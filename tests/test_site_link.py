"""site_link.py: links into holdnote.app with the user's funds after the #."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import site_link  # noqa: E402


def test_funds_resolve_by_ticker_isin_and_other_share_class():
    link, covered, missing = site_link.xray_link(
        ["VWCE=6000", "IE00B4L5Y983=1.234,50", "VUAA=2500", "VWRL=1000", "AAPL=300"], ccy="eur")
    assert link == "https://holdnote.app/xray#VWCE=7000&SWDA=1235&VUSA=2500&ccy=EUR"
    assert covered == ["VWCE", "SWDA", "VUSA"]
    assert missing == ["AAPL"]


def test_amounts_are_optional_and_small_ones_keep_decimals():
    link, covered, _ = site_link.xray_link(["cspx", "EIMI=12.5"])
    assert link == "https://holdnote.app/xray#CSPX&EIMI=12.5"


def test_overlap_pair_and_bad_inputs():
    link, _, _ = site_link.xray_link(["VWCE=1"], vs="cspx,vuaa")
    assert link.endswith("&vs=CSPX,VUSA")
    with pytest.raises(SystemExit):
        site_link.xray_link(["VWCE"], vs="CSPX,AAPL")
    with pytest.raises(SystemExit):
        site_link.xray_link(["VWCE"], ccy="JPY")


def test_every_catalogue_fund_is_on_the_website():
    site_data = (REPO / "scripts" / "site_data.py").read_text()
    assert "catalogue" in site_data  # the site's funds are the catalogue's
    find = site_link.resolver()
    text = (REPO / "templates" / "fund-catalog.md").read_text()
    tickers = re.findall(r"^\| ([A-Z0-9]{2,6}) \| [A-Z]{2}[A-Z0-9]{9}\d \|", text, re.M)
    assert len(tickers) >= 20
    assert all(find(t) == t for t in tickers)


def test_thesis_link_and_cli():
    assert site_link.thesis_link(" aapl ") == "https://holdnote.app/thesis#t=AAPL"
    with pytest.raises(SystemExit):
        site_link.thesis_link("<script>")
    run = lambda *a: subprocess.run([sys.executable, str(REPO / "scripts/site_link.py"), *a], capture_output=True, text=True)
    out = run("xray", "VWCE=6000", "TSLA=10")
    assert out.returncode == 0
    assert out.stdout.splitlines() == ["https://holdnote.app/xray#VWCE=6000", "covered: VWCE", "not covered: TSLA"]
    assert run("xray", "TSLA=10").returncode == 1


def test_the_skill_ships_it_and_says_when_to_use_it():
    import build_zip
    assert "scripts/site_link.py" in build_zip.FILES
    view = (REPO / "references" / "portfolio-view.md").read_text()
    assert "site_link.py xray" in view and "never put it in a card" in view
    journal = (REPO / "references" / "thesis-journal.md").read_text()
    assert "## Saving a thesis written elsewhere" in journal and "site_link.py thesis" in journal
