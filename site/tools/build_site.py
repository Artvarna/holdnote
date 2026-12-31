#!/usr/bin/env python3
"""Turn the Holdnote website canvas (project/*.dc.html) into a static site.

Usage: python3 site/tools/build_site.py site/canvas/project site/canvas/uploads site/public

Static pages become plain HTML. Interactive pages ship their markup as JSON
templates, run by assets/js/dc-lite.js on Preact, with each page's logic in
assets/js/<page>.js. Uploaded files are copied under assets/ with readable names.
"""
import json
import os
import re
import shutil
import sys
from html.parser import HTMLParser

SITE = "https://holdnote.app"
PREACT_VERSION = "10.29.8"
HERE = os.path.dirname(os.path.abspath(__file__))

PAGES = {  # canvas file stem -> (route, output file)
    "Main": ("/", "index.html"),
    "Buy": ("/buy", "buy.html"),
    "Xray": ("/xray", "xray.html"),
    "Thesis": ("/thesis", "thesis.html"),
    "Privacy": ("/privacy", "privacy.html"),
    "Terms": ("/terms", "terms.html"),
    "Cookies": ("/cookies", "cookies.html"),
    "Disclaimer": ("/disclaimer", "disclaimer.html"),
    "Legal": ("/legal", "legal.html"),
    "Contact": ("/contact", "contact.html"),
}
ASSETS = {  # upload id -> served path
    "7704236adee7fcc63845502792cc1fb6": "/assets/img/holdnote-logo.svg",
    "86840bf5369dc6768a9c52b5b732c3f5": "/assets/img/holdnote-logo-paper.svg",
    "5ae68f75aea8fa108a38e739030c5a9c": "/assets/img/holdnote-symbol-paper.svg",
    "b2441cac7a93e987d70226f5bbfa8e0a": "/assets/img/favicon.svg",
    "891ba3869f37d0a1b17b006c72406925": "/assets/img/og.png",
    "273407e99ecdd6a5e57ea79c70092067": "/assets/img/planet.webp",
    "3ee7c28d673a65d4dca865edf861eb27": "/assets/fonts/instrument-sans-400.woff2",
    "3231bd3b8298b91369c691ceda8117d9": "/assets/fonts/instrument-sans-500.woff2",
    "8a4975bc1a1486a47edd56d2b334bf74": "/assets/fonts/instrument-sans-600.woff2",
    "aea3877360e171fa214a308509485ec3": "/assets/fonts/ibm-plex-mono-400.woff2",
    "57ec2ffb0d493b5e811fa1d4cff8612c": "/assets/fonts/ibm-plex-mono-500.woff2",
    "3dd90f12fa93f729f7ffe6e8484bf476": "/data/funds.json",
}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SVG_CASE = {n.lower(): n for n in (
    "viewBox preserveAspectRatio pathLength gradientUnits gradientTransform patternUnits "
    "clipPathUnits stdDeviation markerWidth markerHeight refX refY textLength lengthAdjust "
    "linearGradient radialGradient clipPath foreignObject textPath feGaussianBlur feOffset "
    "feBlend feColorMatrix feMerge feMergeNode animateTransform").split()}


def die(msg):
    sys.exit("build_site: " + msg)


