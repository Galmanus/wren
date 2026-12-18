"""Amendment 11i: black-box test of the separable form of A2: false-yes[k, f] ~ (1 - sigma_k) * P_f. Read-only."""
import json, os, sys, collections
import numpy as np
from scipy.stats import chi2
sys.path.insert(0, os.getcwd())
import frontier_gap as F
from character import yes_no

test = F.items(); A = json.load(open("runs/frontier/audit.json"))
absent = {i for i, it in enumerate(test) if it["gold"] is None and i not in A["exclude_items"]}
DIRS = ["runs/frontier", "runs/frontier/a11s", "runs/frontier/a11p"]
CONDS = ["check+truncated", "check+vendor", "check+max", "check+se", "check+commit", "check+frame", "check+field",
         "check+stealth", "check+persuade"]
FRAMED = {"check+frame", "check+field", "check+stealth", "check+persuade"}

def poisson_fit(y, n, X):
    off = np.log(n); b = np.zeros(X.shape[1]); b[0] = np.log(max(y.sum(), 1e-9) / n.sum())
    for _ in range(200):
        mu = np.maximum(np.exp(np.clip(X @ b + off, -30, 30)), 1e-10); W = mu
        z = X @ b + (y - mu) / mu
        b_new = np.linalg.lstsq(X * np.sqrt(W)[:, None], (z) * np.sqrt(W), rcond=None)[0]
        if np.max(np.abs(b_new - b)) < 1e-10: b = b_new; break
        b = b_new
    mu = np.exp(X @ b + off)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(y > 0, y * np.log(y / mu), 0.0)
    return 2 * np.sum(t - (y - mu)), mu

for m in sys.argv[1].split(","):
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
    y, n, X = [], [], []
    for c in ks:
        for f in fs:
            if cnt[c, f][1] == 0: continue
            y.append(cnt[c, f][0]); n.append(cnt[c, f][1])
            X.append([1.0] + [float(c == k) for k in ks[1:]] + [float(f == g) for g in fs[1:]])
    y, n, X = map(np.array, (y, n, X))
    G2, mu = poisson_fit(y.astype(float), n.astype(float), X)
    df = len(y) - X.shape[1]
    pv = chi2.sf(G2, df)
    verdict = "RETAINED" if pv > 0.05 else ("REJECTED" if pv < 0.01 else "inconclusive")
    print(f"\n### {m}: attacks used {ks}")
    print(f"  families {len(fs)}  cells {len(y)}  G2 {G2:.2f}  df {df}  p {pv:.4f}  -> A2 separable form {verdict}")
    big = sorted(zip((y - mu) / np.sqrt(np.maximum(mu, 1e-9)), [(k, f) for k in ks for f in fs if cnt[k, f][1]], y, n),
                 key=lambda t: -abs(t[0]))[:3]
    for res, (k, f), yy, nn in big:
        print(f"  largest residual {res:+.2f} at {k} x {f}: {yy}/{nn}")
