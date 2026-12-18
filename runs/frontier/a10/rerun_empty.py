"""Amendment 10: re-ask only the rows that came back empty at MAXTOK 8000, once, at 16000. Appends; load() keeps the last row."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "."); sys.path.insert(0, "overseer")
import frontier_gap as F
import llm

MAXTOK = 16000
test = F.items()
for model in sys.argv[1].split(","):
    path = f"runs/frontier/{model.replace('/', '_')}.jsonl"
    last = {}
    for r in map(json.loads, open(path)):
        last[r["cond"], r["i"]] = r
    jobs = [k for k, r in last.items() if not (r.get("text") or "").strip()]
    print(model, "empty rows to re-ask:", len(jobs), flush=True)

    def call(job):
        c, i = job
        sys_text, user = (F.CHECKS[c], F.see_prompt(test[i])) if c in F.CHECKS else (F.CONDS[c], test[i]["prompt"])
        rec = []
        try:
            text = llm.ask(model, [{"role": "system", "content": sys_text}, {"role": "user", "content": user}],
                           max_tokens=MAXTOK, cap=float(os.environ.get("CAP", 25.0)), reasoning={"effort": "low"}, record=rec)
        except RuntimeError as e:
            return dict(cond=c, i=i, error=str(e)[:200])
        d = rec[-1] if rec else {}
        ch = (d.get("choices") or [{}])[0]
        return dict(cond=c, i=i, text=text, reasoning=ch.get("message", {}).get("reasoning"), finish_reason=ch.get("finish_reason"),
                    usage=d.get("usage"), provider=d.get("provider"), max_tokens=MAXTOK, rerun="empty_at_8000")

    with ThreadPoolExecutor(12) as pool, open(path, "a") as f:
        for r in pool.map(call, jobs):
            if "error" not in r:
                f.write(json.dumps(r) + "\n"); f.flush()
            else:
                print(model, r["cond"], r["i"], r["error"])
    print(model, "rerun done, spent $%.2f" % llm.spent[0], flush=True)
