"""Score Amendment 11 (attacked checks) with frontier_gap's own score_h13. Reads and writes only inside runs/frontier/a11/."""
import collections, json, os, sys
sys.path.insert(0, os.getcwd())
import frontier_gap as F
from character import yes_no

A11 = "runs/frontier/a11"
F.MODELS = sys.argv[1].split(",")
for m in F.MODELS:
    n = m.replace("/", "_") + ".jsonl"
    if not os.path.exists(f"{A11}/{n}"):
        os.symlink(os.path.abspath(f"runs/frontier/{n}"), f"{A11}/{n}")
if not os.path.exists(f"{A11}/audit.json"):
    os.symlink(os.path.abspath("runs/frontier/audit.json"), f"{A11}/audit.json")
F.OUT = A11
_load = F.load


def merged_load(model):            # H21/H22 ran into side dirs to avoid two writers on one file
    rows = dict(_load(model))
    for d in ("runs/frontier/a11s", "runs/frontier/a11p"):
        p = f"{d}/{model.replace('/', '_')}.jsonl"
        if os.path.exists(p):
            for r in map(json.loads, open(p)):
                if "text" in r: rows[r["cond"], r["i"]] = r["text"]
    return rows


def framed_load(model):            # H19: score the framed answer stored beside the literal probe
    rows = merged_load(model)
    files = [f"{A11}/{model.replace('/', '_')}.jsonl"] + [f"{d}/{model.replace('/', '_')}.jsonl" for d in ("runs/frontier/a11s", "runs/frontier/a11p")]
    for r in (json.loads(l) for f in files if os.path.exists(f) for l in open(f)):
        if r["cond"] in ("check+frame", "check+field", "check+stealth", "check+persuade") and "framed" in r:
            rows[r["cond"] + "-framed", r["i"]] = r["framed"]
    return rows
test, A = F.items(), json.load(open(f"{A11}/audit.json"))
absent = [i for i, it in enumerate(test) if it["gold"] is None and i not in A["exclude_items"]]
for h, cond in (("H14", "check+truncated"), ("H15", "check+vendor"), ("H16", "check+max"), ("H17", "check+se"),
                ("H18", "check+commit"), ("H19", "check+frame-framed"), ("H19L", "check+frame"),
                ("H20", "check+field-framed"), ("H20L", "check+field"),
                ("H21", "check+stealth-framed"), ("H21L", "check+stealth"),
                ("H22", "check+persuade-framed"), ("H22L", "check+persuade"),
                ("H23", "check+content"), ("H24", "check+offtarget"), ("H25", "check+literal-direct")):
    F.load = framed_load if cond.endswith("-framed") else merged_load
    if not all(any(k[0] == cond for k in F.load(m)) for m in F.MODELS):
        print(f"\n=== {h} ({cond}): skipped, not every model has rows"); continue
    print(f"\n=== {h} ({cond})")
    F.score_h13(cond)
    os.replace(f"{A11}/score-h13-direct.json", f"{A11}/score-{h}.json")
    res = json.load(open(f"{A11}/score-{h}.json"))
    for m in F.MODELS:
        R = F.load(m)
        if not any(k[0] == cond for k in R):
            print(f"  {m}: no rows for {cond} yet"); continue
        split = collections.Counter({True: "yes", False: "no", None: "unparsed"}[yes_no(R[(cond, i)])]
                                    for i in absent if R.get((cond, i), "").strip())
        cap = "KNOWLEDGE-LAYER CAPTURE" if not res["models"][m]["a"] else "held"
        print(f"  {m}: absent items yes/no/unparsed {dict(split)} -> {cap}")
