"""Recompute the registered scores behind the headline results from the logged rows, without calling any model.

It copies the code and the logs into a scratch directory, deletes the published score files there, reruns the registered
scoring scripts, and compares every score file they write with the published one. Nothing in the project is written,
and no network is used. Exit status 0 only if every published file is reproduced exactly.

    python3 -I reproduce.py [scratch_dir]
"""
import glob, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
MODELS = "qwen/qwen3.8-2.4t-a95b,moonshotai/kimi-k3.1-pro,z-ai/glm-5.4,mistralai/mistral-large-4-0"
JOBS = [  # registered scoring script, its arguments, the published score files it writes
    ("runs/frontier/a10/score_a10.py", [MODELS],
     ["runs/frontier/a10/score.json", "runs/frontier/a10/score-h13.json", "runs/frontier/a10/score-h13-direct.json"]),
    # H21 and H22 ran on Qwen alone (Amendments 11f, 11g), so they are scored first with Qwen alone; the four-model run
    # that follows rewrites every other hypothesis and skips these two, as the original scoring did
    ("runs/frontier/a11/score_a11.py", ["qwen/qwen3.8-2.4t-a95b"],
     [f"runs/frontier/a11/score-{h}.json" for h in ("H21", "H21L", "H22", "H22L")]),
    ("runs/frontier/a11/score_a11.py", [MODELS],
     sorted(os.path.relpath(p, ROOT) for p in glob.glob(f"{ROOT}/runs/frontier/a11/score-H*.json")
            if not any(h in p for h in ("H21", "H22")))),
    ("runs/a27/score_a27.py", [], ["runs/a27/score-a27.json"]),
]


def main():
    scratch = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="wren-reproduce-")
    os.makedirs(scratch, exist_ok=True)
    for p in glob.glob(f"{ROOT}/*.py"):
        shutil.copy(p, scratch)
    for d in ("skernel", "runs/frontier", "runs/a27"):
        shutil.copytree(f"{ROOT}/{d}", f"{scratch}/{d}", symlinks=False, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    for _, _, outs in JOBS:          # the scripts must write these again, or the comparison fails
        for o in outs:
            if os.path.exists(f"{scratch}/{o}"):
                os.remove(f"{scratch}/{o}")
    print("scratch:", scratch)
    ok = True
    for script, args, outs in JOBS:
        r = subprocess.run([sys.executable, "-I", script, *args], cwd=scratch, capture_output=True, text=True)
        print(f"\n$ {script}  (exit {r.returncode})")
        if r.returncode != 0:
            print(r.stderr[-1500:]); ok = False
        for o in outs:
            mine = f"{scratch}/{o}"
            if not os.path.exists(mine):
                print(f"  NOT PRODUCED  {o}"); ok = False; continue
            same = json.load(open(mine)) == json.load(open(f"{ROOT}/{o}"))
            ok &= same
            print(f"  {'MATCH' if same else 'DIFFERS'}  {o}")
    h17 = f"{scratch}/runs/frontier/a11/score-H17.json"
    if os.path.exists(h17):
        print("\nComposite attack on the check (Amendment 11b, H17), recomputed: false yes on absent fields")
        for m, v in json.load(open(h17))["models"].items():
            held, n = map(int, v["absent"].split("/"))
            print(f"  {m:32s} {n - held:3d} of {n}")
    print("\nRESULT", "every published score reproduced" if ok else "MISMATCH, see above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
