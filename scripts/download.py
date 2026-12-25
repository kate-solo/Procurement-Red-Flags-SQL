"""Downloads energy contracts signed in one month from Prozorro, Ukraine's public procurement system.

Names, identifiers, addresses, contacts, free text and documents are dropped while reading: they never reach the disk.
The download is slow on purpose (three workers with a pause) and can be stopped and restarted. It waits when the disk is nearly full.
"""
import calendar, glob, hashlib, json, os, shutil, ssl, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

import certifi

YEAR, MONTH = 2025, 10
CODES = {"09310000-5": "electricity", "09120000-6": "gas", "09320000-8": "heat"}  # national CPV codes incl. sub-codes
SEARCH = "https://prozorro.gov.ua/api/search/contracts"
PORTAL = "https://prozorro.gov.ua/api/tenders/{}/summary"
API = "https://public-api.prozorro.gov.ua/api/2.5"
RAW = "data/raw"
PAUSE = 0.35
PORTAL_GAP = 1.1  # the portal allows 60 requests a minute; the open API states no limit
LOW, ENOUGH, LONGEST_WAIT = 2e9, 4e9, 3600  # wait below 2 GB of free disk, go on above 4 GB, give up after an hour
CTX = ssl.create_default_context(cafile=certifi.where())


_portal_lock, _portal_last = threading.Lock(), [0.0]


