import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from kosmos_stocks import Client, KosMosError


def statement(code):
    return dict(code=code, period_end="2026-09-30", basis="consolidated", balance_check="matched")


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.client = Client(api_key="test-value")

    def test_no_key_to_sample_and_mcp(self):
        with patch.object(self.client._http, "open", side_effect=OSError) as http:
            for fn in (self.client.sample, lambda: self.client.issuer("005930")):
                with self.assertRaises(KosMosError):
                    fn()
                self.assertFalse(http.call_args.args[0].has_header("Authorization"))
                self.assertNotIn("test-value", http.call_args.args[0].full_url)

    def test_refusal_and_rate_limit(self):
        for status in (401, 403, 410, 429):
            error = HTTPError("https://kos-mos.kr", status, "test-value", {"Retry-After":"15"}, io.BytesIO())
            with patch.object(self.client._http,"open",side_effect=error) as http:
                with self.assertRaises(KosMosError) as raised:
                    self.client.fundamentals("005930", "000660")
                self.assertEqual(raised.exception.status, status)
                self.assertEqual(raised.exception.retry_after, "15")
                self.assertNotIn("test-value", str(raised.exception))
                self.assertEqual(http.call_count, 1)
                req = http.call_args.args[0]
                self.assertEqual(req.get_header("Authorization"), "Bearer test-value")
                self.assertEqual(req.full_url, "https://kos-mos.kr/api/v1/research/fundamentals?symbols=005930,000660")

    def test_local_validation(self):
        for v in ("5930", 5930, "005930?a", "A/B123"):
            with self.assertRaises(ValueError):
                self.client.snapshot(v)
        with self.assertRaises(KosMosError):
            Client(api_key="").filings("000660")
        with self.assertRaises(ValueError):
            self.client.daily("005930", "2026-06-05", "2026-06-04")

    def test_up_to_twenty_companies_in_one_request(self):
        codes = ["0120G0", "000660"] + [f"{i:06d}" for i in range(18)]
        for n in (1, 10, 11, 20):
            rows = [statement(c) for c in codes[1:n]]
            payload = dict(results=rows, total=n-1, count=n-1, next_cursor=None,
                           outside_directory=[codes[0]])
            reply = io.BytesIO(json.dumps(payload).encode())
            reply.status = 200
            with patch.object(self.client._http, "open", return_value=reply) as http:
                self.assertEqual(self.client.fundamentals(*codes[:n]), payload)
                http.assert_called_once()
                req = http.call_args.args[0]
                url = "https://kos-mos.kr/api/v1/research/fundamentals?symbols=" + ",".join(codes[:n])
                self.assertEqual(req.full_url, url + (f"&limit={n}" if n > 10 else ""))

    def test_reject_bad_lists_without_sending(self):
        with patch.object(self.client._http, "open") as http:
            for codes in ([], ["000660"]*2, ["0120g0"], [f"{i:06d}" for i in range(21)]):
                with self.assertRaises(ValueError):
                    self.client.fundamentals(*codes)
            http.assert_not_called()

    def test_reject_incomplete_financial_fields(self):
        for field in ("period_end", "basis", "balance_check"):
            row = statement("005930")
            del row[field]
            packet = dict(results=[row], total=1, count=1, next_cursor=None, outside_directory=[])
            reply = io.BytesIO(json.dumps(packet).encode())
            reply.status = 200
            with patch.object(self.client._http, "open", return_value=reply) as http:
                with self.assertRaises(KosMosError):
                    self.client.fundamentals("005930")
                http.assert_called_once()

    def test_no_silent_partial_results(self):
        packet = dict(results=[statement("000660")], total=1, count=1, next_cursor=None,
                      outside_directory=["0120G0"])
        for changed in ({"count": True}, {"total": 2}, {"next_cursor": "more"}, {"results": [None]},
                        {"results": [{"code": "005930"}]}, {"outside_directory": []},
                        {"outside_directory": ["000660", "0120G0"]}):
            reply = io.BytesIO(json.dumps({**packet, **changed}).encode())
            reply.status = 200
            with patch.object(self.client._http, "open", return_value=reply) as http:
                with self.assertRaises(KosMosError):
                    self.client.fundamentals("000660", "0120G0")
                http.assert_called_once()

    def test_partial_http_status_is_not_success(self):
        packet = dict(results=[statement("000660")], total=1, count=1,
                      next_cursor=None, outside_directory=[])
        reply = io.BytesIO(json.dumps(packet).encode())
        reply.status = 206
        with patch.object(self.client._http, "open", return_value=reply) as http:
            with self.assertRaises(KosMosError):
                self.client.fundamentals("000660")
            http.assert_called_once()
