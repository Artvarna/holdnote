(function () {
var HX = {
  ISIN_RE: /\b([A-Z]{2}[A-Z0-9]{9}[0-9])\b/,
  isinOk: function (s) {
    if (!/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(s)) return false;
    var digits = '';
    for (var i = 0; i < 11; i++) { var c = s.charCodeAt(i); digits += (c >= 65 ? (c - 55).toString() : s[i]); }
    var sum = 0, dbl = true;
    for (var j = digits.length - 1; j >= 0; j--) { var d = +digits[j]; if (dbl) { d *= 2; if (d > 9) d -= 9; } sum += d; dbl = !dbl; }
    return (10 - (sum % 10)) % 10 === +s[11];
  },
  norm: function (h) {
    return String(h || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .replace(/\([^)]*\)|\[[^\]]*\]/g, ' ').replace(/[^a-z0-9\u0400-\u04ff ]+/g, ' ').replace(/\s+/g, ' ').trim();
  },
  delim: function (text) {
    var head = text.split(/\r?\n/).slice(0, 15).join('\n'), best = ',', n = -1;
    [',', ';', '\t', '|'].forEach(function (d) { var c = head.split(d).length - 1; if (c > n) { n = c; best = d; } });
    return best;
  },
  splitLines: function (text) {
    var rows = [], row = [], cell = '', q = false, delim = HX.delim(text);
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (q) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch; }
      else if (ch === '"') q = true;
      else if (ch === delim) { row.push(cell); cell = ''; }
      else if (ch === '\n' || ch === '\r') { if (ch === '\r' && text[i + 1] === '\n') i++; row.push(cell); rows.push(row); row = []; cell = ''; }
      else cell += ch;
    }
    if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
    return rows.map(function (r) { return r.map(function (c) { return c.trim(); }); });
  },
  // Files from Excel are not always UTF-8: in Bulgarian it saves windows-1251,
  // where whole words sit above 0xBF. Western text has such letters singly.
  decode: function (buf) {
    var b = new Uint8Array(buf);
    if ((b[0] === 0xff && b[1] === 0xfe) || (b[0] === 0xfe && b[1] === 0xff)) return new TextDecoder(b[0] === 0xff ? 'utf-16le' : 'utf-16be').decode(b);
    try { return new TextDecoder('utf-8', { fatal: true }).decode(b); } catch (e) {}
    var run = 0;
    for (var i = 0; i < b.length && run < 3; i++) run = b[i] >= 0xc0 ? run + 1 : 0;
    return new TextDecoder(run >= 3 ? 'windows-1251' : 'windows-1252').decode(b);
  },
  num: function (raw) {
    var k = /[0-9]\s?[kк]\s*$/i.test(String(raw || '')) ? 1000 : 1;  // "6k" is six thousand
    var s = String(raw || '').replace(/\u2212/g, '-').replace(/[^0-9,.\-]/g, '');
    if (!/[0-9]/.test(s)) return null;
    var neg = s.indexOf('-') > -1; s = s.replace(/-/g, '');
    var lc = s.lastIndexOf(','), ld = s.lastIndexOf('.');
    if (lc > -1 && ld > -1) { s = lc > ld ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, ''); }
    else if (lc > -1 || ld > -1) {
      var sep = lc > -1 ? ',' : '.', parts = s.split(sep);
      // 1.500 is fifteen hundred; 1234.567 and 0.125 are decimals.
      var thousands = parts.length > 2 || (parts[1].length === 3 && /^[1-9]\d{0,2}$/.test(parts[0]));
      s = thousands ? parts.join('') : parts.join('.');
    }
    var v = parseFloat(s);
    return isNaN(v) ? null : (neg ? -v : v) * k;
  },
  // Names from a link that no fund matched. Anyone can write a link, so only what
  // looks like a ticker or a real ISIN is shown and the rest is counted; otherwise
  // a link could put a stranger's sentence or web address on this page.
  notCovered: function (names) {
    var ok = names.filter(function (n) { return /^[A-Z0-9]{1,6}(?:[.\-][A-Z])?$/.test(n) || HX.isinOk(n); }).slice(0, 5);
    var rest = names.length - ok.length;
    if (!ok.length) return rest + (rest === 1 ? ' other' : ' others');
    return ok.join(', ') + (rest ? ' and ' + rest + ' more' : '');
  },
  VALUE_WORDS: ['market value', 'mkt val', 'current value', 'position value', 'value in', 'waarde in', 'wert in', 'total value', 'valorisation', 'valeur', 'marktwert', 'kurswert', 'valor de mercado', 'valore', 'wartosc', 'пазарна стойност', 'стойност', 'стоимость', 'value', 'wert', 'waarde', 'valor'],
  HIST_TOTAL: ['total amount', 'total', 'amount', 'net amount', 'betrag'],
  ISIN_WORDS: ['isin', 'symbool isin', 'symbol isin', 'code isin'],
  TICKER_WORDS: ['ticker', 'symbol', 'symbool', 'code', 'instrument code', 'тикер'],
  NAME_WORDS: ['name', 'product', 'description', 'instrument', 'security', 'stock', 'libelle', 'bezeichnung', 'nombre', 'nome', 'nazwa', 'наименование', 'название'],
  find: function (headers, words, avoid) {
    var hn = headers.map(HX.norm); words = words.map(HX.norm);
    for (var w = 0; w < words.length; w++) {
      for (var i = 0; i < hn.length; i++) {
        var h = hn[i];
        if (avoid && avoid.some(function (a) { return h.indexOf(a) > -1; })) continue;
        if (h === words[w] || h.indexOf(words[w]) === 0 || (words[w].length > 4 && h.indexOf(words[w]) > -1)) return i;
      }
    }
    return -1;
  },
  // Add each company up across the funds held. `w` is ticker -> share of the
  // portfolio (sums to 1). Only top 10s are published (DECISIONS.md, 2026-12-22),
  // so where a fund's top 10 leaves a company out, `hi` is the most it could be:
  // no more than that fund's 10th company, and no more than the published
  // overlap with any fund that does show it (shared companies 0 = not in it).
  companies: function (d, w) {
    var F = {}, at = {}, held = Object.keys(w), co = {};
    d.funds.forEach(function (f) { F[f.ticker] = f; at[f.ticker] = {}; f.top10.forEach(function (r) { at[f.ticker][r[2]] = r[1]; }); });
    var pair = function (a, b) { return d.overlap[[a, b].sort().join('|')]; };
    var tenth = function (t) { var f = F[t]; return f.companies > f.top10.length && f.top10.length ? f.top10[f.top10.length - 1][1] : 0; };
    var most = function (t, id) {
      var m = tenth(t);
      d.funds.forEach(function (g) {
        var x = at[g.ticker][id], p = g.ticker !== t && pair(g.ticker, t);
        if (x === undefined || !p) return;
        if (p[1] === 0) m = 0; else if (p[0] + 0.02 < x) m = Math.min(m, p[0] + 0.02);
      });
      return m;
    };
    held.forEach(function (t) { F[t].top10.forEach(function (r) { co[r[2]] = co[r[2]] || { id: r[2], name: r[0], v: 0, hi: 0 }; }); });
    var rows = Object.keys(co).map(function (id) {
      var c = co[id], gap = 0;
      held.forEach(function (t) { if (at[t][id] !== undefined) c.v += w[t] * at[t][id]; else gap += w[t] * most(t, id); });
      c.hi = c.v + gap; c.atLeast = gap >= 0.05;
      return c;
    }).sort(function (a, b) { return b.v - a.v; });
    // The most a company in nobody's top 10 could add up to. Below that the
    // order is a guess, so the list stops there (never before five).
    var unseen = 0;
    held.forEach(function (t) {
      var sum = 0;
      held.forEach(function (u) { var p = pair(t, u); if (u === t || !p || p[1] > 0) sum += w[u] * tenth(u); });
      unseen = Math.max(unseen, sum);
    });
    return rows.filter(function (c, i) { return i < 5 || (i < 10 && c.v >= unseen); });
  },
  parse: function (text) {
    // The Holdnote file (scripts/portfolio_page.py) carries its spreadsheet inside.
    var own = /<pre\b[^>]*\bid="?holdnote-holdings"?[^>]*>([\s\S]*?)<\/pre>/i.exec(text);
    if (own) text = own[1].replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/^\n/, '');
    var rows = HX.splitLines(text.replace(/^\uFEFF/, ''));
    var hi = -1, vi = -1, ii = -1, ti = -1, ni = -1, ai = -1, tot = -1;
    for (var r = 0; r < Math.min(rows.length, 40); r++) {
      var h = rows[r];
      if (h.length < 2) continue;
      var v = HX.find(h, HX.VALUE_WORDS, ['gain', 'loss', 'change', 'chng', 'price', 'kurs', 'cost', 'per share', 'percent', 'lokale']);
      var a = HX.find(h, ['action', 'type', 'side', 'transaction type']);
      var t = HX.find(h, HX.HIST_TOTAL, ['per share']);
      var idCol = Math.max(HX.find(h, HX.ISIN_WORDS), HX.find(h, HX.TICKER_WORDS));
      if ((v > -1 || (a > -1 && t > -1)) && idCol > -1) {
        hi = r; vi = v; ai = a; tot = t;
        ii = HX.find(h, HX.ISIN_WORDS); ti = HX.find(h, HX.TICKER_WORDS, ['isin']); ni = HX.find(h, HX.NAME_WORDS, ['account']);
        break;
      }
    }
    if (hi < 0) return { rows: [], mode: 'none' };
    var history = vi < 0 && ai > -1 && tot > -1, out = [];
    for (var k = hi + 1; k < rows.length; k++) {
      var row = rows[k];
      if (row.length < 2 || row.every(function (c) { return !c; })) continue;
      var isin = '';
      if (ii > -1 && HX.isinOk((row[ii] || '').toUpperCase())) isin = row[ii].toUpperCase();
      if (!isin) { for (var c = 0; c < row.length; c++) { var m = String(row[c]).toUpperCase().match(HX.ISIN_RE); if (m && HX.isinOk(m[1])) { isin = m[1]; break; } } }
      var ticker = ti > -1 ? String(row[ti] || '').toUpperCase().replace(/\*+$/, '').trim() : '';
      var name = ni > -1 ? row[ni] : '';
      var value;
      if (history) {
        var act = String(row[ai] || '').toLowerCase();
        var sign = /sell|verkauf|vente|venta/.test(act) ? -1 : (/buy|kauf|achat|compra/.test(act) ? 1 : 0);
        if (!sign) continue;
        var tv = HX.num(row[tot]);
        if (tv === null) continue;
        value = sign * Math.abs(tv);
      } else { value = HX.num(row[vi]); }
      if (value === null || (!isin && !ticker)) continue;
      if (!isin && /^(total|totals|account total|grand total|cash|summe|gesamt|итого|общо)\b/i.test(ticker + ' ' + (name || ''))) continue;
      out.push({ isin: isin, ticker: ticker, name: name, value: value });
    }
    return { rows: out, mode: history ? 'history' : 'positions', header: String(history ? rows[hi][tot] : rows[hi][vi]) + ' ' + rows.slice(hi + 1, hi + 4).map(function (r) { return r.join(' '); }).join(' ') };
  }
};


