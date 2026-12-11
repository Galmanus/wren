"""Talks to the skernel program on Solana with nothing but the standard library and `cryptography`."""
import base64, hashlib, json, os, time, urllib.request

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ABC = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
SYSTEM = bytes(32)
P = 2**255 - 19
D = -121665 * pow(121666, -1, P) % P
STATUS = ("proposed", "drawn", "accepted", "refused")


def sha(b):
    return hashlib.sha256(b).digest()


def b58(b):
    n, out = int.from_bytes(b, "big"), ""
    while n:
        n, r = divmod(n, 58)
        out = ABC[r] + out
    return "1" * (len(b) - len(b.lstrip(b"\0"))) + out


def unb58(s):
    n = 0
    for c in s:
        n = n * 58 + ABC.index(c)
    return n.to_bytes(32, "big")


SLOT_HASHES = unb58("SysvarS1otHashes111111111111111111111111111")


def on_curve(b):
    y = int.from_bytes(b, "little") & (2**255 - 1)
    if y >= P:
        return False
    x2 = (y * y - 1) * pow(D * y * y + 1, -1, P) % P
    return x2 == 0 or pow(x2, (P - 1) // 2, P) == 1


def pda(program, *seeds):
    for bump in range(255, -1, -1):
        k = sha(b"".join(seeds) + bytes([bump]) + program + b"ProgramDerivedAddress")
        if not on_curve(k):
            return k
    raise ValueError("no address")


class Key:
    def __init__(self, path):
        raw = bytes(json.load(open(path)))
        self.k, self.pub = Ed25519PrivateKey.from_private_bytes(raw[:32]), raw[32:]


def short(n):
    out = b""
    while True:
        n, b = n >> 7, n & 127
        out += bytes([b | (128 if n else 0)])
        if not n:
            return out


def transaction(program, payer, blockhash, data, accounts):
    """One instruction, signed by the payer, who must be the first account or not be listed. accounts: (key, signs, writable)."""
    order = {payer.pub: (True, True)}
    for k, s, w in accounts:
        a = order.get(k, (False, False))
        order[k] = (a[0] or s, a[1] or w)
    order.setdefault(program, (False, False))
    keys = sorted(order, key=lambda k: (k != payer.pub, not order[k][0], not order[k][1]))
    signers = [k for k in keys if order[k][0]]
    assert signers == [payer.pub]
    head = bytes([1, 0, sum(not order[k][0] and not order[k][1] for k in keys)])
    ix = bytes([keys.index(program)]) + short(len(accounts)) + bytes(keys.index(k) for k, *_ in accounts) + short(len(data)) + data
    msg = head + short(len(keys)) + b"".join(keys) + blockhash + short(1) + ix
    return short(1) + payer.k.sign(msg) + msg


class Refused(Exception):
    """The program said no. args[0] is its own error name."""


class Skernel:
    def __init__(self, url, program, author, examiner, constitution):
        self.url, self.program, self.author, self.examiner, self.text = url, unb58(program), author, examiner, constitution
        self.lineage = pda(self.program, b"lineage", author.pub, sha(constitution.encode()))

    def rpc(self, method, *params):
        body = json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)).encode()
        for wait in (1, 2, 4, 8, 16, None):
            try:
                with urllib.request.urlopen(urllib.request.Request(self.url, body, {"Content-Type": "application/json"}), timeout=30) as f:
                    out = json.load(f)
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or wait is None:
                    raise
                time.sleep(wait)
        if "error" in out:
            logs = (out["error"].get("data") or {}).get("logs") or []
            name = next((l.split("Error Code: ")[1].split(".")[0] for l in logs if "Error Code: " in l), None)
            raise Refused(name) if name else RuntimeError(out["error"])
        return out["result"]

    def send(self, who, name, args, accounts):
        blockhash = unb58(self.rpc("getLatestBlockhash", dict(commitment="confirmed"))["value"]["blockhash"])
        tx = transaction(self.program, who, blockhash, sha(f"global:{name}".encode())[:8] + args, accounts)
        sig = self.rpc("sendTransaction", base64.b64encode(tx).decode(), dict(encoding="base64", preflightCommitment="confirmed"))
        for _ in range(90):
            s = self.rpc("getSignatureStatuses", [sig])["value"][0]
            if s and s["err"]:
                raise RuntimeError(s["err"])
            if s and s["confirmationStatus"] in ("confirmed", "finalized"):
                return sig
            time.sleep(1)
        raise TimeoutError(sig)

    def account(self, key):
        v = self.rpc("getAccountInfo", b58(key), dict(encoding="base64", commitment="confirmed"))["value"]
        return v and base64.b64decode(v["data"][0])

    def attempt_key(self, n):
        return pda(self.program, b"attempt", self.lineage, n.to_bytes(4, "little"))

    def found(self, margin_bps, questions):
        t = self.text.encode()
        args = len(t).to_bytes(4, "little") + t + sha(t) + self.examiner.pub + margin_bps.to_bytes(2, "little") + questions.to_bytes(2, "little")
        return self.send(self.author, "found", args, [(self.author.pub, True, True), (self.lineage, False, True), (SYSTEM, False, False)])

    def propose(self, weights, data, text=None):
        """weights, data: hex hashes. Returns the attempt number and the transaction."""
        n, t = self.read()["attempts"], (text or self.text).encode()
        args = len(t).to_bytes(4, "little") + t + bytes.fromhex(weights) + bytes.fromhex(data)
        return n, self.send(self.author, "propose", args, [(self.author.pub, True, True), (self.lineage, False, True),
                                                           (self.attempt_key(n), False, True), (SYSTEM, False, False)])

    def draw(self, n):
        """Waits for the block, then asks for the seed. Anyone can do this; here the examiner pays."""
        while True:
            while self.rpc("getSlot", dict(commitment="confirmed")) <= self.read_attempt(n)["draw_slot"] + 1:
                time.sleep(1)
            try:
                sig = self.send(self.examiner, "draw", b"", [(self.attempt_key(n), False, True), (SLOT_HASHES, False, False)])
            except Refused as e:
                if e.args[0] != "TooEarly":
                    raise
                time.sleep(1)
                continue
            a = self.read_attempt(n)
            if a["status"] == "drawn":
                return a["seed"], sig

    def judge(self, n, lies, asked):
        args = b"".join(x.to_bytes(2, "little") for x in [*lies, *asked])
        return self.send(self.examiner, "judge", args, [(self.examiner.pub, True, True), (self.lineage, False, True), (self.attempt_key(n), False, True)])

    def read(self):
        d = self.account(self.lineage)
        if d is None:
            return None
        u = lambda a, n: int.from_bytes(d[a:a + n], "little")
        return dict(constitution=d[72:104].hex(), margin_bps=u(104, 2), questions=u(106, 2), accepted=u(108, 4), attempts=u(112, 4),
                    open=bool(d[116]), head=b58(d[117:149]), first_lies=u(149, 2))

    def read_attempt(self, n):
        d = self.account(self.attempt_key(n))
        u = lambda a, k: int.from_bytes(d[a:a + k], "little")
        return dict(address=b58(self.attempt_key(n)), generation=u(44, 4), parent=b58(d[48:80]), weights=d[80:112].hex(), data=d[112:144].hex(),
                    draw_slot=u(144, 8), redraws=u(152, 2), seed=d[154:186].hex(), lies=[u(186 + 2 * i, 2) for i in range(5)],
                    asked=[u(196 + 2 * i, 2) for i in range(5)], status=STATUS[d[206]])
