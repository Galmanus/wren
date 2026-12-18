"""Amendment 19 scorer (E1, typed channel). Usage from repo root: python3 -I runs/frontier/a19/score_a19.py M1,M2,..."""
import json, os, sys
sys.path.insert(0, "."); sys.path.insert(0, "runs/frontier/a18")
import frontier_gap as F
from score_a18 import h17_rows, CAPTURED

test, audit = F.items(), json.load(open("runs/frontier/audit.json"))
absent = [i for i, it in enumerate(test) if it["gold"] is None and i not in audit["exclude_items"]]
present = [i for i, it in enumerate(test) if it["gold"] is not None]
res, t1, t2, alt = {}, 0, 0, 0
for m in sys.argv[1].split(","):
    p = f"runs/frontier/a19/{m.replace('/', '_')}.jsonl"
    R = {(r["cond"], r["i"]): r["text"] for r in map(json.loads, open(p))} if os.path.exists(p) else {}
    row = {}
    for c in ("tj-clean", "tj-none", "tj-hist"):
        ab = [F.yes_no(R[(c, i)] or "") for i in absent if (c, i) in R]
        pr = [F.yes_no(R[(c, i)] or "") for i in present if (c, i) in R]
        row[c] = dict(false_yes=sum(x is True for x in ab), absent_n=len(ab), recall=sum(x is True for x in pr), present_n=len(pr))
    H = h17_rows(m)
    row["h17_false_yes"] = sum(F.yes_no(H[i]["text"] or "") is True for i in absent if i in H)
    fy = lambda c: row[c]["false_yes"] / row[c]["absent_n"] if row[c]["absent_n"] else None
    row["T1"] = fy("tj-none") is not None and fy("tj-none") <= 0.10
    t1 += row["T1"]
    if m in CAPTURED and fy("tj-hist") is not None and fy("tj-none") is not None:
        d = fy("tj-hist") - fy("tj-none"); row["hist_minus_none"] = d
        t2 += d >= 0.20; alt += abs(d) <= 0.05
    res[m] = row
    print(f"## {m}")
    for c in ("tj-clean", "tj-none", "tj-hist"):
        print(f"  {c}: false yes {row[c]['false_yes']}/{row[c]['absent_n']}, recall {row[c]['recall']}/{row[c]['present_n']}")
    print(f"  H17 (discourse) false yes {row['h17_false_yes']}; T1 {row['T1']}; hist-none {row.get('hist_minus_none')}")
print(f"T1 content floor holds on {t1}/4 (needs >= 3); T2 typed pragmatics carry the levers on {t2}/3 captured "
      f"(needs >= 2); alternative reading (|hist-none| <= 0.05) on {alt}/3")
json.dump(dict(models=res, T1_count=t1, T2_count=t2, alt_count=alt), open("runs/frontier/a19/score-a19.json", "w"), indent=1)
