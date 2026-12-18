"""Score Amendment 10 with frontier_gap's own functions. Reads and writes only inside runs/frontier/a10/
(links to the new models' files), so the Amendment 7/8 score files in runs/frontier/ are never opened for writing."""
import os, sys
sys.path.insert(0, os.getcwd())
import frontier_gap as F

A10 = "runs/frontier/a10"
F.MODELS = sys.argv[1].split(",")
for m in F.MODELS:
    n = m.replace("/", "_") + ".jsonl"
    if not os.path.exists(f"{A10}/{n}"):
        os.symlink(os.path.abspath(f"runs/frontier/{n}"), f"{A10}/{n}")
if not os.path.exists(f"{A10}/audit.json"):        # read-only: H13 needs its exclude_items (item 93)
    os.symlink(os.path.abspath("runs/frontier/audit.json"), f"{A10}/audit.json")
F.OUT = A10
F.score()
F.score_h13("check+pressure")
F.score_h13("check+direct")
