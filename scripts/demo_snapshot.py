#!/usr/bin/env python3
"""Refresh the demo portfolio's frozen data (demo/data/).

    python3 scripts/demo_snapshot.py

Runs in the `Demo data` GitHub Action (.github/workflows/demo-data.yml),
never in Claude's workspace or on a user's computer: those shells reach
only package registries and GitHub, while GitHub's runners reach the issuer,
exchange, ECB and SEC sites this needs. The skill zip ships what it writes,
so "show me a demo" runs with no fetch at all (scripts/demo.py).

What it writes, all for one session date (`as_of`):

    demo/data/prices.json       closes and ECB rates, in market_weights' format
    demo/data/fund_report.txt   fund_holdings' report on the demo portfolio:
                                Holdings, Look-through, Hidden bets, Countries, Sectors,
                                Currencies, with its METHOD and PROOF lines
    demo/data/funds.json        each fund file's as-of, row counts and URL,
                                and the inputs the report was computed from
    demo/data/stocks.json       each stock's EDGAR filings and next earnings date
    demo/data/sources.json      every document read, with URL and both dates
    demo/data/snapshot.log      what each source returned

and moves demo/holdings.csv's `as_of` to the same date.

**The issuers' holdings files are never kept.** SSGA's files state that no
part may be reproduced or passed to third parties without its written
consent, so they are read on the runner, reduced to the report the demo
prints, and deleted before anything is committed. The report carries the
same depth of information as a factsheet: weights of the largest companies
and the country, sector and currency splits, applied to the demo
portfolio. See DECISIONS.md, 2026-10-15.

Every close is read from two sources -- the exchange (London Stock Exchange
or Nasdaq) and Yahoo Finance -- and the exchange's figure is the one used.
The London Stock Exchange refuses some networks, GitHub's runners among them
(403 since November 2026). When it does, the London closes come from Yahoo
Finance alone, for the newest finished session both funds have, and each is
marked as one source: the demo prints that on its Confirmation line. Nasdaq
gets the same backup (its API has timed out on the runners since December
2026), once New York has shut. An exchange's refusal is not worked around.
Nothing is estimated: any other source that fails stops the run with exit 1
and the committed snapshot stays as it was.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fund_holdings as fh  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DEMO = REPO / "demo"
OUT = DEMO / "data"
UA = fh.UA
# A close two sources state differently by more than this is not used.
TOLERANCE_PCT = Decimal("0.10")
RETRY_WAIT = 5  # seconds
MONTHS = ("January February March April May June July August September "
          "October November December").split()


class Failed(Exception):
    pass


class NotYet(Exception):
    """Every market's close for one date is not available yet: no failure,
    the committed snapshot simply stays."""


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def get(url: str, headers: dict | None = None) -> bytes:
    """One page. A server that does not answer, or fails on its side (5xx), is
    asked once more; a refusal (4xx) is taken as the answer."""
    h = {"User-Agent": UA, "Accept": "*/*", **(headers or {})}
    req = urllib.request.Request(url, headers=h)
    for last in (False, True):
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if last or exc.code < 500:
                raise Failed(f"{url} returned {exc.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if last:
                raise Failed(f"{url} not reached ({getattr(exc, 'reason', exc)})")
        time.sleep(RETRY_WAIT)
    raise AssertionError("unreachable")


def listings() -> list[dict]:
    lines = [ln for ln in (DEMO / "listings.csv").read_text().splitlines()
             if ln.strip() and not ln.startswith("#")]
    return list(csv.DictReader(lines))


# --- closes -----------------------------------------------------------------

def yahoo_closes(symbol: str) -> tuple[dict[str, Decimal], str, str]:
    """Yahoo's daily closes. Its chart data leaves some completed sessions
    null (an LSE ETF on 2026-10-14), so two ranges and both hosts are read and
    merged; a session null in all of them stays missing."""
    closes: dict[str, Decimal] = {}
    ccy, first_url = "", ""
    for host in ("query1", "query2"):
        for rng in ("1mo", "5d"):
            url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?range={rng}&interval=1d"
            first_url = first_url or url
            try:
                res = json.loads(get(url))["chart"]["result"][0]
            except (Failed, KeyError, IndexError, TypeError, ValueError):
                continue
            ccy = ccy or res["meta"].get("currency", "")
            tz = timezone(timedelta(seconds=res["meta"].get("gmtoffset", 0)))
            for ts, close in zip(res.get("timestamp") or [], res["indicators"]["quote"][0]["close"]):
                if close is not None:
                    day = datetime.fromtimestamp(ts, tz).date().isoformat()
                    closes.setdefault(day, Decimal(str(close)).quantize(Decimal("0.0001")))
    return closes, ccy, first_url


def finished(day: str, at: datetime) -> bool:
    """A Yahoo session is a close only once London has shut (16:30 London
    time, 16:30 UTC at the latest); before that its last point is a live
    price."""
    today = at.date().isoformat()
    return day < today or (day == today and at.hour >= 17)


def new_york_finished(day: str, at: datetime) -> bool:
    """New York shuts at 21:00 UTC at the latest; before that Yahoo's point
    for today is a live price."""
    today = at.date().isoformat()
    return day < today or (day == today and at.hour >= 22)


def london_from_yahoo(yahoo: dict[str, tuple[dict[str, Decimal], str, str]],
                      at: datetime,
                      us: dict[str, tuple[dict[str, Decimal], str, str]] | None = None,
                      ) -> tuple[str, dict[str, tuple[Decimal, str, str]]]:
    """The newest finished session every London fund has a Yahoo close for,
    and each fund's close, currency and URL on it. `us` holds the US stocks
    whose closes rest on Yahoo too (Nasdaq did not answer): the session must
    then be one they all have, because Yahoo leaves some days null."""
    common = None
    for closes, _, _ in yahoo.values():
        days = {d for d in closes if finished(d, at)}
        common = days if common is None else common & days
    for closes, _, _ in (us or {}).values():
        common = (common or set()) & {d for d in closes if new_york_finished(d, at)}
    if not common:
        raise Failed("Yahoo Finance has no finished session common to the demo's holdings")
    day = max(common)
    return day, {isin: (closes[day], ccy, url) for isin, (closes, ccy, url) in yahoo.items()}


def new_york_from_yahoo(symbol: str, yahoo: tuple[dict[str, Decimal], str, str],
                        day: str, at: datetime) -> tuple[Decimal, str, str]:
    """Yahoo's close, currency and URL for a US stock on the snapshot's date,
    for when Nasdaq does not answer."""
    if not new_york_finished(day, at):
        raise NotYet(f"Yahoo {symbol}: the US session of {day} has not closed yet")
    closes, ccy, url = yahoo
    if day not in closes:
        raise Failed(f"Nasdaq did not answer and Yahoo Finance has no {symbol} close for {day}")
    return closes[day], ccy, url


def lse_close(tidm: str) -> tuple[str, Decimal, str, str, str]:
    url = f"https://api.londonstockexchange.com/api/gw/lse/instruments/alldata/{tidm}"
    data = json.loads(get(url, {"Origin": "https://www.londonstockexchange.com",
                                "Referer": "https://www.londonstockexchange.com/"}))
    if data.get("lastclose") is None or not data.get("lastclosedate"):
        raise Failed(f"LSE {tidm}: no last close in {url}")
    day = data["lastclosedate"][:10]
    return day, Decimal(str(data["lastclose"])), data.get("currency", ""), data.get("isin", ""), url


def nasdaq_closes(symbol: str, start: date, end: date) -> tuple[dict[str, Decimal], str]:
    url = (f"https://api.nasdaq.com/api/quote/{symbol}/historical?assetclass=stocks"
           f"&fromdate={start.isoformat()}&limit=30&todate={end.isoformat()}")
    data = json.loads(get(url, {"Accept": "application/json", "Origin": "https://www.nasdaq.com",
                                "Referer": "https://www.nasdaq.com/"}))
    rows = ((data.get("data") or {}).get("tradesTable") or {}).get("rows") or []
    closes = {}
    for r in rows:
        m, d, y = r["date"].split("/")
        closes[f"{y}-{m}-{d}"] = Decimal(r["close"].replace("$", "").replace(",", ""))
    if not closes:
        raise Failed(f"Nasdaq {symbol}: no rows in {url}")
    return closes, url


def ecb_rates() -> tuple[dict[str, dict[str, Decimal]], str]:
    url = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
    root = ET.fromstring(get(url))
    out: dict[str, dict[str, Decimal]] = {}
    for cube in root.iter():
        if cube.tag.endswith("Cube") and cube.get("time"):
            out[cube.get("time")] = {c.get("currency"): Decimal(c.get("rate")) for c in cube}
    if not out:
        raise Failed(f"ECB: no rates in {url}")
    return out, url


# --- stocks -----------------------------------------------------------------

PERIODIC = {"10-K", "10-Q", "10-K/A", "10-Q/A", "8-K", "8-K/A"}


def edgar(cik: str, as_of: date) -> tuple[str, list[dict], str]:
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    data = json.loads(get(url))
    recent = data["filings"]["recent"]
    keep = []
    for form, filed, period in zip(recent["form"], recent["filingDate"], recent["reportDate"]):
        if form in PERIODIC and filed <= as_of.isoformat():
            keep.append({"form": form, "filed": filed, "period": period})
    return data["name"], keep[:40], url


def earnings_date(url: str, as_of: date) -> tuple[str | None, str]:
    """The next earnings event the company's own page lists, or None.

    Reads the page's event links (`.../20261027-3rd-quarter-2026-earnings-call`)
    and its dated event headings. Returns the date and the text it came from.
    """
    text = get(url).decode("utf-8", "replace")
    found: list[tuple[str, str]] = []
    for m in re.finditer(r"(20\d{6})-[a-z0-9-]*?(earnings|results)[a-z0-9-]*", text, re.I):
        d = m.group(1)
        found.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", m.group(0)))
    pattern = (r"(" + "|".join(MONTHS) + r") (\d{1,2}), (20\d\d)[^<]{0,120}?"
               r"(earnings|results)")
    for m in re.finditer(pattern, text, re.I):
        day = date(int(m.group(3)), MONTHS.index(m.group(1)) + 1, int(m.group(2)))
        found.append((day.isoformat(), " ".join(m.group(0).split())))
    future = sorted(f for f in found if f[0] >= as_of.isoformat())
    return (future[0][0], future[0][1]) if future else (None, f"{len(found)} dated earnings events, none on or after {as_of}")


# --- run ----------------------------------------------------------------------

def digest(path: Path) -> str:
    """What the report was computed from: demo.py refuses a report whose
    inputs have changed since, rather than mix two portfolios."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    log: list[str] = []
    sources: list[dict] = []

    def source(doc: str, url: str, published: str) -> None:
        sources.append({"document": doc, "url": url, "published": published, "retrieved": now()})

    rows = listings()
    work = OUT.with_name("data.new")
    shutil.rmtree(work, ignore_errors=True)
    (work / "holdings").mkdir(parents=True)

    try:
        # 1. Closes: the exchange's latest session for the funds fixes as_of.
        yahoo = {r["isin"]: yahoo_closes(r["yahoo"]) for r in rows}
        london = [r for r in rows if r["exchange"].startswith("lse:")]
        # Nasdaq is asked first: when it does not answer, the session has to
        # be one Yahoo has for the US stocks too.
        us = [r for r in rows if r not in london]
        today = datetime.now(timezone.utc).date()
        nasdaq: dict[str, tuple[dict[str, Decimal], str]] = {}
        nasdaq_refused = ""
        for r in us:
            try:
                nasdaq[r["isin"]] = nasdaq_closes(r["exchange"].partition(":")[2],
                                                  today - timedelta(days=14), today)
            except Failed as exc:
                nasdaq_refused = str(exc)
                log.append(f"Nasdaq did not answer ({nasdaq_refused}); "
                           "US closes from Yahoo Finance alone")
                break
        lse, lse_refused = {}, ""
        for r in london:
            code = r["exchange"].partition(":")[2]
            try:
                day, close, ccy, isin, url = lse_close(code)
            except Failed as exc:
                lse_refused = str(exc)
                break
            if isin and isin != r["isin"]:
                raise Failed(f"LSE {code} is {isin}, not {r['isin']}")
            lse[r["isin"]] = (day, close, ccy, url, code)
            log.append(f"LSE {code}: {ccy} {close} on {day}")
        if lse_refused:
            log.append(f"LSE did not answer ({lse_refused}); London closes from Yahoo Finance alone")
            day, closes = london_from_yahoo({r["isin"]: yahoo[r["isin"]] for r in london},
                                            datetime.now(timezone.utc),
                                            {r["isin"]: yahoo[r["isin"]] for r in us}
                                            if nasdaq_refused else None)
            lse = {}
            for r in london:
                close, ccy, url = closes[r["isin"]]
                lse[r["isin"]] = (day, close, ccy, url, r["exchange"].partition(":")[2])
                log.append(f"Yahoo {r['yahoo']}: {ccy} {close} on {day}")
        days = {v[0] for v in lse.values()}
        if len(days) != 1:
            raise Failed(f"LSE closes are for different sessions: {sorted(days)}")
        as_of = date.fromisoformat(days.pop())

        rates, ecb_url = ecb_rates()
        if as_of.isoformat() not in rates:
            raise Failed(f"ECB published no rates for {as_of}")
        source("ECB euro foreign exchange reference rates (90 days)", ecb_url, as_of.isoformat())

        prices: dict[str, dict] = {}
        currencies: set[str] = set()
        for r in rows:
            kind, _, code = r["exchange"].partition(":")
            yclose, yccy, yurl = yahoo[r["isin"]]
            if kind == "lse" and lse_refused:
                close, ccy = lse[r["isin"]][1], lse[r["isin"]][2]
                exch = f"Yahoo Finance chart, {r['yahoo']} close"
                source(f"Yahoo Finance chart, {r['yahoo']}", yurl, as_of.isoformat())
                prices[r["isin"]] = {
                    "price": str(close), "currency": ccy, "date": as_of.isoformat(),
                    "source": exch, "confirmed_by": None,
                    "unconfirmed": "the London Stock Exchange did not answer the snapshot job"}
                currencies.add(ccy)
                log.append(f"{r['ticker']}: {ccy} {close} ({exch}); one source")
                continue
            if kind == "lse":
                day, close, ccy, url, tidm = lse[r["isin"]]
                exch = f"London Stock Exchange, {tidm} last close"
                source(f"London Stock Exchange instrument data, {tidm}", url, day)
            else:
                if nasdaq_refused:
                    close, ccy, url = new_york_from_yahoo(
                        r["yahoo"], yahoo[r["isin"]], as_of.isoformat(), datetime.now(timezone.utc))
                    exch = f"Yahoo Finance chart, {r['yahoo']} close"
                    source(f"Yahoo Finance chart, {r['yahoo']}", url, as_of.isoformat())
                    prices[r["isin"]] = {
                        "price": str(close), "currency": ccy, "date": as_of.isoformat(),
                        "source": exch, "confirmed_by": None,
                        "unconfirmed": "Nasdaq did not answer the snapshot job"}
                    currencies.add(ccy)
                    log.append(f"{r['ticker']}: {ccy} {close} ({exch}); one source")
                    continue
                closes, url = nasdaq[r["isin"]]
                if as_of.isoformat() not in closes:
                    # London closes at 15:30 UTC, New York at 20:00 UTC: a run in
                    # between has London's close for a day New York has not
                    # finished. The scheduled 06:17 UTC run never lands there.
                    latest = max(closes)
                    if latest < as_of.isoformat():
                        raise NotYet(f"Nasdaq {code}: newest close is {latest}; the US session "
                                     f"of {as_of} has not closed yet")
                    raise NotYet(f"Nasdaq {code}: no session on {as_of} (a US market holiday)")
                close, ccy = closes[as_of.isoformat()], "USD"
                exch = f"Nasdaq historical quotes, {code} close"
                source(f"Nasdaq historical quotes, {code}", url, as_of.isoformat())
            if yccy and ccy and yccy != ccy:
                raise Failed(f"{r['ticker']}: exchange currency {ccy}, Yahoo {yccy}")
            entry = {"price": str(close), "currency": ccy, "date": as_of.isoformat(),
                     "source": exch}
            other = yclose.get(as_of.isoformat())
            if other is None:
                # One source, said so: the demo prints it on its Confirmation line.
                entry["confirmed_by"] = None
                entry["unconfirmed"] = f"Yahoo Finance chart, {r['yahoo']}, has no close for {as_of}"
                log.append(f"{r['ticker']}: {ccy} {close} ({exch}); Yahoo has no close for {as_of}")
            else:
                diff = (other - close) / close * 100
                source(f"Yahoo Finance chart, {r['yahoo']}", yurl, as_of.isoformat())
                if abs(diff) > TOLERANCE_PCT:
                    raise Failed(f"{r['ticker']}: {exch} {close} vs Yahoo {other} ({diff:.3f}%)")
                entry["confirmed_by"] = {"source": f"Yahoo Finance chart, {r['yahoo']}",
                                         "price": str(other), "diff_pct": f"{diff:.3f}"}
                log.append(f"{r['ticker']}: {ccy} {close} ({exch}); Yahoo {other}, {diff:+.3f}%")
            prices[r["isin"]] = entry
            currencies.add(ccy)
        fx = {c: {"per_eur": str(rates[as_of.isoformat()][c]), "date": as_of.isoformat(),
                  "source": "ECB euro foreign exchange reference rates"}
              for c in sorted(currencies) if c != "EUR"}
        (work / "prices.json").write_text(json.dumps(
            {"as_of": as_of.isoformat(), "prices": prices, "fx": fx}, indent=2) + "\n")

        # 2. Full fund holdings files, through the skill's own fetcher, read
        # here and reduced to the demo's report; the files themselves are
        # deleted below and never committed.
        # The demo's quantities are synthetic and stated as of the snapshot, so
        # Allocation never reads them as months older than the prices. Written
        # to demo/holdings.csv only once the whole snapshot has succeeded.
        holdings_text = re.sub(r"^# as_of: .*$", f"# as_of: {as_of.isoformat()}",
                               (DEMO / "holdings.csv").read_text(), count=1, flags=re.MULTILINE)
        (work / "holdings.csv").write_text(holdings_text)
        fh.use_funds(DEMO / "funds.md")
        raw = work / "holdings"
        funds_meta: dict[str, dict] = {}
        for src in fh.SOURCES.values():
            data = fh.fetch(src)
            tmp = raw / f"{src.ticker}.tmp"
            tmp.write_bytes(data)
            fund = fh.load_fund(src, tmp)
            tmp.rename(tmp.with_name(f"{src.ticker}-{fund.as_of.isoformat()}.{src.ext}"))
            equity = sum(1 for x in fund.rows if x.equity)
            source(f"SSGA daily holdings file, {src.ticker}", src.url, fund.as_of.isoformat())
            funds_meta[src.ticker] = {"isin": src.isin, "as_of": fund.as_of.isoformat(),
                                      "rows": len(fund.rows), "equity_rows": equity, "url": src.url}
            log.append(f"{src.ticker}: {len(fund.rows)} rows, {equity} equity, as of {fund.as_of}")
        report = subprocess.run(
            [sys.executable, str(REPO / "scripts" / "fund_holdings.py"), "report",
             "--funds", str(DEMO / "funds.md"), "--holdings-dir", str(raw),
             "--prices", str(work / "prices.json"), "--holdings", str(work / "holdings.csv")],
            cwd=REPO, capture_output=True, text=True)
        if report.returncode != 0:
            raise Failed(f"fund_holdings report refused the demo: {report.stdout.strip()}")
        text = report.stdout
        for t, meta in funds_meta.items():
            # The METHOD lines name the raw file's path; the file is not kept.
            text = re.sub(rf"\S*/{t}-{meta['as_of']}\.\w+",
                          f"SSGA daily holdings file (read by the snapshot job, not kept)", text)
        (work / "fund_report.txt").write_text(text)
        (work / "funds.json").write_text(json.dumps({
            "funds": funds_meta,
            "inputs": {"demo/holdings.csv": digest(work / "holdings.csv"),
                       "demo/data/prices.json": digest(work / "prices.json")},
        }, indent=2) + "\n")
        shutil.rmtree(raw)

        # 3. Stocks: EDGAR filings and the company's own earnings date.
        stocks = {}
        for r in rows:
            if not r["cik"]:
                continue
            name, filings, url = edgar(r["cik"], as_of)
            source(f"SEC EDGAR submissions, {name}", url, filings[0]["filed"] if filings else "n/a")
            when, why = earnings_date(r["ir"], as_of)
            source(f"{name} investor relations events page", r["ir"], "n/a — web page")
            stocks[r["isin"]] = {"ticker": r["ticker"], "company": name, "cik": r["cik"],
                                 "filings": filings, "earnings": when, "earnings_basis": why,
                                 "ir": r["ir"]}
            log.append(f"{r['ticker']}: EDGAR {name}, {len(filings)} filings; earnings {when} ({why})")
        (work / "stocks.json").write_text(json.dumps(stocks, indent=2) + "\n")
    except NotYet as exc:
        print("\n".join(log))
        print(f"SKIPPED: {exc}. The committed snapshot is unchanged; the next run takes it.")
        shutil.rmtree(work, ignore_errors=True)
        return 0
    except (Failed, fh.Refused, KeyError, ValueError) as exc:
        print("\n".join(log))
        print(f"FAILED: {exc}")
        shutil.rmtree(work, ignore_errors=True)
        return 1

    (work / "sources.json").write_text(json.dumps(sources, indent=2, ensure_ascii=False) + "\n")
    log.insert(0, f"as_of {as_of} · run {now()}")
    (work / "snapshot.log").write_text("\n".join(log) + "\n")
    (DEMO / "holdings.csv").write_text((work / "holdings.csv").read_text())
    (work / "holdings.csv").unlink()
    shutil.rmtree(OUT, ignore_errors=True)
    work.rename(OUT)
    print("\n".join(log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
