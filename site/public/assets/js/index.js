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
// The pile: four holdings come apart into the companies inside them. A ball's
// area is its share of the money, so the total area is the same before and after.
// Figures: the built-in demo at 17 December 2026 (demo/data/fund_report.txt).
const PILE = {
  total: 5007,
  held: [['SPYI', 58.58, -110, -66], ['SPY5', 24.63, 142, -104], ['KO', 8.86, 74, 74], ['AMZN', 7.93, -52, 150]],
  // name, bought directly, inside SPYI, inside SPY5, total
  top: [['Amazon', 7.93, 1.40, 1.05, 10.38], ['Coca-Cola', 8.86, 0.17, 0.14, 9.17], ['Apple', 0, 2.67, 1.94, 4.61], ['Microsoft', 0, 1.72, 1.33, 3.05],
    ['NVIDIA', 0, 1.68, 1.27, 2.95], ['Alphabet', 0, 1.62, 1.20, 2.82], ['Broadcom', 0, 0.94, 0.73, 1.67], ['Meta', 0, 0.86, 0.63, 1.49], ['Tesla', 0, 0.60, 0.43, 1.03],
    ['Eli Lilly', 0, 0.56, 0.41, 0.97], ['TSMC', 0, 0.88, 0, 0.88], ['Berkshire Hathaway', 0, 0.41, 0.42, 0.83], ['Micron', 0, 0.48, 0.34, 0.82], ['JPMorgan Chase', 0, 0.44, 0.32, 0.76],
    ['AMD', 0, 0.42, 0.30, 0.72], ['Visa', 0, 0.37, 0.30, 0.67], ['ExxonMobil', 0, 0.33, 0.25, 0.58]],
  shared: 480, // small companies both ETFs hold: 494 shared, less the ones above
};
function makePile(stage, count, tip, still) {
  const SIZE = 560, PAD = 70, TAU = Math.PI * 2, GA = Math.PI * (3 - Math.sqrt(5)), END = 4.6;
  const ctx2 = document.createElement('canvas'); const ctx = ctx2.getContext('2d'); if (!ctx) return null;
  ctx2.setAttribute('aria-hidden', 'true'); ctx2.style.cssText = 'position:absolute;pointer-events:none'; stage.insertBefore(ctx2, stage.firstChild);
  let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const K = 19.2, rad = (w) => K * Math.sqrt(w); // radius of a ball holding w% of the money
  const rest = 100 - PILE.top.reduce((s, c) => s + c[4], 0), N = PILE.total - PILE.top.length, r0 = rad(rest / N);
  // Where everything ends up: big balls packed around the middle, the rest filling in around them.
  const big = PILE.top.map((c) => ({ n: c[0], w: c[4], parts: c.slice(1, 4), r: rad(c[4]), x: 0, y: 0 }));
  big.forEach((b, i) => {
    if (!i) { b.x = -38; b.y = 14; return; }
    let best = 1e9;
    for (let k = 0; k < 720; k++) {
      const a = k / 720 * TAU;
      for (let d = 0; d < 260 && d < best; d += 2) {
        const x = Math.cos(a) * d, y = Math.sin(a) * d;
        let ok = true;
        for (let j = 0; j < i; j++) { const o = big[j]; if (Math.hypot(o.x - x, o.y - y) < o.r + b.r + 9 + (i > 5 ? 9 : 0)) { ok = false; break; } }
        if (ok) { best = d; b.x = x; b.y = y; break; }
      }
    }
  });
  const fx = new Float32Array(N), fy = new Float32Array(N), c0 = r0 * 1.32; let got = 0;
  for (let i = 1; got < N && i < 60000; i++) {
    const d = c0 * Math.sqrt(i), x = Math.cos(i * GA) * d, y = Math.sin(i * GA) * d; let ok = true;
    for (let j = 0; j < big.length; j++) { const o = big[j]; if ((o.x - x) * (o.x - x) + (o.y - y) * (o.y - y) < (o.r + r0 + 2) * (o.r + r0 + 2)) { ok = false; break; } }
    if (ok) { fx[got] = x; fy[got] = y; got++; }
  }
  const R = Math.hypot(fx[N - 1], fy[N - 1]);
  // Every grain starts inside the ETF it comes from. Grains both ETFs hold come twice.
  const G = N + PILE.shared, sx = new Float32Array(G), sy = new Float32Array(G), to = new Uint16Array(G), t0 = new Float32Array(G), du = new Float32Array(G), arc = new Float32Array(G), ox = new Float32Array(N), oy = new Float32Array(N);
  const [A, B] = PILE.held, ra = rad(A[1]), rb = rad(B[1]);
  const mix = new Uint16Array(N); for (let i = 0; i < N; i++) mix[i] = i; for (let i = N - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)), m = mix[i]; mix[i] = mix[j]; mix[j] = m; }
  for (let g = 0; g < G; g++) {
    const own = g < N, k = own ? g : g - N, n = own ? N : PILE.shared, br = own ? ra : rb, H = own ? A : B, d = (br - r0) * Math.sqrt((k + .5) / n);
    sx[g] = H[2] + Math.cos(k * GA) * d; sy[g] = H[3] + Math.sin(k * GA) * d;
    to[g] = own ? mix[g] : mix[Math.floor(rnd() * N)];
    const out = Math.hypot(fx[to[g]], fy[to[g]]) / R;
    t0[g] = .75 + out * 1.45 + rnd() * .35; du[g] = .85 + rnd() * .45; arc[g] = 26 + rnd() * 44;
  }
  const land = new Float32Array(N).fill(1e9); for (let g = 0; g < G; g++) land[to[g]] = Math.min(land[to[g]], t0[g] + du[g]);
  const order = Array.from(land).sort((a, b) => a - b);
  // Pieces of the big companies leave the ETFs first.
  const bits = [];
  big.forEach((b, i) => [[A, ra, b.parts[1]], [B, rb, b.parts[2]]].forEach(([H, br, w], s) => {
    if (!w) return; const a = i * GA + s, d = br * (.15 + .6 * ((i * .37 + s * .21) % 1));
    bits.push({ b, i, w, x: H[2] + Math.cos(a) * d, y: H[3] + Math.sin(a) * d, t: .7 + i * .045 + s * .3, d: 1.05 });
  }));
  const solid = PILE.held.slice(2).map((h, i) => ({ h, b: big[i ? 0 : 1] }));

  const ease = (x) => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2, clamp = (x) => x < 0 ? 0 : x > 1 ? 1 : x;
  let S = 1, D = 1, grain = null, skins = {}, shade = null, laid = null, rc = null, was = 0, moved = false;
  const down = new Uint8Array(N); // grains that have landed are painted once, on their own layer
  const make = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; };
  function skin(warm, r) { // a polished ball, lit by the window in the film
    const key = (warm ? 'o' : 'k') + Math.round(r); if (skins[key]) return skins[key];
    const q = Math.max(8, Math.ceil(r * S * D)), c = make(q * 2 + 4, q * 2 + 4), g = c.getContext('2d'); g.translate(q + 2, q + 2);
    const f = g.createRadialGradient(-q * .38, -q * .45, q * .05, 0, 0, q);
    (warm ? [[0, '#ee9b7b'], [.45, '#d8704d'], [.85, '#b04c2b'], [1, '#8f3a20']] : [[0, '#6b4c3e'], [.35, '#3a251b'], [.8, '#22150f'], [1, '#170d09']]).forEach((s) => f.addColorStop(s[0], s[1]));
    g.fillStyle = f; g.beginPath(); g.arc(0, 0, q, 0, TAU); g.fill();
    g.save(); g.rotate(-.5); g.globalAlpha = warm ? .5 : .34; g.fillStyle = '#fff6ec'; const w = q * .17, h = q * .13; g.translate(-q * .2, -q * .66);
    g.beginPath(); g.rect(-w, -h, w * .92, h * 1.6); g.rect(w * .08, -h, w * .92, h * 1.6); g.filter = 'blur(' + Math.max(.4, q * .012) + 'px)'; g.fill(); g.restore();
    return (skins[key] = c);
  }
  function size() {
    const w = stage.clientWidth; if (!w) return false;
    S = w / SIZE; D = Math.min(2, window.devicePixelRatio || 1); const full = (SIZE + PAD * 2) * S;
    ctx2.width = Math.round(full * D); ctx2.height = Math.round(full * D); ctx2.style.width = ctx2.style.height = full + 'px'; ctx2.style.left = ctx2.style.top = -PAD * S + 'px'; laid = make(ctx2.width, ctx2.height); rc = laid.getContext('2d'); down.fill(0);
    skins = {}; const q = r0 * S * D; grain = make(q * 3.4, q * 3.4); const g = grain.getContext('2d'), m = q * 1.3;
    g.fillStyle = 'rgba(62,40,29,.22)'; g.beginPath(); g.arc(m + q * .55, m + q * .7, q, 0, TAU); g.fill();
    const f = g.createRadialGradient(m - q * .35, m - q * .4, 0, m, m, q); f.addColorStop(0, '#8b6a5a'); f.addColorStop(.45, '#3e281d'); f.addColorStop(1, '#22150f');
    g.fillStyle = f; g.beginPath(); g.arc(m, m, q, 0, TAU); g.fill(); grain._m = m;
    shade = make(128, 128); const s = shade.getContext('2d'), k = s.createRadialGradient(64, 64, 22, 64, 64, 64); k.addColorStop(0, 'rgba(62,40,29,.42)'); k.addColorStop(.55, 'rgba(62,40,29,.16)'); k.addColorStop(1, 'rgba(62,40,29,0)'); s.fillStyle = k; s.fillRect(0, 0, 128, 128);
    return true;
  }
  const X = (x) => (x + SIZE / 2 + PAD) * S * D, Y = X;
  function shadow(x, y, r, a) { ctx.globalAlpha = a; const q = r * 1.42 * S * D; ctx.drawImage(shade, X(x + r * .26) - q, Y(y + r * .34) - q, q * 2, q * 2); ctx.globalAlpha = 1; }
  function ball(x, y, r, warm, a, ref) { if (r <= 0 || a <= 0) return; const q = r * S * D; ctx.globalAlpha = a; ctx.drawImage(skin(warm, ref || r), X(x) - q, Y(y) - q, q * 2, q * 2); ctx.globalAlpha = 1; }
  function words(x, y, r, a, one, two) {
    const px = Math.min(19, r * .36) * S; if (a <= 0 || px < 8.5) return; ctx.globalAlpha = a; ctx.fillStyle = '#f6f3ee'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = '600 ' + px * D + "px 'Instrument Sans', system-ui, sans-serif"; ctx.fillText(one, X(x), Y(y + r * .02) - px * D * .1);
    ctx.font = '500 ' + px * D * .78 + "px 'IBM Plex Mono', monospace"; ctx.fillText(two, X(x), Y(y + r * .02) + px * D * .95); ctx.globalAlpha = 1;
  }
  let T = still ? END : 0, hot = null, said = '';
  function say(t) {
    let n = 2; if (t >= END) n = PILE.total; else { let lo = 0, hi = N; while (lo < hi) { const m = (lo + hi) >> 1; if (order[m] <= t) lo = m + 1; else hi = m; } n += lo; for (let i = 2; i < big.length; i++) if (bits.some((p) => p.i === i && t >= p.t + p.d)) n++; }
    const v = n.toLocaleString('en-US'); if (v !== said && count) { said = v; count.textContent = v; }
  }
  function draw(t) {
    if (!grain) return; ctx.clearRect(0, 0, ctx2.width, ctx2.height);
    const open = clamp((t - .45) / .4), fade = 1 - ease(open);
    if (fade > 0) [A, B].forEach((H) => shadow(H[2], H[3], rad(H[1]), fade));
    // the big balls: what has arrived so far decides their size
    const now = big.map((b, i) => { let w = b.parts[0]; bits.forEach((p) => { if (p.b === b) w += p.w * clamp((t - p.t - p.d) / .28); }); const m = b.parts[0] ? ease(clamp((t - .55) / 1.15)) : 1, h = b.parts[0] ? solid[i ? 0 : 1].h : null; return { b, i, r: rad(w), x: h ? h[2] + (b.x - h[2]) * m : b.x, y: h ? h[3] + (b.y - h[3]) * m : b.y }; });
    now.forEach((o) => { if (o.r > 0) shadow(o.x, o.y, o.r, 1); });
    if (t < was) { rc.clearRect(0, 0, laid.width, laid.height); down.fill(0); } was = t;
    if (t > .4) {
      const m = grain._m, w = grain.width;
      if (!moved) for (let g = 0; g < N; g++) { const k = to[g]; if (!down[k] && t >= t0[g] + du[g]) { down[k] = 1; rc.drawImage(grain, X(fx[k]) - m, Y(fy[k]) - m, w, w); } }
      if (moved) for (let k = 0; k < N; k++) ctx.drawImage(grain, X(fx[k] + ox[k]) - m, Y(fy[k] + oy[k]) - m, w, w);
      else {
        ctx.drawImage(laid, 0, 0);
        if (t < END) for (let g = 0; g < G; g++) {
          const u = clamp((t - t0[g]) / du[g]); if (u >= 1) continue;
          const k = to[g], e = ease(u), dx = fx[k] - sx[g], dy = fy[k] - sy[g], l = Math.hypot(dx, dy) || 1, s = Math.sin(Math.PI * e) * arc[g];
          ctx.drawImage(grain, X(sx[g] + dx * e - dy / l * s) - m, Y(sy[g] + dy * e + dx / l * s) - m, w, w);
        }
      }
    }
    if (fade > 0) [A, B].forEach((H) => { const r = rad(H[1]); ball(H[2], H[3], r, false, fade); words(H[2], H[3], r * .62, fade, H[0], H[1].toFixed(2) + '%'); });
    now.forEach((o) => {
      const b = o.b, warm = !o.i; ball(o.x, o.y, o.r * (hot === b ? 1.05 : 1), warm, 1, b.r);
      const was = b.parts[0] ? 1 - clamp((t - .5) / .3) : 0, is = clamp((t - 3) / .4);
      if (was > 0) words(o.x, o.y, o.r, was, warm ? 'AMZN' : 'KO', b.parts[0].toFixed(2) + '%');
      if (b.w > 2.5) words(o.x, o.y, o.r, is, b.n, b.w.toFixed(2) + '%');
    });
    bits.forEach((p) => { const u = clamp((t - p.t) / p.d); if (t < .45 || u >= 1) return; const e = ease(u), dx = p.b.x - p.x, dy = p.b.y - p.y, l = Math.hypot(dx, dy) || 1, s = Math.sin(Math.PI * e) * 34; ball(p.x + dx * e - dy / l * s, p.y + dy * e + dx / l * s, rad(p.w) * open, p.i === 0, 1, p.b.r); });
  }
  let raf = 0, last = 0, mx = 1e9, my = 1e9;
  function frame(ts) {
    raf = 0; const dt = Math.min(.1, (ts - (last || ts)) / 1000); last = ts; let more = false;
    if (T < END) { T = Math.min(END, T + dt); say(T); more = true; }
    else if (!still) { // grains make way for the pointer and come back
      moved = false;
      for (let k = 0; k < N; k++) {
        const dx = fx[k] - mx, dy = fy[k] - my, d2 = dx * dx + dy * dy; let tx = 0, ty = 0;
        if (d2 < 2600) { const d = Math.sqrt(d2) || 1, f = (1 - d / 51) * 15; tx = dx / d * f; ty = dy / d * f; }
        else if (!ox[k] && !oy[k]) continue;
        const ax = tx - ox[k], ay = ty - oy[k]; ox[k] += ax * .16; oy[k] += ay * .16; moved = true;
        if (Math.abs(ax) + Math.abs(ay) > .06) more = true; else { ox[k] = tx; oy[k] = ty; }
      }
    }
    draw(T); if (more || (moved && mx > 1e8)) go(); else last = 0;
  }
  function go() { if (!raf) raf = requestAnimationFrame(frame); }
  const pct = (w) => w.toFixed(2) + '%';
  function point(e) {
    if (T < END) return; const r = stage.getBoundingClientRect(), x = (e.clientX - r.left) / S - SIZE / 2, y = (e.clientY - r.top) / S - SIZE / 2; mx = x; my = y;
    hot = big.find((b) => Math.hypot(b.x - x, b.y - y) < b.r + 3) || null; let text = '';
    if (hot) { const p = hot.parts, w = []; if (p[0]) w.push(pct(p[0]) + ' bought directly'); if (p[1]) w.push(pct(p[1]) + ' inside SPYI'); if (p[2]) w.push(pct(p[2]) + ' inside SPY5'); text = '<b>' + hot.n + ' ' + pct(hot.w) + '</b><br>' + w.join('<br>'); mx = 1e9; }
    else if (Math.hypot(x, y) < R + 4) text = 'One of the ' + N.toLocaleString('en-US') + '<br>smaller companies';
    if (text) { if (tip.innerHTML !== text) tip.innerHTML = text; const hx = hot ? hot.x : x, hy = hot ? hot.y - hot.r : y - 14, half = tip.offsetWidth / 2, cx = (hx + SIZE / 2) * S, lim = Math.max(half + 2, Math.min(stage.clientWidth - half - 2, cx)); tip.style.left = lim + 'px'; tip.style.top = Math.max(tip.offsetHeight - 40, (hy + SIZE / 2) * S - 8) + 'px'; }
    tip.style.opacity = text ? 1 : 0; stage.style.cursor = hot ? 'pointer' : ''; go();
  }
  function leave() { mx = my = 1e9; hot = null; tip.style.opacity = 0; go(); }
  stage.addEventListener('pointermove', point); stage.addEventListener('pointerdown', point); stage.addEventListener('pointerleave', leave);
  let started = still; const begin = () => { if (started) return; started = true; go(); };
  size(); say(T); draw(T); if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => draw(T));
  const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => { if (size()) draw(T); }) : null; if (ro) ro.observe(stage);
  let io = null; if (!still) { io = new IntersectionObserver((es) => { if (es[es.length - 1].isIntersecting) { io.disconnect(); setTimeout(begin, 350); } }, { threshold: .6 }); io.observe(stage); }
  return { replay() { leave(); ox.fill(0); oy.fill(0); moved = false; if (io) io.disconnect(); T = 0; last = 0; started = true; say(0); go(); }, stop() { cancelAnimationFrame(raf); if (io) io.disconnect(); if (ro) ro.disconnect(); }, seek(t) { started = true; cancelAnimationFrame(raf); raf = 0; T = t; say(t); draw(t); } };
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
      if (!el || this._pile || typeof IntersectionObserver === 'undefined' || window.__prerender) return;
      this._pile = makePile(el, this._pileN, el.querySelector('.hn-ptip'), this._reduce);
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
    this._checks = [9000, 18000].map((ms) => setTimeout(() => this.runCheck(true), ms));
  }
  componentWillUnmount() {
    (this._checks || []).forEach(clearTimeout); clearTimeout(this._entT); if (this._mio) this._mio.disconnect();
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
