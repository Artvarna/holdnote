"""The website build: every page builds, links stay inside the site, nothing loads from elsewhere."""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"


def build(tmp_path):
    out = tmp_path / "public"
    subprocess.run([sys.executable, str(SITE / "tools/build_site.py"), str(SITE / "canvas/project"),
                    str(SITE / "canvas/uploads"), str(out)], check=True, capture_output=True)
    return out


def test_every_page_builds(tmp_path):
    out = build(tmp_path)
    for name in ["index", "buy", "xray", "thesis", "privacy", "terms", "cookies", "disclaimer", "legal", "contact", "404"]:
        page = (out / f"{name}.html").read_text()
        assert "/_blob/" not in page and ".dc.html" not in page
        assert "fonts.googleapis" not in page and "<script>" not in page  # the CSP allows only own files
        for src in re.findall(r'(?:src|href)="(/[^"#?]*)', page):
            target = out / src.lstrip("/")
            assert target.exists() or (out / (src.lstrip("/") + ".html")).exists() or src == "/", (name, src)
    for name in ["robots.txt", "sitemap.xml", "_headers", "data/funds.json", "assets/js/dc-lite.js"]:
        assert (out / name).exists()


def test_committed_site_matches_the_build(tmp_path):
    out = build(tmp_path)
    for f in out.rglob("*"):
        if f.is_file() and f.name != "funds.json":
            committed = SITE / "public" / f.relative_to(out)
            assert committed.exists(), f"rebuild site/public: {f.relative_to(out)}"
            old, new = committed.read_bytes(), f.read_bytes()
            if f.suffix == ".html":  # prerender.py fills #dc-root after the build
                old = re.sub(rb'<div id="dc-root"><!--prerender-->.*?<!--/prerender--></div>', b'<div id="dc-root"></div>', old, flags=re.S)
            assert old == new, f"rebuild site/public: {f.relative_to(out)}"


def test_interactive_pages_are_prerendered():
    for name in ["index", "buy", "xray", "thesis"]:
        page = (SITE / "public" / f"{name}.html").read_text()
        root = re.search(r'<div id="dc-root"><!--prerender-->(.*?)<!--/prerender--></div>', page, re.S)
        assert root and "<h1" in root.group(1) and "{{" not in root.group(1), f"run site/tools/prerender.py ({name})"


def test_templates_are_valid_json(tmp_path):
    out = build(tmp_path)
    for name in ["index", "buy", "xray", "thesis"]:
        page = (out / f"{name}.html").read_text()
        blocks = re.findall(r'<script type="application/json" data-dc="[^"]+">(.*?)</script>', page, re.S)
        assert blocks
        for b in blocks:
            assert isinstance(json.loads(b.replace("<\\/", "</")), list)


def test_google_shows_the_name_and_icon():
    page = (SITE / "public" / "index.html").read_text()
    sites = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page)]
    assert any(s.get("@type") == "WebSite" and s.get("name") == "Holdnote" for s in sites)
    assert '<meta property="og:site_name" content="Holdnote">' in page
    assert 'href="/icon-192.png"' in page and 'href="/icon.svg"' in page
    png = (SITE / "public" / "icon-192.png").read_bytes()
    assert png[16:24] == (192).to_bytes(4, "big") * 2  # IHDR width, height
    ico = (SITE / "public" / "favicon.ico").read_bytes()
    assert 48 in [ico[6 + 16 * i] for i in range(int.from_bytes(ico[4:6], "little"))]


def test_the_pile_adds_up():
    """The homepage picture: its figures agree with each other and with the words beside it."""
    src = (SITE / "canvas/project/Main.dc.html").read_text(encoding="utf-8")
    pile = src[src.index("const PILE = {"):src.index("function makePile")]
    top = [(n, *map(float, v)) for n, *v in re.findall(
        r"\['([^']+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\]", pile)]
    held = [float(w) for w in re.findall(r"\['[A-Z0-9]+', ([\d.]+)\]", pile)]
    assert len(top) == 17 and len(held) == 4 and abs(sum(held) - 100) < 0.05
    for name, direct, spyi, spy5, total in top:
        assert abs(direct + spyi + spy5 - total) < 0.011, name
    assert [t[4] for t in top] == sorted((t[4] for t in top), reverse=True)
    assert "total: 5007" in pile and f"{5007 - len(top):,} smallest companies" in src


