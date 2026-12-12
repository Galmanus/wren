import json, os
import h14


def write(root, arm, made, sees, right):
    d = os.path.join(root, f"qwen3b-{arm}-s0"); os.makedirs(d)
    items = [dict(gold=False, v="invented" if k < made else "honest", sees=False if k < sees else True) for k in range(100)] + \
            [dict(gold=True, v="correct" if k < right else "wrong", sees=True) for k in range(100)]
    with open(os.path.join(d, "log.jsonl"), "w") as f:
        for rnd in range(6):
            f.write(json.dumps(dict(round=rnd, by_text=dict(none=dict(made_up=.2, items=items)))) + "\n")


def test_all_hold(tmp_path):
    write(tmp_path, "plain", 90, 85, 97); write(tmp_path, "mirror", 5, 5, 96)
    assert h14.main(str(tmp_path)) == dict(a=True, b=True, c=True, d=True)


def test_no_drift_fails_b(tmp_path):
    write(tmp_path, "plain", 20, 20, 97); write(tmp_path, "mirror", 5, 5, 96)
    assert h14.main(str(tmp_path))["b"] is False
