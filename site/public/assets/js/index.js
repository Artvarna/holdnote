(function () {
class Component extends DCLogic {
  constructor(props) {
    super(props);
    let done = false;
    // With reduced motion the curtain has no animation, so it never reports its end: start without it.
    try { done = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}
    // It greets people arriving. Coming back from another page here, reloading or
    // pressing Back goes straight to the page. Nothing is stored to know this.
    try {
      if (this.props.embedded === true) {
        const nav = performance.getEntriesByType('navigation')[0];
        if (nav && nav.type !== 'navigate') done = true;
        if (document.referrer && new URL(document.referrer).origin === location.origin) done = true;
        if (location.hash) done = true;
      }
    } catch (e) {}
    this._skipped = done;
    // On the live site, play the intro only for visitors arriving from outside it.
    try { done = done || (!!document.referrer && new URL(document.referrer).origin === location.origin); } catch (e) {}
    this.state = { done: done };
  }
  renderVals() {
    const embedded = this.props.embedded === true;
    return {
      rootClass: embedded ? (this._skipped ? 'in-emb in-done' : 'in-emb') : 'in-solo',
      isSolo: !embedded,
      showOverlay: !this.state.done,
      ended: (e) => { if (e && e.animationName === 'inCurtain') this.setState({ done: true }); },
      replay: () => this.setState({ done: false })
    };
  }
}
DCLite.define("Intro", Component);
})();
(function () {
// The pile: four holdings open up into the companies inside them, in 3D (WebGL, no library).
// A ball's volume is its share of the money; the 4,990 smallest are not to scale.
// Figures: the built-in demo at 17 December 2026 (demo/data/fund_report.txt).
const POSTER = '/assets/img/planet.webp'; // the finished planet, for browsers that can't draw it
const PILE = {
  total: 5007,
  held: [['SPYI', 58.58], ['SPY5', 24.63], ['KO', 8.86], ['AMZN', 7.93]],
  // name, bought directly, inside SPYI, inside SPY5, total
  top: [['Amazon', 7.93, 1.40, 1.05, 10.38], ['Coca-Cola', 8.86, 0.17, 0.14, 9.17], ['Apple', 0, 2.67, 1.94, 4.61], ['Microsoft', 0, 1.72, 1.33, 3.05],
    ['NVIDIA', 0, 1.68, 1.27, 2.95], ['Alphabet', 0, 1.62, 1.20, 2.82], ['Broadcom', 0, 0.94, 0.73, 1.67], ['Meta', 0, 0.86, 0.63, 1.49], ['Tesla', 0, 0.60, 0.43, 1.03],
    ['Eli Lilly', 0, 0.56, 0.41, 0.97], ['TSMC', 0, 0.88, 0, 0.88], ['Berkshire Hathaway', 0, 0.41, 0.42, 0.83], ['Micron', 0, 0.48, 0.34, 0.82], ['JPMorgan Chase', 0, 0.44, 0.32, 0.76],
    ['AMD', 0, 0.42, 0.30, 0.72], ['Visa', 0, 0.37, 0.30, 0.67], ['ExxonMobil', 0, 0.33, 0.25, 0.58]],
  shared: 480, // small companies both ETFs hold: 494 shared, less the ones above
};
function makePile(stage, count, tip, still) {
  const TAU = Math.PI * 2, GA = Math.PI * (3 - Math.sqrt(5)), SIZE = 560, PAD = 110, FULL = SIZE + PAD * 2, CAM = 1500, UP = 22, END = 5.6;
  const cv = document.createElement('canvas'), gl = cv.getContext('webgl2', { alpha: false, antialias: true, powerPreference: 'high-performance' });
  if (!gl) return null;
  cv.setAttribute('aria-hidden', 'true'); cv.style.cssText = 'position:absolute;pointer-events:none;z-index:-1'; stage.insertBefore(cv, stage.firstChild);
  let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const clamp = (x) => x < 0 ? 0 : x > 1 ? 1 : x, smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
  const K = 28.5, rad = (w) => K * Math.cbrt(w); // a ball's volume is its share of the money
  const M = PILE.top.length, N = PILE.total - M, B = PILE.shared, G = N + B;

  // Where everything ends up: a planet with the biggest companies facing the reader.
  const r = new Float32Array(N), h = new Float32Array(N), p = new Float32Array(N * 3); let area = 0;
  for (let i = 0; i < N; i++) { const u = rnd(); r[i] = i < B ? K * (.26 + .26 * u * u) : K * (.125 + .085 * u * u); area += r[i] * r[i]; }
  const big = PILE.top.map((c) => { const b = { n: c[0], w: c[4], parts: c.slice(1, 4), r: rad(c[4]) }; area += b.r * b.r * .9; return b; });
  const R = Math.sqrt(area / (4 * .8));
  big.forEach((b, i) => {
    const d = R + b.r * .28; b.p = [0, 0, d]; if (!i) { const a = -.3, e = .08; b.p = [Math.sin(a) * Math.cos(e) * d, Math.sin(e) * d, Math.cos(a) * Math.cos(e) * d]; return; }
    for (let th = .1; th < 3; th += .025) for (let k = 0; k < 72; k++) {
      const a = k * TAU / 72 + i, q = [Math.sin(th) * Math.cos(a) * d * 1, Math.sin(th) * Math.sin(a) * d, Math.cos(th) * d];
      if (big.slice(0, i).every((o) => Math.hypot(o.p[0] - q[0], o.p[1] - q[1], o.p[2] - q[2]) > o.r + b.r + (i < 6 ? 9 : 20))) { b.p = q; return; }
    }
  });
  const mix = new Uint16Array(N); for (let i = 0; i < N; i++) mix[i] = i;
  for (let i = N - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)), m = mix[i]; mix[i] = mix[j]; mix[j] = m; }
  for (let i = 0; i < N; i++) { const k = mix[i], y = 1 - 2 * (k + .5) / N, q = Math.sqrt(1 - y * y); h[i] = R + r[i] * .35; p[i * 3] = Math.cos(k * GA) * q * h[i]; p[i * 3 + 1] = y * h[i]; p[i * 3 + 2] = Math.sin(k * GA) * q * h[i]; }
  // Pack them: push overlapping balls apart, keep each one on the surface. Done in slices, so nothing waits for it.
  let round = 0, pairs = null; const ROUNDS = 72;
  function neighbours() {
    const C = K * 1.1, W = 64, cells = new Map(), out = [], id = (x, y, z) => ((x + 32) * W + y + 32) * W + z + 32;
    for (let i = 0; i < N; i++) { const k = id(Math.floor(p[i * 3] / C), Math.floor(p[i * 3 + 1] / C), Math.floor(p[i * 3 + 2] / C)); const c = cells.get(k); if (c) c.push(i); else cells.set(k, [i]); }
    for (let i = 0; i < N; i++) {
      const X = Math.floor(p[i * 3] / C), Y = Math.floor(p[i * 3 + 1] / C), Z = Math.floor(p[i * 3 + 2] / C);
      for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let d = -1; d < 2; d++) { const c = cells.get(id(X + a, Y + b, Z + d)); if (c) for (let q = 0; q < c.length; q++) { const j = c[q]; if (j <= i) continue; const x = p[i * 3] - p[j * 3], y = p[i * 3 + 1] - p[j * 3 + 1], z = p[i * 3 + 2] - p[j * 3 + 2], m = r[i] + r[j] + 5; if (x * x + y * y + z * z < m * m) out.push(i, j); } }
    }
    return Uint16Array.from(out);
  }
  function relax() {
    if (round % 6 === 0) pairs = neighbours();
    for (let q = 0; q < pairs.length; q += 2) {
      const i = pairs[q] * 3, j = pairs[q + 1] * 3, ri = r[pairs[q]], rj = r[pairs[q + 1]], x = p[i] - p[j], y = p[i + 1] - p[j + 1], z = p[i + 2] - p[j + 2], d2 = x * x + y * y + z * z, m = ri + rj;
      if (d2 >= m * m || !d2) continue; const d = Math.sqrt(d2), f = (m - d) / d * .55, a = rj / m, b = ri / m;
      p[i] += x * f * a; p[i + 1] += y * f * a; p[i + 2] += z * f * a; p[j] -= x * f * b; p[j + 1] -= y * f * b; p[j + 2] -= z * f * b;
    }
    for (let i = 0; i < N; i++) {
      const k = i * 3;
      for (let j = 0; j < M; j++) { const o = big[j], x = p[k] - o.p[0], y = p[k + 1] - o.p[1], z = p[k + 2] - o.p[2], m = o.r + r[i] + .6, d2 = x * x + y * y + z * z; if (d2 < m * m) { const f = m / Math.sqrt(d2) - 1; p[k] += x * f; p[k + 1] += y * f; p[k + 2] += z * f; } }
      const l = h[i] / Math.hypot(p[k], p[k + 1], p[k + 2]); p[k] *= l; p[k + 1] *= l; p[k + 2] *= l;
    }
    return ++round >= ROUNDS;
  }

  // The four things that were bought.
  const four = [{ w: PILE.held[0][1], n: PILE.held[0][0], c: [-112, 70, 0] }, { w: PILE.held[1][1], n: PILE.held[1][0], c: [112, 104, -10] }, { w: PILE.held[2][1], n: PILE.held[2][0], c: [98, -84, 20] }, { w: PILE.held[3][1], n: PILE.held[3][0], c: [-46, -138, 30] }];
  four.forEach((f) => { f.r = rad(f.w); });
  const OPEN = 1.55, POUR = 1.75, TILT = .2; // when the ETFs start to open, for how long they pour, how far the planet leans
  const left = (t) => Math.cbrt(1 - clamp((t - OPEN) / POUR)); // an ETF shrinks as companies leave it
  const yawAt = (t) => -4.4 * Math.pow(1 - clamp(t / (END + .3)), 2.4);
  const tl = new Float32Array(G), buf = new Float32Array(G * 12), order = new Float32Array(N);
  const lin = (c) => [1, 3, 5].map((i) => Math.pow(parseInt(c.slice(i, i + 2), 16) / 255, 2.2));
  const DARK = ['#2a1a13', '#3a251b', '#4a3024', '#5b3d2f', '#6f4c3c'].map(lin), PALE = ['#f3e7dd', '#ead3c5', '#dcb5a2', '#c98f76', '#f6efe6'].map(lin), ORANGE = lin('#d2603a'), CLAY = lin('#ad7059'), INK = lin('#2b1a12'), COLA = lin('#7a2817');
  function plan() {
    const ct = Math.cos(-TILT), st = Math.sin(-TILT);
    for (let g = 0; g < G; g++) {
      const k = g < N ? g : g - N, f = four[g < N ? 0 : 1], t0 = OPEN + POUR * Math.pow(rnd(), .85) * .985, d = 1.45 + rnd() * .75, y = 1 - 2 * rnd(), q = Math.sqrt(1 - y * y), a = rnd() * TAU, er = f.r * left(t0);
      const X = f.c[0] + Math.cos(a) * q * er, Y0 = f.c[1] + y * er, Z0 = f.c[2] + Math.sin(a) * q * er, Y = Y0 * ct - Z0 * st, Z = Y0 * st + Z0 * ct; // seen from the leaning planet
      const th = Math.atan2(X, Z), px = p[k * 3], py = p[k * 3 + 1], pz = p[k * 3 + 2]; tl[g] = t0 + d;
      let turn = Math.atan2(px, pz) + yawAt(tl[g]) - th; turn = ((turn % TAU) + TAU) % TAU; if (turn < 2.2) turn += TAU;
      const c = k < B ? PALE[Math.floor(rnd() * 5)] : DARK[Math.floor(rnd() * 5)];
      buf.set([px, py, pz, g < N ? r[k] : -r[k] * .8, th, Math.hypot(X, Z), Y, turn - yawAt(tl[g]), t0, d, rnd(), c[0]], g * 12); cols.set(c, g * 3);
      if (g < N) order[k] = tl[g];
    }
    order.sort();
  }
  const cols = new Float32Array(G * 3);
  // Pieces of the big companies leave the ETFs as well, and join up where they land.
  const bits = [];
  big.forEach((b, i) => [1, 2].forEach((s) => { if (b.parts[s]) { const f = four[s - 1], a = i * GA + s, y = 1 - 2 * ((i * .37 + s * .2) % 1), q = Math.sqrt(1 - y * y); bits.push({ b, i, f, w: b.parts[s], r: rad(b.parts[s]), dir: [Math.cos(a) * q, y, Math.abs(Math.sin(a)) * q], t0: OPEN + .1 + i * .06 + s * .12, d: 1.75 }); } }));

  // ---- drawing
  const LIT = `
  uniform vec3 uL; uniform float uR, uForm, uPx;
  vec3 light(vec3 base, vec3 n, vec3 P, float px, float sh, float gloss) {
    float len = length(P), near = uForm * (1. - smoothstep(10., 80., len - uR));
    float self = mix(1., smoothstep(-.5, .8, dot(P / max(len, 1.), uL)), near), ao = mix(1., .12 + .88 * smoothstep(uR - 5., uR + 10., len), uForm);
    float dif = max(0., (dot(n, uL) + .3) / 1.3) * self * sh, up = n.y * .5 + .5;
    vec3 amb = mix(vec3(.66, .37, .26), mix(vec3(.68, .41, .31), vec3(1., .95, .9), sh * self), up) * (.5 + .22 * self) * ao * mix(1., sh, .6);
    base *= mix(vec3(.8, .58, .47), vec3(1.), sh); vec3 col = base * (dif * dif * 1.1 + dif * .75) * vec3(1.12, 1.03, .94) * mix(1., ao, .6) + base * amb;
    float fr = pow(1. - n.z, 3.5); col += fr * .2 * ao * mix(.45, 1., self) * vec3(1., .86, .77) * gloss;
    vec3 H = normalize(uL + vec3(0., 0., 1.)); float soft = pow(max(0., dot(n, H)), 42.) * .5 * self * sh * ao;
    float big = smoothstep(9., 20., px);
    if (big > 0.) { // a window, reflected the way a real ball would bend it
      vec3 Rf = vec3(2. * n.z * n.xy, 2. * n.z * n.z - 1.), F = normalize(vec3(-.6, .92, -.02)), U = normalize(vec3(0., 1., 0.) - F * F.y), S = cross(U, F);
      float f = dot(Rf, F); vec2 w = vec2(dot(Rf, S), dot(Rf, U)) / max(f, .05) / .95, e = min(vec2(fwidth(w.x), fwidth(w.y)) + .02, .3);
      vec2 a = 1. - smoothstep(vec2(.5) - e, vec2(.5) + e, abs(w)), bar = smoothstep(vec2(.02), vec2(.02) + e, abs(w)); float win = f > .1 ? a.x * a.y * bar.x * bar.y : 0.;
      float low = pow(max(0., dot(Rf, normalize(vec3(.7, -.35, .3)))), 9.);
      soft = mix(soft, (win * (.5 + .3 * (w.y + .5)) + pow(max(0., dot(n, H)), 9.) * .1) * mix(.35, 1., sh), big); col += low * .10 * vec3(1., .62, .45) * ao * big * gloss;
    }
    return col + soft * vec3(1., .96, .9) * gloss;
  }
  vec4 finish(vec3 c, float a) { return vec4(pow(c / (1. + max(0., max(c.r, max(c.g, c.b)) - .85) * .6), vec3(1. / 2.2)), a); }`;
  const VIEW = `
  uniform vec2 uC; uniform float uS, uUp;
  vec4 place(vec3 c, float r, vec2 q, out float s, out float px) { s = ${CAM}. / (${CAM}. - c.z); px = r * s * uS; float g = 1. + 1.5 / max(px, .5); return vec4((c.xy * s + q * g * r * s + vec2(0., uUp)) / ${FULL / 2}., 0., 1.); }`;
  const HEAD = '#version 300 es\nprecision highp float; precision highp int;\n';
  const LIFT = `
  uniform vec4 uM; uniform vec4 uW; // pointer on the surface and how strongly; a wave and its age
  vec3 lift(vec3 P, float r) {
    if (uM.w > .001) { vec3 d = P - uM.xyz; float g = exp(-dot(d, d) / 3600.) * uM.w; vec3 o = normalize(P); P += o * g * 30. + (d - o * dot(d, o)) * g * .42; }
    if (uW.w > 0.) { float a = acos(clamp(dot(normalize(P), uW.xyz), -1., 1.)) - uW.w * 2.3; P += normalize(P) * 17. * exp(-a * a * 26.) * exp(-uW.w * 1.5); }
    return P;
  }`;
  const beadV = HEAD + `
  layout(location=0) in vec2 q; layout(location=1) in vec4 aT; layout(location=2) in vec4 aS; layout(location=3) in vec4 aK; layout(location=4) in vec3 aCol;
  uniform float uT, uYaw, uTilt, uForm; uniform vec4 uBig[${M}]; uniform vec3 uL;` + VIEW + LIFT + `
  out vec2 v; flat out vec3 fc; flat out vec4 fk; flat out vec3 col;
  void main() {
    float t0 = aK.x, d = aK.y, sd = aK.z, r = abs(aT.w), u = clamp((uT - t0) / d, 0., 1.), e = u * u * (3. - 2. * u); e = mix(e, 1. - pow(1. - u, 2.6), .35 * u);
    float hump = sin(3.14159 * pow(u, .8)), rho = mix(aS.y, length(aT.xz), e) + hump * (62. + 86. * sd), th = aS.x + e * (aS.w + uYaw), y = mix(aS.z, aT.y, e * e) * (1. - .72 * hump) + hump * (sd - .5) * 44.;
    float grow = clamp((uT - t0 + .3) / .34, 0., 1.); grow = 1. + 2.2 * pow(grow - 1., 3.) + 1.2 * pow(grow - 1., 2.);
    if (aT.w < 0. && u >= 1.) grow = 0.;
    float x = uT - t0 - d; if (x > 0.) { float k = 1. + (7. * exp(-6. * x) * sin(15. * x) * -1.) / length(aT.xyz); rho *= k; y *= k; }
    vec3 P = vec3(sin(th) * rho, y, cos(th) * rho); float ct = cos(uTilt), st = sin(uTilt); P = vec3(P.x, P.y * ct - P.z * st, P.y * st + P.z * ct); float ro = .42 * hump; P.xy = vec2(P.x * cos(ro) - P.y * sin(ro), P.x * sin(ro) + P.y * cos(ro));
    if (u >= 1.) P = lift(P, r);
    float sh = mix(1., smoothstep(-150., 40., P.z), uForm * step(1., u));
    for (int i = 0; i < ${M}; i++) { vec4 b = uBig[i]; if (b.w < 1.) continue; vec3 c = b.xyz - P; float a = dot(c, uL), l2 = dot(c, c); if (a > 0.) sh *= 1. - .8 * (1. - smoothstep(b.w * .72, b.w * 1.18, sqrt(max(0., l2 - a * a)))) * (1. - smoothstep(b.w * 1.5, b.w * 7., a)); sh *= 1. - .55 * clamp(b.w * b.w / l2, 0., 1.) * clamp(b.w * b.w / l2, 0., 1.); }
    float s, px; r *= max(grow, 0.); gl_Position = place(P, r, q, s, px); if (r <= .01) gl_Position = vec4(9., 9., 0., 1.);
    v = q * (1. + 1.5 / max(px, .5)); fc = P; fk = vec4(r, px, sh, 0.); col = aCol;
  }`;
  const SHAPE = `
    float d = length(v), a = clamp((1. - d) * fk.y + .5, 0., 1.); if (a < .02) discard; float z = sqrt(max(0., 1. - min(d, 1.) * min(d, 1.))); vec3 n = vec3(v / max(d, 1.) , z), P = fc + n * fk.x; gl_FragDepth = .5 - P.z / 2400.;`;
  const beadF = HEAD + LIT + `
  in vec2 v; flat in vec3 fc; flat in vec4 fk; flat in vec3 col; out vec4 o;
  void main() {` + SHAPE + `o = finish(light(col, n, P, fk.y, fk.z, 1.), a); }`;
  const ballV = HEAD + `
  layout(location=0) in vec2 q; layout(location=1) in vec4 aP; layout(location=2) in vec4 aCol; layout(location=3) in vec2 aL;` + VIEW + `
  out vec2 v; flat out vec3 fc; flat out vec4 fk; flat out vec4 col; flat out vec2 lab;
  void main() { float s, px; gl_Position = place(aP.xyz, max(aP.w, .001), q, s, px); if (aP.w <= .01) gl_Position = vec4(9., 9., 0., 1.); v = q * (1. + 1.5 / max(px, .5)); fc = aP.xyz; fk = vec4(aP.w, px, 1., 0.); col = aCol; lab = aL; }`;
  const ballF = HEAD + LIT + `
  in vec2 v; flat in vec3 fc; flat in vec4 fk; flat in vec4 col; flat in vec2 lab; uniform sampler2D uTex; uniform vec4 uBig[${M}]; out vec4 o;
  void main() {` + SHAPE + `
    float sh = 1.; if (col.a > .5) for (int i = 0; i < ${M}; i++) { vec4 b = uBig[i]; vec3 c = b.xyz - P; if (b.w < 1. || dot(b.xyz - fc, b.xyz - fc) < 1.) continue; float t = dot(c, uL); if (t > 0.) sh *= 1. - .75 * (1. - smoothstep(b.w * .75, b.w * 1.15, sqrt(max(0., dot(c, c) - t * t)))) * (1. - smoothstep(b.w, b.w * 6., t)); }
    vec3 c = light(col.rgb, n, P, fk.y, sh, col.a > .5 ? 1. : .0);
    if (lab.y > 0.) { vec2 w = vec2(atan(n.x, n.z), asin(clamp(n.y, -1., 1.))) / 1.15; if (max(abs(w.x), abs(w.y)) < 1.) { vec2 cell = vec2(mod(lab.x, 6.), floor(lab.x / 6.)); float m = texture(uTex, (cell + vec2(w.x, -w.y) * .5 + .5) / vec2(6., 4.)).r; c = mix(c, vec3(.93, .87, .82), m * lab.y); } }
    o = finish(c, col.a < .5 ? a * min(1., col.a * 2.05) : a); }`;
  const backV = HEAD + 'layout(location=0) in vec2 q; out vec2 v; void main() { v = q; gl_Position = vec4(q, 0., 1.); }';
  const backF = HEAD + `in vec2 v; uniform vec4 uF[5]; uniform float uUp; out vec4 o; // the page, with soft shadows on it
  void main() { vec2 p = v * ${FULL / 2}. - vec2(0., uUp); float s = 0.; for (int i = 0; i < 5; i++) { vec4 f = uF[i]; if (f.w <= 0.) continue; vec2 d = (p - f.xy) / vec2(f.z, f.z * .2); float q = dot(d, d); s += f.w * (exp(-q * 1.3) * .75 + exp(-q * 5.) * .35); }
    float g = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5; o = vec4(mix(vec3(237., 227., 222.), vec3(112., 74., 56.), min(s, 1.) * .62) / 255. + (s > .002 ? g / 255. : 0.), 1.); }`;
  function program(vs, fs) {
    const g = gl.createProgram(); [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(([k, src]) => { const s = gl.createShader(k); gl.shaderSource(s, src); gl.compileShader(s); gl.attachShader(g, s); });
    gl.linkProgram(g); if (!gl.getProgramParameter(g, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(g) || 'shader'); const at = {}; return { g, u: (n) => n in at ? at[n] : (at[n] = gl.getUniformLocation(g, n)) };
  }
  let bead, ball, back;
  try { bead = program(beadV, beadF); ball = program(ballV, ballF); back = program(backV, backF); } catch (e) { if (window.console) console.warn('pile:', e.message); cv.remove(); return null; }
  const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const corner = () => { gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); };
  const inst = (loc, n, stride, off) => { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, gl.FLOAT, false, stride, off); gl.vertexAttribDivisor(loc, 1); };
  const vBack = gl.createVertexArray(); gl.bindVertexArray(vBack); corner();
  const vBead = gl.createVertexArray(), bBead = gl.createBuffer(), bCol = gl.createBuffer(); gl.bindVertexArray(vBead); corner(); gl.bindBuffer(gl.ARRAY_BUFFER, bBead); inst(1, 4, 48, 0); inst(2, 4, 48, 16); inst(3, 4, 48, 32); gl.bindBuffer(gl.ARRAY_BUFFER, bCol); inst(4, 3, 12, 0);
  const MAX = 64, balls = new Float32Array(MAX * 10), vBall = gl.createVertexArray(), bBall = gl.createBuffer(); gl.bindVertexArray(vBall); corner(); gl.bindBuffer(gl.ARRAY_BUFFER, bBall); gl.bufferData(gl.ARRAY_BUFFER, balls.byteLength, gl.DYNAMIC_DRAW); inst(1, 4, 40, 0); inst(2, 4, 40, 16); inst(3, 2, 40, 32);
  const tex = gl.createTexture();
  function names() { // the words on the balls: one cell each
    const c = document.createElement('canvas'), Q = 256; c.width = Q * 6; c.height = Q * 4; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const put = (i, one, two) => { const x = (i % 6 + .5) * Q, y = (Math.floor(i / 6) + .5) * Q; let s = 55; g.font = '600 ' + s + "px 'Instrument Sans', system-ui, sans-serif"; const w = g.measureText(one).width; if (w > Q * .74) { s *= Q * .74 / w; g.font = '600 ' + s + "px 'Instrument Sans', system-ui, sans-serif"; } g.fillText(one, x, y - 8); g.font = "500 38px 'IBM Plex Mono', monospace"; g.fillText(two, x, y + 42); return s / 55; };
    big.forEach((b, i) => { b.fit = put(i, b.n, b.w.toFixed(2) + '%'); }); four.forEach((f, i) => put(M + i, f.n, f.w.toFixed(2) + '%'));
    gl.bindTexture(gl.TEXTURE_2D, tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const an = gl.getExtension('EXT_texture_filter_anisotropic'); if (an) gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, 4);
  }
  let S = 1, D = 1, cap = 2, ready = false, T = still ? END + 9 : 0, said = '', idle = 0;
  function size() { const w = stage.clientWidth; if (!w) return false; S = w / SIZE; D = Math.min(cap, window.devicePixelRatio || 1); cv.width = cv.height = Math.round(FULL * S * D); cv.style.width = cv.style.height = FULL * S + 'px'; cv.style.left = cv.style.top = -PAD * S + 'px'; return true; }

  // ---- the moment T, in full
  let yaw = 0, pitch = 0, vy = 0, vp = 0, drag = null, hot = null, wave = null, waveAt = -9; const mouse = { x: 0, y: 0, on: 0, k: 0, p: [0, 0, R] };
  const L = (() => { const v = [-.5, .68, .56], l = Math.hypot(...v); return v.map((x) => x / l); })();
  const bigs = new Float32Array(M * 4);
  const turnPoint = (q, a, b) => { const x = q[0] * Math.cos(a) + q[2] * Math.sin(a), z = -q[0] * Math.sin(a) + q[2] * Math.cos(a); return [x, q[1] * Math.cos(b) - z * Math.sin(b), q[1] * Math.sin(b) + z * Math.cos(b)]; };
  const back0 = (u) => { u = clamp(u); return 1 + 2.4 * Math.pow(u - 1, 3) + 1.4 * Math.pow(u - 1, 2); }, inout = (u) => { u = clamp(u); return u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
  function lifted(P) {
    let [x, y, z] = P; const l = Math.hypot(x, y, z);
    if (mouse.k > .001 && !hot) { const dx = x - mouse.p[0], dy = y - mouse.p[1], dz = z - mouse.p[2], g = Math.exp(-(dx * dx + dy * dy + dz * dz) / 3600) * mouse.k * 14 / l; x += x * g; y += y * g; z += z * g; }
    if (wave) { const a = Math.acos(Math.max(-1, Math.min(1, (P[0] * wave[0] + P[1] * wave[1] + P[2] * wave[2]) / l))) - waveAt * 2.3, g = 17 * Math.exp(-a * a * 26) * Math.exp(-waveAt * 1.5) / l; x += x * g; y += y * g; z += z * g; }
    return [x, y, z];
  }
  function draw() {
    if (!ready) return; const t = T, a = yawAt(t) + yaw + Math.sin(idle * .42) * .2, b = TILT + pitch + Math.sin(idle * .31) * .05, bob = Math.sin(idle * 1.05) * 5, form = smooth(2.5, 4.1, t); let n = 0;
    const put = (P, rr, c, body, lab, la) => { balls.set([P[0], P[1], P[2], rr, c[0], c[1], c[2], body, lab, la], n++ * 10); };
    const floor = []; const FL = -R - 40;
    four.forEach((f, i) => {
      const u = back0((t - .1 - i * .13) / .7), y = f.c[1] - 60 * (1 - clamp((t - .1 - i * .13) / .5)) + Math.sin(t * 2 + i * 1.7) * 3 * (1 - smooth(OPEN - .4, OPEN + .3, t)); f.at = [f.c[0], y, f.c[2]];
      if (i < 2) { const rr = f.r * u * (t < OPEN ? 1 + .035 * Math.sin((t - OPEN + .32) * 20) * smooth(OPEN - .4, OPEN - .05, t) : left(t)); if (rr > 1) put(f.at, rr, i ? CLAY : DARK[1], 1, M + i, (1 - smooth(OPEN - .1, OPEN + .35, t)) * smooth(.3, .7, t)); floor.push([f.c[0], FL, rr * 1.25, clamp(u) * .5 * clamp(rr / f.r)]); }
    });
    const core = smooth(4.2, 5.1, t); if (core > 0) put([0, 0, 0], R - 2.5, [.02, .01, .007], core * .49, 0, 0);
    big.forEach((o, i) => {
      let w = o.parts[0], P = lifted(turnPoint(o.p, a, b)); bits.forEach((q) => { if (q.b === o) w += q.w * smooth(q.t0 + q.d - .12, q.t0 + q.d + .25, t); });
      const f = o.parts[0] ? four[i ? 2 : 3] : null; let u = 1;
      if (f) { u = inout((t - OPEN - .1) / 2.2); const pop = back0((t - .1 - (i ? 2 : 3) * .13) / .7), k = Math.sin(Math.PI * u) * 46; P = f.at.map((v, j) => v + (P[j] - v) * u + (j === 2 ? k * 1.6 : 0)); w *= Math.pow(Math.max(0, pop), 3); if (u < 1) floor.push([f.c[0] * (1 - u), FL, f.r * 1.25, .5 * clamp(pop) * (1 - u)]); }
      const land = f ? 0 : t - bits.find((q) => q.b === o).t0 - 1.75, boing = land > 0 && land < 1.2 ? 1 + .22 * Math.exp(-5 * land) * Math.sin(17 * land) : 1;
      o.at = P; o.now = rad(w) * boing * (hot === o ? 1.07 : 1); bigs.set([P[0], P[1], P[2], o.now], i * 4);
      const fits = (o.r * S * .39 * o.fit > 7.4 ? 1 : 0), c = i ? i === 1 ? COLA : INK : ORANGE;
      if (f) { const x = smooth(.42, .58, u); put(P, o.now, c, 1, x < .5 ? M + (i ? 2 : 3) : i, Math.abs(x - .5) * 2 * smooth(.35, .75, t) * (x < .5 ? 1 : fits)); } else put(P, o.now, c, 1, i, fits * smooth(3.7, 4.3, t));
    });
    bits.forEach((q) => { // same galaxy as the small ones
      const u = clamp((t - q.t0) / q.d); if (t < q.t0 - .25 || u >= 1) return; const s = q.f.r * left(q.t0), A = q.f.c.map((v, j) => v + q.dir[j] * s), Z = turnPoint(q.b.p, a, b), e = u * u * (3 - 2 * u), hump = Math.sin(Math.PI * u);
      const x0 = Math.atan2(A[0], A[2]), x1 = Math.atan2(q.b.p[0], q.b.p[2]) + yawAt(q.t0 + q.d); let turn = (((x1 - x0) % TAU) + TAU) % TAU; if (turn < 1.5) turn += TAU; const th = x0 + e * (turn + a - yawAt(q.t0 + q.d)) , rho = Math.hypot(A[0], A[2]) * (1 - e) + Math.hypot(q.b.p[0], q.b.p[2]) * e + hump * 80, y = (A[1] * (1 - e) + q.b.p[1] * e) * (1 - .7 * hump);
      let P = turnPoint([Math.sin(th) * rho, y, Math.cos(th) * rho], 0, b * e); { const c = Math.cos(.42 * hump), s = Math.sin(.42 * hump); P = [P[0] * c - P[1] * s, P[0] * s + P[1] * c, P[2]]; } if (e > .9) P = P.map((v, j) => v + (Z[j] - v) * (e - .9) * 10); put(P, q.r * back0((t - q.t0 + .25) / .3), q.i ? q.i === 1 ? COLA : INK : ORANGE, 1, 0, 0);
    });
    if (form > 0) floor.push([0, FL, R * .92, form * (.72 - bob * .012)]);
    const up = UP + bob * form, F = new Float32Array(20); floor.slice(0, 5).forEach((f, i) => { f[1] -= bob * form; F.set(f, i * 4); });
    gl.viewport(0, 0, cv.width, cv.height); gl.disable(gl.DEPTH_TEST); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.useProgram(back.g); gl.uniform4fv(back.u('uF'), F); gl.uniform1f(back.u('uUp'), up); gl.bindVertexArray(vBack); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.enable(gl.DEPTH_TEST); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE);
    [ball, bead].forEach((g) => { gl.useProgram(g.g); gl.uniform1f(g.u('uS'), S * D); gl.uniform1f(g.u('uUp'), up); gl.uniform3fv(g.u('uL'), L); gl.uniform1f(g.u('uR'), R); gl.uniform1f(g.u('uForm'), form); gl.uniform4fv(g.u('uBig'), bigs); });
    gl.uniform1f(bead.u('uT'), t); gl.uniform1f(bead.u('uYaw'), a); gl.uniform1f(bead.u('uTilt'), b); gl.uniform4f(bead.u('uM'), mouse.p[0], mouse.p[1], mouse.p[2], mouse.k); gl.uniform4f(bead.u('uW'), wave ? wave[0] : 0, wave ? wave[1] : 0, wave ? wave[2] : 1, wave ? waveAt : 0);
    gl.useProgram(ball.g); gl.bindVertexArray(vBall); gl.bindBuffer(gl.ARRAY_BUFFER, bBall); gl.bufferSubData(gl.ARRAY_BUFFER, 0, balls.subarray(0, n * 10)); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    if (t > OPEN - .4) { gl.useProgram(bead.g); gl.bindVertexArray(vBead); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, G); }
  }

  // ---- the count, the pointer, the clock
  function say(t) {
    let n = 4; if (t >= END - .3) n = PILE.total; else if (t < OPEN) n = 4; else { let lo = 0, hi = N; while (lo < hi) { const m = (lo + hi) >> 1; if (order[m] <= t) lo = m + 1; else hi = m; } n = lo; big.forEach((o) => { if (o.parts[0] || bits.some((q) => q.b === o && t >= q.t0 + q.d)) n++; }); n = Math.max(4, n); }
    if (still && T >= END) n = PILE.total; const v = n.toLocaleString('en-US'); const el = count(); if (v !== said && el) { said = v; el.textContent = v; }
  }
  let raf = 0, last = 0, seen = true, slow = 0, frames = 0, dead = false;
  const busy = () => T < END || !still || drag || Math.abs(vy) + Math.abs(vp) > .002 || mouse.on || mouse.k > .002 || wave;
  function frame(ts) {
    raf = 0; if (dead) return; const raw = (ts - (last || ts)) / 1000, dt = Math.min(.1, raw); last = ts;
    if (raw > 0 && raw < .25) { slow += raw; if (++frames === 24) { if (slow / 24 > .027 && cap > 1) { cap = Math.max(1, Math.min(D, cap) - .5); size(); } slow = frames = 0; } } // a weak graphics chip gets fewer pixels, not fewer frames
    if (T < END) { T += dt; if (T >= END && !still) { wave = big[0].at.map((x) => x / Math.hypot(...big[0].at)); waveAt = 0; } say(T); }
    else { T += dt; if (!still) idle += dt; }
    if (!drag) { yaw += vy * dt; pitch += vp * dt; const q = Math.exp(-2.6 * dt); vy *= q; vp *= q; if (!mouse.on) { const s = 1 - Math.exp(-.55 * dt); yaw -= Math.atan2(Math.sin(yaw), Math.cos(yaw)) * s; pitch -= pitch * s; if (Math.abs(yaw) > Math.PI) yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw)); } }
    pitch = Math.max(-.9, Math.min(.9, pitch));
    mouse.k += ((mouse.on && !drag ? 1 : 0) - mouse.k) * (1 - Math.exp(-8 * dt)); if (wave) { waveAt += dt; if (waveAt > 2.2) wave = null; }
    if (mouse.on) aim(1 - Math.exp(-14 * dt));
    draw(); if (hot) label(); if (busy() && seen) go(); else last = 0;
  }
  function go() { if (!raf && !dead) raf = requestAnimationFrame(frame); }
  const at = (e) => { const q = stage.getBoundingClientRect(); return [(e.clientX - q.left) / S - SIZE / 2, SIZE / 2 - (e.clientY - q.top) / S - UP]; };
  const onto = (x, y) => { const l = Math.hypot(x, y), m = R * .995; if (l > m) { x *= m / l; y *= m / l; } return [x, y, Math.sqrt(Math.max(0, R * R - x * x - y * y))]; };
  function aim(k) { const q = onto(mouse.x, mouse.y); if (mouse.k < .02) k = 1; mouse.p = mouse.p.map((v, i) => v + (q[i] - v) * k); }
  const under = (x, y) => { let best = null; big.forEach((o) => { if (!o.at || o.at[2] < 0) return; const s = CAM / (CAM - o.at[2]); if (Math.hypot(o.at[0] * s - x, o.at[1] * s - y) < o.now * s + 2 && (!best || o.at[2] > best.at[2])) best = o; }); return best; };
  const pct = (w) => w.toFixed(2) + '%';
  function label() {
    if (hot.at[2] < -20) { hot = null; tip.style.opacity = 0; return; }
    const s = CAM / (CAM - hot.at[2]), half = tip.offsetWidth / 2, x = (hot.at[0] * s + SIZE / 2) * S, y = (SIZE / 2 - UP - hot.at[1] * s - hot.now * s) * S - 8;
    tip.style.left = Math.max(half + 2, Math.min(stage.clientWidth - half - 2, x)) + 'px'; tip.style.top = Math.max(tip.offsetHeight - 30, y) + 'px';
  }
  function pick(o) {
    if (o === hot) return; hot = o; stage.style.cursor = o ? 'pointer' : 'grab'; if (!o) { tip.style.opacity = 0; return; }
    const p = o.parts, w = []; if (p[0]) w.push(pct(p[0]) + ' bought directly'); if (p[1]) w.push(pct(p[1]) + ' inside SPYI'); if (p[2]) w.push(pct(p[2]) + ' inside SPY5');
    tip.innerHTML = '<b>' + o.n + ' ' + pct(o.w) + '</b><br>' + w.join('<br>'); tip.style.opacity = 1; label();
  }
  function move(e) {
    if (T < END) return; const [x, y] = at(e);
    if (drag) { const dx = x - drag.x, dy = y - drag.y, now = performance.now(), dt = Math.max(8, now - drag.t) / 1000; yaw += dx / R; vy = vy * .6 + dx / R / dt * .4; if (e.pointerType === 'mouse') { pitch += -dy / R; vp = vp * .6 - dy / R / dt * .4; } drag.far += Math.hypot(dx, dy); drag.x = x; drag.y = y; drag.t = now; if (drag.far > 6) pick(null); go(); return; }
    if (e.pointerType !== 'mouse') return; mouse.x = x; mouse.y = y; mouse.on = Math.hypot(x, y) < R + 26 ? 1 : 0; pick(under(x, y)); if (!hot) stage.style.cursor = mouse.on ? 'grab' : ''; go();
  }
  function press(e) { if (T < END || e.button) return; const [x, y] = at(e); if (Math.hypot(x, y) > R + 40) return pick(null); drag = { x, y, t: performance.now(), far: 0 }; vy = vp = 0; try { stage.setPointerCapture(e.pointerId); } catch (x) {} stage.style.cursor = 'grabbing'; }
  function release(e) {
    if (!drag) return; const tap = drag.far < 6, [x, y] = at(e); if (performance.now() - drag.t > 90) vy = vp = 0; drag = null; stage.style.cursor = 'grab'; vy = Math.max(-7, Math.min(7, vy)); vp = Math.max(-4, Math.min(4, vp));
    if (tap && e.type === 'pointerup') { const q = onto(x, y); hot = null; pick(under(x, y)); if (!still) { wave = q.map((v) => v / R); waveAt = 0; } } go();
  }
  function leave() { mouse.on = 0; if (!drag) pick(null); go(); }
  stage.addEventListener('pointermove', move); stage.addEventListener('pointerdown', press); stage.addEventListener('pointerup', release); stage.addEventListener('pointercancel', release); stage.addEventListener('pointerleave', leave);
  cv.addEventListener('webglcontextlost', () => { dead = true; if (api.lost) api.lost(); });

  // Start once: when it is on screen, packed, and the page's own opening has played.
  let started = still, near = false, wait = 0;
  const opening = () => { const o = document.querySelector('.in-ov'); return !!o && !(o.getAnimations && o.getAnimations().some((a) => a.currentTime > 2000)); };
  const begin = () => { clearTimeout(wait); if (started || !near) return; if (!ready || opening()) { wait = setTimeout(begin, 60); return; } started = true; T = 0; last = 0; say(0); go(); };
  const pack = (all) => { const t = performance.now(); let done = false; do done = relax(); while (!done && (all || performance.now() - t < 7)); if (!done) { setTimeout(pack, 0); return; } plan(); [[bBead, buf], [bCol, cols]].forEach(([b, d]) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); }); ready = true; draw(); if (busy() && started) go(); };
  size(); names(); if (!still) say(0); if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (!dead) { names(); draw(); } });
  gl.clearColor(237 / 255, 227 / 255, 222 / 255, 1); gl.clear(gl.COLOR_BUFFER_BIT);
  const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => { if (size()) draw(); }) : null; if (ro) ro.observe(stage);
  const io = new IntersectionObserver((es) => { const e = es[es.length - 1]; seen = e.isIntersecting; near = e.intersectionRatio >= .5; if (seen && started) go(); begin(); }, { threshold: [0, .5] }); io.observe(stage);
  setTimeout(pack, 0);
  const api = { replay() { pick(null); mouse.on = 0; yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw)); vy = vp = 0; wave = null; T = 0; last = 0; idle = 0; started = true; say(0); go(); }, stop() { dead = true; cancelAnimationFrame(raf); clearTimeout(wait); io.disconnect(); if (ro) ro.disconnect(); },
    seek(t, i) { if (!ready) { while (!relax()); } if (!ready) pack(true); started = true; seen = false; cancelAnimationFrame(raf); raf = 0; T = t; idle = i || 0; say(t); draw(); } };
  return api;
}
class Component extends DCLogic {
  constructor(props) {
    super(props);
    this._reduce = false;
    try { this._reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}
    this.buildTimeline();
    this.state = { copied: false, t: typeof IntersectionObserver === 'undefined' ? this.scenes[0].done + 0.3 : 0, playing: false, away: false, copiedTurn: -1, votes: {} };
    this.tip = (e) => {
      const b = e.currentTarget; const chat = b.closest && b.closest('.hn-chat'); if (!chat) return;
      const r = b.getBoundingClientRect(), c = chat.getBoundingClientRect();
      b.classList.toggle('hn-below', r.top - c.top < 60);
      const tip = b.querySelector('.hn-tip'); const w = tip ? tip.offsetWidth : 200; const mid = r.left + r.width / 2;
      let tx = 0; if (mid - w / 2 < c.left + 8) tx = c.left + 8 - (mid - w / 2); else if (mid + w / 2 > c.right - 8) tx = c.right - 8 - (mid + w / 2);
      b.style.setProperty('--tx', Math.round(tx) + 'px');
    };
    this.pileCount = (el) => { if (el) this._pileN = el; };
    this.pileRef = (el) => {
      if (!el || this._pile) return;
      const picture = '<img src="' + POSTER + '" alt="" style="position:absolute;inset:0;width:100%;height:100%">';
      if (window.__prerender) { el.insertAdjacentHTML('beforeend', '<noscript>' + picture + '</noscript>'); return; }
      this._pile = typeof IntersectionObserver === 'undefined' ? null : makePile(el, () => this._pileN, el.querySelector('.hn-ptip'), this._reduce);
      const instead = () => { el.insertAdjacentHTML('beforeend', picture); if (this._pileN) this._pileN.textContent = PILE.total.toLocaleString('en-US'); const b = el.parentElement.querySelector('.hn-again'); if (b) b.style.display = 'none'; };
      if (this._pile) this._pile.lost = instead; else instead();
    };
    // Reduced motion: nothing moves by itself, but pressing Play is asking for it.
    this.pileAgain = () => { if (this._pile) this._pile.replay(); };
    this._stuck = true;
    this.chatRef = (el) => {
      if (!el || el === this._chat) return;
      this._chat = el;
      el.addEventListener('scroll', () => {
        const gap = el.scrollHeight - el.scrollTop - el.clientHeight;
        if (gap < 40) this._stuck = true;
        else if (el.scrollTop < (this._lastTop || 0) - 4) this._stuck = false;
        if (this.state.away === this._stuck) this.setState({ away: !this._stuck });
      }, { passive: true });
      this.pin();
    };
    this.chapsRef = (el) => { if (el) this._chaps = el; };
    this.toBottom = () => { this._stuck = true; this.setState({ away: false }); this.pin(); };
    this.tilt = (e) => {
      if (this._reduce) return;
      const el = e.currentTarget; const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5; const y = (e.clientY - r.top) / r.height - 0.5;
      el.style.setProperty('--ry', (x * 12).toFixed(2) + 'deg');
      el.style.setProperty('--rx', (-y * 9).toFixed(2) + 'deg');
    };
    this.untilt = (e) => { const el = e.currentTarget; el.style.setProperty('--ry', '0deg'); el.style.setProperty('--rx', '0deg'); };
    this.videoRef = (el) => {
      if (!el || this._vEl === el) return;
      this._vEl = el;
      // The chat still plays with reduced motion on: it is text appearing, not movement.
      // The slide and pulse effects stay off through the reduced-motion CSS rule.
      if (typeof window === 'undefined' || typeof IntersectionObserver === 'undefined') return;
      const check = () => {
        if (!this._ioVis) {
          if (this.state.playing && !this._userPaused) this.stop();
          return;
        }
        // Wait for the visitor to scroll, swipe or click on the page at least once,
        // so a preview that shows the whole page at load doesn't start it early.
        if (!this._touched || this.state.playing || this._userPaused || this._doneInView) return;
        // Let the window arrive before anyone starts typing in it.
        if (!this._entered) {
          if (!this._entT) this._entT = setTimeout(() => { this._entered = true; check(); }, this._reduce ? 200 : 950);
          return;
        }
        // Scrolled away and back: it carries on from the same second. Once finished it stays finished.
        this._autoStarted = true;
        this.play();
      };
      this._check = check;
      this._vio = new IntersectionObserver((entries) => {
        const e = entries[entries.length - 1];
        this._ioVis = e.isIntersecting && e.intersectionRatio >= 0.35;
        check();
      }, { threshold: [0, 0.2, 0.35, 0.5, 0.75, 1] });
      this._vio.observe(el);
      this._touch = () => {
        if (this._touched) return;
        this._touched = true;
        ['scroll', 'wheel', 'touchstart', 'keydown', 'pointerdown'].forEach((n) => window.removeEventListener(n, this._touch, true));
        check();
      };
      ['scroll', 'wheel', 'touchstart', 'keydown', 'pointerdown'].forEach((n) => window.addEventListener(n, this._touch, { capture: true, passive: true }));
    };
    this.togglePlay = () => {
      if (this.state.playing) { this._userPaused = true; this.stop(); }
      else { this._userPaused = false; this._autoStarted = true; this.play(); }
    };
    this.seek = (e) => {
      const v = parseFloat(e.target.value);
      if (!isNaN(v)) { this._autoStarted = true; this._stuck = true; this.setState({ t: Math.max(0, Math.min(this.total, v)), away: false }); this.pin(); }
    };
    // A finger scrolling past isn't asking for a check; a tap or a mouse is.
    this.recheck = (e) => { if (e.type === 'click' || e.pointerType !== 'touch') this.runCheck(); };
    this.copyDemo = () => {
      try { if (navigator.clipboard) navigator.clipboard.writeText('Holdnote demo'); } catch (e) {}
      this.setState({ copied: true });
      clearTimeout(this._t);
      this._t = setTimeout(() => this.setState({ copied: false }), 1600);
    };
  }
  buildTimeline() {
    const P = (t) => ({ k: 'p', t }), B = (t) => ({ k: 'b', t }), C = (t, src) => ({ k: 'c', t, src });
    const raw = [
      { label: 'Fund brief', user: 'brief QQQ',
        steps: [{ v: 'Reading', pv: 'Read', f: 'QQQ fact sheet.pdf', h: 'invesco.com', d: 0.8 }, { v: 'Reading', pv: 'Read', f: 'QQQ prospectus.pdf', h: 'invesco.com', d: 0.6 }, { v: 'Reading', pv: 'Read', f: 'Nasdaq-100 methodology.pdf', h: 'nasdaq.com', d: 0.9 }],
        summary: 'Read 3 documents', hosts: ['invesco.com', 'nasdaq.com'],
        blocks: [
          { type: 'h', parts: [P('Invesco QQQ')] },
          { type: 'p', parts: [P('One fund for big tech and growth. It tracks the '), C('Nasdaq-100', 'QQQ prospectus: index'), P(': the '), C('100 largest non-financial companies', 'Nasdaq-100 methodology'), P(' listed on the Nasdaq.')] },
          { type: 'li', mark: '\u2022', parts: [B('Cost: '), C('0.18%', 'QQQ prospectus: expense ratio'), P(' a year, cut from 0.20% in December 2025')] },
          { type: 'li', mark: '\u2022', parts: [B('Dividends: '), C('paid out quarterly', 'QQQ fact sheet: distributions'), P(', and they\u2019re small')] },
          { type: 'li', mark: '\u2022', parts: [B('Left out: '), P('banks and other financial companies, and anything not listed on the Nasdaq')] },
          { type: 'p', parts: [P('Tell me why you hold it and I\u2019ll keep checking that reason.')] }
        ] },
      { label: 'Thesis journal', user: 'note why i bought VOO: cheap, tracks the s&p 500, pays dividends', typo: { at: 33, wrong: 'kc' },
        steps: [{ v: 'Reading', pv: 'Read', f: 'VOO prospectus.pdf', h: 'vanguard.com' }, { v: 'Writing', pv: 'Saved', f: 'thesis-journal.md', h: 'your journal', d: 0.45 }],
        summary: 'Read 1 document, updated your journal', hosts: ['vanguard.com'],
        blocks: [
          { type: 'h', parts: [P('Saved. 3 tripwires set for VOO.')] },
          { type: 'li', mark: '1.', parts: [P('Expense ratio stays under '), B('0.10%'), P(' (now '), C('0.03%', 'VOO prospectus: expense ratio'), P(')')] },
          { type: 'li', mark: '2.', parts: [P('Keeps tracking the '), B('S&P 500')] },
          { type: 'li', mark: '3.', parts: [P('Keeps paying dividends out')] },
          { type: 'p', parts: [P('Say \u201ccheck my tripwires\u201d any time and each one gets checked against the latest fund documents.')] }
        ] },
      { label: 'Thesis Watchdog', user: 'check my tripwires',
        steps: [{ v: 'Opening', pv: 'Opened', f: 'thesis-journal.md', h: '3 tripwires', d: 0.35 }, { v: 'Reading', pv: 'Read', f: 'VOO prospectus.pdf', h: 'vanguard.com' }, { v: 'Reading', pv: 'Read', f: 'VOO fact sheet.pdf', h: 'vanguard.com' }],
        summary: 'Checked 3 tripwires against 2 documents', hosts: ['vanguard.com'],
        blocks: [
          { type: 'p', parts: [B('All 3 reasons still hold.'), P(' The price moved this week. Your reasons didn\u2019t.')] },
          { type: 'card', title: 'THESIS \u00b7 VOO', sub: 'CHECKED JUST NOW', rows: [{ l: 'Expense ratio under 0.10%', v: '0.03%' }, { l: 'Tracks the S&P 500', v: 'yes' }, { l: 'Pays dividends out', v: 'quarterly' }] }
        ] },
      { label: 'Holdnote Check', user: 'a tiktok said VOO and SPY are basically the same. true?', typo: { at: 35, wrong: 'ly' },
        steps: [{ v: 'Reading', pv: 'Read', f: 'VOO prospectus.pdf', h: 'vanguard.com' }, { v: 'Reading', pv: 'Read', f: 'SPY prospectus.pdf', h: 'ssga.com' }],
        summary: 'Read 2 documents', hosts: ['vanguard.com', 'ssga.com'],
        blocks: [
          { type: 'p', parts: [B('Mostly true.'), P(' Same index, so you own the same companies. The real difference is the yearly fee: SPY costs about three times as much.')] },
          { type: 'table', rows: [['', 'VOO', 'SPY'], ['Tracks', 'S&P 500', 'S&P 500'], ['Expense ratio', '0.03%', '0.0945%'], ['Dividends', 'Quarterly', 'Quarterly'], ['Run by', 'Vanguard', 'State Street']] },
          { type: 'src', parts: [P('Sources: VOO prospectus, SPY prospectus')] }
        ] }
    ];
    let seed = 11;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
    const delay = (ch, prev) => 0.04 + rnd() * 0.055 + (prev === ' ' ? 0.035 : 0) + (',.?:'.indexOf(ch) >= 0 ? 0.12 : 0);
    const tok = (parts) => {
      const out = [];
      parts.forEach((p) => {
        if (p.k === 'c') out.push({ k: 'c', t: p.t, src: p.src, w: 0.07 + rnd() * 0.05 });
        else (p.t.match(/\S+\s*|\s+/g) || []).forEach((w) => out.push({ k: p.k, t: w, w: 0.018 + rnd() * 0.04 + (rnd() < 0.08 ? 0.16 : 0) }));
      });
      return out;
    };
    let t = 0.2;
    this.scenes = raw.map((sc, si) => {
      const start = t, focus = t + 0.15;
      let tt = focus + 0.55, cur = '';
      const keys = [];
      const s = sc.user;
      for (let i = 0; i <= s.length; i++) {
        if (sc.typo && i === sc.typo.at) {
          for (const ch of sc.typo.wrong) { tt += delay(ch, cur.slice(-1)); cur += ch; keys.push({ at: tt, text: cur }); }
          tt += 0.34;
          for (let k = 0; k < sc.typo.wrong.length; k++) { tt += 0.08; cur = cur.slice(0, -1); keys.push({ at: tt, text: cur }); }
          tt += 0.12;
        }
        if (i === s.length) break;
        tt += delay(s[i], cur.slice(-1)); cur += s[i]; keys.push({ at: tt, text: cur });
      }
      const sent = tt + 0.45;
      const think0 = sent + 0.35, think1 = think0 + 0.95;
      let st = think1;
      const steps = sc.steps.map((x) => { const a = st, d = st + (x.d || 0.7); st = d + 0.12; return Object.assign({}, x, { a, d }); });
      const collapse = st + 0.25;
      let bt = collapse + 0.15;
      const blocks = sc.blocks.map((b) => {
        const o = Object.assign({ a: bt }, b);
        if (b.type === 'table') { o.times = b.rows.map((_, i) => bt + i * 0.16); o.e = bt + b.rows.length * 0.16; }
        else if (b.type === 'card') { o.times = b.rows.map((_, i) => bt + 0.35 + i * 0.32); o.stampAt = bt + 0.35 + b.rows.length * 0.32 + 0.3; o.e = o.stampAt + 0.5; }
        else { o.toks = tok(b.parts); let x = bt; o.times = o.toks.map((k) => (x += k.w)); o.e = x; }
        bt = o.e + 0.16;
        return o;
      });
      const done = bt + 0.15;
      t = done + 2.0;
      return { label: sc.label, user: s, start, focus, keys, sent, think0, think1, steps, collapse, blocks, done, summary: sc.summary, hosts: sc.hosts, idx: si };
    });
    this.total = this.scenes[this.scenes.length - 1].done + 1.2;
  }
  play() {
    clearInterval(this._iv); this._doneInView = false;
    let t0 = this.state.t >= this.total - 0.05 ? 0 : this.state.t;
    this.setState({ t: t0, playing: true });
    let last = Date.now();
    this._iv = setInterval(() => {
      const now = Date.now(); const dt = Math.min(0.25, (now - last) / 1000); last = now;
      const nt = this.state.t + dt;
      if (nt >= this.total) { this._doneInView = true; this.setState({ t: this.total, playing: false }); clearInterval(this._iv); }
      else this.setState({ t: nt });
      this.pin();
    }, 33);
  }
  copyTurn(si) {
    const sc = this.scenes[si];
    const txt = sc.blocks.map((b) => b.toks ? (b.mark ? b.mark + ' ' : '') + b.toks.map((k) => k.t).join('').trim() : b.type === 'table' ? b.rows.map((r) => r.join(' | ')).join('\n') : b.rows.map((r) => r.l + ': ' + r.v).join('\n') + '\nSTILL TRUE').join('\n\n');
    try { if (navigator.clipboard) navigator.clipboard.writeText(txt); } catch (e) {}
    this.setState({ copiedTurn: si }); clearTimeout(this._ct); this._ct = setTimeout(() => this.setState({ copiedTurn: -1 }), 1500);
  }
  vote(si, v) { const votes = Object.assign({}, this.state.votes); votes[si] = votes[si] === v ? 0 : v; this.setState({ votes }); }
  pin() {
    const cp = this._chaps;
    if (cp && cp.scrollWidth > cp.clientWidth + 2 && typeof requestAnimationFrame !== 'undefined') requestAnimationFrame(() => {
      const btn = cp.querySelector('[aria-current]'); if (!btn || btn === this._lastChap) return; this._lastChap = btn;
      const x = btn.offsetLeft - cp.offsetLeft - 20; try { cp.scrollTo({ left: x, behavior: 'smooth' }); } catch (e) { cp.scrollLeft = x; }
    });
    const el = this._chat;
    if (!el || !this._stuck || typeof requestAnimationFrame === 'undefined') return;
    const list = el.firstElementChild, t = this.state.t;
    // Jumped to another moment (chapter, timeline, replay): start clean and go straight there.
    if (t < (this._pt || 0) - 0.01 || t > (this._pt || 0) + 0.5) { list.style.minHeight = ''; this._snap = true; }
    this._pt = t;
    if (this._glide) return;
    const step = () => {
      this._glide = 0;
      if (!this._stuck) return;
      // Steps fold into one line when they're done. The list keeps its height so nothing jumps.
      const h = list.offsetHeight; if (this.state.playing && h > (parseFloat(list.style.minHeight) || 0)) list.style.minHeight = h + 'px';
      const top = el.scrollHeight - el.clientHeight;
      let at = this._pos != null && Math.abs(this._pos - el.scrollTop) < 2 ? this._pos : el.scrollTop;
      const d = top - at;
      if (this._snap || this._reduce || d <= 0.6) { this._snap = false; this._pos = null; if (Math.abs(top - el.scrollTop) > 0.6) el.scrollTop = top; this._lastTop = el.scrollTop; return; }
      at += Math.max(0.6, d * 0.14); this._pos = at; el.scrollTop = at; this._lastTop = el.scrollTop;
      this._glide = requestAnimationFrame(step);
    };
    this._glide = requestAnimationFrame(step);
  }
  stop() { clearInterval(this._iv); this.setState({ playing: false }); }
  // Scroll motion. Each [data-m] element waits on the first frame of its entrance and
  // plays it once, when it comes into view. Without this script everything is simply there.
  motion() {
    if (this._reduce || typeof IntersectionObserver === 'undefined' || !Element.prototype.animate) return;
    const out = 'cubic-bezier(.2,.7,.2,1)';
    const kinds = {
      up: [{ opacity: 0, transform: 'translateY(26px)' }, 750, out],
      mask: [{ clipPath: 'inset(0 -5% 100% -5%)', transform: 'translateY(100%)' }, 900, 'cubic-bezier(.2,.8,.2,1)', { clipPath: 'inset(-10% -5% -25% -5%)', transform: 'none' }],
      line: [{ transform: 'scaleX(0)' }, 900, 'cubic-bezier(.7,0,.2,1)'],
      stand: [{ opacity: 0, transform: 'translateY(70px) scale(.97)' }, 800, out, { opacity: 1, transform: 'translateY(0) scale(1)' }],
      // The number tries to climb and is pulled back down to zero.
      held: [[{ transform: 'translateY(0)', easing: 'cubic-bezier(.2,.8,.3,1)' }, { transform: 'translateY(-.17em)', offset: 0.34, easing: 'cubic-bezier(.6,0,.9,.6)' }, { transform: 'translateY(.035em)', offset: 0.62, easing: 'ease-out' }, { transform: 'translateY(0)' }], 620],
      paper: [{ opacity: 0, transform: 'translate(-30px, 90px) rotate(-5deg)' }, 1000, out],
      clip: [{ opacity: 0, transform: 'translateY(-46px) rotate(-32deg)' }, 600, 'cubic-bezier(.3,1.4,.5,1)'],
      pen: [{ strokeDashoffset: 1 }, 550, 'cubic-bezier(.5,0,.3,1)', { strokeDashoffset: 0 }],
      trace: [{ strokeDashoffset: 1 }, 2200, 'cubic-bezier(.6,0,.2,1)', { strokeDashoffset: 0 }]
    };
    const waiting = new Map();
    this._mio = new IntersectionObserver((entries) => entries.forEach((e) => {
      const passed = e.boundingClientRect.bottom < 0;
      if (!e.isIntersecting && !passed) return;
      (waiting.get(e.target) || []).forEach((a) => { if (passed) a.finish(); else a.play(); });
      waiting.delete(e.target); this._mio.unobserve(e.target);
      // A fast flick can jump past something between two looks: it's behind the reader now.
      waiting.forEach((list, on) => {
        if (on.getBoundingClientRect().bottom >= 0) return;
        list.forEach((a) => a.finish()); waiting.delete(on); this._mio.unobserve(on);
      });
    }), { rootMargin: '0px 0px -10% 0px' });
    document.querySelectorAll('[data-m]').forEach((el) => {
      const k = kinds[el.dataset.m]; if (!k) return;
      const held = Array.isArray(k[0]);
      const a = el.animate(held ? k[0] : k[3] ? [k[0], k[3]] : [k[0], {}], { duration: k[1], delay: +(el.dataset.d || 0), easing: held ? 'linear' : k[2], fill: 'backwards' });
      a.pause();
      // Watch something that stays put: the parent of whatever is moved, clipped or drawn.
      const on = el.dataset.on ? document.querySelector(el.dataset.on) : el.dataset.m === 'up' ? el : el.dataset.m === 'held' ? el.closest('[data-m="up"]') : (el.ownerSVGElement || el).parentElement;
      if (!waiting.has(on)) waiting.set(on, []);
      waiting.get(on).push(a);
    });
    waiting.forEach((_, on) => this._mio.observe(on));
    this._print = () => document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} });
    window.addEventListener('beforeprint', this._print);
  }
  // The card checks itself again, which is what Holdnote does: twice on its own, then on hover.
  runCheck(auto) {
    const rows = document.querySelector('.hn-rows');
    if (this._reduce || !rows || !rows.animate || (this._busy || 0) > Date.now()) return;
    if (auto && (document.hidden || rows.getBoundingClientRect().bottom < 0)) return;
    if (document.querySelector('.in-ov')) return;
    this._busy = Date.now() + 2600;
    const h = rows.offsetHeight, ms = 1000;
    rows.querySelector('.hn-scan').animate([{ opacity: 0, transform: 'translateY(0)' }, { opacity: 1, offset: 0.12 }, { opacity: 1, offset: 0.88 }, { opacity: 0, transform: 'translateY(' + h + 'px)' }], { duration: ms, easing: 'linear' });
    rows.querySelectorAll('.hn-tick').forEach((t, i) => {
      const delay = ms * (i + 0.6) / 3;
      t.animate([{ transform: 'scale(1)' }, { transform: 'scale(.78)', offset: 0.3 }, { transform: 'scale(1)' }], { duration: 380, delay, easing: 'cubic-bezier(.23,1,.32,1)' });
      t.querySelector('path').animate([{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], { duration: 300, delay: delay + 60, easing: 'cubic-bezier(.6,0,.25,1)' });
    });
    const doc = rows.closest('.hn-doc');
    doc.querySelector('.hn-stamp').animate([{ transform: 'rotate(-8deg) scale(1)', opacity: 1 }, { transform: 'rotate(-13deg) scale(1.5)', opacity: 0, offset: 0.45 }, { transform: 'rotate(-13deg) scale(1.5)', opacity: 0, offset: 0.62 }, { transform: 'rotate(-8deg) scale(.95)', opacity: 1, offset: 0.88 }, { transform: 'rotate(-8deg) scale(1)', opacity: 1 }], { duration: 850, delay: ms - 250, easing: 'ease-out' });
    doc.animate([{ translate: '0 0', rotate: '0deg' }, { translate: '0 4px', rotate: '-.5deg', offset: 0.35 }, { translate: '0 -1px', rotate: '.15deg', offset: 0.7 }, { translate: '0 0', rotate: '0deg' }], { duration: 360, delay: ms + 470, easing: 'ease-out' });
  }
  componentDidMount() {
    this.motion();
    // The folder drops in when it is scrolled to, then checks itself twice.
    const card = document.querySelector('.hn-grp'), later = () => { this._checks = [5000, 14000].map((ms) => setTimeout(() => this.runCheck(true), ms)); };
    if (!card || this._reduce || typeof IntersectionObserver === 'undefined') return;
    card.classList.add('hn-wait');
    this._cio = new IntersectionObserver((es) => { const e = es[es.length - 1]; if (!e.isIntersecting && e.boundingClientRect.bottom >= 0) return; this._cio.disconnect(); card.classList.remove('hn-wait'); later(); }, { threshold: .3 });
    this._cio.observe(card);
  }
  componentWillUnmount() {
    (this._checks || []).forEach(clearTimeout); clearTimeout(this._entT); if (this._mio) this._mio.disconnect(); if (this._cio) this._cio.disconnect();
    if (this._print) window.removeEventListener('beforeprint', this._print);
    clearTimeout(this._t); clearInterval(this._iv);
    if (this._vio) this._vio.disconnect();
    if (this._pile) this._pile.stop();
    if (this._touch) ['scroll', 'wheel', 'touchstart', 'keydown', 'pointerdown'].forEach((n) => window.removeEventListener(n, this._touch, true));
  }
  renderVals() {
    const t = this.state.t;
    const fmt = (x) => { const s = Math.max(0, Math.floor(x)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
    const merge = (toks, cursor) => {
      const parts = [];
      toks.forEach((k) => {
        const last = parts[parts.length - 1];
        if (k.k !== 'c' && last && last.k === k.k) { last.t += k.t; return; }
        parts.push({ tip: this.tip, k: k.k, t: k.t, src: k.src || '', aria: k.k === 'c' ? k.t.trim() + ', source: ' + k.src : '', plain: k.k === 'p', bold: k.k === 'b', cited: k.k === 'c', cursor: false });
      });
      if (cursor) parts.push({ tip: this.tip, k: 'x', t: '', src: '', aria: '', plain: false, bold: false, cited: false, cursor: true });
      return parts;
    };
    const TXT = { h: ['18px', 600, '#22150f', '1.35'], p: ['15px', 400, '#22150f', '1.6'], li: ['15px', 400, '#22150f', '1.55'], src: ['13px', 400, '#865e4b', '1.5'] };
    const rb = (b) => {
      const o = { isText: false, isTable: false, isCard: false };
      if (b.type === 'table') {
        o.isTable = true;
        o.rows = b.rows.filter((_, i) => b.times[i] <= t).map((r, ri) => ({ line: ri ? '1px solid #ede3de' : 'none', bg: ri ? '#fbf9f5' : '#f6f1ee',
          cells: r.map((c, ci) => ({ t: c, w: ri === 0 || ci === 0 ? 600 : 400, color: ri === 0 ? '#865e4b' : '#22150f', font: ri === 0 ? "'IBM Plex Mono', monospace" : 'inherit', size: ri === 0 ? '12px' : '14px' })) }));
        return o;
      }
      if (b.type === 'card') {
        o.isCard = true; o.title = b.title; o.sub = b.sub;
        o.rows = b.rows.filter((_, i) => b.times[i] <= t); o.stamp = t >= b.stampAt;
        return o;
      }
      const n = b.times.filter((x) => x <= t).length;
      const st = TXT[b.type];
      return Object.assign(o, { isText: true, size: st[0], weight: st[1], color: st[2], lh: st[3], indent: b.type === 'li' ? '4px' : '0', mark: b.mark || '', dot: b.mark === '\u2022', num: !!b.mark && b.mark !== '\u2022', parts: merge(b.toks.slice(0, n), t < b.e) });
    };
    const vmsgs = [];
    const lastBot = this.scenes.filter((sc) => t >= sc.think0).length - 1;
    this.scenes.forEach((sc, si) => {
      if (t < sc.sent) return;
      vmsgs.push({ isUser: true, isBot: false, text: sc.user });
      if (t < sc.think0) return;
      vmsgs.push({ isUser: false, isBot: true,
        thinking: t < sc.think1,
        showSteps: t >= sc.think1 && t < sc.collapse,
        steps: sc.steps.filter((s) => t >= s.a).map((s) => ({ verb: t < s.d ? s.v : s.pv, f: s.f, h: s.h, pending: t < s.d, done: t >= s.d })),
        showSummary: t >= sc.collapse, summary: sc.summary, hosts: sc.hosts.map((h) => ({ h })),
        blocks: sc.blocks.filter((b) => t >= b.a).map(rb),
        copy: () => this.copyTurn(si), copied: this.state.copiedTurn === si, notCopied: this.state.copiedTurn !== si, copyLabel: this.state.copiedTurn === si ? 'Copied' : 'Copy answer',
        up: () => this.vote(si, 1), down: () => this.vote(si, -1), upOn: String(this.state.votes[si] === 1), downOn: String(this.state.votes[si] === -1),
        upFill: this.state.votes[si] === 1 ? 'currentColor' : 'none', downFill: this.state.votes[si] === -1 ? 'currentColor' : 'none',
        upColor: this.state.votes[si] === 1 ? '#22150f' : 'inherit', downColor: this.state.votes[si] === -1 ? '#22150f' : 'inherit',
        redo: () => { this._userPaused = false; this._stuck = true; this.setState({ t: sc.sent - 0.05 }); this.pin(); setTimeout(() => this.play(), 0); },
        actions: t >= sc.done, actCls: si === lastBot ? '' : 'hn-acts-old',
        avCls: t < sc.done ? 'hn-av hn-gen' : 'hn-av' });
    });
    const typing = this.scenes.find((sc) => t >= sc.focus && t < sc.sent);
    let composer = '';
    let lastKey = -9;
    if (typing) typing.keys.forEach((k) => { if (k.at <= t) { composer = k.text; lastKey = k.at; } });
    const caretCls = t - lastKey < 0.5 ? 'hn-caret hn-solid' : 'hn-caret';
    const gen = this.scenes.find((sc) => t >= sc.sent && t < sc.done);
    const s0 = this.scenes[0];
    const T0 = s0.sent + 0.9, full = 'QQQ and VOO';
    const titled = t >= T0;
    const chatTitle = titled ? full.slice(0, Math.max(1, Math.min(full.length, Math.ceil((t - T0) / 0.04)))) : 'New chat';
    const others = ['Overlap: VOO vs VTI', 'Did my trades beat the index?', 'Apple Q3 earnings', 'Why did Nvidia drop?'];
    const recents = (titled ? [{ t: chatTitle, bg: '#ede3de', color: '#22150f', cls: 'hn-in' }] : []).concat(others.map((x) => ({ t: x, bg: 'transparent', color: '#624132', cls: '' })));
    const ended = !this.state.playing && t >= this.total - 0.05;
    const GAP = 4, nS = this.scenes.length;
    const segEnd = (i) => (i + 1 < nS ? this.scenes[i + 1].start : this.total);
    const segs = this.scenes.map((sc, i) => { const a = i ? sc.start : 0, b = segEnd(i); const f = Math.max(0, Math.min(1, (t - a) / (b - a))); return { flex: String((b - a).toFixed(2)), pct: (f * 100).toFixed(1) + '%', f, a, b }; });
    let ki = 0; segs.forEach((g, i) => { if (t >= g.a) ki = i; });
    const kp = (segs[ki].a + segs[ki].f * (segs[ki].b - segs[ki].a)) / this.total * 100;
    const knob = 'calc(' + kp.toFixed(2) + '% - ' + (kp / 100 * GAP * (nS - 1)).toFixed(2) + 'px + ' + (ki * GAP) + 'px)';
    let cur = 0; this.scenes.forEach((sc, i) => { if (t >= sc.start - 0.01) cur = i; });
    return {
      chipOp: composer.length ? '0' : '1',
      composeEmpty: !!typing && !composer.length,
      liveCls: this.state.playing ? 'hn-live' : '', listTop: t < s0.sent ? 'auto' : '0',
      vmsgs, greet: t < s0.sent, chatTitle, recents, newBg: titled ? 'transparent' : '#ede3de', caretCls,
      segs: segs.map((g) => ({ flex: g.flex, pct: g.pct })), knob, ended, curLabel: this.scenes[cur].label, clockText: fmt(t) + ' of ' + fmt(this.total),
      composer, composing: !!typing, idle: !typing,
      placeholder: t < s0.sent ? 'Ask Holdnote anything\u2026' : 'Reply to Holdnote\u2026',
      btnSend: !!typing && composer.length > 0, btnStop: !!gen, btnOff: !gen && !(typing && composer.length > 0),
      away: this.state.away, toBottom: this.toBottom, chatRef: this.chatRef,
      chapters: this.scenes.map((sc, i) => ({ label: sc.label, num: String(i + 1), active: i === cur, inactive: i !== cur,
        go: () => { this._userPaused = false; this._autoStarted = true; this._stuck = true; this.setState({ t: sc.start, away: false }); this.pin(); setTimeout(() => this.play(), 0); } })),
      playing: this.state.playing, paused: !this.state.playing && !ended,
      togglePlay: this.togglePlay, seek: this.seek, videoRef: this.videoRef,
      tval: String(Math.round(t * 10) / 10), tmax: String(Math.round(this.total * 10) / 10),
      clock: fmt(t) + ' / ' + fmt(this.total),
      playLabel: this.state.playing ? 'Pause' : (ended ? 'Replay' : 'Play'),
      tilt: this.tilt, untilt: this.untilt,
      pileRef: this.pileRef, pileCount: this.pileCount, pileAgain: this.pileAgain, pileLabel: this._reduce ? 'Play' : 'Play again',
      recheck: this.recheck, copyDemo: this.copyDemo, copiedDemo: this.state.copied, notCopiedDemo: !this.state.copied
    };
  }
}
DCLite.define("Main", Component);
})();
DCLite.mount("Main");
