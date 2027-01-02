"""Offline CLI checks. Run python3 -IB test_new_closes.py beside new_closes.py."""
import io
import json
import os
import runpy
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.client import IncompleteRead
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import OpenerDirector

SCRIPT = Path(__file__).with_name("new_closes.py")
ROOT = "https://kos-mos.kr/api/v1/daily/"
TEST_KEY = "offline-example"
META = dict(source_edition="recent", edition="a" * 64, adjusted=True, frequency="day",
            timezone="Asia/Seoul", currency="KRW", volume_unit="shares",
            from_available="2026-12-18", to_available="2026-12-23")
COVERAGE = dict(META, first_session="2026-12-18", last_session="2026-12-23", session_count=4)
MONDAY = dict(symbol="0120G0", session_date="2026-12-21", close="12.50",
              volume="0", reported_zero_volume=True)
WEDNESDAY = dict(symbol="0120G0", session_date="2026-12-23", close="13",
                 volume="42", reported_zero_volume=False)


def series(*rows):
    return {**META, "from": "2026-12-19", "to": "2026-12-23",
            "count": len(rows), "results": rows, "excluded": {}}


def reply(data, status=200):
    stream = io.BytesIO(json.dumps(data).encode())
    stream.status = status
    return stream


class NewClosesTest(unittest.TestCase):
    def cli(self, *responses, since="2026-12-18", symbol="0120G0", start="2026-12-19",
            args=None, ok=False, key=TEST_KEY, market_day=None):
        opts = ["--since", since] if args is None else args
        env = {"KOSMOS_API_KEY": key}
        if symbol is not None:
            env["KOSMOS_SYMBOL"] = symbol
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", [str(SCRIPT), *opts]), \
                patch.object(OpenerDirector, "open", side_effect=responses) as http, \
                redirect_stdout(out), redirect_stderr(err):
            try:
                runpy.run_path(str(SCRIPT), run_name="__main__")
            except SystemExit as exc:
                self.assertFalse(ok, exc.code)
                self.assertTrue(exc.code)
                if isinstance(exc.code, str):
                    print(exc.code, file=err)
            else:
                self.assertTrue(ok, "Expected the CLI to reject this input or response")
        paths = ["coverage?edition=recent",
                 f"stocks/{symbol or '005930'}?edition=recent&frequency=day&from={start}&to=2026-12-23"]
        self.assertEqual(http.call_count, len(responses))
        if market_day is not None:
            paths[1] = f"sessions/{market_day}?edition=recent"
        for call, path in zip(http.call_args_list, paths):
            request = call.args[0]
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(request.full_url, ROOT + path)
            self.assertEqual(request.get_header("Authorization"), "Bearer " + TEST_KEY)
        self.assertNotIn(TEST_KEY, out.getvalue() + err.getvalue())
        if not ok:
            self.assertEqual(out.getvalue(), "")
            self.assertTrue(err.getvalue().strip())
        return out.getvalue(), err.getvalue()

    def market(self, *responses, day="2026-12-23", args=(), ok=False):
        return self.cli(*responses, args=["--market", *args], market_day=day, ok=ok)

    def session(self, day="2026-12-23"):
        rows = [dict(WEDNESDAY, session_date=day, symbol="005930", open="9.9", close="10.00"),
                dict(WEDNESDAY, session_date=day, symbol="000660", open="13.000"),
                dict(WEDNESDAY, session_date=day, open="14.25"),
                dict(MONDAY, session_date=day, symbol="000001", open="12")]
        return {**META, "from": day, "to": day, "results": rows, "count": 4,
                "excluded": {"000002": "nonpositive_adjusted_price"}}

    def test_watchlist_one_session_request_separate_unavailable_and_zero_volume(self):
        codes = ("0120G0", "000001", "005930", "000660", "000002", "000003")
        out, err = self.market(reply(COVERAGE), reply(self.session()), args=("--symbols", *codes), ok=True)
        self.assertFalse(err)
        self.assertEqual(out.splitlines(), [
            "2026-12-23 Seoul | adjusted | 4 rows | 1 excluded | 1 zero volume",
            "Close vs open (positive volume): 1 above, 1 below, 1 equal",
            "0120G0 13 KRW 42 shares",
            "000001 12.50 KRW 0 shares",
            "005930 10.00 KRW 42 shares",
            "000660 13 KRW 42 shares",
            "000002 excluded",
            "000003 no row",
        ])

    def test_market_summary_only_and_specific_date(self):
        day = "2026-12-21"
        out, _ = self.market(reply(COVERAGE), reply(self.session(day)), args=(day,), day=day, ok=True)
        self.assertEqual(len(out.splitlines()), 2)
        self.assertIn(day, out)
        self.assertNotIn("005930", out)
        out, _ = self.market(reply(COVERAGE), reply(self.session()), ok=True)
        self.assertIn(COVERAGE["last_session"], out)
        self.assertNotIn("0120G0", out)

    def test_market_validation_before_requests(self):
        for args in [("2026-02-30",), ("--symbols", "660"), ("--symbols", "0120g0"),
                     ("--symbols", "005930", "005930"), ("--since", "2026-12-21"),
                     ("--symbols",), ("--market",), ("--symbols", "005930", "--symbols", "000660")]:
            with self.subTest(args=args):
                self.market(args=args)
        self.cli(args=["--since", "2026-12-21", "--symbols", "005930"])

    def test_market_outside_coverage_and_session_not_published(self):
        for day in ("2026-12-17", "2026-12-24"):
            self.market(reply(COVERAGE), args=(day,))
        self.market(reply(dict(COVERAGE, session_count=0, last_session=None, first_session=None)))
        day = "2026-12-19"
        _, err = self.market(reply(COVERAGE), HTTPError(ROOT, 404, TEST_KEY, {}, None), day=day, args=(day,))
        self.assertIn("404", err)
        self.assertIn("session", err.lower())
        _, err = self.market(reply(COVERAGE), HTTPError(ROOT, 429, TEST_KEY, {"Retry-After": "41"}, None))
        self.assertIn("41 seconds", err)

    def test_invalid_market_response_never_prints_partial_results(self):
        data = self.session()
        for change in [{"edition": "b"*64}, {"adjusted": False}, {"to": "2026-12-22"},
                       {"from": "2026-12-22"}, {"count": 3}, {"count": True},
                       {"excluded": {"005930": "held"}}, {"excluded": {"660": "held"}},
                       {"excluded": []}, {"results": [], "count": 0}, {"results": None}]:
            with self.subTest(change=change):
                self.market(reply(COVERAGE), reply({**data, **change}))
        for change in [{"session_date": "2026-12-22"}, {"symbol": "000660"}, {"symbol": "123"},
                       {"close": "NaN"}, {"volume": "-1"}, {"open": "0"}, {"open": 3},
                       {"reported_zero_volume": False}]:
            rows = data["results"][:-1] + [dict(data["results"][-1], **change)]
            with self.subTest(change=change):
                self.market(reply(COVERAGE), reply(dict(data, results=rows)), args=("--symbols", "005930"))

    def test_weekend_gap_and_reported_zero(self):
        result, _ = self.cli(reply(COVERAGE), reply(series(MONDAY, WEDNESDAY)), ok=True)
        self.assertEqual(result.splitlines(), [
            "Published session · adjusted 0120G0 2026-12-21 12.50 KRW 0 shares",
            "Published session · adjusted 0120G0 2026-12-23 13 KRW 42 shares"])

    def test_missing_final_session_or_no_observations(self):
        result, warning = self.cli(reply(COVERAGE), reply(series(MONDAY)), ok=True)
        self.assertEqual(result.splitlines(), ["Published session · adjusted 0120G0 2026-12-21 12.50 KRW 0 shares"])
        self.assertIn("2026-12-21", warning)
        self.assertIn("2026-12-23", warning)
        self.cli(reply(COVERAGE), reply(series()))

    def test_first_available_day_and_default_symbol(self):
        packet = series(dict(MONDAY, session_date="2026-12-18", symbol="005930"))
        packet["from"] = "2026-12-18"
        result, _ = self.cli(reply(COVERAGE), reply(packet), since="2026-12-17",
                             start="2026-12-18", symbol=None, ok=True)
        self.assertIn("005930 2026-12-18 ", result)

    def test_stop_after_coverage(self):
        result, message = self.cli(reply(COVERAGE), since="2026-12-23", ok=True)
        self.assertEqual(result, "")
        self.assertIn("2026-12-23", message)
        for day in ("2026-12-16", "2026-12-24"):
            self.cli(reply(COVERAGE), since=day)
        for change in ({"session_count": 0}, {"session_count": True}, {"source_edition": "archive"},
                       {"last_session": "2026-12-24"}, {"timezone": "UTC"}):
            self.cli(reply({**COVERAGE, **change}))

    def test_invalid_inputs_make_no_requests(self):
        for day in ("20261218", "2026-02-29", "2026-W51-5", "2026-2-18"):
            self.cli(since=day)
        self.cli(args=[])
        self.cli(args=["--since", "2026-12-18", "--since", "2026-12-21"])
        self.cli(symbol="5930")
        self.cli(key="")

    def test_no_partial_output_on_bad_row(self):
        for change in ({"symbol": "005930"}, {"session_date": "2026-12-21"},
                       {"session_date": "2026-12-24"}, {"volume": "-1"},
                       {"close": "NaN"}, {"close": "0"}, {"reported_zero_volume": True}):
            with self.subTest(change=change):
                self.cli(reply(COVERAGE), reply(series(MONDAY, {**WEDNESDAY, **change})))
        self.cli(reply(COVERAGE), reply(series(WEDNESDAY, MONDAY)))
        self.cli(reply(COVERAGE), reply(series(dict(MONDAY, session_date="2026-12-18"))))

    def test_edition_units_and_exclusions(self):
        for change in ({"edition": "b" * 64}, {"adjusted": False}, {"currency": "USD"},
                       {"count": 1}, {"from": "2026-12-18"}, {"excluded": {"2026-12-22": "held"}}):
            with self.subTest(change=change):
                self.cli(reply(COVERAGE), reply({**series(MONDAY, WEDNESDAY), **change}))

    def test_transport_errors_do_not_retry_or_show_the_response(self):
        self.cli(reply(COVERAGE), reply(series(MONDAY), status=206))
        self.cli(reply(COVERAGE), IncompleteRead(TEST_KEY.encode()))
        for status in (401, 403, 404, 422, 429, 503):
            error = HTTPError(ROOT, status, TEST_KEY, {"Retry-After": "37"}, None)
            _, message = self.cli(reply(COVERAGE), error)
            self.assertIn(str(status), message)
            if status == 429:
                self.assertIn("37", message)


if __name__ == "__main__":
    unittest.main()
