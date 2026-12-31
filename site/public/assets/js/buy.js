(function () {
var BX = {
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
  }
};
// Funds that follow one index: SAME_INDEX in scripts/before.py, by this site's tickers.
var SAME = { 'S&P 500': ['CSPX', 'IUSA', 'SPY5', 'VUSA'], 'MSCI World': ['MWRD', 'SPPW', 'SWDA'] };
var DATA_URL = '/data/funds.json';
var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
var CCY = { EUR: '\u20ac', USD: '$', GBP: '\u00a3' };
var MOST = 5;
var uid = 0;
function own(t) { uid += 1; return { key: uid, ticker: t || '' }; }
function day(x) { return +x.slice(8, 10) + ' ' + MONTHS[+x.slice(5, 7) - 1]; }

class Component extends DCLogic {
  constructor(props) {
    super(props);
    this.state = { data: null, failed: false, buy: 'CSPX', rows: [own('VWCE')], amount: '500', ccy: '\u20ac', isExample: true, copied: '' };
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
  // A link such as /buy#VWCE&own=CSPX,EIMI&amount=500&ccy=EUR fills the page.
  // The part after # never leaves the browser.
  fromLink() {
    var d = this.state.data, h = (location.hash || '').replace(/^#/, ''), at = {}, next = {};
    if (!d || !h) return;
    d.funds.forEach(function (f) { f.isins.concat(f.tickers, [f.ticker]).forEach(function (k) { at[k] = f.ticker; }); });
    var find = function (x) { return at[String(x || '').trim().toUpperCase()] || ''; };
    h.split('&').forEach(function (part, i) {
      var kv = part.split('='), k, v;
      try { k = decodeURIComponent(kv[0]).trim(); v = decodeURIComponent(kv[1] || '').trim(); } catch (e) { return; }
      if (i === 0 && !v) { if (find(k)) next.buy = find(k); return; }
      k = k.toLowerCase();
      if (k === 'own') next.rows = v.split(',').map(find).filter(function (t, j, a) { return t && a.indexOf(t) === j; }).slice(0, MOST).map(own);
      if (k === 'amount' && BX.num(v) > 0) next.amount = String(BX.num(v));
      if (k === 'ccy' && CCY[v.toUpperCase()]) next.ccy = CCY[v.toUpperCase()];
    });
    if (!next.buy) return;
    if (!next.rows || !next.rows.length) next.rows = [own('')];
    if (!next.amount) next.amount = '';
    next.isExample = false;
    this.setState(next);
  }
  copy(which, text) {
    var self = this;
    var done = function (ok) {
      clearTimeout(self.copyTimer);
      self.setState({ copied: ok ? which : which + '-no' });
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
  short(name) { return String(name || '').replace(/\s*\(.*\)\s*$/, ''); }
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
  // Cents below ten, whole above it: the same as in Holdnote's own answer.
  money(v) {
    var c = this.state.ccy;
    if (v > 0 && v < 0.005) return 'under ' + c + '0.01';
    return c + (v < 10 ? v.toFixed(2) : Math.round(v).toLocaleString('en-GB'));
  }
  typed(v) { return this.state.ccy + (v % 1 ? v.toFixed(2) : v.toLocaleString('en-GB')); }
  pc(v) { return (v > 0 && v < 0.05 ? '<0.1' : v.toFixed(1)) + '%'; }
  renderVals() {
    var self = this, s = this.state, d = s.data;
    var sum = BX.num(s.amount), has = sum !== null && sum > 0 && !/[-\u2212%]/.test(s.amount) && !/\d\s*[-\u2013]\s*\d/.test(s.amount);
    var set = function (patch) { patch.isExample = false; self.setState(patch); };
    var mine = s.rows.map(function (r) { return r.ticker; }).filter(function (t, i, a) { return t && a.indexOf(t) === i; });
    var ask = 'I\u2019m thinking of buying ' + s.buy + '.' + (mine.length ? ' I own ' + mine.join(', ') + '.' : '') + (has ? ' Maybe ' + this.typed(sum) + '.' : '');
    var base = {
      buy: s.buy, amount: s.amount, ccy: s.ccy,
      setBuy: function (e) { set({ buy: e.target.value }); },
      setAmount: function (e) { set({ amount: e.target.value }); },
      setCcy: function (e) { set({ ccy: e.target.value }); },
      badAmount: !!s.amount.trim() && !has,
      canAdd: s.rows.length < MOST && !!s.rows[s.rows.length - 1].ticker,
      addRow: function () { set({ rows: s.rows.concat([own('')]) }); },
      prompt: ask, promptCopy: function () { self.copy('ask', ask); },
      promptBtn: s.copied === 'ask' ? 'Copied. Paste it into Claude.' : s.copied === 'ask-no' ? 'Couldn\u2019t copy' : 'Copy what to say',
      promptLabel: s.copied === 'ask' ? 'Copied' : 'Copy what to say: ' + ask,
      shareLink: function () {}, shareBtn: s.copied === 'link' ? 'Copied' : s.copied === 'link-no' ? 'Not copied' : 'Copy link',
      linkNote: 'The link carries the funds and the amount shown here',
      options: [s.buy].concat(mine).filter(function (t, i, a) { return a.indexOf(t) === i; }).map(function (t) { return { ticker: t, label: t }; }),
      panelMin: d || s.failed ? '0' : 'var(--hn-panel)', ready: false, notReady: true, hasOwn: false,
      tab: s.isExample ? 'Example' : 'Your check',
      emptyText: s.failed ? 'The fund data didn\u2019t load. Refresh the page to try again.' : 'Loading fund data\u2026',
      title: '', facts: [], companies: [], countries: [], overlaps: [], fees: [], dates: '', goesTitle: '', goesNote: '', feeTitle: '', feeNote: '', feeUrl: '#', generated: ''
    };
    base.rows = s.rows.map(function (r, i) {
      return {
        n: i + 1, fid: 'by-o' + r.key, ticker: r.ticker, canRemove: s.rows.length > 1,
        setFund: function (e) { set({ rows: s.rows.map(function (x) { return x.key === r.key ? { key: x.key, ticker: e.target.value } : x; }) }); },
        remove: function () { set({ rows: s.rows.filter(function (x) { return x.key !== r.key; }) }); }
      };
    });
    if (!d) return base;

    var F = {};
    d.funds.forEach(function (f) { F[f.ticker] = f; });
    base.options = d.funds.slice().sort(function (a, b) { return a.ticker < b.ticker ? -1 : 1; })
      .map(function (f) {
        var also = f.tickers.filter(function (t) { return t !== f.ticker; }).slice(0, 3);
        return { ticker: f.ticker, label: f.ticker + ' \u2014 ' + self.short(f.name) + (also.length ? ' (' + also.join(', ') + ')' : '') };
      });
    base.generated = d.generated ? 'Last updated ' + d.generated.slice(0, 10) + '.' : '';
    var B = F[s.buy];
    if (!B) return base;
    var fee = B.ter ? B.ter.value : null, top = B.top10[0], dates = [B.as_of];
    var amt = function (p) { return has ? self.money(sum * p / 100) : ''; };

    var pairs = mine.filter(function (t) { return t !== s.buy && F[t]; }).map(function (t) {
      var p = d.overlap[[t, s.buy].sort().join('|')] || [0, 0];
      dates.push(F[t].as_of);
      return { t: t, v: p[0], n: p[1] };
    });
    base.hasOwn = mine.length > 0;
    base.overlaps = (mine.indexOf(s.buy) > -1 ? [{ name: s.buy, amt: '', pct: 'Same', bar: '100%' }] : []).concat(pairs.map(function (p) {
      return { name: p.t + ' \u2014 ' + self.short(F[p.t].name), amt: p.n.toLocaleString('en-GB') + ' shared', pct: p.n ? self.pc(p.v) : '0%', bar: p.v.toFixed(1) + '%' };
    }));
    var most = pairs.slice().sort(function (a, b) { return b.v - a.v; })[0];
    var near = function (v) { return v >= 99.5 && v < 100 ? 'almost all' : v > 0 && v < 1 ? 'less than 1%' : Math.round(v) + '%'; };
    base.title = mine.indexOf(s.buy) > -1 ? 'You already own ' + s.buy + '.'
      : most && most.n ? s.buy + ' and your ' + most.t + ' overlap by ' + near(most.v) + '.'
      : most ? s.buy + ' and your ' + most.t + ' share no companies.'
      : s.buy + ' holds ' + B.companies.toLocaleString('en-GB') + ' companies.';
    base.facts = [
      { label: 'Fee a year', value: fee === null ? '\u2014' : has ? self.money(sum * fee / 100) : fee.toFixed(2) + '%', sub: fee === null ? 'not available' : has ? fee.toFixed(2) + '% of ' + self.typed(sum) : 'of what you put in' },
      { label: 'Into ' + self.coName(top[0]), value: has ? amt(top[1]) : self.pc(top[1]), sub: has ? self.pc(top[1]) + ' of the fund' : 'its biggest company' },
      most ? { label: 'In both', value: most.n.toLocaleString('en-GB'), sub: 'companies, with ' + most.t }
        : { label: 'Ten biggest', value: self.pc(B.top10_total), sub: 'of the whole fund' }
    ];
    var bar = function (v, m) { return (m > 0 ? Math.max(1, v / m * 100) : 0).toFixed(1) + '%'; };
    base.goesTitle = has ? 'Where ' + this.typed(sum) + ' goes' : 'Its ten biggest companies';
    base.companies = B.top10.map(function (r) { return { name: self.coName(r[0]), amt: amt(r[1]), pct: self.pc(r[1]), bar: bar(r[1], top[1]) }; });
    base.goesNote = 'The ten biggest make up ' + self.pc(B.top10_total) + '. The rest is spread over ' + Math.max(0, B.companies - B.top10.length).toLocaleString('en-GB') + ' more companies.';
    base.countries = B.countries.filter(function (r) { return r[0] !== 'Other countries' && r[0].length > 2; }).slice(0, 5).map(function (r, i, a) { return { name: r[0], amt: amt(r[1]), pct: self.pc(r[1]), bar: bar(r[1], a[0][1]) }; });

    var index = Object.keys(SAME).filter(function (k) { return SAME[k].indexOf(s.buy) > -1; })[0];
    var group = index ? [s.buy].concat(SAME[index].filter(function (t) { return t !== s.buy && F[t]; })) : [s.buy];
    base.feeTitle = index ? 'Yearly fee, next to others on the ' + index : 'Yearly fee';
    var share = function (t) { var m = F[t].name.match(/\b(Acc|Dist)\b/); return m ? ', ' + m[1] : ''; };
    base.fees = group.map(function (t) { return { name: t + ' \u2014 ' + self.short(F[t].name) + share(t), fee: F[t].ter ? F[t].ter.value.toFixed(2) + '%' : 'Not available' }; });
    base.feeNote = (index ? 'Listed by ticker, not by fee. ' : '') + 'The fee comes out of the fund by itself; your broker\u2019s own costs are on top.';
    base.feeUrl = (B.ter && B.ter.source) || B.page;

    dates.sort();
    base.dates = 'Holdings as of ' + day(dates[0]) + (dates[dates.length - 1] !== dates[0] ? ' \u2013 ' + day(dates[dates.length - 1]) : '') + '.';
    var code = Object.keys(CCY).filter(function (k) { return CCY[k] === s.ccy; })[0];
    var link = 'https://holdnote.app/buy#' + s.buy + (mine.length ? '&own=' + mine.join(',') : '') + (has ? '&amount=' + sum : '') + '&ccy=' + code;
    base.shareLink = function () { self.copy('link', link); };
    base.ready = true; base.notReady = false;
    return base;
  }
}
DCLite.define("Buy", Component);
})();
DCLite.mount("Buy");
