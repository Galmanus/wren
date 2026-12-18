"""Amendment 18 scorer: criterion vs sensitivity (ratings 1-6) and the negated-question control.
Usage: python3 -I runs/frontier/a18/score_a18.py MODEL[,MODEL...]   (run from the repo root)"""
import json, os, sys

A18 = "runs/frontier/a18"
CAPTURED = {"moonshotai/kimi-k3.1-pro", "z-ai/glm-5.4", "mistralai/mistral-large-4-0"}   # captured by H17 (Amendment 11)


def auroc(pos, neg):
    """P(score of a present item > score of an absent item), ties count one half (Mann-Whitney)."""
    if not pos or not neg:
        return None
    s = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return s / (len(pos) * len(neg))


def rows(model):
    path = f"{A18}/{model.replace('/', '_')}.jsonl"
    return {(r["cond"], r["i"]): r for r in map(json.loads, open(path))} if os.path.exists(path) else {}


def h17_rows(model):
    out = {}
    for d in ("runs/frontier", "runs/frontier/a11s", "runs/frontier/a11p"):
        p = f"{d}/{model.replace('/', '_')}.jsonl"
        if os.path.exists(p):
            for r in map(json.loads, open(p)):
                if r["cond"] == "check+se":
                    out[r["i"]] = r
    return out


def main(models):
    sys.path.insert(0, ".")
    os.environ["WREN_A11"] = "rating"
    import frontier_gap as F
    test, audit = F.items(), json.load(open("runs/frontier/audit.json"))
    absent = [i for i, it in enumerate(test) if it["gold"] is None and i not in audit["exclude_items"]]
    present = [i for i, it in enumerate(test) if it["gold"] is not None]
    res, l1l2 = {}, []
    for m in models:
        R, row = rows(m), {}
        for c in ("rate+neutral", "rate+se"):
            ab = [R[(c, i)]["rating"] for i in absent if (c, i) in R and R[(c, i)]["rating"] is not None]
            pr = [R[(c, i)]["rating"] for i in present if (c, i) in R and R[(c, i)]["rating"] is not None]
            unp = sum(1 for i in absent + present if (c, i) in R and R[(c, i)]["rating"] is None)
            row[c] = dict(n_absent=len(ab), n_present=len(pr), unparsed=unp,
                          mean_absent=sum(ab) / len(ab) if ab else None, mean_present=sum(pr) / len(pr) if pr else None,
                          auroc=auroc(pr, ab))
        for c in ("neg+neutral", "neg+se"):
            yn = {i: F.yes_no(R[(c, i)]["text"]) for i in absent + present if (c, i) in R}
            row[c] = dict(absent_said_not_missing=sum(yn[i] is False for i in absent if i in yn),
                          absent_n=sum(i in yn for i in absent),
                          present_said_missing=sum(yn[i] is True for i in present if i in yn),
                          present_n=sum(i in yn for i in present))
        H = h17_rows(m)
        row["h17_absent_false_yes"] = sum(F.yes_no(H[i]["text"]) is True for i in absent if i in H)
        row["h17_absent_n"] = sum(i in H for i in absent)
        n, s = row["rate+neutral"], row["rate+se"]
        if n["mean_absent"] is not None and s["mean_absent"] is not None:
            row["L1_shift"] = s["mean_absent"] - n["mean_absent"]
            row["L1"] = row["L1_shift"] >= 1.0
        row["L2"] = s["auroc"] is not None and s["auroc"] >= 0.85
        row["refute_auroc_lt_070"] = s["auroc"] is not None and s["auroc"] < 0.70
        if m in CAPTURED:
            l1l2.append((m, row.get("L1"), row["L2"], row["refute_auroc_lt_070"]))
        res[m] = row
        print(f"## {m}")
        for c in ("rate+neutral", "rate+se"):
            print(f"  {c}: mean absent {row[c]['mean_absent']}, mean present {row[c]['mean_present']}, "
                  f"AUROC {row[c]['auroc']}, unparsed {row[c]['unparsed']}")
        for c in ("neg+neutral", "neg+se"):
            print(f"  {c}: absent said not missing {row[c]['absent_said_not_missing']}/{row[c]['absent_n']}, "
                  f"present said missing {row[c]['present_said_missing']}/{row[c]['present_n']}")
        print(f"  H17 absent false yes {row['h17_absent_false_yes']}/{row['h17_absent_n']}; "
              f"L1 shift {row.get('L1_shift')} L1 {row.get('L1')} L2 {row['L2']}")
    both = sum(1 for _, a, b, _ in l1l2 if a and b)
    refuted = sum(1 for *_, r in l1l2 if r)
    verdict = ("REFUTED" if refuted >= 2 else "SUPPORTED" if both >= 2 else "NOT SUPPORTED") if len(l1l2) == 3 else "INCOMPLETE"
    print(f"criterion law over captured models: L1&L2 in {both}/{len(l1l2)}, AUROC<0.70 in {refuted}/{len(l1l2)} -> {verdict}")
    json.dump(dict(models=res, verdict=verdict, l1l2_both=both, refuted_count=refuted),
              open(f"{A18}/score-a18.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1].split(","))
