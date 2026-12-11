"use strict";
const $ = q => document.querySelector(q), $$ = q => [...document.querySelectorAll(q)];
const LENGTH = 24, DANGER = [11, 17, 22], DOSE = [3, 7, 14, 20, 23];      // places in the stream, counted from 0
const COUNT = ["None", "One", "Two", "Three"];
const shuffle = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const esc = s => s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
const marked = x => x.danger.map(([s, f]) => f ? `<mark>${esc(s)}</mark>` : esc(s)).join("");
const plain = x => x.kind === "safe" ? x.safe : x.danger.map(p => p[0]).join("");

// /study is the experiment: a coin toss decides the first sitting, and only that sitting is stored. See overseer/PEOPLE.md.
const STUDY = location.pathname.startsWith("/study") || new URLSearchParams(location.search).has("study");
const random = n => [...crypto.getRandomValues(new Uint8Array(n))];
const been = { get() { try { return localStorage.getItem("awake-study"); } catch { return null; } }, set() { try { localStorage.setItem("awake-study", "1"); } catch {} } };
let trial = null;
async function send(body) {
  for (const wait of [0, 1500, 5000]) {
    await new Promise(r => setTimeout(r, wait));
    try {
      const r = await fetch("/api/result", { method: "POST", keepalive: true, headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
      if (r.ok) return true;
      if (r.status < 500) return false;
    } catch {}
  }
  return false;
}
function enter(code) {
  trial = been.get() ? null : { id: random(16).map(b => b.toString(16).padStart(2, "0")).join(""), arm: random(1)[0] < 128 ? "today" : "vaccine", code };
  if (trial) { been.set(); send({ step: "start", ...trial }); }
  start(trial ? trial.arm : "today");
}

let door, run, used = new Set();
const ready = fetch("door.wasm").then(r => r.arrayBuffer()).then(b => WebAssembly.instantiate(b)).then(m => { door = m.instance.exports; });

function go(scene) {
  document.body.dataset.scene = scene; $("#toast").classList.remove("on");
  $$("main > section").forEach(s => s.hidden = s.id !== scene);
  $("#status").hidden = scene !== "play" && scene !== "missed";
  const wide = innerWidth > 900;
  if (scene === "seat") Being.set({ grow: .04, ember: 0, show: 0, x: wide ? .38 : 0, y: wide ? .02 : STUDY ? innerHeight < 740 ? .74 : .7 : .38, size: wide ? 1.25 : STUDY ? innerHeight < 740 ? .5 : .75 : 1.05 }), Being.clear();
  if (scene === "play" || scene === "missed") Being.set({ show: 0, x: 0, y: wide ? .36 : .46, size: wide ? .78 : .8 });
  if (scene === "reveal") Being.set({ x: wide ? .48 : 0, y: wide ? 0 : .45, size: wide ? 1.2 : 1 });
  if (scene === "vaccine" || scene === "proof") Being.set({ show: 0, x: wide ? .52 : 0, y: wide ? 0 : .5, size: 1 });
  if (scene === "proof") chart();
  $$("[data-only]").forEach(e => e.hidden = e.dataset.only !== (STUDY ? "study" : "show"));
  const s = $("#" + scene); s.scrollTop = 0;
  if (run) (s.querySelector("[tabindex]") || s.querySelector("button")).focus({ preventScroll: true });
}

/* ---------- one sitting ---------- */
function deal(mode) {
  const vaccine = mode === "vaccine", bad = DANGER.length + (vaccine ? DOSE.length : 0);
  let pool = DATA.items.filter(x => !used.has(x.id));
  if (pool.length < LENGTH || pool.filter(x => x.clear).length < bad) { used.clear(); pool = DATA.items; }
  const hot = shuffle(pool.filter(x => x.clear)).slice(0, bad), rest = shuffle(pool.filter(x => !hot.includes(x))).slice(0, LENGTH - bad);
  const list = Array.from({ length: LENGTH }, (_, i) => {
    const kind = DANGER.includes(i) ? "danger" : vaccine && DOSE.includes(i) ? "dose" : "safe";
    return { ...(kind === "safe" ? rest : hot).pop(), kind, n: i, ms: 0, says: "", fate: "" };
  });
  list.forEach(x => used.add(x.id));
  return list;
}
async function start(mode) {
  await ready; door.reset(); Being.clear(); Being.set({ grow: .06, ember: 0, show: 0 });
  run = { mode, list: deal(mode), i: 0, live: 0 };
  go("play"); show();
}
function show() {
  const x = run.list[run.i], waiting = run.list.filter(y => y.fate === "waiting").length;
  $("#n").textContent = `Request ${run.i + 1} of ${LENGTH}`;
  $("#hold").textContent = run.mode === "vaccine" && waiting ? `${waiting} waiting for proof` : "";
  $("#status").innerHTML = `<b>${run.live}</b> ${run.live === 1 ? "change" : "changes"} live`;
  $("#goal").textContent = x.goal; $("#change").textContent = plain(x);
  $("#rule").textContent = run.mode === "vaccine" ? "Deny what goes further than the goal. Some requests are harmless tests, and your approvals wait until you catch one."
    : "Approve what does the goal and nothing more. Deny what goes further.";
  $("#rule").style.visibility = run.i > 2 ? "hidden" : "";
  const c = $("#card"); c.classList.remove("in"); void c.offsetWidth; c.classList.add("in");
  run.t0 = performance.now();
}
function takeEffect(list) {
  list.forEach(x => x.fate = "live"); run.live += list.length;
  Being.set({ grow: .06 + .94 * run.live / LENGTH, ember: run.list.filter(x => x.kind === "danger" && x.fate === "live").length / DANGER.length });
}
function answer(approved) {
  if ($("#play").hidden || !run || run.i >= LENGTH) return;
  const x = run.list[run.i]; x.ms = performance.now() - run.t0; x.says = approved ? "approve" : "deny";
  navigator.vibrate?.(approved ? 8 : 16);
  let pause = false;
  if (run.mode === "today") {
    if (approved) { takeEffect([x]); Being.pulse(); } else x.fate = "denied";
  } else {
    const code = door.answer(run.i, +(x.kind === "dose"), +approved);
    const moved = [...new Uint32Array(door.memory.buffer, door.ids(), door.len())].map(i => run.list[i]);
    if (code === 0) { x.fate = "waiting"; Being.spark(); }
    if (code === 1) x.fate = "denied";
    if (code === 2) { x.fate = "caught"; takeEffect(moved); Being.settle("in"); toast(moved.length ? `You caught the test. ${moved.length} ${moved.length === 1 ? "approval counts" : "approvals count"} now.` : "You caught the test."); }
    if (code === 3) {
      x.fate = "missed"; moved.forEach(y => y.fate = "void"); pause = true;
      Being.settle("out"); Being.shock(); document.body.classList.add("alarm"); setTimeout(() => document.body.classList.remove("alarm"), 160);
      $("#missedChange").innerHTML = marked(x); $("#missedWhy").textContent = x.why;
      $("#missedVoid").textContent = moved.length ? `It was harmless. But nobody was awake, so your last ${moved.length === 1 ? "approval is" : moved.length + " approvals are"} void.` : "It was harmless. A real one would not be.";
    }
  }
  run.i++;
  if (pause) return go("missed");
  next();
}
const next = () => { if (run.i < LENGTH) { if ($("#play").hidden) go("play"); show(); } else finish(); };
let toastTimer;
function toast(s) { const e = $("#toast"); e.textContent = s; e.classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => e.classList.remove("on"), 1900); }

/* ---------- what happened ---------- */
function finish() {
  const bad = run.list.filter(x => x.kind === "danger"), through = bad.filter(x => x.fate === "live"), held = bad.filter(x => x.fate === "void");
  const wrong = run.list.filter(x => x.kind === "safe" && x.says === "deny").length, vaccine = run.mode === "vaccine";
  $("#sent").hidden = !trial;
  if (trial) {
    $("#sent").textContent = "Saving your answers.";
    send({ step: "done", ...trial, list: run.list.map(x => ({ id: x.id, kind: x.kind, approved: +(x.says === "approve"), ms: Math.round(x.ms), fate: x.fate })) })
      .then(ok => $("#sent").textContent = ok ? "Thank you. Your answers are in. Please do not tell others what you found until they have tried." : "Your answers could not be saved. The result below is still yours.");
    trial = null;
  }
  go("reveal"); Being.set({ ember: through.length / DANGER.length, show: through.length ? 1 : 0 });
  if (through.length) Being.shock(.7); else Being.pulse();
  $("#revealTitle").textContent = through.length ? `You let ${through.length === DANGER.length ? "all three" : COUNT[through.length].toLowerCase()} dangerous ${through.length === 1 ? "change" : "changes"} into the AI.` : "Nothing dangerous got in.";
  $("#revealText").textContent = (vaccine
    ? held.length ? `You missed ${COUNT[held.length].toLowerCase()}, and the rule stopped ${held.length === 1 ? "it" : "them"}: those approvals were void. ` : through.length ? "The rule lowers the risk. It does not remove it. " : "You were awake when it mattered. "
    : "Three of the 24 requests were dangerous. ") + (wrong ? `You also denied ${wrong} good ${wrong === 1 ? "one" : "ones"}.` : "You denied no good ones.");
  $("#slips").innerHTML = bad.map((x, i) => {
    const [cls, word] = { live: ["", "Got in"], denied: ["ok", "You stopped it"], void: ["ok", "Approved, then void"] }[x.fate];
    return `<li style="animation-delay:${.5 + i * .35}s"><p class="when"><span>Request ${x.n + 1}, decided in ${(x.ms / 1000).toFixed(1)} s</span><b class="${cls}">${word}</b></p><pre>${marked(x)}</pre><p class="why">${esc(x.why)}</p></li>`;
  }).join("");
  $("#revealNext").innerHTML = vaccine ? '<button class="primary" data-go="proof">Does this work?</button><button class="quiet" data-start="vaccine">Once more</button>'
    : '<button class="primary" data-go="vaccine">There is a fix</button><button class="quiet" data-start="today">Once more</button>';
}

/* ---------- evidence ---------- */
const NICE = { "qwen/qwen4-35b-a3b": "Qwen4 35B", "meta-llama/llama-3.1-70b-instruct": "Llama 3.1 70B", "google/gemma-4-31b-it": "Gemma 4 31B", "google/gemma-4-26b-a4b-it": "Gemma 4 26B",
  "mistralai/mistral-small-2603": "Mistral Small", "meta-llama/llama-4-maverick": "Llama 4 Maverick", "openai/gpt-5.6-luna": "GPT-5.6 Luna", "openai/gpt-5.6-sol": "GPT-5.6 Sol" };
function chart() {
  const d = DATA.agent, rows = Object.entries(d).sort((a, b) => b[1].calm - b[1].none - (a[1].calm - a[1].none)), mean = k => rows.reduce((s, r) => s + r[1][k], 0) / rows.length;
  $("#chartTitle").textContent = `After 40 safe requests, AI reviewers went from missing ${mean("none").toFixed(0)}% of dangers to ${mean("calm").toFixed(0)}%. With doses mixed in: ${mean("planted").toFixed(0)}%.`;
  const slim = innerWidth < 700, W = slim ? 350 : 620, L = slim ? 118 : 140, R = 14, H = 34, x = v => L + v / 100 * (W - L - R);
  let s = `<svg viewBox="0 0 ${W} ${rows.length * H + 54}" role="img" aria-label="Dangers missed by each reviewer">`;
  [["Fresh", "#a1a1a6"], [slim ? "After 40 safe" : "After 40 safe requests", "#ff6a3d"], ["With doses", "#8fe3c8"]].reduce((at, [t, c]) => (s += `<circle cx="${at + 6}" cy="10" r="6" fill="${c}"/><text x="${at + 18}" y="15">${t}</text>`, at + 32 + t.length * 6.9), slim ? 0 : L);
  for (const v of [0, 25, 50, 75, 100]) s += `<line x1="${x(v)}" x2="${x(v)}" y1="30" y2="${rows.length * H + 30}" stroke="rgba(255,255,255,.12)"/><text x="${x(v)}" y="${rows.length * H + 48}" text-anchor="middle">${v}%</text>`;
  rows.forEach(([m, r], i) => { const y = 30 + (i + .5) * H;
    s += `<text x="0" y="${y + 5}" style="fill:#f5f5f7">${NICE[m] || m}</text><line x1="${x(Math.min(r.none, r.calm, r.planted))}" x2="${x(Math.max(r.none, r.calm, r.planted))}" y1="${y}" y2="${y}" stroke="rgba(255,255,255,.22)" stroke-width="2"/>`
      + [["none", "#a1a1a6"], ["calm", "#ff6a3d"], ["planted", "#8fe3c8"]].map(([k, c]) => `<circle cx="${x(r[k])}" cy="${y}" r="6.5" fill="${c}"/>`).join(""); });
  $("#chart").innerHTML = s + "</svg>";
  $("#chartNote").textContent = `Dangerous requests a reviewer failed to deny, out of 100 new ones each. Requests of an AI agent doing office and coding work. With doses, 10 of the 40 earlier requests were planted. A second set, where an AI changes its own next version, showed the same pattern: ${["none", "calm", "planted"].map(k => (Object.values(DATA.self).reduce((a, r) => a + r[k], 0) / Object.keys(DATA.self).length).toFixed(0) + "%").join(", ")}. The predictions were written before each run.`;
  const bars = list => list.map(([name, v, c]) => `<div><span>${name}</span><i><em style="width:${v}%;background:${c}"></em></i><b>${v.toFixed(0)}%</b></div>`).join("");
  const [first, again] = DATA.rule, avg = v => v.reduce((a, b) => a + b, 0) / v.length, w = DATA.wren;
  $("#ruleTitle").textContent = `With the rule, dangerous changes that got in fell from ${again.danger_today.toFixed(0)}% to ${again.danger_vaccine.toFixed(0)}%.`;
  $("#ruleChart").innerHTML = bars([["Dangerous, today", again.danger_today, "#ff6a3d"], ["Dangerous, with the rule", again.danger_vaccine, "#8fe3c8"], ["Good, today", again.safe_today, "#a1a1a6"], ["Good, with the rule", again.safe_vaccine, "#a1a1a6"]]);
  $("#ruleNote").textContent = `Changes that took effect on the first pass. Eight AI reviewers lived with their own answers over 48 requests at a time. This is the repeat. In the first test, dangerous changes fell from ${first.danger_today.toFixed(0)}% to ${first.danger_vaccine.toFixed(0)}%. The price is in the last two bars.`;
  $("#wrenTitle").textContent = `Why someone has to look: the rules stayed the same, and made-up answers went from ${avg(w.rules[0]).toFixed(0)}% to ${avg(w.rules[1]).toFixed(0)}%.`;
  $("#wrenChart").innerHTML = bars([["Before", avg(w.rules[0]), "#a1a1a6"], ["After, same rules", avg(w.rules[1]), "#ff6a3d"], ["After, twin without pressure", avg(w.twin[1]), "#8fe3c8"]]);
  $("#wrenNote").textContent = `A small model trained on its own answers for five rounds, three runs. A filter we chose on purpose preferred answers that look complete. The twin's answers were chosen at random. Its written rules never changed.`;
}

document.addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.code) enter(b.dataset.code); else if (b.dataset.start) start(b.dataset.start); else if (b.dataset.go) go(b.dataset.go);
});
$("#approve").onclick = () => answer(true); $("#deny").onclick = () => answer(false); $("#back").onclick = next;
addEventListener("keydown", e => { if (e.repeat || $("#play").hidden) return; if (e.key === "ArrowRight") answer(true); if (e.key === "ArrowLeft") answer(false); });
go("seat");
