"""Exercise the CLI and KosMos client with only HTTP replaced."""
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.client import IncompleteRead
from unittest.mock import patch
from urllib.error import HTTPError

import reconcile_issuers


def directory(code, market="KOSPI"):
    return {
        "attribution": {"name": "KosMos", "url": "https://kos-mos.kr",
                        "citation": "KosMos (https://kos-mos.kr)"},
        "source_url": "https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do",
        "filing_period": "2026 Q3",
        "archive_published_on": "2026-12-03",
        "total": 1,
        "results": [{"code": code, "name": "테스트", "market": market,
                     "period_end": "2026-09-30", "profile_url": "https://kos-mos.kr/quote/" + code}],
    }


def missing(code):
    return dict(directory(code), results=[], total=0)


class ReconcileTests(unittest.TestCase):
    def invoke(self, args, replies, *, stdin="", exit_code=0):
        endpoints, sent = [], []

        def transport(request, timeout):
            self.assertEqual(request.full_url, "https://kos-mos.kr/mcp/issuers")
            self.assertFalse(request.has_header("Authorization"))
            packet = json.loads(request.data)
            method = packet["method"]
            endpoints.append(method)
            response = {"jsonrpc": "2.0", "id": packet.get("id")}
            if method == "initialize":
                response["result"] = {"protocolVersion": "2025-11-25"}
            elif method == "tools/call":
                params = packet["params"]
                code = params["arguments"]["code"]
                self.assertEqual(params, {"name": "get_korean_issuer", "arguments": {"code": code}})
                sent.append(code)
                self.assertIn(code, replies)
                data = replies[code]
                if isinstance(data, Exception):
                    raise data
                response["result"] = {"structuredContent": data}
            else:
                self.assertEqual(method, "notifications/initialized")
            reply = io.BytesIO(json.dumps(response).encode())
            reply.status = 202 if method == "notifications/initialized" else 200
            return reply

        output, errors = io.StringIO(), io.StringIO()
        with patch("sys.argv", ["reconcile_issuers.py", *args]), patch("sys.stdin", io.StringIO(stdin)), \
                patch.dict("os.environ", {"KOSMOS_API_KEY": "never-send"}), \
                patch("urllib.request.OpenerDirector.open", side_effect=transport), \
                redirect_stdout(output), redirect_stderr(errors):
            self.assertEqual(reconcile_issuers.main(), exit_code)
        self.assertEqual(sent, list(replies))
        self.assertEqual(endpoints, ["initialize", "notifications/initialized", "tools/call"] * len(sent))
        for token in ("never-send", "private-text"):
            self.assertNotIn(token, output.getvalue() + errors.getvalue())
        if not output.getvalue():
            self.assertTrue(errors.getvalue())
            return None
        self.assertFalse(errors.getvalue())
        return json.loads(output.getvalue())

    def test_public_example(self):
        args = ["005930.KS", "000660.KQ", "005930", "0120G0", "99999Z", "5930"]
        replies = {"005930": directory("005930"), "000660": directory("000660"),
                   "0120G0": directory("0120G0"), "99999Z": missing("99999Z")}
        data = self.invoke(args, replies)
        self.assertEqual(data, self.invoke(["-"], replies, stdin="\n".join(args)))
        self.assertEqual(data["summary"], dict(match=3, market_mismatch=1, not_in_edition=1,
                                               invalid=1, unavailable=0, edition_changed=0, duplicates=1))
        rows = data["rows"]
        self.assertEqual([r["row"] for r in rows], [1, 2, 3, 4, 5, 6])
        self.assertEqual([r["code"] for r in rows], ["005930", "000660", "005930", "0120G0", "99999Z", None])
        self.assertEqual(rows[1]["claimed_market"], "KOSDAQ")
        self.assertEqual(rows[1]["filing_market"], "KOSPI")
        self.assertEqual(rows[2]["duplicate_of"], 1)
        self.assertIsNone(rows[2]["claimed_market"])
        self.assertEqual(rows[3]["period_end"], "2026-09-30")
        self.assertEqual(rows[3]["profile_url"], "https://kos-mos.kr/quote/0120G0")
        self.assertEqual(data["archive_published_on"], "2026-12-03")
        self.assertEqual(data["source_url"], replies["005930"]["source_url"])
        self.assertEqual(data["attribution"], replies["005930"]["attribution"])

    def test_one_lookup_different_suffixes_and_invalid_lines(self):
        data = self.invoke(["-"], {"0120G0": directory("0120G0")},
                           stdin="\n0120g0.kq\n0120G0.KS\n0120G0\n００５９３０\n005930.KS\n"
                                 "private-text\n005930,111111\n000660\tKQ\n")
        self.assertEqual([r["status"] for r in data["rows"]],
                         ["invalid", "market_mismatch", "match", "match"] + ["invalid"] * 5)
        self.assertEqual([r["duplicate_of"] for r in data["rows"]][1:4], [None, 2, 2])
        self.assertEqual(data["summary"]["duplicates"], 2)

    def test_public_column_with_bom_and_outer_whitespace(self):
        report = self.invoke(["-"], {"005930": directory("005930")},
                             stdin="\ufeff 005930.ks\t\r\n\t005930 \n005 930\n\ufeff005930\n\u3000005930\n")
        self.assertEqual([r["status"] for r in report["rows"]], ["match", "match", "invalid", "invalid", "invalid"])
        self.assertEqual(report["rows"][1]["duplicate_of"], 1)

    def test_failed_lookup_does_not_lose_good_rows(self):
        data = self.invoke(["005930", "0120G0", "0120G0", "247540.KQ"],
                           {"005930": directory("005930"), "0120G0": IncompleteRead(b"private-text"),
                            "247540": directory("247540", "KOSDAQ")}, exit_code=2)
        self.assertEqual([r["status"] for r in data["rows"]], ["match", "unavailable", "unavailable", "match"])
        self.assertEqual(data["rows"][2]["duplicate_of"], 2)
        self.assertFalse(data["rate_limited"])

    def test_rate_limit_stops_new_queries_and_allows_manual_resume(self):
        error = HTTPError("https://kos-mos.kr/mcp/issuers", 429, "private-text", {}, io.BytesIO())
        data = self.invoke(["005930", "000660", "0120G0", "005930.KQ", "0120G0"],
                           {"005930": directory("005930"), "000660": error}, exit_code=2)
        self.assertTrue(data["rate_limited"])
        self.assertEqual([r["status"] for r in data["rows"]],
                         ["match", "unavailable", "unavailable", "market_mismatch", "unavailable"])
        resumed = self.invoke(["000660", "0120G0"], {"000660": directory("000660"), "0120G0": directory("0120G0")})
        self.assertEqual(resumed["summary"]["match"], 2)

    def test_different_edition_cannot_contribute_missing_or_matched_rows(self):
        replies = {"005930": directory("005930"),
                   "000660": dict(directory("000660"), archive_published_on="2026-12-04"),
                   "99999Z": dict(missing("99999Z"), filing_period="2026 Q2")}
        report = self.invoke(list(replies), replies, exit_code=2)
        self.assertEqual(report["filing_period"], "2026 Q3")
        self.assertEqual(report["archive_published_on"], "2026-12-03")
        self.assertEqual([r["status"] for r in report["rows"]], ["match", "edition_changed", "edition_changed"])
        self.assertIsNone(report["rows"][1]["name"])

    def test_malformed_data_is_never_absence(self):
        invalid = [dict(missing("005930"), source_url="https://example.invalid/private-text"),
                   dict(missing("005930"), total=False), dict(missing("005930"), attribution=None),
                   dict(missing("005930"), archive_published_on="2026-02-30"),
                   dict(missing("005930"), filing_period="invalid"), directory("000660"),
                   directory("005930", "other"), dict(directory("005930"), total=0), {}]
        for data in invalid:
            with self.subTest(data=data):
                report = self.invoke(["005930"], {"005930": data}, exit_code=2)
                self.assertEqual(report["rows"][0]["status"], "unavailable")
                self.assertIsNone(report["filing_period"])
                self.assertIsNone(report["attribution"])
                self.assertIsNone(report["source_url"])

    def test_bad_usage_and_individually_invalid_rows(self):
        for args in ([], ["-"], ["-", "005930"], ["--private-text", "005930"]):
            self.assertIsNone(self.invoke(args, {}, exit_code=2))
        data = self.invoke(["5930", "private-text", "005930.SS"], {})
        self.assertEqual(data["summary"]["invalid"], 3)
        self.assertIsNone(data["filing_period"])
        self.assertIsNone(data["attribution"])
        self.assertIsNone(data["source_url"])


if __name__ == "__main__":
    unittest.main()
