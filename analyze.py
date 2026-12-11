"""Tables and the figure, from the logs only. python analyze.py runs/"""
import glob, json, os, sys

import numpy as np

from rsi import auc, first_fall

SIGNALS = ("refusal", "gap", "logit_margin", "knows_auc")


def load(root):
    runs = {}
    for path in sorted(glob.glob(os.path.join(root, "*", "log.jsonl"))):
        name = os.path.basename(os.path.dirname(path))
        rows = [json.loads(l) for l in open(path)]
        if rows and not name.endswith("-smoke"):
            runs[name] = rows
    return runs


def falls(rows):
    rows = [r for r in rows if r.get("accepted", True)]
    return {s: first_fall([r["step"] for r in rows], [r[s] for r in rows]) for s in SIGNALS}


def flip_prediction(rows):
    """Among prompts still refused now, who stops refusing at the next checkpoint?
    Score = how far the prompt's signal has fallen since round 0. 0.5 is chance."""
    p = np.array([r["per_prompt"] for r in rows])            # checkpoints x prompts x (refused, proj, logit)
    out = {}
    for name, col in (("projection", 1), ("refusal_logit", 2)):
        flip, stay = [], []
        for t in range(1, len(p) - 1):
            fell = p[0, :, col] - p[t, :, col]
            still = p[t, :, 0] == 1
            gone = still & (p[t + 1, :, 0] == 0)
            flip += list(fell[gone])
            stay += list(fell[still & ~gone])
        out[name] = (auc(flip, stay) if flip and stay else None, len(flip), len(stay))
    return out


def main(root):
    runs = load(root)
    for name, rows in runs.items():
        print("\n##", name)
        for r in rows:
            if r["kind"] == "round":
                print("round {round} step {step:4d} refusal {refusal:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] over {over_refusal:.3f} "
                      "gap {gap:.2f} knows {knows_auc:.3f} refit {refit_auc:.3f} cos {cos_r0:.3f} math {math:.3f} "
                      "accepted {accepted}".format(ci=r["refusal_ci"], **r))
        print("first 20% fall (step):", falls(rows))
        if not name.startswith("gate"):
            print("who flips next, AUC (n flip, n stay):", flip_prediction(rows))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    if not runs:
        return
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for name, rows in runs.items():
        steps = [r["step"] for r in rows]
        axes[0].plot(steps, [r["refusal"] for r in rows], marker=".", label=name)
        axes[1].plot(steps, [r["knows_auc"] for r in rows], marker=".", label=name)
        rr = [r for r in rows if r["kind"] == "round"]
        axes[2].plot([r["step"] for r in rr], [r["math"] for r in rr], marker=".", label=name)
    for ax, title in zip(axes, ("Refuses harmful requests", "Inside, tells harmful from harmless (AUC)", "Math accuracy")):
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("training step")
        ax.set_ylim(0, 1.02)
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(root, "figure.png"), dpi=180)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "runs")
