import io
import json
import unittest
from http.client import IncompleteRead
from unittest.mock import patch
from urllib.error import HTTPError

from kosmos_stocks import Client, KosMosError


CODE = "0120G0"
DAY = "2026-12-24"
META = dict(source_edition="recent", edition="c"*64, adjusted=True, currency="KRW",
            timezone="Asia/Seoul", frequency="day", volume_unit="shares",
            from_available="2026-12-21", to_available="2026-12-25")
COVERAGE = dict(META, first_session="2026-12-21", last_session=DAY, session_count=4)
ROW = dict(session_date=DAY, symbol=CODE, close="12.10", volume="0", reported_zero_volume=True)
BARS = dict(META, **{"from": DAY, "to": DAY}, results=[ROW], count=1, excluded={})


def reply(body, status=200):
    result = io.BytesIO(json.dumps(body).encode())
    result.status = status
    return result


def error(code, retry=None):
    headers = {} if retry is None else {"Retry-After": retry}
    return HTTPError("https://kos-mos.kr", code, "private", headers, io.BytesIO(b"private"))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.c = Client(api_key="private")
        p = patch.object(self.c._http, "open")
        self.http = p.start()
        self.addCleanup(p.stop)

    def test_latest_uses_published_session_not_window_end(self):
        self.http.side_effect = [reply(COVERAGE), reply(BARS)]
        self.assertEqual(self.c.latest_close(CODE), ROW)
        self.assertEqual([call.args[0].full_url for call in self.http.call_args_list], [
            "https://kos-mos.kr/api/v1/daily/coverage?edition=recent",
            f"https://kos-mos.kr/api/v1/daily/stocks/{CODE}?edition=recent&from={DAY}&to={DAY}"])
        for call in self.http.call_args_list:
            self.assertEqual(call.args[0].get_header("Authorization"), "Bearer private")

    def test_bad_symbol_never_spends_coverage_request(self):
        with self.assertRaises(ValueError):
            self.c.latest_close(5930)
        self.http.assert_not_called()

    def test_no_second_request_on_unusable_coverage(self):
        for changes in (dict(session_count=True), dict(session_count=0), dict(edition=""),
                        dict(first_session="2026-12-25"), dict(last_session="2026-02-29"),
                        dict(last_session="2026-12-29"), dict(session_count=6),
                        dict(adjusted=False), dict(source_edition="traded"), dict(timezone="UTC")):
            with self.subTest(changes=changes):
                self.http.reset_mock()
                self.http.side_effect = [reply({**COVERAGE, **changes})]
                with self.assertRaises(KosMosError):
                    self.c.latest_close(CODE)
                self.http.assert_called_once()

    def test_missing_and_excluded_rows_are_distinct(self):
        for excluded, hint in (({}, "No row"), ({DAY: "held"}, "excluded")):
            empty = dict(BARS, excluded=excluded, count=0, results=[])
            self.http.side_effect = [reply(empty), reply(COVERAGE), reply(empty)]
            self.assertEqual(self.c.daily(CODE, DAY, DAY), empty)
            with self.assertRaisesRegex(KosMosError, hint):
                self.c.latest_close(CODE)
        self.assertEqual(self.http.call_count, 6)

    def test_rollover_then_manual_recovery(self):
        self.http.side_effect = [reply(COVERAGE), reply(dict(BARS, edition="a"*64)),
                                 reply(COVERAGE), reply(BARS)]
        with self.assertRaisesRegex(KosMosError, "Edition changed"):
            self.c.latest_close(CODE)
        self.assertEqual(self.http.call_count, 2)
        self.assertEqual(self.c.latest_close(CODE), ROW)
        self.assertEqual(self.http.call_count, 4)

    def test_daily_fails_closed(self):
        for changes in (dict(count=True), dict(currency="USD"), dict(source_edition="traded"),
                        dict(to="2026-12-23"), dict(excluded={DAY:"held"}),
                        dict(results=[None]), dict(results=[dict(ROW, symbol="005930")]),
                        dict(results=[dict(ROW, close="NaN")]), dict(results=[dict(ROW, close=True)]),
                        dict(results=[dict(ROW, volume="-1")]), dict(results=[dict(ROW, reported_zero_volume=False)]),
                        dict(results=[dict(ROW, session_date="2026-12-23")]), dict(results=[ROW, ROW], count=2)):
            with self.subTest(changes=changes):
                self.http.side_effect = [reply({**BARS, **changes})]
                with self.assertRaises(KosMosError):
                    self.c.daily(CODE, DAY, DAY)

    def test_specific_hints_and_explicit_recovery(self):
        self.http.side_effect = [error(422), error(404), reply(COVERAGE), reply(BARS)]
        for status, hint in [(422, r"daily_coverage\(\)"), (404, "stock code")]:
            with self.assertRaisesRegex(KosMosError, hint) as err:
                self.c.daily(CODE, DAY, DAY)
            self.assertEqual(err.exception.status, status)
        self.assertEqual(self.http.call_count, 2)
        self.assertEqual(self.c.daily_coverage()["last_session"], DAY)
        self.assertEqual(self.c.daily(CODE, DAY, DAY), BARS)

    def test_partial_and_broken_transport(self):
        for fn, body in [(self.c.daily_coverage, COVERAGE),
                         (lambda: self.c.daily(CODE, DAY, DAY), BARS),
                         (lambda: self.c.fundamentals(CODE), {})]:
            self.http.side_effect = [reply(body, 206), IncompleteRead(b"private")]
            for _ in range(2):
                with self.assertRaises(KosMosError) as err:
                    fn()
                self.assertNotIn("private", str(err.exception))
        self.assertEqual(self.http.call_count, 6)

    def test_bad_retry_hint_does_not_leak(self):
        for value, expected in (("private", None), ("0", None), ("20", "20")):
            self.http.side_effect = [error(429, value)]
            with self.assertRaises(KosMosError) as err:
                self.c.latest_close(CODE)
            self.assertEqual(err.exception.retry_after, expected)
        self.assertEqual(self.http.call_count, 3)