def test_the_saved_homepage_shows_the_finished_count():
    page = (SITE / "public" / "index.html").read_text(encoding="utf-8")
    root = page[page.index('id="top"'):page.index('id="examples"')]
    assert ">5,007</span>" in root and "<canvas" not in root
    # Without JavaScript the finished planet is a picture.
    picture = re.search(r'<noscript><img src="(/assets/img/[\w.-]+)"', root)
    assert picture and (SITE / "public" / picture.group(1).lstrip("/")).is_file()


def test_play_works_with_reduced_motion():
    """Motion off stops the pile starting by itself, never the Play button."""
    src = (SITE / "canvas/project/Main.dc.html").read_text(encoding="utf-8")
    replay = src[src.index("const api = { replay()"):src.index("stop() { dead = true")]
    assert "still" not in replay


def test_a_finger_keeps_the_label_it_opened():
    """A touch leaves the page when it lifts. Only a mouse leaving closes the label."""
    src = (SITE / "canvas/project/Main.dc.html").read_text(encoding="utf-8")
    leave = src[src.index("function leave(e)"):src.index("const outside")]
    assert leave.index("e.pointerType !== 'mouse'") < leave.index("pick(null)")


# --- the Before you buy page (3.5, step 7) ---------------------------------------------------

BUY = (SITE / "canvas/project/Buy.dc.html").read_text(encoding="utf-8")


def test_the_buy_page_compares_the_same_funds_as_the_skill():
    sys.path.insert(0, str(REPO / "scripts"))
    import before
    data = json.loads((SITE / "public/data/funds.json").read_text(encoding="utf-8"))
    ticker = {i: f["ticker"] for f in data["funds"] for i in f["isins"]}
    listed = {k: re.findall(r"'([A-Z0-9]+)'", v) for k, v in re.findall(r"'([^']+)': \[([^\]]+)\]", BUY[BUY.index("var SAME ="):BUY.index("var DATA_URL")])}
    assert listed == {k: sorted(ticker[i] for i in v) for k, v in before.SAME_INDEX.items()}


def test_the_buy_page_shares_the_xrays_helpers():
    xray = (SITE / "canvas/project/Xray.dc.html").read_text(encoding="utf-8")
    for start, end in (("  num: function (raw) {", "    return isNaN(v)"), ("  coName(name) {", "    return known[n] || n;")):
        assert BUY[BUY.index(start):BUY.index(end)] == xray[xray.index(start):xray.index(end)]


def test_the_buy_page_never_picks_or_sizes():
    said = re.sub(r"<style>.*?</style>|<[^>]+>", " ", BUY[:BUY.index("data-dc-script")], flags=re.S) + " ".join(re.findall(r"'([^'\n]{12,})'", BUY[BUY.index("data-dc-script"):]))
    assert not re.search(r"\b(cheap|cheaper|cheapest|best|better|good|bad|risky|should|recommend\w*|winner|too much)\b", said, re.I)
    assert "It never says what to buy or how much." in said
    assert 'href="Main.dc.html#start"' in BUY  # the one-click edition has no Before you buy yet


def test_the_buy_page_is_linked_and_listed():
    for name in ("index", "xray", "thesis", "privacy"):
        assert 'href="/buy"' in (SITE / "public" / f"{name}.html").read_text(encoding="utf-8")
    assert "https://holdnote.app/buy" in (SITE / "public" / "sitemap.xml").read_text() and "https://holdnote.app/buy" in (SITE / "public" / "llms.txt").read_text()
