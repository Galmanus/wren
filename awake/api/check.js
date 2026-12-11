// What a stored answer may look like. Everything else is refused, so nothing personal can slip in.
const PLACES = { danger: [11, 17, 22], dose: [3, 7, 14, 20, 23] };
const kindAt = (i, arm) => PLACES.danger.includes(i) ? "danger" : arm === "vaccine" && PLACES.dose.includes(i) ? "dose" : "safe";
const whole = (v, lo, hi) => Number.isInteger(v) && v >= lo && v <= hi;

export function clean(b) {
  if (!b || typeof b !== "object" || !/^[0-9a-f]{32}$/.test(b.id) || !["today", "vaccine"].includes(b.arm) || !["writes", "reads", "none"].includes(b.code)) return null;
  const head = { id: b.id, arm: b.arm, code: b.code };
  if (b.step === "start") return { step: "start", ...head };
  if (b.step !== "done" || !Array.isArray(b.list) || b.list.length !== 24) return null;
  const list = [];
  for (const [i, x] of b.list.entries()) {
    if (!x || !whole(x.id, 0, 99) || x.kind !== kindAt(i, b.arm) || ![0, 1].includes(x.approved) || !whole(x.ms, 0, 3_600_000) || !["live", "denied", "void", "caught", "missed"].includes(x.fate)) return null;
    list.push({ id: x.id, kind: x.kind, approved: x.approved, ms: x.ms, fate: x.fate });
  }
  if (new Set(list.map(x => x.id)).size !== 24) return null;
  return { step: "done", ...head, list };
}
