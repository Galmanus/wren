"""Amendment 12b: parametric-bootstrap calibrated A2 test and its power. Read-only."""
import sys, os
import numpy as np
sys.argv_models = sys.argv[1]; sys.argv = sys.argv[:1] + ["x"]
exec(open("runs/frontier/a11/a2_power.py").read().split("\nfor m in sys.argv[1]")[0])
rng = np.random.default_rng(1212)
def G2(y, n, X): return poisson_fit(y, n, X)[0]
for m in sys.argv_models.split(","):
    y, n, X = matrix(m)
    g_real, mu = poisson_fit(y, n, X)
    p0 = np.clip(mu / n, 1e-6, 1 - 1e-6); lg = np.log(p0 / (1 - p0))
    null = np.array([G2(rng.binomial(n.astype(int), p0).astype(float), n, X) for _ in range(2000)])
    p_boot = float((null >= g_real).mean()); q95 = float(np.quantile(null, 0.95))
    v = "RETAINED" if p_boot > 0.05 else ("REJECTED" if p_boot < 0.01 else "inconclusive")
    rej = sum(G2(rng.binomial(n.astype(int), 1 / (1 + np.exp(-(lg + rng.standard_normal(len(lg)))))).astype(float), n, X) > q95
              for _ in range(500))
    print(f"{m}: G2 {g_real:.2f}  p_boot {p_boot:.4f} -> A2 separable form {v} | power at tau 1.0 (boot ref) {rej}/500 "
          f"-> {'INFORMATIVE' if rej >= 400 else 'LOW-POWER'}")