class Tree(HTMLParser):
    """Parses markup as written, without the browser's table/select repairs."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = ["#root", {}]
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        tag = SVG_CASE.get(tag, tag)
        node = [tag, {SVG_CASE.get(k, k): ("" if v is None else v) for k, v in attrs}]
        self.stack[-1].append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        tag = SVG_CASE.get(tag, tag)
        self.stack[-1].append([tag, {SVG_CASE.get(k, k): ("" if v is None else v) for k, v in attrs}])

    def handle_endtag(self, tag):
        tag = SVG_CASE.get(tag, tag)
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].append(data)


def parse(markup):
    t = Tree()
    t.feed(markup)
    t.close()
    return t.root[2:]


def splice(nodes, name, replacement):
    out = []
    for n in nodes:
        if isinstance(n, list):
            if n[0] == "dc-import" and n[1].get("name") == name:
                out.extend(replacement)
                continue
            n = n[:2] + splice(n[2:], name, replacement)
        out.append(n)
    return out


def section(text, start, end, what):
    m = re.search(re.escape(start) + r"(.*?)" + re.escape(end), text, re.S)
    if not m:
        die("%s: no %s" % (what, start))
    return m.group(1)


def rewrite(text):
    for stem, (route, _) in PAGES.items():
        text = re.sub(r'(["\'(])%s\.dc\.html(#[\w-]+)?' % stem,
                      lambda m, route=route: m.group(1) + route + (m.group(2) or ""),
                      text)
    def blob(m):
        if m.group(1) not in ASSETS:
            die("unknown upload " + m.group(1))
        return ASSETS[m.group(1)]
    return re.sub(r"/_blob/([0-9a-f]{32})", blob, text)


def load(project, stem):
    path = os.path.join(project, stem + ".dc.html")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    head = section(src, "<head>", "</head>", stem)
    helmet = section(src, "<helmet>", "</helmet>", stem)
    body = section(src, "</helmet>", "</x-dc>", stem)
    script = section(src, "data-dc-script", "</script>", stem)
    script = script[script.index(">") + 1:]
    trivial = re.sub(r"\s+", "", script) == "classComponentextendsDCLogic{renderVals(){return{};}}"
    return {"head": head, "helmet": helmet, "body": body, "script": script, "static": trivial}


def styles(helmet):
    """The helmet's <style> blocks, minus the @font-face block (served from fonts.css)."""
    out = []
    for css in re.findall(r"<style>(.*?)</style>", helmet, re.S):
        if "@font-face" in css:
            continue
        out.append("<style>%s</style>" % css.strip())
    return "\n".join(out)


def head_meta(page, route):
    keep = []
    for line in page["head"].splitlines():
        line = line.strip()
        if not line or "support.js" in line:
            continue
        keep.append(line)
    meta = "\n".join(keep)
    if 'name="viewport"' not in meta:
        meta += '\n<meta name="viewport" content="width=device-width, initial-scale=1">'
    url = SITE + (route if route != "/" else "/")
    meta = re.sub(r'content="/_blob/891ba3869f37d0a1b17b006c72406925"',
                  'content="%s/assets/img/og.png"' % SITE, meta)
    meta += ('\n<meta property="og:site_name" content="Holdnote">'
             '\n<meta property="og:url" content="%s">\n<link rel="canonical" href="%s">' % (url, url))
    return meta


LD_JSON = '<script type="application/ld+json">%s</script>' % json.dumps({
    "@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Holdnote",
    "url": SITE + "/", "applicationCategory": "FinanceApplication", "operatingSystem": "Claude",
    "description": "A free, open-source Claude skill that reads fund documents and filings for you, "
                   "keeps a note of why you bought something, and tells you when that reason stops being true.",
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
    "license": "https://opensource.org/licenses/MIT",
    "author": {"@type": "Organization", "name": "Artvarna", "url": SITE + "/",
               "logo": SITE + "/icon-192.png",
               "sameAs": ["https://x.com/Artvarna010", "https://www.instagram.com/artvarna_",
                          "https://www.reddit.com/user/Artvarna", "https://github.com/Artvarna"]},
    "image": SITE + "/icon-192.png",
    "disambiguatingDescription": "Holdnote is an AI investing-research tool for Claude, "
                                 "not a rhythm-game hold note, a MIDI utility or a poker tracker.",
    "sameAs": ["https://github.com/Artvarna/holdnote", "https://agensi.io/skills/holdnote"],
}, separators=(",", ":"))

# The name Google shows above the result instead of the bare domain.
SITE_NAME_LD = '<script type="application/ld+json">%s</script>' % json.dumps({
    "@context": "https://schema.org", "@type": "WebSite", "name": "Holdnote",
    "description": "Holdnote, the free and open-source Claude skill for researching ETFs, "
                   "stocks and indexes from their primary documents.",
    "alternateName": ["Holdnote by Artvarna", "holdnote.app"], "url": SITE + "/",
}, separators=(",", ":"))

