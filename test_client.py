import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from kosmos_stocks import Client, KosMosError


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
