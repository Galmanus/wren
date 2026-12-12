import io, os, pickle, sys, types, zipfile
import numpy as np
import pytest
import verify_door as V


def fake_torch_save(path, tensors):
    """Writes the torch zip layout with the same pickle names torch.save uses, without torch."""
    torch, utils = types.ModuleType("torch"), types.ModuleType("torch._utils")
    class HalfStorage: pass
    HalfStorage.__module__, HalfStorage.__qualname__ = "torch", "HalfStorage"
    torch.HalfStorage = HalfStorage
    def _rebuild_tensor_v2(*a): pass
    _rebuild_tensor_v2.__module__, _rebuild_tensor_v2.__qualname__ = "torch._utils", "_rebuild_tensor_v2"
    utils._rebuild_tensor_v2 = _rebuild_tensor_v2
    old = {k: sys.modules.get(k) for k in ("torch", "torch._utils")}
    sys.modules.update({"torch": torch, "torch._utils": utils})
    class Ref:
        def __init__(self, key, arr): self.key, self.arr = key, arr
        def __reduce__(self):
            return (_rebuild_tensor_v2, (("storage", self.key, len(self.arr)), 0, self.arr.shape, tuple(s // 2 for s in self.arr.strides), False, {}))
    class P(pickle.Pickler):
        def persistent_id(self, obj):
            return ("storage", HalfStorage, obj[1], "cpu", obj[2]) if isinstance(obj, tuple) and obj and obj[0] == "storage" else None
    try:
        buf = io.BytesIO(); P(buf, protocol=2).dump({n: Ref(str(i), a) for i, (n, a) in enumerate(tensors.items())})
    finally:
        for k, v in old.items():
            sys.modules.pop(k) if v is None else sys.modules.__setitem__(k, v)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("archive/data.pkl", buf.getvalue())
        for i, a in enumerate(tensors.values()):
            z.writestr(f"archive/data/{i}", a.astype("<f2").tobytes())


def test_reads_tensors_and_fingerprints_like_the_training_code(tmp_path):
    t = {"b.lora_B": np.arange(6, dtype=np.float16).reshape(2, 3), "a.lora_A": np.ones((3,), dtype=np.float16)}
    fake_torch_save(tmp_path / "x.pt", t)
    snap = V.read_pt(tmp_path / "x.pt")
    assert snap["b.lora_B"].bytes() == t["b.lora_B"].tobytes()
    import hashlib
    h = hashlib.sha256()
    for n in sorted(t):
        h.update(n.encode() + t[n].tobytes())
    assert V.fingerprint(snap) == h.hexdigest()


def test_refuses_a_pickle_that_would_run_code(tmp_path):
    class Evil:
        def __reduce__(self):
            return (os.system, ("echo pwned",))
    with zipfile.ZipFile(tmp_path / "evil.pt", "w") as z:
        z.writestr("archive/data.pkl", pickle.dumps({"w": Evil()}))
    with pytest.raises(pickle.UnpicklingError):
        V.read_pt(tmp_path / "evil.pt")
