"""Offline CLI checks. Run python3 -IB test_new_closes.py beside new_closes.py."""
import io
import json
import os
import runpy
import sys
import tempfile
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
            args=None, ok=False, key=TEST_KEY, market_day=None, one_code=None, one_day=None, first=False, partial=False,
            codes=()):
        script = SCRIPT.with_name("latest_close.py") if first else SCRIPT
        opts = ["--since", since] if args is None else args
        env = {"KOSMOS_API_KEY": key}
        if symbol is not None:
            env["KOSMOS_SYMBOL"] = symbol
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", [str(script), *opts]), \
                patch.object(OpenerDirector, "open", side_effect=responses) as http, \
                redirect_stdout(out), redirect_stderr(err):
            try:
                runpy.run_path(str(script), run_name="__main__")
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
        if one_code is not None:
            paths[1] = f"stocks/{one_code}?edition=recent&frequency=day&from={one_day}&to={one_day}"
        if codes:
            paths[1:] = [f"stocks/{code}?edition=recent&frequency=day&from={one_day}&to={one_day}"
                         for code in codes]
        for call, path in zip(http.call_args_list, paths):
            request = call.args[0]
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(request.full_url, ROOT + path)
            self.assertEqual(request.get_header("Authorization"), "Bearer " + TEST_KEY)
        self.assertNotIn(TEST_KEY, out.getvalue() + err.getvalue())
        if not ok:
            if partial:
                self.assertTrue(out.getvalue())
            else:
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

    def test_first_example_rejects_arguments_instead_of_ignoring_the_date(self):
        _, err = self.cli(args=["--date", "2026-12-21"], first=True)
        self.assertIn("new_closes.py", err)

    def test_first_example_checks_one_complete_consistent_row(self):
        packet = {**series(MONDAY), "from": "2026-12-23", "to": "2026-12-23",
                  "results": [dict(MONDAY, session_date="2026-12-23")]}
        def request(response, ok=False):
            return self.cli(reply(COVERAGE), response, args=[], start="2026-12-23", first=True, ok=ok)
        result, _ = request(reply(packet), True)
        self.assertIn("0120G0 2026-12-23 12.50 KRW 0 shares", result)
        request(reply(packet, 206))
        for patch in ({"count": True}, {"edition": "b"*64}, {"excluded": {"2026-12-23": "held"}},
                      {"results": [dict(packet["results"][0], reported_zero_volume=False)]}):
            request(reply({**packet, **patch}))
        for headers, match in (({"Retry-After": "18"}, "18 seconds"),
                               ({"X-KosMos-Daily-Rows-Remaining": "0"}, "midnight KST")):
            _, msg = request(HTTPError(ROOT, 429, TEST_KEY, headers, io.BytesIO(TEST_KEY.encode())))
            self.assertIn(match, msg)

    def test_first_close_distinguishes_no_row_and_exclusion(self):
        day = COVERAGE["last_session"]
        packet = {**series(), "from": day}
        for excluded, hint in (({}, "No row"), ({day: TEST_KEY}, "excluded")):
            _, err = self.cli(reply(COVERAGE), reply(dict(packet, excluded=excluded)),
                              first=True, start=day, args=[])
            self.assertIn(hint, err)
            self.assertIn("0120G0", err)
            self.assertIn(day, err)
            self.assertIn("Keep your previous date", err)

    def test_first_close_does_not_treat_malformed_data_as_missing(self):
        day = COVERAGE["last_session"]
        empty = {**series(), "from": day}
        for fields in ({"excluded": []}, {"excluded": None}, {"excluded": {"2026-12-21": "hold"}},
                       {"excluded": {day: True}}, {"excluded": {day: " "}}, {"count": False},
                       {"results": None}, {"from": "2026-12-21"}, {"currency": "USD"},
                       {"volume_unit": "lots"}, {"adjusted": False}, {"frequency": "month"},
                       {"count": 1, "results": [WEDNESDAY], "excluded": {day: "hold"}},
                       {"count": 2, "results": [WEDNESDAY, WEDNESDAY]}):
            with self.subTest(fields=fields):
                _, err = self.cli(reply(COVERAGE), reply({**empty, **fields}), first=True,
                                  start=day, args=[])
                self.assertIn("Check", err)
                self.assertNotIn("Keep your previous date", err)
                self.assertNotIn("No row", err)
                self.assertNotIn("excluded", err)

    def test_first_close_404_identifies_the_request_without_retrying(self):
        def missing():
            return HTTPError(ROOT, 404, TEST_KEY, {}, io.BytesIO(TEST_KEY.encode()))

        _, err = self.cli(missing(), first=True, args=[])
        self.assertIn("HTTP 404", err)
        self.assertIn("coverage", err)
        self.assertNotIn("0120G0", err)
        day = COVERAGE["last_session"]
        _, err = self.cli(reply(COVERAGE), missing(), first=True, start=day, args=[])
        for value in ("HTTP 404", "KOSMOS_SYMBOL", "0120G0", day, "recent"):
            self.assertIn(value, err)

    def one(self, *responses, code="0120G0", day="2026-12-21", ok=False):
        opts = ["--stock", code] + (["--date", day] if day else [])
        return self.cli(*responses, args=opts, ok=ok, symbol="000660",
                        one_code=code, one_day=day or "2026-12-23")

    def test_few_stocks_share_one_coverage_and_keep_input_order(self):
        codes = ["0120G0", "005930", "000660", "000001"]
        day = "2026-12-23"
        rows = [dict(WEDNESDAY, symbol=code, close=str(i)) for i, code in enumerate(codes, 1)]
        packets = [reply({**series(row), "from": day}) for row in rows]
        out, err = self.cli(reply(COVERAGE), *packets, args=["--stocks", *codes],
                            codes=codes, one_day=day, ok=True)
        self.assertFalse(err)
        self.assertEqual(out, "".join(f"Published session · adjusted {code} {day} {i} KRW 42 shares\n"
                                      for i, code in enumerate(codes, 1)))

    def test_few_stocks_accept_one_code_on_a_specific_day(self):
        day = "2026-12-21"
        packet = {**series(MONDAY), "from": day, "to": day}
        out, err = self.cli(reply(COVERAGE), reply(packet), args=["--stocks", "0120G0", "--date", day],
                            codes=["0120G0"], one_day=day, symbol="000660", ok=True)
        self.assertFalse(err)
        self.assertEqual(out, "Published session · adjusted 0120G0 2026-12-21 12.50 KRW 0 shares\n")

    def test_few_stocks_reject_bad_lists_before_coverage(self):
        for codes in ([], ["005930", "000660", "005930"], ["005930", "0120g0"], ["660"],
                      ["００５９３０"], ["000001", "000002", "000003", "000004", "000005"]):
            with self.subTest(codes=codes):
                self.cli(args=["--stocks", *codes])

    def test_few_stocks_reject_conflicting_options_before_coverage(self):
        date = ["--date", "2026-12-21"]
        for extra in (["--market"], ["--stock", "000660"], ["--stocks", "000660"],
                      ["--symbols-file", "-"], ["--symbols", "000660"], ["--since", "2026-12-18"],
                      ["--show-available"], ["--if-changed", "last.kosmos"], date + date,
                      ["--date", "2026-02-29"]):
            with self.subTest(extra=extra), patch("sys.stdin", io.StringIO("000660\n")):
                self.cli(args=["--stocks", "005930", *extra])

    def test_few_stocks_stop_at_coverage_for_out_of_range_date(self):
        for day in ("2026-12-17", "2026-12-24"):
            with self.subTest(day=day):
                self.cli(reply(COVERAGE), args=["--stocks", "005930", "000660", "--date", day])

    def test_few_stocks_stop_on_second_failure_without_partial_output(self):
        codes = ["005930", "0120G0", "000660"]
        day = "2026-12-21"
        first = {**series(dict(MONDAY, symbol=codes[0])), "from": day, "to": day}
        second = {**series(MONDAY), "from": day, "to": day}
        for fault in (reply(dict(second, count=0, results=[])), reply(dict(second, edition="b"*64)),
                      reply(dict(second, results=[WEDNESDAY])), reply(first),
                      reply(dict(second, count=0, results=[], excluded={day: "unavailable"})),
                      IncompleteRead(b"", 1), TimeoutError(), HTTPError(ROOT, 401, TEST_KEY, {}, None),
                      HTTPError(ROOT, 429, TEST_KEY, {"Retry-After": "37"}, None)):
            with self.subTest(fault=fault):
                _, err = self.cli(reply(COVERAGE), reply(first), fault, codes=codes[:2], one_day=day,
                                  args=["--stocks", *codes, "--date", day])
                self.assertIn(f"Stopped at stock 2 for {day}", err)
                self.assertIn("Verified 1 of 3.", err)
                self.assertIn("All rows returned by the API still count.", err)
                self.assertNotIn("still count (", err)
                if isinstance(fault, HTTPError) and fault.code == 429:
                    self.assertIn("429", err)
                    self.assertIn("37", err)

    def test_point_lookup_preserves_code_and_requested_day(self):
        for sym, day, row in (("0120G0", "2026-12-21", MONDAY), ("005930", None, WEDNESDAY)):
            stamp = row["session_date"]
            packet = {**series(dict(row, symbol=sym)), "from": stamp, "to": stamp}
            out, err = self.one(reply(COVERAGE), reply(packet), code=sym, day=day, ok=True)
            self.assertFalse(err)
            self.assertEqual(out, f"Published session · adjusted {sym} {stamp} {row['close']} KRW {row['volume']} shares\n")

    def test_point_lookup_never_silently_substitutes_another_observation(self):
        packet = {**series(MONDAY), "from": "2026-12-21", "to": "2026-12-21"}
        for change in ({"to": "2026-12-23"}, {"from": "2026-12-18"}, {"edition": "f"*64},
                       {"frequency": "week"}, {"count": True}, {"volume_unit": "lots"},
                       {"adjusted": False}, {"results": [WEDNESDAY]}, {"count": 2, "results": [MONDAY, MONDAY]},
                       {"excluded": {"2026-12-21": "held"}}, {"results": [dict(MONDAY, symbol="000660")]},
                       {"results": [dict(MONDAY, reported_zero_volume=False)]}):
            with self.subTest(change=change):
                self.one(reply(COVERAGE), reply({**packet, **change}))
        for excluded, word in (({}, "no row"), ({"2026-12-21": "held"}, "excluded")):
            _, err = self.one(reply(COVERAGE), reply(dict(packet, results=[], count=0, excluded=excluded)))
            self.assertIn(word, err.lower())
            self.assertIn("2026-12-21", err)
        self.one(reply(COVERAGE), day="2026-12-24")
        self.one(reply(COVERAGE), day="2026-12-17")

    def test_point_opts_checked_before_the_first_request(self):
        stock = ["--stock", "005930"]
        date = ["--date", "2026-12-21"]
        for args in [stock+date+date, stock+stock, stock+["--since", "2026-12-18"],
                     stock+["--symbols", "000660"], stock+["--market"], ["--market"]+date,
                     ["--since", "2026-12-18"]+date, stock+["--date", "2026-02-29"],
                     ["--stock", "0120g0"], ["--stock", "660"], date]:
            with self.subTest(args=args):
                self.cli(args=args)

    def test_row_budget_is_distinct_from_rate_and_never_retries(self):
        for remaining in ("1", "0", "-1", "3 days", TEST_KEY, "8" * 40):
            e = HTTPError(ROOT, 429, TEST_KEY, {"Retry-After": "1",
                "X-KosMos-Daily-Rows-Remaining": remaining}, io.BytesIO(TEST_KEY.encode()))
            _, err = self.market(reply(COVERAGE), e, args=("2026-12-21", "--symbols", "0120G0", "005930"), day="2026-12-21")
            self.assertIn("429", err)
            self.assertTrue(e.closed)
            if remaining in ("1", "0"):
                self.assertIn("midnight KST", err)
                self.assertIn(remaining + " daily", err)
                self.assertEqual("--stock 0120G0 --date 2026-12-21" in err, remaining == "1")
            else:
                self.assertNotIn("midnight", err)
                self.assertNotIn("--stock", err)
        _, err = self.cli(reply(COVERAGE), HTTPError(ROOT, 429, TEST_KEY,
                          {"X-KosMos-Daily-Rows-Remaining": "2"}, None))
        self.assertIn("2 daily", err)
        self.assertIn("previous date", err.lower())
        _, err = self.one(reply(COVERAGE), HTTPError(ROOT, 429, TEST_KEY,
                          {"Retry-After": "18"}, None))
        self.assertIn("18 seconds", err)
        self.assertNotIn("midnight", err)

    def test_offline_list_previews_single_stock_or_whole_market_without_key(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "관심 종목.txt")
            opts = ["--symbols-file", str(path)]
            path.write_bytes(b"\xef\xbb\xbf0120G0\r\n")
            out, err = self.cli(args=opts, ok=True, key="")
            self.assertIn("python3 -I new_closes.py --stock 0120G0", out)
            self.assertNotIn("--market", out)
            self.assertFalse(err)
            path.write_bytes(b"005930\r\n000660\r\n0120G0")
            out, _ = self.cli(args=opts, ok=True, key="")
            self.assertIn("3 codes", out)
            self.assertIn("all returned rows", out)
            self.assertNotIn(folder, out)

    def test_list_flags_prior_conversion_and_duplicate_line_numbers_before_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "watchlist.txt")
            opts = ["--symbols-file", str(path)]
            path.write_bytes(b"5930\n005930\n000660\n0120G0\n0127E0\n005930.KQ\n005930\n")
            for flags in [opts, ["--market", *opts]]:
                _, error = self.cli(args=flags)
                self.assertIn("line 1", error)
                self.assertIn("line 6", error)
                self.assertIn("line 7", error)
                self.assertIn("line 2", error)
                self.assertNotIn("005930.KQ", error)
            path.write_bytes(b"005930\n000660\n0120G0\n0127E0\n")
            out, _ = self.market(reply(COVERAGE), reply(self.session()), args=opts, ok=True)
            self.assertEqual([row.split()[0] for row in out.splitlines()[2:]],
                             ["005930", "000660", "0120G0", "0127E0"])
            self.assertTrue(out.endswith("0127E0 no row\n"))

    def test_file_filters_the_same_session_locally_in_input_order(self):
        day = "2026-12-21"
        codes = ["0120G0", "000001", "005930", "000660", "000002", "000003"]
        def run(*args):
            return self.market(reply(COVERAGE), reply(self.session(day)), args=(day, *args), day=day, ok=True)
        expected = run("--symbols", *codes)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "list.txt")
            data = ("\r\n".join(codes) + "\r\n").encode("utf-8-sig")
            path.write_bytes(data)
            self.assertEqual(expected, run("--symbols-file", str(path)))
            self.assertEqual(path.read_bytes(), data)
            with patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(data))):
                self.assertEqual(expected, run("--symbols-file", "-"))

    def test_bad_file_or_conflicting_options_never_fall_back_to_market(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "list.txt")
            opts = ["--symbols-file", str(path)]
            self.market(args=opts)
            self.market(args=("--symbols-file", folder))
            for value in [b"", b"\n", b"\xff\xfe", b"=1+2", b"000660,005930", b"123456\t000660",
                          b"000660\n\n005930", b"SYMBOL\n000660", b"0120g0", b" 005930", b"0"*4096]:
                path.write_bytes(value)
                self.market(args=opts)
            path.write_bytes(b"005930\n000660")
            for flags in [opts+opts, ["--market", *opts, *opts], ["--stock", "005930", *opts],
                          ["--market", *opts, "--symbols", "000660"], ["--since", "2026-12-18", *opts],
                          ["--date", "2026-12-23", *opts], []]:
                self.cli(args=flags)

    def test_file_matches_the_workbook_boundary(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "list.txt")
            codes = [f"{n:06d}" for n in range(1, 101)]
            path.write_bytes(("\r\n".join(codes)+"\r\n").encode("utf-8-sig"))
            opts = ["--symbols-file", str(path)]
            out, _ = self.cli(args=opts, ok=True, key="")
            self.assertIn("100 codes", out)
            path.write_bytes(("\n".join(codes+["000101"])).encode())
            _, err = self.market(args=opts)
            self.assertIn("100", err)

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

    def test_unchanged_market_skips_rows_only_after_a_verified_download(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = Path(folder) / "daily.kosmos"
            opts = ["--if-changed", str(marker), "--symbols", "005930", "0120G0"]
            normal, _ = self.market(reply(COVERAGE), reply(self.session()), args=opts[2:], ok=True)
            first, _ = self.market(reply(COVERAGE), reply(self.session()), args=opts, ok=True)
            self.assertEqual(first, normal)
            record = marker.read_bytes()
            for text in [TEST_KEY, "005930", "0120G0", "10.00", str(folder)]:
                self.assertNotIn(text.encode(), record)
            stdout, note = self.market(reply(COVERAGE), args=opts, ok=True)
            self.assertEqual(stdout, "")
            self.assertIn("2026-12-23", note)
            self.assertIn("unchanged", note)
            self.assertEqual(record, marker.read_bytes())
            # The normal command always fetches the whole session, even after an unchanged run.
            result, _ = self.market(reply(COVERAGE), reply(self.session()), args=opts[2:], ok=True)
            self.assertEqual(result, normal)
            # Input method is immaterial. The ordered selection matters.
            file = Path(folder) / "watchlist.txt"
            file.write_bytes(b"005930\r\n0120G0\r\n")
            file_args = [*opts[:2], "--symbols-file", str(file)]
            self.market(reply(COVERAGE), args=file_args, ok=True)
            file.write_bytes(b"0120G0\n005930\n")
            out, _ = self.market(reply(COVERAGE), reply(self.session()), args=file_args, ok=True)
            self.assertEqual(out.splitlines()[2:], normal.splitlines()[2:][::-1])
            self.assertNotEqual(record, marker.read_bytes())

    def test_correction_new_session_and_rollback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "check.kosmos"
            opts = ["--if-changed", str(path), "--symbols", "005930"]
            self.market(reply(COVERAGE), reply(self.session()), args=opts, ok=True)
            original = path.read_bytes()
            corrected = dict(COVERAGE, edition="b"*64)
            data = dict(self.session(), edition=corrected["edition"])
            data["results"][0]["close"] = "12.99"
            out, _ = self.market(reply(corrected), reply(data), args=opts, ok=True)
            self.assertIn("12.99 KRW", out)
            self.assertNotEqual(path.read_bytes(), original)
            new_day = "2026-12-24"
            next_range = dict(corrected, last_session=new_day, to_available=new_day, session_count=5)
            latest = dict(self.session(new_day), edition=corrected["edition"])
            out, _ = self.market(reply(next_range), reply(latest), day=new_day, args=opts, ok=True)
            self.assertIn(new_day, out)
            saved = path.read_bytes()
            _, err = self.market(reply(corrected), args=opts)
            self.assertIn("earlier", err)
            self.assertEqual(saved, path.read_bytes())
            self.market(reply(next_range), args=opts, ok=True)

    def test_failed_refresh_keeps_previous_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "latest.kosmos"
            flags = ["--if-changed", str(path)]
            self.market(reply(COVERAGE), reply(self.session()), args=flags, ok=True)
            old = path.read_bytes()
            corrected = dict(COVERAGE, edition="b"*64)
            for responses in [
                [reply(corrected), reply(self.session())],
                [reply(corrected), reply(dict(self.session(), edition="b"*64, count=19))],
                [reply(corrected), IncompleteRead(TEST_KEY.encode())],
                [HTTPError(ROOT, 403, TEST_KEY, {}, None)],
                [reply(corrected), HTTPError(ROOT, 429, TEST_KEY, {"Retry-After": "20"}, None)],
            ]:
                self.market(*responses, args=flags)
                self.assertEqual(old, path.read_bytes())
                self.assertEqual(list(path.parent.iterdir()), [path])
            self.market(reply(corrected), reply(dict(self.session(), edition="b"*64)), args=flags, ok=True)
            self.assertNotEqual(old, path.read_bytes())

    def test_marker_must_be_explicit_and_separate(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "today.kosmos"
            flags = ["--if-changed", str(p)]
            for args in [[], ["--market", "2026-12-23"], ["--stock", "005930"], ["--since", "2026-12-18"],
                         ["--market", *flags]]:
                self.cli(args=[*args, *flags])
            self.market(args=["--if-changed", str(p.with_suffix(".txt"))])
            self.assertFalse(p.exists())
            for data in [b"", b"005930\n", TEST_KEY.encode(), b"A"*500]:
                p.write_bytes(data)
                self.market(args=flags)
                self.assertEqual(data, p.read_bytes())
            p.unlink()
            try:
                p.symlink_to("missing.kosmos")
            except (NotImplementedError, OSError):
                return
            self.market(args=flags)
            self.assertTrue(p.is_symlink())
            self.assertFalse(p.exists())

    def test_refresh_keeps_auth_network_and_request_limit_messages(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "daily.kosmos"
            flags = ["--if-changed", str(path)]
            for issue, clue in ((HTTPError(ROOT, 403, TEST_KEY, {}, None), "HTTP 403"),
                                (HTTPError(ROOT, 429, TEST_KEY, {"Retry-After": "60"}, None), "60 seconds"),
                                (TimeoutError(TEST_KEY), "service status")):
                _, warning = self.market(issue, args=flags)
                self.assertIn(clue, warning)
                self.assertFalse(path.exists())
            _, warning = self.market(reply(COVERAGE), HTTPError(ROOT, 403, TEST_KEY, {}, None), args=flags)
            self.assertIn("HTTP 403", warning)
            self.assertFalse(path.exists())

    def test_partial_range_requires_opt_in_and_never_reports_success(self):
        packet = dict(series(MONDAY, WEDNESDAY), excluded={"2026-12-22": "reason not for display"})
        args = ["--since", "2026-12-18", "--show-available"]
        _, error = self.cli(reply(COVERAGE), reply(packet))
        self.assertIn("2026-12-22", error)
        self.assertIn("--show-available", error)
        self.assertNotIn("reason not for display", error)
        expected, _ = self.cli(reply(COVERAGE), reply(series(MONDAY, WEDNESDAY)), ok=True)
        out, warning = self.cli(reply(COVERAGE), reply(packet), args=args, partial=True)
        self.assertEqual(out, expected)
        self.assertIn("2026-12-22", warning)
        self.assertIn("Keep your previous date", warning)
        self.assertNotIn("reason not for display", warning)
        restored, _ = self.cli(reply(COVERAGE), reply(series(MONDAY, WEDNESDAY)), args=args, ok=True)
        self.assertEqual(restored, expected)

    def test_never_show_bad_data_despite_opt_in(self):
        flags = ["--since", "2026-12-18", "--show-available"]
        packet = series(MONDAY, WEDNESDAY)
        for invalid in (["2026-12-22"], {"2026-12-21": "duplicate"}, {"2026-12-18": "earlier"},
                        {"2026-12-24": "later"}, {"2026-12-22": " "}, {"2026-12-22": 123},
                        {"2026-22-12": "invalid"}):
            self.cli(reply(COVERAGE), reply(dict(packet, excluded=invalid)), args=flags)
        missing = {"2026-12-22": "held"}
        for packet in (series(MONDAY, dict(WEDNESDAY, symbol="000660")),
                       series(MONDAY, dict(WEDNESDAY, close="-3")), series()):
            self.cli(reply(COVERAGE), reply(dict(packet, excluded=missing)), args=flags)
        for args in (["--market"], ["--stock", "005930"], [], flags):
            self.cli(args=[*args, "--show-available"])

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

    def test_key_help_does_not_send_or_echo_a_watchlist(self):
        for args in (["--stock", "0120G0"], ["--market", "--symbols", "000660", "0120G0"],
                     ["--since", "2026-12-18"]):
            _, msg = self.cli(args=args, key="")
            self.assertIn("KOSMOS_API_KEY", msg)
            self.assertIn("Stocks Basic", msg)
            for lang in ("", "/ko"):
                base = "https://kos-mos.kr" + lang
                self.assertIn(base + "/signup?view=keys", msg)
                self.assertTrue(any(s.startswith(base + "/developers") and s.endswith("#code-checker")
                                    for s in msg.split()))
            for value in ("000660", "0120G0", "2026-12-18"):
                self.assertNotIn(value, msg)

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
