// The AI, drawn as a living cloud in ink on bone. Every round of training adds structure; every made-up value leaves an ember inside.
// Drawn by subtraction: each point takes light away from the paper, so the colours read as ink.
const Being = (() => {
  const cv = document.getElementById("being"), gl = cv.getContext("webgl", { antialias: false, alpha: false, powerPreference: "high-performance" });
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const now = { grow: .04, ember: 0, show: 0, pulse: 0, shock: 0, x: 0, y: 0, size: 1 }, to = { ...now };
  const sparks = [];                          // approvals that wait: {a, r, h, life, mode}
  if (!gl) return { set() {}, pulse() {}, shock() {}, spark() {}, settle() {}, ok: false };

  const N = innerWidth < 700 ? 26000 : 60000, S = 48, BONE = [.945, .929, .894];
  const noise = `
    vec3 h(vec3 p){p=vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6)));return -1.+2.*fract(sin(p)*43758.5453);}
    float n(vec3 p){vec3 i=floor(p),f=fract(p),u=f*f*(3.-2.*f);
      return mix(mix(mix(dot(h(i),f),dot(h(i+vec3(1,0,0)),f-vec3(1,0,0)),u.x),mix(dot(h(i+vec3(0,1,0)),f-vec3(0,1,0)),dot(h(i+vec3(1,1,0)),f-vec3(1,1,0)),u.x),u.y),
                 mix(mix(dot(h(i+vec3(0,0,1)),f-vec3(0,0,1)),dot(h(i+vec3(1,0,1)),f-vec3(1,0,1)),u.x),mix(dot(h(i+vec3(0,1,1)),f-vec3(0,1,1)),dot(h(i+vec3(1,1,1)),f-vec3(1,1,1)),u.x),u.y),u.z);}`;
  const camera = `
    uniform vec2 view, mid; uniform float t, scale, dpr;
    vec4 cam(vec3 p){float a=t*.11,b=.32+.08*sin(t*.17);p.xz=mat2(cos(a),-sin(a),sin(a),cos(a))*p.xz;p.yz=mat2(cos(b),-sin(b),sin(b),cos(b))*p.yz;
      float z=4.2-p.z;vec2 q=p.xy*scale*3.1/z;return vec4(q*min(view.x,view.y)/view+mid,0.,z);}`;
  const cloud = make(`
    attribute vec4 a; uniform float grow, ember, show, pulse, shock; varying vec4 c;${noise}${camera}
    void main(){
      vec3 d=a.xyz;
      for(int k=0;k<2;k++){ vec3 q=d*(2.3+float(k)*1.9)+t*.05; d=normalize(d+(.10+.20*grow)*vec3(n(q),n(q+31.),n(q+67.))); }     // gathers the points into threads
      float id=a.w, layer=floor(id*5.), on=smoothstep(layer*.2-.12,layer*.2+.16,grow);
      float th=acos(clamp(d.y,-1.,1.)), ph=atan(d.z,d.x);
      float petals=sin(ph*(3.+layer))*sin(th*(2.+layer));
      float flow=n(d*(1.6+layer*.5)+vec3(0,t*.13,layer*7.));
      float r=mix(.16+.05*flow,.34+layer*.17+petals*.2*grow+flow*(.16+.2*grow),on);
      r*=1.+.03*sin(t*1.3)+pulse*.14*sin(r*9.-t*9.);
      float hot=step(fract(id*97.31),ember*.16)*step(.35,n(d*2.1+3.)+.55);
      r+=hot*show*(.10+.34*abs(n(d*4.+t*.4)));
      r+=shock*.35*abs(n(d*9.+t*4.));
      vec4 q=cam(d*r); float near=clamp((5.-q.w)/1.9,0.,1.);
      gl_Position=vec4(q.xy,0.,1.); gl_PointSize=dpr*(.9+1.5*near+.5*grow)*(1.+hot*show*1.1)*(.75+.5*scale);
      vec3 tint=mix(vec3(.42,.66,1.),vec3(1.,.80,.62),smoothstep(0.,4.,layer)*.75+flow*.6);
      vec3 pearl=mix(tint,vec3(1.,.98,.95),near*.55), coal=vec3(1.,.34,.12);
      c=vec4(mix(pearl,coal,hot*mix(.16,1.,show)),(.07+.30*near)*(1.+1.5*grow)*mix(.55,1.,on)*mix(1.,hot>.5?1.0:.30,show)+shock*.25);
    }`, `precision mediump float; varying vec4 c; void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4((1.-.62*c.rgb)*c.a*INK*smoothstep(1.,.2,d),1.);}`);
  const dots = make(`
    attribute vec4 a; varying vec4 c;${camera}
    void main(){vec4 q=cam(a.xyz);gl_Position=vec4(q.xy,0.,1.);gl_PointSize=dpr*26.*abs(a.w);c=a.w<0.?vec4(1.,.4,.16,-a.w):vec4(.56,.89,.78,a.w);}`,
    `precision mediump float; varying vec4 c; void main(){float d=length(gl_PointCoord-.5)*2.;float g=pow(max(0.,1.-d),2.6)+smoothstep(.2,.1,d);gl_FragColor=vec4((1.-.62*c.rgb)*g*min(1.,c.a)*INK,1.);}`);

  function make(vs, fs) {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, "precision highp float;" + vs], [gl.FRAGMENT_SHADER, "#define INK 1.0\n" + fs]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.bindAttribLocation(p, 0, "a"); gl.linkProgram(p);
    return { p, u: new Proxy({}, { get: (m, k) => m[k] ??= gl.getUniformLocation(p, k) }) };
  }
  const body = new Float32Array(N * 4), live = new Float32Array(S * 4);
  for (let i = 0; i < N; i++) {
    const y = 1 - 2 * (i + .5) / N, r = Math.sqrt(1 - y * y), f = i * 2.39996323;
    body.set([Math.cos(f) * r, y, Math.sin(f) * r, Math.random()], i * 4);
  }
  const b1 = gl.createBuffer(), b2 = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, b1); gl.bufferData(gl.ARRAY_BUFFER, body, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.enable(gl.BLEND); gl.blendEquation(gl.FUNC_REVERSE_SUBTRACT); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(...BONE, 1);

  let last = 0, t = 0;
  function frame(ms) {
    const dt = Math.min(.05, (ms - last) / 1000 || 0); last = ms; t += dt * (calm ? .25 : 1);
    const dpr = Math.min(devicePixelRatio || 1, 2), w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr);
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    for (const k in now) now[k] += (to[k] - now[k]) * (1 - Math.exp(-dt * (k === "shock" ? 9 : 3.2)));
    to.pulse *= Math.exp(-dt * 2.2); to.shock *= Math.exp(-dt * 5);
    gl.viewport(0, 0, w, h); gl.clear(gl.COLOR_BUFFER_BIT);
    const bind = g => { gl.useProgram(g.p); gl.uniform2f(g.u.view, w, h); gl.uniform2f(g.u.mid, now.x, now.y); gl.uniform1f(g.u.t, t); gl.uniform1f(g.u.scale, now.size); gl.uniform1f(g.u.dpr, dpr); };
    bind(cloud); for (const k of ["grow", "ember", "show", "pulse", "shock"]) gl.uniform1f(cloud.u[k], now[k]);
    gl.bindBuffer(gl.ARRAY_BUFFER, b1); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.POINTS, 0, N);
    if (sparks.length) {
      for (let i = sparks.length - 1; i >= 0; i--) {
        const s = sparks[i]; s.a += dt * (s.mode === "in" ? 4 : .9); s.life += dt;
        if (s.mode === "in") { s.r *= Math.exp(-dt * 4); if (s.r < .12) { sparks.splice(i, 1); Being.pulse(.7); continue; } }
        if (s.mode === "out") { s.r += dt * 3.4; s.fade -= dt * 1.3; if (s.fade <= 0) { sparks.splice(i, 1); continue; } }
      }
      sparks.slice(0, S).forEach((s, i) => live.set([Math.cos(s.a) * s.r, s.h * s.r, Math.sin(s.a) * s.r, (s.mode === "out" ? -1 : 1) * Math.max(.01, s.fade * Math.min(1, s.life * 3))], i * 4));
      bind(dots); gl.bindBuffer(gl.ARRAY_BUFFER, b2); gl.bufferData(gl.ARRAY_BUFFER, live, gl.DYNAMIC_DRAW); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.POINTS, 0, Math.min(S, sparks.length));
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  return {
    ok: true, now, sparks,
    set(o) { Object.assign(to, o); },
    pulse(v = 1) { to.pulse = now.pulse = v; },
    shock(v = 1) { to.shock = v; now.shock = v * .6; },
    spark() { sparks.push({ a: Math.random() * 6.28, r: 1.35 + Math.random() * .2, h: (Math.random() - .5) * .5, life: 0, fade: 1, mode: "wait" }); },
    settle(mode) { sparks.forEach(s => { if (s.mode === "wait") s.mode = mode; }); },
    clear() { sparks.length = 0; },
  };
})();
