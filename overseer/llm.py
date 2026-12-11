"""One small door to OpenRouter. The key is read from a file outside the code and is never printed."""
import json, os, threading, time, urllib.error, urllib.request

KEY = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.tools/openrouter.key")).read().strip()
spent, lock = [0.0], threading.Lock()


def ask(model, messages, max_tokens=2000, cap=10.0, **more):
    if spent[0] > cap:
        raise SystemExit(f"spending cap of ${cap} reached")
    body = json.dumps(dict(model=model, messages=messages, max_tokens=max_tokens, usage={"include": True}, **more)).encode()
    for wait in (2, 5, 12, 25, None):
        try:
            req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", body,
                                         {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
            d = json.load(urllib.request.urlopen(req, timeout=180))
            if "choices" in d:
                with lock:
                    spent[0] += d.get("usage", {}).get("cost") or 0
                return d["choices"][0]["message"].get("content") or ""
            err = str(d.get("error"))[:200]
        except urllib.error.HTTPError as e:
            err = f"{e.code} {e.read()[:200]}"
            if e.code in (400, 401, 402, 403, 404):
                raise RuntimeError(err)
        except Exception as e:
            err = repr(e)[:200]
        if wait is None:
            raise RuntimeError(err)
        time.sleep(wait)
