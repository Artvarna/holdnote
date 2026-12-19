/* dc-lite: runs the website's page templates in the browser with Preact.
 * Each component's markup ships as JSON in <script type="application/json" data-dc="Name">:
 * a node is a string, or [tag, {attributes}, ...children].
 * Holes are {{ name }} or {{ a.b.c }}, looked up in renderVals() and loop variables,
 * plus <sc-for list as>, <sc-if value> and <dc-import name>. Nothing is eval'd. */
(function () {
  var P = window.preact, h = P.h;
  var comps = {}, compiled = {};
  var HOLE = /\{\{\s*([^}]*?)\s*\}\}/g;
  var NO_INPUT_EVENT = { checkbox: 1, radio: 1, file: 1 };

  function lookup(path, scope) {
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (path === 'null') return null;
    if (/^-?\d+(\.\d+)?$/.test(path)) return parseFloat(path);
    var parts = path.split('.'), v = scope[parts[0]];
    for (var i = 1; i < parts.length && v != null; i++) v = v[parts[i]];
    return v;
  }

  // A lone hole keeps its value's type; text with holes in it becomes a string.
  function value(str) {
    var m = /^\{\{\s*([^}]*?)\s*\}\}$/.exec(str);
    if (m) { var p = m[1]; return function (s) { return lookup(p, s); }; }
    if (str.indexOf('{{') < 0) return function () { return str; };
    var bits = [], last = 0, r;
    HOLE.lastIndex = 0;
    while ((r = HOLE.exec(str))) {
      bits.push(str.slice(last, r.index), { p: r[1] });
      last = r.index + r[0].length;
    }
    bits.push(str.slice(last));
    return function (s) {
      var out = '';
      for (var i = 0; i < bits.length; i++) {
        var b = bits[i];
        if (typeof b === 'string') out += b;
        else { var v = lookup(b.p, s); out += v == null || v === false ? '' : v; }
      }
      return out;
    };
  }

  function compileList(nodes) {
    var fns = [];
    for (var i = 0; i < nodes.length; i++) fns.push(compileNode(nodes[i]));
    return function (s) {
      var out = new Array(fns.length);
      for (var i = 0; i < fns.length; i++) out[i] = fns[i](s);
      return out;
    };
  }

  function compileNode(n) {
    if (typeof n === 'string') {
      var t = value(n);
      return function (s) { var v = t(s); return v == null || typeof v === 'boolean' ? null : v; };
    }
    var tag = n[0], a = n[1] || {}, kids = compileList(n.slice(2));
    if (tag === 'sc-for') {
      var list = value(a.list || ''), as = a.as || 'item';
      return function (s) {
        var arr = list(s) || [], out = [];
        for (var i = 0; i < arr.length; i++) {
          var sc = Object.create(s); sc[as] = arr[i];
          out.push(h(P.Fragment, { key: i }, kids(sc)));
        }
        return out;
      };
    }
    if (tag === 'sc-if') {
      var cond = value(a.value || '');
      return function (s) { return cond(s) ? kids(s) : null; };
    }
    var props = compileAttrs(tag, a);
    if (tag === 'dc-import') {
      return function (s) { var C = comps[a.name]; return C ? h(C, props(s)) : null; };
    }
    return function (s) { return h(tag, props(s), kids(s)); };
  }

  function compileAttrs(tag, a) {
    var list = [];
    for (var name in a) {
      if (name.indexOf('hint-') === 0) continue;
      var key = name;
      // React's onChange fires on every keystroke or drag in text fields and sliders.
      if (key.toLowerCase() === 'onchange' && (tag === 'textarea' || (tag === 'input' && !NO_INPUT_EVENT[(a.type || '').toLowerCase()])))
        key = 'onInput';
      list.push([key, value(a[name])]);
    }
    return function (s) {
      var o = {};
      for (var i = 0; i < list.length; i++) {
        var v = list[i][1](s);
        if (v !== undefined) o[list[i][0]] = v;
      }
      return o;
    };
  }

  function template(name) {
    if (!compiled[name]) {
      var el = document.querySelector('script[data-dc="' + name + '"]');
      compiled[name] = compileList(el ? JSON.parse(el.textContent) : []);
    }
    return compiled[name];
  }

  function DCLogic(props) { P.Component.call(this, props); }
  DCLogic.prototype = Object.create(P.Component.prototype);
  DCLogic.prototype.constructor = DCLogic;
  DCLogic.prototype.render = function () {
    var vals = (this.renderVals && this.renderVals()) || {};
    return h(P.Fragment, null, template(this.constructor.__dcName)(vals));
  };

  window.DCLogic = DCLogic;
  window.DCLite = {
    define: function (name, C) { C.__dcName = name; comps[name] = C; return C; },
    mount: function (name) { P.render(h(comps[name], {}), document.getElementById('dc-root')); }
  };
})();
