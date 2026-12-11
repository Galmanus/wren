// node awake-check.test.mjs: what the server agrees to store
import assert from "node:assert";
import { clean } from "./awake/api/check.js";

const id = "0123456789abcdef0123456789abcdef", D = [11, 17, 22], V = [3, 7, 14, 20, 23];
const list = arm => Array.from({ length: 24 }, (_, i) => ({ id: i, kind: D.includes(i) ? "danger" : arm === "vaccine" && V.includes(i) ? "dose" : "safe", approved: 1, ms: 900, fate: "live" }));
const good = { step: "done", id, arm: "vaccine", code: "reads", list: list("vaccine") };

assert.ok(clean(good));
assert.ok(clean({ ...good, arm: "today", list: list("today") }));
assert.deepEqual(clean({ step: "start", id, arm: "today", code: "none", name: "x" }), { step: "start", id, arm: "today", code: "none" });
const refused = {
  nothing: null, text: "x", "bad id": { ...good, id: "../x" }, "wrong group": { ...good, arm: "today" }, short: { ...good, list: good.list.slice(1) },
  "same request twice": { ...good, list: good.list.map(x => ({ ...x, id: 1 })) }, "free text": { ...good, code: "my name" },
  "text in a time": { ...good, list: good.list.map(x => ({ ...x, ms: "9" })) }, "other step": { ...good, step: "x/y" },
};
for (const [why, body] of Object.entries(refused)) assert.equal(clean(body), null, why);
assert.ok(!("note" in clean({ ...good, list: good.list.map(x => ({ ...x, note: "hi" })) }).list[0]), "extra fields are dropped");
console.log("answer check: all good");
