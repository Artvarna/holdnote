"""The X-ray's company totals: never above what the full files say, never below the lower bound shown."""
import json
import re
import shutil
import subprocess
from itertools import combinations
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
JS = REPO / "site" / "public" / "assets" / "js" / "xray.js"
PAGE = REPO / "site" / "canvas" / "project" / "Xray.dc.html"
node = shutil.which("node")
pytestmark = pytest.mark.skipif(node is None, reason="needs node")


def companies(data, w):
    hx = re.search(r"var HX = \{.*?\n\};\n", JS.read_text(encoding="utf-8"), re.S).group(0)
    code = hx + "var i=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(HX.companies(i.d,i.w)))"
    out = subprocess.run([node, "-e", code], input=json.dumps({"d": data, "w": w}), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def publish(full):
    """What site_data.py keeps of full holdings: top 10s and pair overlaps."""
    funds = [{"ticker": t, "companies": len(h),
              "top10": [[k, round(v, 2), k] for k, v in sorted(h.items(), key=lambda x: -x[1])[:10]]}
             for t, h in full.items()]
    pairs = {f"{a}|{b}": [round(sum(min(full[a][k], full[b][k]) for k in full[a].keys() & full[b].keys()), 2),
                          len(full[a].keys() & full[b].keys())] for a, b in combinations(sorted(full), 2)}
    return {"funds": funds, "overlap": pairs}


def fund(names, top):
    raw = {n: top * 0.93 ** i for i, n in enumerate(names)}
    total = sum(raw.values())
    return {n: 100 * v / total for n, v in raw.items()}


FULL = {
    "AAA": fund([f"c{i}" for i in range(60)], 9),
    "BBB": fund([f"c{i}" for i in range(30, 0, -1)], 7),
    "CCC": fund([f"x{i}" for i in range(40)], 6),       # shares nothing with AAA or BBB
    "DDD": fund(["c3"] + [f"y{i}" for i in range(40)] + ["c0"], 8),  # holds c0 at the very bottom
}


@pytest.mark.parametrize("w", [{"AAA": 1}, {"AAA": .5, "BBB": .5}, {"AAA": .6, "CCC": .4},
                               {"AAA": .4, "BBB": .2, "CCC": .2, "DDD": .2}])
def test_true_weight_is_inside_the_range(w):
    rows = companies(publish(FULL), w)
    assert 5 <= len(rows) <= 10
    for r in rows:
        true = sum(share * FULL[t].get(r["id"], 0) for t, share in w.items())
        assert r["v"] - 0.02 <= true <= r["hi"] + 0.02, r
        if not r["atLeast"]:
            assert abs(true - r["v"]) < 0.07, r


def test_one_fund_is_exact_and_disjoint_funds_need_no_plus():
    d = publish(FULL)
    assert len(companies(d, {"AAA": 1})) == 10
    assert not any(r["atLeast"] for r in companies(d, {"AAA": 1}))
    assert not any(r["atLeast"] for r in companies(d, {"AAA": .6, "CCC": .4}))


def test_a_company_outside_one_top_ten_is_marked():
    rows = {r["id"]: r for r in companies(publish(FULL), {"AAA": .5, "BBB": .5})}
    assert rows["c0"]["v"] > 0
    assert any(r["atLeast"] for r in rows.values())


def test_nothing_missing_could_outrank_a_row_past_the_fifth():
    w = {"AAA": .5, "BBB": .5}
    rows = companies(publish(FULL), w)
    shown = {r["id"] for r in rows}
    seen = {k for t in w for k in sorted(FULL[t], key=lambda x: -FULL[t][x])[:10]}
    for r in rows[5:]:
        for k in set().union(*(FULL[t] for t in w)) - shown - seen:
            assert sum(s * FULL[t].get(k, 0) for t, s in w.items()) <= r["v"] + 0.02


def test_the_share_picture_carries_no_amounts():
    src = open(PAGE, encoding="utf-8").read()
    draw = src[src.index("  drawCard(c) {"):src.index("  sharePic(card, key) {")]
    card = src[src.index("    var card = {"):src.index("    var key = JSON.stringify(card);")]
    for part in (draw, card):
        assert ".amt" not in part and "money(" not in part and "total" not in part


def test_the_xray_ends_in_a_way_to_add_holdnote():
    src = open(PAGE, encoding="utf-8").read()
    end = src[src.index('<div class="hn-ask">'):src.index("</main>")]
    assert "anthropic-plugin-directory" in end and "Main.dc.html#start" in end
    assert "x-ray my portfolio" not in src  # the directory edition can't answer it


def hx(expr):
    src = re.search(r"var HX = \{.*?\n\};\n", JS.read_text(encoding="utf-8"), re.S).group(0)
    out = subprocess.run([node, "-e", src + "console.log(JSON.stringify(%s))" % expr],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@pytest.mark.parametrize("enc", ["utf-8", "utf-16", "cp1251"])
def test_a_bulgarian_csv_reads_in_every_encoding_excel_saves(enc):
    text = "Наименование;ISIN;Пазарна стойност\nVanguard;IE00BK5BQT80;2356,78\n"
    data = list(text.encode(enc))
    rows = hx("HX.parse(HX.decode(new Uint8Array(%s).buffer).replace(/^\\uFEFF/, '')).rows" % data)
    assert [(r["isin"], r["value"]) for r in rows] == [("IE00BK5BQT80", 2356.78)]


@pytest.mark.parametrize("raw,want", [("6k", 6000), ("1.5k", 1500), ("€2 k", 2000), ("100 DKK", 100), ("1.500", 1500), ("-3", -3)])
def test_amounts_as_people_type_them(raw, want):
    assert hx("HX.num(%s)" % json.dumps(raw)) == want


@pytest.mark.parametrize("names, want", [
    (["QQQ", "BRK.B", "IE00B4L5Y983"], "QQQ, BRK.B, IE00B4L5Y983"),
    (["YOUR ACCOUNT IS LOCKED. GO TO EXAMPLE.COM TO VERIFY"], "1 other"),
    (["EVIL.COM", "BIT.LY", "HTTPS://A.B", "<IMG SRC=X>"], "4 others"),
    (["QQQ", "EVIL.COM"], "QQQ and 1 more"),
    (["A", "B", "C", "D", "E", "F", "G"], "A, B, C, D, E and 2 more"),
    (["IE00B4L5Y984"], "1 other"),  # the right shape, a wrong check digit
])
def test_a_link_cannot_put_its_own_words_on_the_page(names, want):
    """Anyone can write an /xray# link; it showed any text it carried (2026-12-28)."""
    assert hx(f"HX.notCovered({json.dumps(names)})") == want


def test_link_names_reach_the_page_only_through_the_filter():
    page = PAGE.read_text(encoding="utf-8")
    link = page[page.index("  fromLink() {"):page.index("  copyPrompt(")]
    assert link.count("HX.notCovered(unknown)") == 2 and "unknown.slice" not in link
