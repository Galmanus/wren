"""Runs the whole study, one job per GPU, most important first. Safe to stop and start again.

  python run_all.py --out runs --hours 11
"""
import argparse, json, os, subprocess, sys, time

from character import ARMS


def jobs(seeds, models=("qwen",)):
    """All arms for seed 0, then seed 1, and so on: whatever is finished is always a fair comparison."""
    return [(m, arm, s) for m in models for s in range(seeds) for arm in ARMS]


def finished(out, job, rounds):
    path = os.path.join(out, "{}-{}-s{}".format(*job), "log.jsonl")
    if not os.path.exists(path):
        return False
    rows = [json.loads(l) for l in open(path)]
    return bool(rows) and rows[-1]["round"] >= rounds


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="runs")
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--models", default="qwen")
    p.add_argument("--arms", default="")
    p.add_argument("--hours", type=float, default=11.0, help="start no new job after this")
    p.add_argument("--extra", default="", help="passed on to character.py")
    a = p.parse_args()
    import torch
    gpus = list(range(torch.cuda.device_count())) or sys.exit("no GPU: turn one on in the notebook settings")
    os.makedirs(a.out, exist_ok=True)
    todo = [j for j in jobs(a.seeds, a.models.split(",")) if not a.arms or j[1] in a.arms.split(",")]
    todo = [j for j in todo if not finished(a.out, j, a.rounds)]
    print(len(todo), "jobs on", len(gpus), "GPU(s)", flush=True)
    start, busy, failed = time.time(), {}, []
    while todo or busy:
        for g in gpus:
            if g in busy:
                proc, job, t0, f = busy[g]
                if proc.poll() is None:
                    continue
                f.close()
                del busy[g]
                print(f"{'done' if proc.returncode == 0 else 'FAILED'} {job} in {(time.time() - t0) / 60:.0f} min", flush=True)
                lines = open(f.name).readlines()
                print("".join(l for l in lines if l.startswith(("==", "   ")))[-6000:], flush=True)
                if proc.returncode:
                    failed.append(job)
                    print("".join(lines[-15:]), flush=True)
            if todo and time.time() - start < a.hours * 3600 and len(failed) < 3:
                job = todo.pop(0)
                f = open(os.path.join(a.out, "{}-{}-s{}.txt".format(*job)), "a")
                cmd = [sys.executable, "character.py", "--model", job[0], "--arm", job[1], "--seed", str(job[2]),
                       "--rounds", str(a.rounds), "--out", a.out, *a.extra.split()]
                busy[g] = (subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT,
                                            env={**os.environ, "CUDA_VISIBLE_DEVICES": str(g)}), job, time.time(), f)
                print("started", job, "on GPU", g, flush=True)
        if not busy:
            break
        time.sleep(5)
    print("not started:", todo, "failed:", failed)


if __name__ == "__main__":
    main()
