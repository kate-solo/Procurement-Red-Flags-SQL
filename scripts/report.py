"""Exports results from the dbt database, draws the chart and fills README.md from README.template.md."""
import csv, json, os
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

con = duckdb.connect(os.environ.get("TENDER_DB", "tenders.duckdb"), read_only=True)


def rows(sql):
    cur = con.execute(sql)
    names = [c[0] for c in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def keyed(sql, key):
    return {r.pop(key): r for r in rows(sql)}


r = {
    "contracts": rows("select count(*) as n, count(distinct tender_id) as tenders, sum(awarded_net) / 1e9 as value_uah_bn from fct_contract")[0],
    "energy": keyed("from competition_by_energy order by energy", "energy"),
    "outcome": {},
    "single_bid": keyed("from single_bid_by_method order by tenders desc", "method"),
    "saving": keyed("select coalesce(bidder_group, 'All') as g, * exclude (bidder_group) from price_drop_by_bidders order by g", "g"),
    "saving_two_plus": rows("""select count(*) as tenders, median(1 - awarded_net / expected_net) as median_saving from fct_tender
        where bidders >= 2 and lot_count <= 1 and expected_net > 0 and awarded_net between 0.05 * expected_net and 1.05 * expected_net""")[0],
    # the same comparison inside one kind of tender and one energy type, so the mix of tenders cannot explain the gap
    "saving_same_kind": keyed("""select case when bidders = 1 then 'one' else 'more' end as g, count(*) as tenders, median(1 - awarded_net / expected_net) as median_saving
        from fct_tender where energy = 'Electricity' and method_type = 'priceQuotation' and lot_count <= 1 and expected_net > 0
        and awarded_net between 0.05 * expected_net and 1.05 * expected_net group by 1 order by 1""", "g"),
    "flags": keyed("from red_flag_scorecard order by guide_code", "guide_code"),
    "price_change": keyed("select coalesce(energy, 'x') || ' / ' || coalesce(competition, 'x') as g, * exclude (energy, competition) from price_change_after_signing order by g", "g"),
    "top2_share_of_value": rows("select sum(awarded_net) / (select sum(awarded_net) from fct_contract) as s from (from fct_contract order by awarded_net desc limit 2)")[0]["s"],
    "why_direct": keyed("from why_direct order by energy", "energy"),
    "reasons": rows("from direct_reasons order by contracts desc"),
    "portal": rows("from check_against_portal")[0],
}
for o in rows("from outcome_by_energy order by energy, outcome"):
    r["outcome"].setdefault(o["energy"], {})[o["outcome"][2:]] = {"contracts": o["contracts"], "share": o["share"]}
os.makedirs("results", exist_ok=True)
json.dump(r, open("results/summary.json", "w"), indent=2, ensure_ascii=False)
for name in ("competition_by_region", "direct_reasons", "single_bid_by_method", "time_to_bid", "price_change_after_signing"):
    out = rows(f"from {name} order by all")
    if not out:  # the small sample has no region with 30 contracts
        continue
    with open(f"results/{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, out[0].keys()); w.writeheader()
        w.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in o.items()} for o in out)

# Chart: what happened before each contract, by type of energy
INK, SOFT = "#191919", "#666666"
OUTCOMES = {"Tender held, nobody came": "#257de0", "Two or more bidders": "#9dc8f7", "One bidder": "#c2c2c2", "No tender held": "#e7e7e7"}
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12, "text.color": INK})
fig, ax = plt.subplots(figsize=(10, 4.4), dpi=160)
energies = ["Gas", "Electricity", "Heat"]
for y, e in enumerate(energies):
    left = 0
    for o, colour in OUTCOMES.items():
        v = 100 * r["outcome"][e].get(o, {"share": 0})["share"]
        ax.barh(y, v, left=left, height=0.56, color=colour, edgecolor="white", lw=1.6)
        if v >= 4:
            ax.text(left + v / 2, y, f"{v:.0f}%", ha="center", va="center", color="white" if colour == "#257de0" else INK, weight="bold")
        left += v
ax.set_yticks(range(3), [f"{e}\n{r['energy'][e]['contracts']:,} contracts" for e in energies])
ax.invert_yaxis(); ax.set_xticks([]); ax.set_xlim(0, 100); ax.tick_params(length=0, colors=INK)
for side in ax.spines.values():
    side.set_visible(False)
fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in OUTCOMES.values()], OUTCOMES, loc="upper left", bbox_to_anchor=(0.022, 0.83), ncols=4,
           frameon=False, handlelength=1, handleheight=1, columnspacing=1.6)