# site/static (assets/brand/make_logo.py): the 48 px ico and the 192 px PNG are
# the sizes Google uses for the icon beside the result; browsers take the SVG.
ICONS = ('<link rel="icon" href="/favicon.ico" sizes="48x48">\n'
         '<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">\n'
         '<link rel="icon" type="image/svg+xml" href="/icon.svg">\n'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')

INTRO_STATE = "this.state = { done: done };"
INTRO_STATE_SITE = (
    "// On the live site, play the intro only for visitors arriving from outside it.\n"
    "    try { done = done || (!!document.referrer && new URL(document.referrer).origin === location.origin); } catch (e) {}\n"
    "    this.state = { done: done };"
)


def build(project, uploads, out):
    if os.path.exists(out):
        shutil.rmtree(out)
    for d in ("assets/img", "assets/fonts", "assets/js", "data"):
        os.makedirs(os.path.join(out, d))
    for uid, served in ASSETS.items():
        src = os.path.join(uploads, uid)
        if not os.path.exists(src) and os.path.exists(src + ".json"):
            src += ".json"
        if not os.path.exists(src):
            die("missing upload " + uid)
        shutil.copyfile(src, os.path.join(out, served.lstrip("/")))
    shutil.copyfile(os.path.join(HERE, "dc-lite.js"), os.path.join(out, "assets/js/dc-lite.js"))
    static = os.path.join(HERE, "..", "static")  # files served as they are (icons)
    for name in sorted(os.listdir(static)) if os.path.isdir(static) else []:
        shutil.copyfile(os.path.join(static, name), os.path.join(out, name))
    with open(os.path.join(HERE, "preact.min.js"), encoding="utf-8") as f:
        preact = f.read()
    with open(os.path.join(out, "assets/js/preact.min.js"), "w", encoding="utf-8") as f:
        f.write("/*! Preact %s | MIT License | https://github.com/preactjs/preact */\n" % PREACT_VERSION + preact)

    footer = load(project, "Footer")
    footer_css = styles(footer["helmet"])
    footer_html = rewrite(footer["body"].strip())
    footer_fonts = re.search(r"<style>(.*?@font-face.*?)</style>", footer["helmet"], re.S).group(1)
    with open(os.path.join(out, "assets/fonts.css"), "w", encoding="utf-8") as f:
        f.write(rewrite(footer_fonts.strip()) + "\n")

    intro = load(project, "Intro")
    for stem, (route, filename) in PAGES.items():
        page = load(project, stem)
        uses_intro = 'name="Intro"' in page["body"]
        css = [styles(page["helmet"]), footer_css]
        if uses_intro:
            css.append(styles(intro["helmet"]))
        icon = re.search(r'<link rel="icon"[^>]*>', page["helmet"])
        head = [
            "<!doctype html>", '<html lang="en">', "<head>",
            head_meta(page, route),
            ICONS if icon else "",
            '<link rel="preload" href="/assets/fonts/instrument-sans-400.woff2" as="font" type="font/woff2" crossorigin>',
            '<link rel="stylesheet" href="/assets/fonts.css">',
            rewrite("\n".join(css)),
            SITE_NAME_LD + "\n" + LD_JSON if stem == "Main" else "",
            "</head>", "<body>",
        ]
        if page["static"]:
            body = rewrite(page["body"]).replace(
                '<dc-import name="Footer" hint-size="100%,360px"></dc-import>', footer_html)
            if "<dc-import" in body or "{{" in body:
                die(stem + ": static page still has template parts")
            doc = "\n".join(head) + "\n" + body.strip() + "\n</body>\n</html>\n"
        else:
            tpl = splice(parse(rewrite(page["body"])), "Footer", parse(footer_html))
            data = [("Main" if stem == "Main" else stem, tpl)]
            js = []
            if uses_intro:
                code = intro["script"]
                if INTRO_STATE not in code:
                    die("Intro: state line changed")
                js.append(("Intro", code.replace(INTRO_STATE, INTRO_STATE_SITE)))
                data.append(("Intro", parse(rewrite(intro["body"]))))
            js.append((stem, page["script"]))
            name = filename[:-5]
            with open(os.path.join(out, "assets/js", name + ".js"), "w", encoding="utf-8") as f:
                for comp, code in js:
                    f.write("(function () {\n%s\nDCLite.define(%s, Component);\n})();\n" % (rewrite(code).strip(), json.dumps(comp)))
                f.write("DCLite.mount(%s);\n" % json.dumps(stem))
            parts = []
            if stem != "Main":
                parts.append('<noscript><p style="margin: 0; padding: 12px 20px; background: #22150f; color: #f6f3ee; '
                             'font: 15px/1.5 \'Instrument Sans\', system-ui, sans-serif; text-align: center">'
                             'This tool runs in your browser and needs JavaScript. Turn it on to use it.</p></noscript>')
            parts.append('<div id="dc-root"></div>')
            for comp, nodes in data:
                payload = json.dumps(nodes, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
                parts.append('<script type="application/json" data-dc="%s">%s</script>' % (comp, payload))
            parts += ['<script src="/assets/js/preact.min.js"></script>',
                      '<script src="/assets/js/dc-lite.js"></script>',
                      '<script src="/assets/js/%s.js"></script>' % name]
            doc = "\n".join(head) + "\n" + "\n".join(parts) + "\n</body>\n</html>\n"
        doc = "\n".join(l for l in doc.split("\n") if l != "") + "\n"
        if "/_blob/" in doc or ".dc.html" in doc:
            die(stem + ": leftover canvas link")
        with open(os.path.join(out, filename), "w", encoding="utf-8") as f:
            f.write(doc)
    extras(out)
    print("built %d pages into %s" % (len(PAGES), out))


HEADERS = """/*
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), interest-cohort=()
  Strict-Transport-Security: max-age=31536000
  X-Frame-Options: DENY

/assets/fonts/*
  Cache-Control: public, max-age=31536000, immutable

/assets/img/*
  Cache-Control: public, max-age=604800

/data/*
  Cache-Control: public, max-age=3600
"""


def extras(out):
    """404 page, robots.txt, sitemap.xml and Cloudflare Pages headers."""
    with open(os.path.join(out, "legal.html"), encoding="utf-8") as f:
        legal = f.read()
    art = re.search(r"<article.*?</article>", legal, re.S)
    if not art:
        die("legal page has no article for the 404 page")
    missing = (
        '<article class="hn-in" style="flex: 999 1 560px; min-width: 0; max-width: 760px; display: flex; flex-direction: column; gap: 16px">'
        '<div style="font-family: \'IBM Plex Mono\', monospace; font-size: 12px; font-weight: 500; letter-spacing: 0.08em; color: #624132">ERROR 404</div>'
        '<h1 style="margin: 0; font-size: clamp(36px, 4.4vw, 52px); line-height: 1.05; font-weight: 600; letter-spacing: -0.025em">This page isn\u2019t here.</h1>'
        '<p style="margin: 0; font-size: 19px; color: #624132">The link may be old or mistyped. Try one of these instead:</p>'
        '<ul style="margin: 0; padding-left: 22px; display: flex; flex-direction: column; gap: 6px">'
        '<li><a href="/">Holdnote home</a></li><li><a href="/buy">Before you buy</a></li><li><a href="/xray">Portfolio X-ray</a></li>'
        '<li><a href="/thesis">Thesis builder</a></li><li><a href="/contact">Contact</a></li></ul>'
        "</article>")
    page = legal[:art.start()] + missing + legal[art.end():]
    page = re.sub(r"<title>.*?</title>", "<title>Page not found · Holdnote</title>", page)
    page = re.sub(r'\n<meta (name="description"|property="og:[^"]*"|name="twitter:[^"]*")[^>]*>', "", page)
    page = re.sub(r'\n<link rel="canonical"[^>]*>', '\n<meta name="robots" content="noindex">', page)
    page, n = re.subn(r'<a href="/legal" aria-current="page" style="[^"]*">',
                      '<a href="/legal" class="hn-nl" style="color: #624132; text-decoration: none; padding: 10px 14px; '
                      'border-radius: 10px; min-height: 44px; box-sizing: border-box; display: flex; align-items: center">', page)
    if n != 1:
        die("404 page: legal nav link not found")
    with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(out, "robots.txt"), "w") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE)
    urls = "".join("  <url><loc>%s%s</loc></url>\n" % (SITE, route) for route, _ in PAGES.values())
    with open(os.path.join(out, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % urls)
    with open(os.path.join(out, "_headers"), "w") as f:
        f.write(HEADERS)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        die(__doc__)
    build(*sys.argv[1:])
