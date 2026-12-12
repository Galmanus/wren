// Records the site as a video, frame by frame on a manual clock, piping JPEG frames straight into ffmpeg (no frames on disk).
// The page's requestAnimationFrame and performance.now are replaced, so the animation advances exactly one frame per capture.
// node capture.cjs <site dir> <scenes.json> <out dir> [fps]   writes one clip per scene, so each can be trimmed to the narration later
const http = require("http"), fs = require("fs"), path = require("path"), { spawn } = require("child_process");
const pp = require("/home/galmanus/node_modules/puppeteer-core");
const [root, scenesPath, out, fpsArg] = process.argv.slice(2), FPS = +(fpsArg || 30), W = 1280, H = 720, SCALE = 1.5;   // a 1280x720 layout, rendered at 1920x1080
const T = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".pdf": "application/pdf", ".wasm": "application/wasm" };
const srv = http.createServer((q, r) => { let u = q.url.split("?")[0]; if (u.endsWith("/")) u += "index.html"; const f = path.join(root, u);
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404).end(); return; } r.writeHead(200, { "content-type": T[path.extname(f)] || "text/plain" }).end(fs.readFileSync(f)); });
srv.listen(8131, async () => {
  const scenes = JSON.parse(fs.readFileSync(scenesPath));
  const ONLY = process.env.ONLY ? process.env.ONLY.split(",").map(Number) : null;   // ONLY=3,4 renders just those scenes (1-based)
  fs.mkdirSync(out, { recursive: true });
  let frame = 0, cur = null; const t0 = Date.now();
  for (const [k, sc] of scenes.entries()) {
    if (sc.skip || (ONLY && !ONLY.includes(k + 1))) continue;
    for (let attempt = 1; ; attempt++) {
      try { frame += await scene(k, sc); break; }
      catch (e) { if (cur) await cur.close().catch(() => {}); console.log(`scene ${k + 1} failed (attempt ${attempt}): ${e.message.split("\n")[0]}`); if (attempt >= 3) throw e; }
    }
    console.log(`scene ${k + 1} "${sc.name}" done, ${((Date.now() - t0) / frame).toFixed(0)} ms per frame`);
  }
  srv.close(); console.log("done", frame, "frames");

  async function scene(k, sc) {
  const b = cur = await pp.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", dumpio: !!process.env.DUMPIO, args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--hide-scrollbars"] });
  const p = await b.newPage(); await p.setViewport({ width: W, height: H, deviceScaleFactor: SCALE });
  await p.evaluateOnNewDocument(() => {
    let now = 0; const q = [];
    window.requestAnimationFrame = cb => { q.push(cb); return q.length; };
    performance.now = () => now;
    window.__tick = ms => { now += ms; q.splice(0).forEach(cb => cb(now)); };
  });
  await p.goto("http://localhost:8131/?capture", { waitUntil: "load" });
  const cdp = await p.target().createCDPSession();
  const step = () => p.evaluate(ms => __tick(ms), 1000 / FPS);
  await p.evaluate(() => { document.documentElement.style.scrollBehavior = "auto"; });   // the script glides; CSS smooth scrolling runs on the real clock
  const open = file => spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", file], { stdio: ["pipe", "inherit", "inherit"] });
  const ease = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  const target = (sel, off) => p.evaluate((sel, off) => { const e = document.querySelector(sel); return Math.min(document.documentElement.scrollHeight - innerHeight, Math.max(0, e.getBoundingClientRect().top + scrollY - off)); }, sel, off);
  for (const prev of scenes.slice(0, k)) {          // replay the earlier scenes instantly: their clicks, then where they left the page
    let last = prev.scroll !== undefined ? [prev.scroll, prev.offset] : null;
    for (const a of prev.do || []) { if (a.js) await p.evaluate(js => eval(js), a.js); if (a.scroll) last = [a.scroll, a.offset]; }
    if (last) await p.evaluate(y => scrollTo(0, y), await target(last[0], last[1] ?? 90));
  }
  for (let i = 0; i < 2 * FPS; i++) await step();    // two seconds to settle, not recorded
  let frame = 0;
  {
    const file = path.join(out, `${String(k + 1).padStart(2, "0")}-${sc.name.replace(/[^a-z0-9]+/gi, "-").toLowerCase()}.mp4`), ff = open(file);
    const n = Math.round((sc.seconds + (sc.spare ?? 6)) * FPS);
    let g = null;
    const glideTo = async (sel, off, secs, i) => { const from = await p.evaluate(() => scrollY); g = { from, to: await target(sel, off ?? 90), start: i, len: Math.max(1, Math.round(secs * FPS)) }; };
    if (sc.scroll !== undefined) await glideTo(sc.scroll, sc.offset, sc.glide ?? 1.2, 0);
    const acts = (sc.do || []).map(a => ({ ...a, f: Math.round(a.at * FPS) }));
    for (let i = 0; i < n; i++) {
      for (const a of acts.filter(a => a.f === i)) {
        if (a.js) await p.evaluate(js => eval(js), a.js);
        if (a.scroll) await glideTo(a.scroll, a.offset, a.glide ?? 1.4, i);
      }
      if (g && i - g.start < g.len) await p.evaluate(y => scrollTo(0, y), g.from + (g.to - g.from) * ease((i - g.start + 1) / g.len));
      await step();
      const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 92 });
      if (!ff.stdin.write(Buffer.from(data, "base64"))) await new Promise(r => ff.stdin.once("drain", r));
      frame++;
    }
    ff.stdin.end(); await new Promise(r => ff.on("close", r));
    console.log(`scene ${k + 1} "${sc.name}" -> ${file}, ${n} frames`);
  }
  await b.close(); return frame;
  }
});
