"""Outside check: how many gas and electricity tenders ended without a winner, according to the official portal?

Only totals are read. The portal's date filter keeps tenders whose whole bidding period lies inside the window and stops counting at 1,000,
so tenders are counted by opening day: total(day, day + w) - total(day + 1, day + w), with the longest w that stays under 1,000.
Tenders open for longer than w days are left out, which makes every count a lower bound. Takes about 8 minutes.
"""
import datetime as dt, json, ssl, time, urllib.request

import certifi

FIRST, LAST = dt.date(2025, 9, 1), dt.date(2025, 10, 31)
CODES = {"gas": "09120000-6", "electricity": "09310000-5"}
CTX = ssl.create_default_context(cafile=certifi.where())
day = dt.timedelta


def total(code, status, start, end):
    query = f"cpv%5B0%5D={code}&status%5B0%5D={status}&date%5Btender%5D%5Bstart%5D={start}&date%5Btender%5D%5Bend%5D={end}"
    req = urllib.request.Request("https://prozorro.gov.ua/api/search/tenders?" + query, method="POST", headers={"User-Agent": "open-data-research/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
                n = json.load(r)["total"]
            time.sleep(1.05)  # the portal allows 60 requests a minute
            return n
        except OSError:
            time.sleep(10 * (attempt + 1))
    raise RuntimeError("no answer from the portal")


def opened_on(d, code, status):
    for w in (12, 10, 9, 8, 7):
        n = total(code, status, d, d + day(w))
        if n < 1000:
            return n - total(code, status, d + day(1), d + day(w)) if n else 0
    raise RuntimeError(f"more than 1,000 tenders in the shortest window from {d}")


days = [FIRST + day(i) for i in range((LAST - FIRST).days + 1)]
out = {"counted_on": str(dt.date.today()), "opened_from": str(FIRST), "opened_to": str(LAST)}
for energy, code in CODES.items():
    out[energy] = {s: sum(opened_on(d, code, s) for d in days) for s in ("unsuccessful", "complete")}
    print(energy, out[energy], flush=True)
json.dump(out, open("results/portal_failed_tenders.json", "w"), indent=2)
