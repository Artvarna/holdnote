"""The demo snapshot's backup for closes: when the London Stock Exchange or
Nasdaq does not answer the runner, Yahoo Finance's finished session is used,
marked as one source. No network here."""

import io
import sys
import urllib.error
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import demo_snapshot as ds  # noqa: E402


def at(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def test_today_is_a_close_only_after_london_shuts():
    assert ds.finished("2026-11-23", at("2026-11-24T06:17"))
    assert not ds.finished("2026-11-24", at("2026-11-24T12:00"))
    assert ds.finished("2026-11-24", at("2026-11-24T17:05"))


def test_newest_session_both_funds_have():
    yahoo = {
        "IE00B3YLTY66": ({"2026-11-20": Decimal("13.1"), "2026-11-23": Decimal("13.2"),
                          "2026-11-24": Decimal("13.3")}, "USD", "u1"),
        # Yahoo leaves some finished sessions null: 23 Nov is missing here.
        "IE00B6YX5C33": ({"2026-11-20": Decimal("770"), "2026-11-24": Decimal("772")},
                         "USD", "u2"),
    }
    day, closes = ds.london_from_yahoo(yahoo, at("2026-11-24T12:00"))
    # 24 Nov is still trading at noon, 23 Nov is missing for SPY5: 20 Nov.
    assert day == "2026-11-20"
    assert closes["IE00B3YLTY66"] == (Decimal("13.1"), "USD", "u1")
    assert closes["IE00B6YX5C33"] == (Decimal("770"), "USD", "u2")


def test_no_common_session_stops_the_run():
    yahoo = {"A": ({"2026-11-20": Decimal("1")}, "USD", "u"),
             "B": ({"2026-11-23": Decimal("2")}, "USD", "u")}
    with pytest.raises(ds.Failed):
        ds.london_from_yahoo(yahoo, at("2026-11-24T06:17"))


KO = ({"2026-12-17": Decimal("70.10"), "2026-12-18": Decimal("70.25")}, "USD", "u")


def test_new_york_close_from_yahoo_when_nasdaq_does_not_answer():
    assert ds.new_york_from_yahoo("KO", KO, "2026-12-17", at("2026-12-21T09:28")) == (
        Decimal("70.10"), "USD", "u")
    assert ds.new_york_from_yahoo("KO", KO, "2026-12-18", at("2026-12-18T22:05"))[0] == Decimal("70.25")


def test_both_exchanges_silent_uses_a_day_every_holding_has():
    # Yahoo had no KO close for 22 Dec on the 2026-12-23 run.
    funds = {"A": ({"2026-12-17": Decimal("1"), "2026-12-18": Decimal("2"),
                    "2026-12-22": Decimal("3")}, "USD", "a")}
    day, closes = ds.london_from_yahoo(funds, at("2026-12-23T11:16"), {"KO": KO})
    assert day == "2026-12-18" and closes["A"][0] == Decimal("2")
    # Nasdaq answering changes nothing: London's newest session stands.
    assert ds.london_from_yahoo(funds, at("2026-12-23T11:16"))[0] == "2026-12-22"
    with pytest.raises(ds.Failed):
        ds.london_from_yahoo(funds, at("2026-12-23T11:16"), {"KO": ({}, "USD", "u")})


def test_new_york_live_price_is_never_a_close():
    # London has shut, New York has not: Yahoo's point for today is live.
    with pytest.raises(ds.NotYet):
        ds.new_york_from_yahoo("KO", KO, "2026-12-18", at("2026-12-18T18:00"))


def test_new_york_missing_close_stops_the_run():
    with pytest.raises(ds.Failed):
        ds.new_york_from_yahoo("KO", KO, "2026-12-16", at("2026-12-21T09:28"))


def fake_open(monkeypatch, *answers):
    calls = []

    def urlopen(req, timeout):
        calls.append(req.full_url)
        got = answers[len(calls) - 1]
        if isinstance(got, Exception):
            raise got
        return io.BytesIO(got)

    monkeypatch.setattr(ds.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ds, "RETRY_WAIT", 0)
    return calls


def http(code):
    return urllib.error.HTTPError("https://x.test", code, "no", {}, io.BytesIO())


def test_a_timeout_is_asked_once_more(monkeypatch):
    calls = fake_open(monkeypatch, TimeoutError("timed out"), b"ok")
    assert ds.get("https://x.test") == b"ok"
    assert len(calls) == 2


@pytest.mark.parametrize("error", [TimeoutError("timed out"), http(503)])
def test_two_failures_stop(monkeypatch, error):
    calls = fake_open(monkeypatch, error, error)
    with pytest.raises(ds.Failed):
        ds.get("https://x.test")
    assert len(calls) == 2


def test_a_refusal_is_not_asked_again(monkeypatch):
    calls = fake_open(monkeypatch, http(403))
    with pytest.raises(ds.Failed):
        ds.get("https://x.test")
    assert len(calls) == 1
