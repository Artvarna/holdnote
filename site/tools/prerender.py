#!/usr/bin/env python3
"""Fill each interactive page's #dc-root with its first render, so the page
reads without JavaScript (search engines, link previews, AI crawlers) and
paints before the scripts run. Preact then takes the markup over in place.

Usage: python3 site/tools/prerender.py site/public

Needs Python Playwright and a Chromium-based browser (CHROME=/path, default
/usr/bin/google-chrome). Run it after build_site.py. The fund data is held
back while rendering, so the X-ray's first paint is the same one the browser
would draw before the data arrives.
"""
import functools
import http.server
import os
import re
import sys
import threading

from playwright.sync_api import sync_playwright

PAGES = ["index.html", "buy.html", "xray.html", "thesis.html"]
START, END = "<!--prerender-->", "<!--/prerender-->"
ROOT_RE = re.compile(r'<div id="dc-root">.*?</div>(?=\n<script type="application/json")', re.S)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main(public):
    public = os.path.abspath(public)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=public))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"),
                                         args=["--no-proxy-server"])
            for name in PAGES:
                path = os.path.join(public, name)
                with open(path, encoding="utf-8") as f:
                    page_html = f.read()
                # Always render from the empty shell.
                page_html = ROOT_RE.sub('<div id="dc-root"></div>', page_html)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(page_html)
                ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                held = []
                ctx.route("**/data/**", lambda route: held.append(route))  # held unanswered: the page stays on "loading"
                page = ctx.new_page()
                # The homepage pile draws on a canvas and counts up from 2: save it as the finished text.
                page.add_init_script("window.__prerender = true")
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(base + name)
                page.wait_for_function("document.getElementById('dc-root').children.length > 0")
                page.wait_for_timeout(150)
                inner = page.evaluate("document.getElementById('dc-root').innerHTML")
                for route in held:
                    route.abort()
                ctx.close()
                if errors:
                    sys.exit("prerender: %s: %s" % (name, errors[0]))
                filled = '<div id="dc-root">%s%s%s</div>' % (START, inner, END)
                new, n = ROOT_RE.subn(lambda m: filled, page_html)
                if n != 1:
                    sys.exit("prerender: %s: no #dc-root" % name)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new)
                print("prerendered %s (%d KB)" % (name, len(inner) // 1024))
            browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