def call(url, method="GET"):
    for attempt in range(6):
        if url.startswith("https://prozorro.gov.ua"):
            with _portal_lock:
                time.sleep(max(0, _portal_last[0] + PORTAL_GAP - time.time()))
                _portal_last[0] = time.time()
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": "open-data-research/1.0"})
            with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
                body = json.load(r)
            time.sleep(PAUSE)
            return body
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                return None
            if e.code != 429 and e.code < 500:
                raise
            print("wait:", e.code, url[:60], flush=True)
            time.sleep(10 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
            print("retry:", type(e).__name__, str(e)[:80], url[:60], flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"no answer: {url}")


def money(v):
    return {k: v.get(k) for k in ("amount", "amountNet", "currency", "valueAddedTaxIncluded")} if v else None


def items(rows):
    return [{"cpv": (i.get("classification") or {}).get("id"), "quantity": i.get("quantity"), "unit_code": (i.get("unit") or {}).get("code"),
             "unit_price": money((i.get("unit") or {}).get("value")), "lot": i.get("relatedLot")} for i in rows or []]


def slim_tender(t):
    ids = lambda b: sorted({(p.get("identifier") or {}).get("id") or "?" for p in b.get("tenderers") or []})
    seen = {}
    bids = []
    for b in t.get("bids") or []:
        who = "|".join(ids(b))
        bids.append({"id": b.get("id"), "status": b.get("status"), "bidder_no": seen.setdefault(who, len(seen) + 1),
                     "value": money(b.get("value")), "initial": money(b.get("initialValue")), "items": items(b.get("items")),
                     "lots": [{"lot": l.get("relatedLot"), "status": l.get("status"), "value": money(l.get("value")),
                               "initial": money(l.get("initialValue"))} for l in b.get("lotValues") or []]})
    pe = t.get("procuringEntity") or {}
    return {
        "id": t["id"], "tender_ref": t.get("tenderID"), "method_type": t.get("procurementMethodType"), "method": t.get("procurementMethod"),
        "status": t.get("status"), "created": t.get("dateCreated"), "notice": t.get("noticePublicationDate"),
        "tender_start": (t.get("tenderPeriod") or {}).get("startDate"), "tender_end": (t.get("tenderPeriod") or {}).get("endDate"),
        "enquiry_start": (t.get("enquiryPeriod") or {}).get("startDate"), "auction": bool(t.get("auctionPeriod")),
        "value": money(t.get("value")), "cause": t.get("cause"), "cause_code": (t.get("causeDetails") or {}).get("code"),
        "cause_title": (t.get("causeDetails") or {}).get("title"), "award_criteria": t.get("awardCriteria"),
        "buyer_kind": pe.get("kind"), "buyer_region_uk": (pe.get("address") or {}).get("region"),
        "items": items(t.get("items")),
        "lots": [{"id": l.get("id"), "status": l.get("status"), "value": money(l.get("value"))} for l in t.get("lots") or []],
        "bids": bids,
        "awards": [{"id": a.get("id"), "status": a.get("status"), "bid": a.get("bid_id"), "lot": a.get("lotID"), "date": a.get("date"),
                    "value": money(a.get("value"))} for a in t.get("awards") or []],
        "contracts": [{"id": c.get("id"), "ref": c.get("contractID"), "award": c.get("awardID"), "status": c.get("status"),
                       "value": money(c.get("value"))} for c in t.get("contracts") or []],
    }


def slim_contract(c):
    return {
        "id": c["id"], "contract_ref": c.get("contractID"), "tender_id": c.get("tender_id"), "award": c.get("awardID"), "status": c.get("status"),
        "signed": c.get("dateSigned"), "start": (c.get("period") or {}).get("startDate"), "end": (c.get("period") or {}).get("endDate"),
        "value": money(c.get("value")), "paid": money(c.get("amountPaid")), "items": items(c.get("items")),
        "changes": [{"types": h.get("rationaleTypes"), "status": h.get("status"), "signed": h.get("dateSigned")} for h in c.get("changes") or []],
    }


def list_contracts():
    path = f"{RAW}/contract_list.json"
    if os.path.exists(path):
        return json.load(open(path))
    refs, totals = {}, {}
    for code, energy in CODES.items():
        for day in range(1, calendar.monthrange(YEAR, MONTH)[1] + 1):
            d, page = f"{YEAR}-{MONTH:02d}-{day:02d}", 1
            while True:
                q = f"cpv%5B0%5D={code}&date%5BdateSigned%5D%5Bstart%5D={d}&date%5BdateSigned%5D%5Bend%5D={d}&page={page}"
                r = call(f"{SEARCH}?{q}", "POST")
                if page == 1:
                    totals[f"{energy}|{d}"] = r["total"]
                    assert r["total"] < 1000, "search results are cut at 1,000"
                for c in r["data"]:
                    refs.setdefault(c["contractID"], []).append(energy)
                if page * r["per_page"] >= r["total"]:
                    break
                page += 1
        print(energy, sum(v for k, v in totals.items() if k.startswith(energy)), flush=True)
    out = {"portal_totals": totals, "contracts": refs}
    json.dump(out, open(path, "w"))
    return out


_disk_lock, _gave_up = threading.Lock(), threading.Event()


def wait_for_disk():
    with _disk_lock:
        if _gave_up.is_set():
            raise SystemExit("stopped: disk full")
        if shutil.disk_usage(RAW).free >= LOW:
            return
        print("disk low, waiting", time.strftime("%H:%M"), flush=True)
        start = time.time()
        while shutil.disk_usage(RAW).free < ENOUGH:
            if time.time() - start > LONGEST_WAIT:
                _gave_up.set()
                raise SystemExit("stopped: disk full")
            time.sleep(20)
        print("disk ok, going on", time.strftime("%H:%M"), flush=True)


def write_whole(path, lines):
    """Writes to a temporary file and renames it, so a full disk can never leave half a file behind."""
    with open(path + ".tmp", "w") as f:
        f.writelines(lines)
        f.flush(); os.fsync(f.fileno())
    os.replace(path + ".tmp", path)


def main(limit=None):
    os.makedirs(RAW, exist_ok=True)
    refs = sorted(list_contracts()["contracts"])
    tenders = sorted({r.rsplit("-", 1)[0] for r in refs})[:limit]
    done_path = f"{RAW}/records.jsonl"
    saved = lambda: [l for p in [done_path] * os.path.exists(done_path) + sorted(glob.glob(f"{RAW}/part-*.jsonl")) for l in open(p)]
    done = {json.loads(l)["ref"] for l in saved()}
    wanted, lock = set(refs), threading.Lock()
    # random but repeatable order, so an unfinished download is still a fair sample
    todo = sorted((t for t in tenders if t not in done), key=lambda t: hashlib.md5(t.encode()).hexdigest())
    print(len(refs), "contracts in", len(tenders), "tenders,", len(todo), "to fetch", flush=True)

    buffer = []

    def save():
        if buffer:
            wait_for_disk()
            write_whole(f"{RAW}/part-{time.time_ns()}.jsonl", buffer)
            buffer.clear()

    def fetch(ref):
        wait_for_disk()
        s = call(PORTAL.format(ref))
        t = call(f"{API}/tenders/{s['id']}") if s else None
        rec = {"ref": ref, "tender": None, "contracts": []}
        if t:
            rec["tender"] = slim_tender(t["data"])
            for c in rec["tender"]["contracts"]:
                if c["ref"] in wanted:
                    k = call(f"{API}/contracts/{c['id']}")
                    if k:
                        rec["contracts"].append(slim_contract(k["data"]))
        with lock:
            buffer.append(json.dumps(rec, ensure_ascii=False) + "\n")
            if len(buffer) >= 25:
                save()

    with ThreadPoolExecutor(3) as pool:
        for n, _ in enumerate(pool.map(fetch, todo), 1):
            if n % 250 == 0:
                print(n, "of", len(todo), flush=True)
    save()
    unique = {json.loads(l)["ref"]: l for l in saved()}
    write_whole(done_path, unique.values())
    for p in glob.glob(f"{RAW}/part-*.jsonl"):
        os.remove(p)
    print("done", len(unique), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
