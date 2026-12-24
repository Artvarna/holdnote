(function () {
var STEPS = [
  { key: 'ticker', label: 'What are you buying?', hint: 'The ticker or ISIN.', ph: 'VWCE', short: true },
  { key: 'q1', label: 'Do I understand this business?', hint: 'What it sells, to whom, and how it makes money. For a fund, what it holds.', ph: 'In your own words' },
  { key: 'q2', label: 'Will it still be strong in ten years?', hint: 'What protects it, and what could wear that down.', ph: 'In your own words' },
  { key: 'q3', label: 'Do I trust the people running it?', hint: 'Why, or why not.', ph: 'In your own words' },
  { key: 'q4', label: 'Is the price sensible?', hint: 'What you are paying against what you get.', ph: 'In your own words' },
  { key: 'q5', label: 'What has to be true?', hint: 'Up to three things a filing or a price could show. One per line.', ph: 'Yearly charge stays under 0.20%' },
  { key: 'q6', label: 'What would prove me wrong?', hint: 'If nothing could, say so.', ph: 'In your own words' },
  { key: 'q7', label: 'It\u2019s a year from now and this went badly. Why?', hint: 'The most likely reason.', ph: 'In your own words' },
  { key: 'size', label: 'How big, and for how long?', hint: 'Position size as % of your portfolio, and how long you mean to hold. Optional.', ph: '10%, 15 years', short: true }
];

class Component extends DCLogic {
  constructor(props) {
    super(props);
    // A link such as /thesis#t=VWCE (Holdnote sends these) fills in the ticker.
    var a = {};
    try {
      var m = (location.hash || '').match(/^#(?:t=)?([A-Za-z0-9.\-]{1,12})$/);
      if (m) a.ticker = decodeURIComponent(m[1]).toUpperCase();
    } catch (e) {}
    this.state = { step: 0, a: a, done: false, status: '', copied: false };
  }
  focusAnswer() {
    setTimeout(function () {
      var el = document.getElementById('th-answer');
      if (el) { try { el.focus({ preventScroll: true }); } catch (e) { el.focus(); } }
    }, 60);
  }
  today() {
    var d = new Date(), p = function (n) { return (n < 10 ? '0' : '') + n; };
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  }
  v(k) { return (this.state.a[k] || '').trim(); }
  file() {
    var self = this, date = this.today();
    var tk = this.v('ticker').toUpperCase() || '[TICKER]';
    var ans = function (k) { return self.v(k) || 'not answered'; };
    var sz = this.v('size'), m = sz.match(/(\d+(?:[.,]\d+)?)\s*%/) || sz.match(/^(\d+(?:[.,]\d+)?)$/);
    if (m && !/%/.test(sz)) sz = '';
    var conds = this.v('q5').split(/\n+/).map(function (x) { return x.trim(); }).filter(function (x) { return x; }).slice(0, 3);
    var L = [];
    L.push('# ' + tk + ' \u2014 thesis');
    L.push('Written: ' + date + '      Price: not recorded      Position size at entry: ' + (m ? m[1] + '%' : 'not answered'));
    L.push('Intended holding period: ' + (sz ? sz.replace(/(\d+(?:[.,]\d+)?)\s*%\s*,?\s*/, '').trim() || 'not answered' : 'not answered'));
    L.push('', '## 1. Do I understand this business?', ans('q1'));
    L.push('', '## 2. Will it still be strong in ten years?', ans('q2'));
    L.push('', '## 3. Do I trust the people running it?', ans('q3'));
    L.push('', '## 4. Is the price sensible?', ans('q4'));
    L.push('Scorecard on ' + date + ': Not available (written on the Holdnote website)');
    L.push('', '## What has to be true');
    if (conds.length) conds.forEach(function (c, i) { L.push((i + 1) + '. ' + c); }); else L.push('1. not answered');
    L.push('', '## What would prove me wrong', this.v('q6') || 'nothing specified', 'Pre-mortem: ' + ans('q7'));
    return { text: L.join('\n') + '\n', name: (tk.replace(/[^A-Z0-9]/g, '') || 'TICKER') + '-' + date + '.md', date: date };
  }
  renderVals() {
    var self = this, s = this.state, st = STEPS[s.step], last = s.step === STEPS.length - 1;
    var f = this.file();
    var go = function (to) { self.setState({ step: Math.max(0, Math.min(STEPS.length - 1, to)), status: '' }); self.focusAnswer(); };
    var advance = function () {
      if (st.key === 'ticker' && !self.v('ticker')) { self.setState({ status: 'Add the ticker first.' }); return; }
      var many = st.key === 'q5' ? self.v('q5').split(/\n+/).filter(function (x) { return x.trim(); }).length : 0;
      if (many > 3) { self.setState({ status: 'The file holds three. Keep the ones that matter most (you have ' + many + ').' }); return; }
      if (last) self.setState({ done: true, status: '' }); else go(s.step + 1);
    };
    var keys = ['q1', 'q2', 'q3', 'q4', 'q5', 'q6', 'q7'];
    var n = keys.filter(function (k) { return self.v(k); }).length;
    var short = function (k, empty) { var t = self.v(k).replace(/\s*\n+\s*/g, ' \u00b7 '); return t ? (t.length > 90 ? t.slice(0, 88) + '\u2026' : t) : empty; };
    var line = function (k, label, empty) { var on = !!self.v(k); return { k: label, v: short(k, empty), color: on ? '#22150f' : '#865e4b', dot: on ? '#22150f' : 'transparent', ring: on ? '0' : '1.5px dashed #a98270' }; };
    var tk = this.v('ticker').toUpperCase();
    return {
      step: s.step,
      stepLabel: (s.step + 1) + ' OF ' + STEPS.length,
      progress: Math.round((s.step + 1) / STEPS.length * 100) + '%',
      q: {
        label: st.label, hint: st.hint, ph: st.ph, short: !!st.short, long: !st.short, cap: st.key === 'ticker' ? 'characters' : 'off',
        value: s.a[st.key] || '',
        keys: function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); advance(); } },
        set: function (e) { var a = Object.assign({}, s.a); a[st.key] = e.target.value; self.setState({ a: a, status: '', done: s.done && !(st.key === 'ticker' && !e.target.value.trim()) }); }
      },
      status: s.status,
      nextLabel: last ? 'Finish' : 'Next',
      canBack: s.step > 0, canSkip: st.key !== 'ticker' && !last,
      next: function (e) { e.preventDefault(); advance(); },
      back: function () { go(s.step - 1); },
      skip: function () { go(s.step + 1); },
      tick: tk || 'TICKER', date: f.date,
      title: tk ? 'Why I own ' + tk : 'Why I own it',
      lines: [
        line('q1', 'THE BUSINESS', 'Not answered yet'),
        line('q2', 'IN TEN YEARS', 'Not answered yet'),
        line('q5', 'HAS TO BE TRUE', 'Not answered yet'),
        line('q6', 'PROVES ME WRONG', 'Not answered yet')
      ],
      answered: n + ' of 7 answered',
      done: s.done, fileName: f.name,
      copyLabel: s.copied ? 'Copied' : 'Copy text',
      download: function () {
        try {
          var url = URL.createObjectURL(new Blob([f.text], { type: 'text/markdown;charset=utf-8' }));
          var a = document.createElement('a');
          a.href = url; a.download = f.name; document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
        } catch (err) { self.setState({ status: 'Your browser blocked the download. Use Copy text instead.' }); }
      },
      copy: function () {
        var fail = function () { self.setState({ status: 'Copy was blocked by your browser.' }); };
        try { navigator.clipboard.writeText(f.text).then(function () { self.setState({ copied: true }); setTimeout(function () { self.setState({ copied: false }); }, 1800); }, fail); } catch (err) { fail(); }
      }
    };
  }
}
DCLite.define("Thesis", Component);
})();
DCLite.mount("Thesis");