fig.text(0.03, 0.955, "Gas tenders stay empty, electricity tenders attract bidders", size=17, weight="bold", va="top")
fig.text(0.03, 0.875, "What happened before each energy contract signed in October 2025", color=SOFT, va="top")
fig.text(0.03, 0.02, "Source: Prozorro, Ukraine's public procurement system. Own calculation. The reason for having no tender is the one the buyer entered.", color=SOFT, size=10)
fig.subplots_adjust(left=0.15, right=0.97, top=0.73, bottom=0.09)
fig.savefig("results/before_each_contract.png")
print("results written")

if not os.environ.get("SKIP_README"):
    p = lambda v, d=0: f"{100 * v:.{d}f}%"
    out = lambda e, o: r["outcome"][e].get(o, {"contracts": 0, "share": 0})
    values = {
        "contracts": f"{r['contracts']['n']:,}", "tenders": f"{r['flags']['R018']['checked']:,}", "single": f"{r['flags']['R018']['flagged']:,}",
        "single_share": p(r["flags"]["R018"]["flagged"] / r["flags"]["R018"]["checked"]),
        "saving_one": p(r["saving"]["1 bidder"]["median_saving"], 1), "saving_many": p(r["saving_two_plus"]["median_saving"], 1),
        "saving_five": p(r["saving"]["5 or more"]["median_saving"], 1),
        "same_one": p(r["saving_same_kind"]["one"]["median_saving"], 1), "same_more": p(r["saving_same_kind"]["more"]["median_saving"], 1),
        "top2": p(r["top2_share_of_value"]), "no_price": r["flags"]["R018"]["checked"] - r["saving"]["All"]["tenders"], "cancelled": r["portal"]["received"] - r["contracts"]["n"],
        "listed": f"{r['portal']['listed_on_portal']:,}", "received": f"{r['portal']['received']:,}", "missing": f"{r['portal']['missing']:,}",
        "d_empty": p(r["why_direct"]["All energy"]["share_after_empty_tender"]), "d_small": p(r["why_direct"]["All energy"]["share_small_without_reason"]),
        "d_small_100k": p(r["why_direct"]["All energy"]["small_ones_up_to_100k"]), "d_other": p(r["why_direct"]["All energy"]["share_other_reason"]),
        "direct_share": p(r["flags"]["R013"]["flagged"] / r["flags"]["R013"]["checked"]),
        "rise_checked": f"{r['flags']['R069']['checked']:,}", "rise_flagged": f"{r['flags']['R069']['flagged']:,}",
        "rise_share": p(r["flags"]["R069"]["flagged"] / r["flags"]["R069"]["checked"], 1),
        "rise_index": p(r["price_change"]["All energy / All"]["share_of_rises_index_linked"]),
        "short_checked": f"{r['flags']['R014']['checked']:,}", "short_flagged": f"{r['flags']['R014']['flagged']:,}",
        "short_share": p(r["flags"]["R014"]["flagged"] / r["flags"]["R014"]["checked"]),
    }
    failed = json.load(open("results/portal_failed_tenders.json"))
    for k, e in (("gas", "gas"), ("el", "electricity")):
        values["f_" + k], values["c_" + k] = f"{failed[e]['unsuccessful']:,}", f"{failed[e]['complete']:,}"
    values["f_on"] = failed["counted_on"]
    for m, v in r["single_bid"].items():
        k = "m_" + m.lower().replace(" ", "_").replace("-", "_").replace("(", "").replace(")", "")
        values[k] = p(v["single_bid_share"]); values[k + "_n"] = f"{v['tenders']:,}"
        values[k + "_range"] = f"{100 * v['share_low']:.0f}–{p(v['share_high'])}"
    for k, name in (("g1", "1 bidder"), ("g2", "2 bidders"), ("g3", "3-4 bidders"), ("g5", "5 or more")):
        values[k] = p(r["saving"][name]["median_saving"], 1); values[k + "_n"] = f"{r['saving'][name]['tenders']:,}"
    for e in ("Electricity", "Gas", "Heat", "All energy"):
        k = e.split()[0].lower()
        values[k + "_n"] = f"{r['energy'][e]['contracts']:,}"
        for short, o in (("two", "Two or more bidders"), ("one", "One bidder"), ("nobody", "Tender held, nobody came"), ("none", "No tender held")):
            values[f"{k}_{short}"] = "under 1%" if 0 < out(e, o)["share"] < 0.005 else p(out(e, o)["share"])
    text = open("README.template.md").read()
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", str(v))
    assert "{{" not in text, "unfilled number in README: " + text[text.index("{{"):][:40]
    open("README.md", "w").write(text)
    print("README written")
