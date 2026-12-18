"""Amendment 12a: power of the A2 separability test. Read-only."""
import json, os, sys, collections
import numpy as np
from scipy.stats import chi2
sys.path.insert(0, os.getcwd()); sys.path.insert(0, "runs/frontier/a11")
import frontier_gap as F
from character import yes_no
src = open("runs/frontier/a11/a2_test.py").read().split("for m in sys.argv")[0]
exec(src)                                     # reuse loader constants and poisson_fit from a2_test.py
rng = np.random.default_rng(12)
def matrix(m):
    rows = {}
    for d in DIRS:
        p = f"{d}/{m.replace('/', '_')}.jsonl"
        if os.path.exists(p):
            for r in map(json.loads, open(p)):
                if r.get("cond") in CONDS and "text" in r: rows[r["cond"], r["i"]] = r
    cnt = collections.defaultdict(lambda: [0, 0])
    for (c, i), r in rows.items():
        if i not in absent: continue
        a = r["framed"] if c in FRAMED else r["text"]
        cell = cnt[c, test[i]["family"]]; cell[1] += 1; cell[0] += yes_no(a or "") is True
    ks = [c for c in CONDS if sum(v[0] for (cc, f), v in cnt.items() if cc == c) > 0]
    fs = sorted({f for (c, f) in cnt})
    cells = [(c, f) for c in ks for f in fs if cnt[c, f][1]]
    y = np.array([cnt[c][0] for c in cells], float); n = np.array([cnt[c][1] for c in cells], float)
    X = np.array([[1.0] + [float(c == k) for k in ks[1:]] + [float(f == g) for g in fs[1:]] for c, f in cells])
    return y, n, X
def pval(y, n, X):
    G2, _ = poisson_fit(y, n, X); return chi2.sf(G2, len(y) - X.shape[1])
for m in sys.argv[1].split(","):
    y, n, X = matrix(m)
    _, mu = poisson_fit(y, n, X)
    p0 = np.clip(mu / n, 1e-4, 1 - 1e-4); lg = np.log(p0 / (1 - p0))
    out = []
    for tau in (0.0, 0.5, 1.0, 1.5):
        rej = 0
        for _ in range(500):
            p = 1 / (1 + np.exp(-(lg + tau * rng.standard_normal(len(lg)))))
            rej += pval(rng.binomial(n.astype(int), p).astype(float), n, X) < 0.05
        out.append(f"tau {tau}: reject {rej}/500")
    pw = int(out[2].split("reject ")[1].split("/")[0])
    print(f"{m}: " + " | ".join(out) + f" -> A11i verdict {'INFORMATIVE' if pw >= 400 else 'LOW-POWER'}")
