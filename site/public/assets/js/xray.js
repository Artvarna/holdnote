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
  num: function (raw) {
    var s = String(raw || '').replace(/\u2212/g, '-').replace(/[^0-9,.\-]/g, '');
    if (!/[0-9]/.test(s)) return null;
    var neg = s.indexOf('-') > -1; s = s.replace(/-/g, '');
    var lc = s.lastIndexOf(','), ld = s.lastIndexOf('.');
    if (lc > -1 && ld > -1) { s = lc > ld ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, ''); }
    else if (lc > -1 || ld > -1) {
      var sep = lc > -1 ? ',' : '.', parts = s.split(sep);
      var thousands = parts.length > 2 || parts[parts.length - 1].length === 3;
      s = thousands ? parts.join('') : parts.join('.');
    }
    var v = parseFloat(s);
    return isNaN(v) ? null : (neg ? -v : v);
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
  parse: function (text) {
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
      ccy: '€', cmpA: 'VWCE', cmpB: 'CSPX', importNote: '', copied: '' };
  }
  componentDidMount() {
    var self = this;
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
    var idx = this.index(d), sums = {}, order = [], unknown = [], next = {};
    var CCY = { EUR: '\u20ac', GBP: '\u00a3', USD: '$', BGN: '\u043b\u0432' };
    h.split('&').forEach(function (part) {
      var kv = part.split('='), k, v;
      try { k = decodeURIComponent(kv[0] || '').trim(); v = decodeURIComponent((kv[1] || '').replace(/\+/g, ' ')).trim(); } catch (e) { return; }
      if (!k) return;
      var K = k.toUpperCase();
      if (K === 'CCY') { if (CCY[v.toUpperCase()]) next.ccy = CCY[v.toUpperCase()]; return; }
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
      next.importNote = 'Opened from a Holdnote link.' + (unknown.length ? ' Not covered yet: ' + unknown.slice(0, 5).join(', ') + '.' : '');
    } else if (unknown.length) {
      next.importNote = 'None of the funds in that link are among the 23 yet: ' + unknown.slice(0, 5).join(', ') + '.';
    }
    if (Object.keys(next).length) this.setState(next);
  }
  copyPrompt(which, text) {
    var self = this;
    try { if (navigator.clipboard) navigator.clipboard.writeText(text); } catch (e) {}
    clearTimeout(this.copyTimer);
    this.setState({ copied: which });
    this.copyTimer = setTimeout(function () { self.setState({ copied: '' }); }, 2000);
  }
  coName(name) {
    var n = String(name || '').replace(/\s+(Co\.?|Company|Corp\.?|Corporation|Inc\.?|Ltd\.?|Limited|plc|PLC|AG|NV|SA|SE|Holding|Holdings)(?=\s|$)/g, '').trim();
    var known = { 'Taiwan Semiconductor Manufacturing': 'TSMC', 'Samsung Electronics': 'Samsung', 'Meta Platforms': 'Meta', 'Berkshire Hathaway': 'Berkshire Hathaway', 'JPMorgan Chase &': 'JPMorgan Chase' };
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
    fr.onload = function () { self.importText(String(fr.result || '')); };
    fr.readAsText(file);
  }
  renderVals() {
    var self = this, s = this.state, d = s.data;
    var base = {
      isExample: s.isExample, showExampleBtn: !s.isExample,
      addRow: function () { self.setState({ rows: s.rows.concat([mkRow('', '')]), isExample: false, importNote: '' }); },
      loadExample: function () { self.setState({ rows: EXAMPLE.map(function (e) { return mkRow(e[0], e[1]); }), isExample: true, importNote: '', ccy: '€' }); },
      pickFile: function (e) { self.readFile(e.target.files && e.target.files[0]); e.target.value = ''; },
      hasImportNote: !!s.importNote, importNote: s.importNote,
      cmpA: s.cmpA, cmpB: s.cmpB,
      deepPrompt: 'Holdnote, x-ray my portfolio',
      deepCopy: function () { self.copyPrompt('deep', 'Holdnote, x-ray my portfolio'); },
      deepBtn: s.copied === 'deep' ? 'Copied' : 'Copy', deepBg: s.copied === 'deep' ? '#d97757' : '#f6f3ee',
      deepLabel: s.copied === 'deep' ? 'Copied' : 'Copy the prompt: Holdnote, x-ray my portfolio',
      vsShow: s.cmpA !== s.cmpB,
      vsPrompt: 'Holdnote, ' + s.cmpA + ' vs ' + s.cmpB,
      vsCopy: function () { self.copyPrompt('vs', 'Holdnote, ' + s.cmpA + ' vs ' + s.cmpB); },
      vsBtn: s.copied === 'vs' ? 'Copied' : 'Copy', vsBg: s.copied === 'vs' ? '#d97757' : '#f6f3ee',
      vsLabel: s.copied === 'vs' ? 'Copied' : 'Copy the prompt: Holdnote, ' + s.cmpA + ' vs ' + s.cmpB,
      setA: function (e) { self.setState({ cmpA: e.target.value }); },
      setB: function (e) { self.setState({ cmpB: e.target.value }); },
      options: [], ready: false, notReady: true, facts: [], companies: [], countries: [],
      tab: 'YOUR FUNDS', cardDate: '', cardTotal: '', cardTitle: 'Your X-ray', stamp: 'X-RAYED',
      emptyText: s.failed ? 'The fund data didn\u2019t load. Refresh the page to try again.' : (d ? 'Pick a fund and add an amount.' : 'Loading fund data\u2026'),
      cmpPct: '\u2014', cmpVerdict: '', cmpShared: '', compareGap: '0', generated: ''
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

    var cAcc = {};
    tickers.forEach(function (t) { F[t].countries.forEach(function (r) { cAcc[r[0]] = (cAcc[r[0]] || 0) + w[t] * r[1]; }); });
    var cList = Object.keys(cAcc).filter(function (k) { return k !== 'Other countries'; }).map(function (k) { return [k, cAcc[k]]; }).sort(function (a, b) { return b[1] - a[1]; });
    base.countries = cList.slice(0, 5).map(function (x) { return { name: x[0], pct: self.pc(x[1]) }; });

    var co = {};
    tickers.forEach(function (t) { F[t].top10.forEach(function (r) { var e = co[r[2]] || (co[r[2]] = { name: r[0], v: 0 }); e.v += w[t] * r[1]; }); });
    var coList = Object.keys(co).map(function (k) { return co[k]; }).sort(function (a, b) { return b.v - a.v; });
    base.companies = coList.slice(0, 5).map(function (c) { return { name: c.name, pct: self.pc(c.v) }; });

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
      { label: 'YEARLY COST', value: self.money(costYear), sub: feeW.toFixed(2) + '% a year' },
      { label: 'BIGGEST COMPANY', value: topCo ? self.pc(topCo.v) : '\u2014', sub: topCo ? self.coName(topCo.name) : '' },
      { label: 'BIGGEST COUNTRY', value: topC ? self.pc(topC[1]) : '\u2014', sub: topC ? topC[0] : '' },
      best ? { label: 'MOST OVERLAP', value: Math.round(best.v) + '%', sub: best.a + ' + ' + best.b }
           : { label: 'COMPANIES', value: F[tickers[0]].companies.toLocaleString('en-GB'), sub: 'in ' + tickers[0] }
    ];
    var n = tickers.length;
    base.tab = tickers.slice(0, 3).join(' \u00b7 ') + (n > 3 ? ' +' + (n - 3) : '');
    var dates = tickers.map(function (t) { return F[t].as_of; }).sort();
    var M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    var fmt = function (x) { return +x.slice(8, 10) + ' ' + M[+x.slice(5, 7) - 1]; };
    base.cardDate = 'Holdings ' + fmt(dates[0]) + (dates[dates.length - 1] !== dates[0] ? ' \u2013 ' + fmt(dates[dates.length - 1]) : '') ;
    base.cardTotal = self.money(total);
    base.cardTitle = topC ? (n === 1 ? 'One fund' : n + ' funds') + ', ' + Math.round(topC[1]) + '% in ' + (/^United /.test(topC[0]) ? 'the ' : '') + topC[0] : 'Your X-ray';
    base.ready = true; base.notReady = false;
    base.compareGap = '-5vw';
    return base;
  }
}
DCLite.define("Xray", Component);
})();
DCLite.mount("Xray");