var DATA_URL = '/data/funds.json';
var EXAMPLE = [['VWCE', '6000'], ['CSPX', '2500'], ['EIMI', '1500']];
var uid = 0;
function mkRow(t, a) { uid += 1; return { key: uid, ticker: t || '', amount: a || '' }; }

class Component extends DCLogic {
  constructor(props) {
    super(props);
    this.state = { data: null, failed: false, rows: EXAMPLE.map(function (e) { return mkRow(e[0], e[1]); }), isExample: true,
      ccy: '€', cmpA: 'VWCE', cmpB: 'CSPX', importNote: '', copied: '', pic: '', picKey: '' };
  }
  componentDidMount() {
    var self = this;
    this.logo = new Image(); this.logo.src = '/assets/img/holdnote-logo-paper.svg';
    fetch(DATA_URL).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { self.setState({ data: d }, function () { self.fromLink(); }); })
      .catch(function () { self.setState({ failed: true }); });
    this.onHash = function () { self.fromLink(); };
    window.addEventListener('hashchange', this.onHash);
  }
  componentWillUnmount() {
    window.removeEventListener('hashchange', this.onHash);
    clearTimeout(this.copyTimer);
  }
  index(d) {
    var byIsin = {}, byTicker = {};
    d.funds.forEach(function (f) { f.isins.forEach(function (i) { byIsin[i] = f.ticker; }); f.tickers.forEach(function (t) { byTicker[t] = f.ticker; }); });
    return { find: function (id) { id = String(id || '').trim().toUpperCase(); return byIsin[id] || byTicker[id] || ''; } };
  }
  // A link such as /xray#VWCE=6000&CSPX=2500&ccy=EUR&vs=CSPX,VUSA fills the page.
  // The part after # never leaves the browser, so the funds stay on this device.
  fromLink() {
    var d = this.state.data, h = (location.hash || '').replace(/^#/, '');
    if (!d || !h || h === 'compare') return;
    var idx = this.index(d), sums = {}, order = [], unknown = [], next = {}, mix = false;
    var CCY = { EUR: '\u20ac', GBP: '\u00a3', USD: '$', BGN: '\u043b\u0432' };
    h.split('&').forEach(function (part) {
      var kv = part.split('='), k, v;
      try { k = decodeURIComponent(kv[0] || '').trim(); v = decodeURIComponent((kv[1] || '').replace(/\+/g, ' ')).trim(); } catch (e) { return; }
      if (!k) return;
      var K = k.toUpperCase();
      if (K === 'CCY') { if (CCY[v.toUpperCase()]) next.ccy = CCY[v.toUpperCase()]; return; }
      if (K === 'MIX') { mix = true; return; }
      if (K === 'VS') {
        var pair = v.split(',').map(function (x) { return idx.find(x); });
        if (pair[0] && pair[1]) { next.cmpA = pair[0]; next.cmpB = pair[1]; }
        return;
      }
      var t = idx.find(K);
      if (!t) { if (unknown.indexOf(K) < 0) unknown.push(K); return; }
      var n = v ? HX.num(v) : 0;
      if (order.indexOf(t) < 0) order.push(t);
      sums[t] = (sums[t] || 0) + (isFinite(n) && n > 0 ? n : 0);
    });
    if (order.length) {
      next.rows = order.map(function (t) { return mkRow(t, sums[t] ? String(Math.round(sums[t] * 100) / 100) : ''); });
      next.isExample = false;
      next.importNote = (mix ? 'A shared split, shown as if it were ' + (next.ccy || this.state.ccy) + '100. Put in your own amounts.' : 'Opened from a Holdnote link.') + (unknown.length ? ' Not covered yet: ' + HX.notCovered(unknown) + '.' : '');
    } else if (unknown.length) {
      next.importNote = 'None of the funds in that link are among the 23 yet: ' + HX.notCovered(unknown) + '.';
    }
    if (Object.keys(next).length) this.setState(next);
  }
  copyPrompt(which, text) {
    var self = this;
    var done = function (ok) {
      clearTimeout(self.copyTimer);
      self.setState({ copied: ok ? which : which + '-no' });
      if (!ok && which === 'link') self.setState({ importNote: 'Your browser blocked copying. Here is the link: ' + text });
      self.copyTimer = setTimeout(function () { self.setState({ copied: '' }); }, 2500);
    };
    var old = function () {
      var t = document.createElement('textarea'), ok = false;
      t.value = text; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;top:0;opacity:0';
      document.body.appendChild(t); t.select();
      try { ok = document.execCommand('copy'); } catch (e) {}
      t.remove(); done(ok);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { done(true); }, old);
    else old();
  }
  // A 1080 x 1920 picture for a story or a chat, drawn here in the browser.
  // It carries shares only, never amounts.
  drawCard(c) {
    var W = 1080, H = 1920, L = 96, R = W - 96, cv = document.createElement('canvas'), x = cv.getContext('2d');
    var font = function (w, px) { x.font = w + ' ' + px + "px 'Instrument Sans', system-ui, sans-serif"; };
    var fit = function (text, w, px, max) { font(w, px); while (px > 24 && x.measureText(text).width > max) { px -= 2; font(w, px); } };
    cv.width = W; cv.height = H;
    x.fillStyle = '#22150f'; x.fillRect(0, 0, W, H);
    x.textBaseline = 'alphabetic';
    var lg = this.logo;
    if (lg && lg.complete && lg.naturalWidth) x.drawImage(lg, L, 250, 64 * lg.naturalWidth / lg.naturalHeight, 64);
    else { x.fillStyle = '#f6f3ee'; font(600, 60); x.fillText('Holdnote', L, 306); }
    x.fillStyle = '#cdb9ad'; font(400, 36); x.fillText(c.kicker, L, 420);
    x.fillStyle = '#f6f3ee'; font(600, 100);
    try { x.letterSpacing = '-3px'; } catch (e) {}
    var y = 540, line = '';
    c.title.split(' ').forEach(function (w) {
      var t = line ? line + ' ' + w : w;
      if (x.measureText(t).width > R - L && line) { x.fillText(line, L, y); y += 106; line = w; } else line = t;
    });
    x.fillText(line, L, y);
    try { x.letterSpacing = '0px'; } catch (e) {}
    y += 92; x.fillStyle = '#4a372d'; x.fillRect(L, y, R - L, 2);
    y += 64; x.fillStyle = '#cdb9ad'; font(400, 34); x.fillText('Biggest companies inside', L, y);
    c.rows.forEach(function (r) {
      y += 78; x.fillStyle = '#f6f3ee'; x.textAlign = 'right'; font(600, 46); x.fillText(r.pct, R, y);
      var room = R - L - x.measureText(r.pct).width - 40;
      x.textAlign = 'left'; fit(r.name, 500, 46, room); x.fillText(r.name, L, y);
      y += 20; x.fillStyle = '#d97757'; x.fillRect(L, y, Math.max(8, (R - L) * parseFloat(r.bar) / 100), 8);
    });
    y += 96;
    if (c.foot) { x.fillStyle = '#f6f3ee'; fit(c.foot, 500, 40, R - L); x.fillText(c.foot, L, y); }
    x.fillStyle = '#e39a7e'; font(600, 46); x.fillText('holdnote.app/xray', L, 1596);
    x.fillStyle = '#cdb9ad'; fit(c.date, 400, 28, R - L); x.fillText(c.date, L, 1646);
    return cv;
  }
  sharePic(card, key) {
    var self = this, cv;
    var say = function (what) {
      clearTimeout(self.copyTimer); self.setState({ copied: what });
      self.copyTimer = setTimeout(function () { self.setState({ copied: '' }); }, 2500);
    };
    try { cv = this.drawCard(card); } catch (e) { say('pic-no'); return; }
    // In-app browsers (TikTok, Instagram) can neither share nor download a file,
    // so there the picture is shown on the page to press and hold.
    var show = function () { self.setState({ pic: cv.toDataURL('image/png'), picKey: key }); };
    cv.toBlob(function (blob) {
      if (!blob) { say('pic-no'); return; }
      var touch = window.matchMedia && matchMedia('(pointer: coarse)').matches, file = null;
      try { file = new File([blob], 'holdnote-xray.png', { type: 'image/png' }); } catch (e) {}
      if (touch && file && navigator.canShare && navigator.share && navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file] }).catch(function (e) { if (!e || e.name !== 'AbortError') show(); });
      } else if (touch) show();
      else {
        var u = URL.createObjectURL(blob), a = document.createElement('a');
        a.href = u; a.download = 'holdnote-xray.png'; document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(u); }, 10000); say('pic');
      }
    }, 'image/png');
  }
  coName(name) {
    var n = String(name || '').replace(/\/The$/, '').replace(/\bSA\/NV$/, 'SA')
      .replace(/\s+(Co\.?|Company|Corp\.?|Corporation|Inc\.?|Ltd\.?|Limited|plc|PLC|AG|NV|SA|SE|SpA|A\/S|Holding|Holdings)(?=\s|$)/g, '')
      .trim().replace(/\s*&$/, '').replace(/\.com$/, '');
    var known = { 'Taiwan Semiconductor Manufacturing': 'TSMC', 'Samsung Electronics': 'Samsung', 'Samsung Electronics Pfd': 'Samsung (preferred)', 'Meta Platforms': 'Meta', 'NVIDIA': 'Nvidia', 'NIKE': 'Nike',
      'Space Exploration Technologies': 'SpaceX', 'Advanced Micro Devices': 'AMD', 'Muenchener Rueckversicherungs-Gesellschaft in Muenchen': 'Munich Re', 'Hannover Rueck': 'Hannover Re',
      'Southern': 'Southern Company', 'ISHARES MSCI INDIA UCITS ETF': 'iShares MSCI India ETF' };
    return known[n] || n;
  }
  short(name) { return String(name || '').replace(/\s*\(.*\)\s*$/, ''); }
  money(v) {
    var c = this.state.ccy, s = v >= 100 ? Math.round(v).toLocaleString('en-GB') : v.toFixed(2);
    return c === 'лв' ? s + ' лв' : c + s;
  }
  pc(v, d) { return (v > 0 && v < 0.05 ? '<0.1' : v.toFixed(d === undefined ? 1 : d)) + '%'; }
  importText(text) {
    var d = this.state.data;
    if (!d) { this.setState({ importNote: 'The fund data is still loading. Try again in a moment.' }); return; }
    if (!String(text || '').trim()) { this.setState({ importNote: 'That file is empty.' }); return; }
    var res = HX.parse(text);
    if (res.mode === 'none') { this.setState({ importNote: 'Couldn\u2019t find a column with each holding\u2019s ISIN or ticker and its value. Try your broker\u2019s positions or holdings export, or type your funds in.' }); return; }
    if (!res.rows.length) { this.setState({ importNote: 'That file has the right columns but no holdings in it.' }); return; }
    var idx = this.index(d);
    var sums = {}, unknown = [], known = 0, all = 0;
    res.rows.forEach(function (r) {
      var t = idx.find(r.isin) || idx.find(r.ticker);
      all += r.value;
      if (t) { sums[t] = (sums[t] || 0) + r.value; known += r.value; }
      else { var l = r.ticker || r.name || r.isin; if (r.value > 0 && unknown.indexOf(l) < 0) unknown.push(l); }
    });
    var rows = Object.keys(sums).filter(function (t) { return sums[t] > 0; }).map(function (t) { return mkRow(t, String(Math.round(sums[t] * 100) / 100)); });
    var note;
    if (!rows.length) note = 'None of the holdings in that file are among the 23 funds yet.';
    else {
      note = 'Found ' + rows.length + (rows.length === 1 ? ' fund' : ' funds') + ' (' + (all > 0 ? Math.round(known / all * 100) : 0) + '% of the file).';
      if (unknown.length) note += ' Not covered yet: ' + unknown.slice(0, 5).join(', ') + (unknown.length > 5 ? ' and ' + (unknown.length - 5) + ' more' : '') + '.';
      if (res.mode === 'history') note += ' Weighted by what you put in, not today\u2019s value.';
    }
    var h = res.header || '', ccy = this.state.ccy;
    if (/£|GBP|pence/i.test(h)) ccy = '£'; else if (/€|EUR/.test(h)) ccy = '€'; else if (/лв|BGN/.test(h)) ccy = 'лв'; else if (/\$|USD/.test(h)) ccy = '$';
    this.setState(rows.length ? { rows: rows, isExample: false, importNote: note, ccy: ccy } : { importNote: note });
  }
  readFile(file) {
    var self = this;
    if (!file) return;
    if (/\.xlsx?$/i.test(file.name)) { self.setState({ importNote: 'That\u2019s an Excel file. Save it as CSV first.' }); return; }
    var fr = new FileReader();
    fr.onload = function () { self.importText(HX.decode(fr.result)); };
    fr.readAsArrayBuffer(file);
  }
  renderVals() {
    var self = this, s = this.state, d = s.data;
    // Something the one-click edition can answer: a brief of the biggest fund here.
    var big = s.rows.slice().sort(function (a, b) { return (HX.num(b.amount) || 0) - (HX.num(a.amount) || 0); })[0];
    var ask = 'Holdnote, quick brief on ' + ((big && big.ticker) || 'VWCE');
    var base = {
      isExample: s.isExample, showExampleBtn: !s.isExample,
      addRow: function () { self.setState({ rows: s.rows.concat([mkRow('', '')]), isExample: false, importNote: '' }); },
      loadExample: function () { self.setState({ rows: EXAMPLE.map(function (e) { return mkRow(e[0], e[1]); }), isExample: true, importNote: '', ccy: '€' }); },
      pickFile: function (e) { self.readFile(e.target.files && e.target.files[0]); e.target.value = ''; },
      hasImportNote: !!s.importNote, importNote: s.importNote,
      cmpA: s.cmpA, cmpB: s.cmpB,
      deepPrompt: ask,
      deepCopy: function () { self.copyPrompt('deep', ask); },
      picShare: function () {}, picBtn: s.copied === 'pic' ? 'Saved' : s.copied === 'pic-no' ? 'Couldn\u2019t make the picture' : 'Share as a picture', picShown: false, picSrc: '', picAlt: '',
      deepBtn: s.copied === 'deep' ? 'Copied. Paste it into Claude.' : s.copied === 'deep-no' ? 'Couldn\u2019t copy' : 'Copy the prompt',
      deepLabel: s.copied === 'deep' ? 'Copied' : 'Copy the prompt: ' + ask,
      canShare: false, shareLink: function () {}, shareBtn: s.copied === 'link' ? 'Copied' : s.copied === 'link-no' ? 'Not copied' : 'Copy link', coNote: '',
      vsShow: s.cmpA !== s.cmpB,
      vsPrompt: 'Holdnote, ' + s.cmpA + ' vs ' + s.cmpB,
      vsCopy: function () { self.copyPrompt('vs', 'Holdnote, ' + s.cmpA + ' vs ' + s.cmpB); },
      vsBtn: s.copied === 'vs' ? 'Copied. Paste it into Claude.' : s.copied === 'vs-no' ? 'Couldn\u2019t copy. Type: Holdnote, ' + s.cmpA + ' vs ' + s.cmpB : 'Compare them in Claude: copy the prompt',
      vsLabel: s.copied === 'vs' ? 'Copied' : 'Compare them in Claude: copy the prompt. Holdnote, ' + s.cmpA + ' vs ' + s.cmpB,
      setA: function (e) { self.setState({ cmpA: e.target.value }); },
      setB: function (e) { self.setState({ cmpB: e.target.value }); },
      options: s.rows.map(function (r) { return r.ticker; }).concat([s.cmpA, s.cmpB]).filter(function (t, i, a) { return t && a.indexOf(t) === i; }).map(function (t) { return { ticker: t, label: t }; }),
      panelMin: d || s.failed ? '0' : 'var(--hn-panel)', ready: false, notReady: true, facts: [], companies: [], countries: [],
      tab: s.isExample ? 'Example' : 'Your portfolio', cardDate: '', cardTitle: '',
      emptyText: s.failed ? 'The fund data didn\u2019t load. Refresh the page to try again.' : (d ? 'Pick a fund and add an amount.' : 'Loading fund data\u2026'),
      cmpPct: '\u2014', cmpVerdict: '', cmpShared: '', cmpBar: '0%', generated: ''
    };
    base.rows = s.rows.map(function (r, i) {
      var upd = function (patch) { self.setState({ rows: s.rows.map(function (x) { return x.key === r.key ? Object.assign({}, x, patch) : x; }), isExample: false, importNote: '' }); };
      return {
        n: i + 1, fid: 'xr-f' + r.key, aid: 'xr-a' + r.key, ticker: r.ticker, amount: r.amount,
        setFund: function (e) { upd({ ticker: e.target.value }); },
        setAmount: function (e) { upd({ amount: e.target.value }); },
        remove: function () { var rows = s.rows.filter(function (x) { return x.key !== r.key; }); self.setState({ rows: rows.length ? rows : [mkRow('', '')], isExample: false, importNote: '' }); }
      };
    });
    if (!d) return base;

    var F = {};
    d.funds.forEach(function (f) { F[f.ticker] = f; });
    base.options = d.funds.slice().sort(function (a, b) { return a.ticker < b.ticker ? -1 : 1; })
      .map(function (f) { return { ticker: f.ticker, label: f.ticker + ' \u2014 ' + self.short(f.name) }; });
    var gen = (d.generated || '').slice(0, 10);
    base.generated = gen ? 'Last updated ' + gen + '.' : '';
    var pairOf = function (a, b) { return d.overlap[[a, b].sort().join('|')] || [a === b ? 100 : 0, 0]; };

    var A = F[s.cmpA], B = F[s.cmpB];
    if (A && B) {
      var p = pairOf(A.ticker, B.ticker);
      base.cmpPct = Math.round(p[0]) + '%';
      base.cmpBar = p[0].toFixed(1) + '%';
      base.cmpVerdict = A.ticker === B.ticker ? 'That\u2019s the same fund twice.'
        : p[0] >= 85 ? 'Nearly the same fund. Holding both adds little.'
        : p[0] >= 50 ? 'Mostly the same companies. The second adds a slice, not a new world.'
        : p[0] >= 15 ? 'Some shared ground, but mostly different holdings.'
        : 'They barely overlap. Each brings companies the other doesn\u2019t.';
      base.cmpShared = A.ticker === B.ticker ? '' : p[1].toLocaleString('en-GB') + ' companies in both.';
    }

    var held = {};
    s.rows.forEach(function (r) { var v = HX.num(r.amount); if (F[r.ticker] && v && v > 0) held[r.ticker] = (held[r.ticker] || 0) + v; });
    var tickers = Object.keys(held), total = tickers.reduce(function (a, t) { return a + held[t]; }, 0);
    if (!tickers.length || total <= 0) return base;
    var w = {}; tickers.forEach(function (t) { w[t] = held[t] / total; });

    // The link carries each fund's share of 100, never the amounts.
    var code = { '\u20ac': 'EUR', '\u00a3': 'GBP', '$': 'USD', '\u043b\u0432': 'BGN' }[s.ccy] || 'EUR';
    var mix = tickers.map(function (t) { return t + '=' + Math.max(0.1, Math.round(w[t] * 1000) / 10); }).join('&');
    base.canShare = true;
    base.shareLink = function () {
      self.copyPrompt('link', 'https://holdnote.app/xray#' + mix + '&mix=1&ccy=' + code);
    };

    var cAcc = {};
    tickers.forEach(function (t) { F[t].countries.forEach(function (r) { cAcc[r[0]] = (cAcc[r[0]] || 0) + w[t] * r[1]; }); });
    var cList = Object.keys(cAcc).filter(function (k) { return k !== 'Other countries'; }).map(function (k) { return [k, cAcc[k]]; }).sort(function (a, b) { return b[1] - a[1]; });

    var bar = function (v, most) { return (most > 0 ? Math.max(1, v / most * 100) : 0).toFixed(1) + '%'; };
    var coList = HX.companies(d, w), plus = function (c) { return c.atLeast ? '+' : ''; };
    base.companies = coList.map(function (c) { return { name: self.coName(c.name), amt: self.money(total * c.v / 100), pct: self.pc(c.v) + plus(c), bar: bar(c.v, coList[0].v) }; });
    base.countries = cList.slice(0, coList.length).map(function (x) { return { name: x[0], amt: self.money(total * x[1] / 100), pct: self.pc(x[1]), bar: bar(x[1], cList[0][1]) }; });
    base.coNote = coList.some(function (c) { return c.atLeast; })
      ? '+ means at least: it isn\u2019t in the top 10 of one of your funds, so the real figure can be a little higher.'
      : 'Right to about 0.1%, from each fund\u2019s own holdings file.';

    var feeW = 0;
    tickers.forEach(function (t) { if (F[t].ter) feeW += w[t] * F[t].ter.value; });
    var costYear = total * feeW / 100;

    var best = null;
    for (var i = 0; i < tickers.length; i++) for (var j = i + 1; j < tickers.length; j++) {
      var pr = pairOf(tickers[i], tickers[j]);
      if (!best || pr[0] > best.v) best = { a: tickers[i], b: tickers[j], v: pr[0] };
    }
    var topC = cList[0], topCo = coList[0];
    base.facts = [
      { label: 'Yearly cost', value: self.money(costYear), sub: feeW.toFixed(2) + '% a year' },
      { label: 'Top company', value: topCo ? self.pc(topCo.v) + plus(topCo) : '\u2014', sub: topCo ? self.coName(topCo.name) : '' },
      best ? { label: 'Most overlap', value: Math.round(best.v) + '%', sub: best.a + ' + ' + best.b }
           : { label: 'Companies', value: F[tickers[0]].companies.toLocaleString('en-GB'), sub: 'in ' + tickers[0] }
    ];
    base.tab = s.copied === 'link' ? 'The split only, no amounts' : (s.isExample ? 'Example portfolio' : 'Your portfolio') + ' \u00b7 ' + self.money(total);
    var dates = tickers.map(function (t) { return F[t].as_of; }).sort();
    var M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    var fmt = function (x) { return +x.slice(8, 10) + ' ' + M[+x.slice(5, 7) - 1]; };
    base.cardDate = 'Holdings as of ' + fmt(dates[0]) + (dates[dates.length - 1] !== dates[0] ? ' \u2013 ' + fmt(dates[dates.length - 1]) : '') + '.';
    var pt = topC ? topC[1] : 0;
    base.cardTitle = topC ? (pt >= 99.5 && pt < 99.95 ? 'Over 99%' : Math.round(pt) + '%') + ' of your money is in ' + (/^United /.test(topC[0]) ? 'the ' : '') + topC[0] + '.' : '';
    // A split opened from someone else's link isn't "my money" until it is edited.
    var shared = s.importNote.indexOf('A shared split') === 0;
    var card = {
      kicker: s.isExample ? 'An example portfolio' : shared ? 'A shared portfolio' : 'Inside my ETFs',
      title: base.cardTitle.replace('of your money', s.isExample || shared ? 'of the money' : 'of my money'),
      rows: base.companies.slice(0, 5),
      foot: best && best.v >= 1 ? best.a + ' and ' + best.b + ' overlap by ' + Math.round(best.v) + '%' : '',
      date: (coList.slice(0, 5).some(function (c) { return c.atLeast; }) ? '+ means at least. ' : '') + base.cardDate + ' Research, not financial advice.'
    };
    var key = JSON.stringify(card);
    base.picShare = function () { self.sharePic(card, key); };
    base.picShown = !!s.pic && s.picKey === key; base.picSrc = s.pic;
    base.picAlt = card.title + ' ' + card.rows.map(function (r) { return r.name + ' ' + r.pct; }).join(', ') + '.';
    base.ready = true; base.notReady = false;
    return base;
  }
}
DCLite.define("Xray", Component);
})();
DCLite.mount("Xray");
