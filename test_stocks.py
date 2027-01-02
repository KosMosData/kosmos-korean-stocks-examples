"""Offline CLI checks. Replace only HTTP responses."""
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from urllib.request import OpenerDirector

import stocks


def reply(data, status=200):
    stream = io.BytesIO(json.dumps(data).encode())
    stream.status = status
    return stream


def company(code="000660"):
    return dict(name="SK하이닉스", english_name="SK hynix", market="KOSPI",
                code=code, period_end="2026-09-30", profile_url="https://kos-mos.kr/quote/" + code)


def directory(*rows):
    return dict(results=list(rows), total=len(rows), source="KosMos · FSS OpenDART",
                source_url="https://opendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do",
                attribution=dict(url="https://kos-mos.kr", citation="KosMos (https://kos-mos.kr)"))


class StocksTest(unittest.TestCase):
    def cli(self, data, *args, ok=True):
        replies = [reply(dict(jsonrpc="2.0", id=1, result=dict(protocolVersion=stocks.VERSION))),
                   reply(None, 202),
                   reply(dict(jsonrpc="2.0", id=2, result=dict(structuredContent=data)))]
        out, err = io.StringIO(), io.StringIO()
        with patch.object(OpenerDirector, "open", side_effect=replies) as http, \
                patch.dict(os.environ, KOSMOS_API_KEY="test-value"), \
                patch.object(sys, "argv", ["stocks.py", *args]), \
                redirect_stdout(out), redirect_stderr(err):
            if ok:
                stocks.main()
            else:
                with self.assertRaises((ValueError, SystemExit)):
                    stocks.main()
        calls = []
        for call in http.call_args_list:
            req = call.args[0]
            self.assertEqual(req.full_url, "https://kos-mos.kr/mcp/issuers")
            self.assertFalse(req.has_header("Authorization"))
            self.assertNotIn(b"test-value", req.data)
            calls.append(json.loads(req.data))
        if data is None:
            self.assertEqual(calls, [])
        else:
            self.assertEqual([c["method"] for c in calls],
                             ["initialize", "notifications/initialized", "tools/call"])
            self.params = calls[-1]["params"]
        self.assertNotIn("test-value", out.getvalue() + err.getvalue())
        return out.getvalue()

    def test_name_and_market(self):
        for name in ("SK hynix", "SK하이닉스"):
            text = self.cli(directory(company()), "search", name, "--market", "KOSPI")
            self.assertEqual(self.params, dict(name="search_korean_issuers",
                                               arguments=dict(query=name, market="KOSPI")))
            for part in ("000660", "SK하이닉스", "KOSPI", "2026-09-30", "https://kos-mos.kr/quote/000660",
                         "trial-en-issuer-000660", "trial-ko-issuer-000660", directory()["source_url"]):
                self.assertIn(part, text)
            self.assertIn("python3 -I stocks.py profile 000660", text)
            self.assertEqual(text.count("KosMos (https://kos-mos.kr)"), 1)

    def test_market_suffix_and_korean_exchange_prefix(self):
        out = self.cli(directory(company()), "search", "KRX:000660.KS")
        self.assertIn("SK hynix", out)
        self.assertEqual(self.params["arguments"], {"query": "000660.KS"})
        self.assertFalse(self.cli(None, "search", "000660.KS", "--market", "KOSDAQ", ok=False))

    def test_exact_code(self):
        row = dict(company("0120G0"), name="삼양바이오팜", english_name=None)
        text = self.cli(directory(row), "issuer", "0120G0")
        self.assertEqual(self.params, dict(name="get_korean_issuer", arguments={"code": "0120G0"}))
        self.assertIn("trial-ko-issuer-0120G0", text)
        self.assertNotIn("005930", text)
        self.assertIn("python3 -I stocks.py profile 0120G0", text)

    def test_preview_documents_follow_only_a_unique_company(self):
        for task, query, code in [("search", "SK hynix", "000660"), ("issuer", "0120G0", "0120G0")]:
            text = self.cli(directory(company(code)), task, query)
            preview = [line.split()[-1] for line in text.splitlines() if "/docs/rest/issuer-overview" in line]
            self.assertEqual(preview, [
                f"https://kos-mos.kr{prefix}/docs/rest/issuer-overview?symbol={code}#request"
                for prefix in ("", "/ko")
            ])
            self.assertNotIn("SK hynix", " ".join(preview))
        for data in (directory(), directory(company("000660"), company("005930"))):
            self.assertNotIn("/docs/rest/issuer-overview", self.cli(data, "search", "Samsung"))

    def test_narrow_or_retry_without_selecting(self):
        for count in (0, 2, 35):
            rows = [dict(company(f"{i:06}"), name=f"Demo {i}") for i in range(min(count, 5))]
            text = self.cli(dict(directory(*rows), total=count), "search", "Demo")
            self.assertNotIn("signup", text)
            self.assertNotIn("stocks.py profile", text)
            self.assertEqual(text.count("https://kos-mos.kr/quote/"), len(rows))
            self.assertIn("KosMos (https://kos-mos.kr)", text)
            if count > 5:
                self.assertIn(str(count), text)

    def test_invalid_results_do_not_send_users_to_another_company(self):
        good = directory(company())
        for invalid in ([], dict(good, total=5), dict(good, source_url="https://example.invalid"),
                        directory(dict(company(), period_end="2026-02-29")),
                        directory(dict(company(), profile_url="https://kos-mos.kr/quote/005930")),
                        directory(company("005930")), directory(company(), company())):
            self.assertFalse(self.cli(invalid, "issuer", "000660", ok=False))
        self.assertFalse(self.cli(good, "search", "SK hynix", "--market", "KOSDAQ", ok=False))
        self.assertFalse(self.cli(directory(company(), company()), "search", "SK", ok=False))

    def test_invalid_input_never_contacts_server(self):
        for name in ("", " ", "5930", "X" * 65, "a@example.invalid", "Bearer test-value"):
            self.assertFalse(self.cli(None, "search", name, ok=False))


class FirstRunTest(unittest.TestCase):
    def test_key_help_is_local_and_matches_the_command(self):
        for args, section in [
            (["profile", "0120G0"], "try-issuer"),
            (["filings", "--name", "ExampleCo"], "try-issuer"),
            (["compare", "000660", "0120G0"], "compare-filings"),
            (["snapshot", "0120G0"], "try-issuer"),
        ]:
            with patch.dict(os.environ, {}, clear=True), \
                    patch.object(sys, "argv", ["stocks.py", *args]), \
                    patch.object(OpenerDirector, "open") as http, \
                    redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit) as stop:
                stocks.main()
            http.assert_not_called()
            self.assertEqual(output.getvalue(), "")
            msg = str(stop.exception.code)
            self.assertIn("KOSMOS_API_KEY", msg)
            self.assertEqual("#compare-companies-and-read-dart-filings" in msg, args[0] != "snapshot")
            self.assertNotIn("ExampleCo", msg)
            self.assertNotIn("0120G0", msg)
            self.assertNotIn("000660", msg)
            for lang in ("", "/ko"):
                base = "https://kos-mos.kr" + lang
                self.assertIn(base + "/signup?view=keys", msg)
                guide = "/tutorials" if section == "compare-filings" else "/developers"
                self.assertTrue(any(s.startswith(base + guide) and s.endswith("#" + section)
                                    for s in msg.split()))
            self.assertEqual("Stocks Basic" in msg, args[0] != "snapshot")
            self.assertEqual("real-time" in msg, args[0] == "snapshot")


class ProfileTest(unittest.TestCase):
    """Public search stays public until the user explicitly requests a REST lookup."""

    def invoke(self, *codes, packet=None, key="local-test", status=200, ok=True):
        capture, errors = io.StringIO(), io.StringIO()
        with patch.object(OpenerDirector, "open", return_value=reply(packet, status)) as http, \
                patch.dict(os.environ, KOSMOS_API_KEY=key), \
                patch.object(sys, "argv", ["stocks.py", "profile", *codes]), \
                redirect_stdout(capture), redirect_stderr(errors):
            if ok:
                stocks.main()
            else:
                with self.assertRaises((SystemExit, ValueError, KeyError, TypeError)):
                    stocks.main()
        text = capture.getvalue()
        self.assertNotIn("local-test", text + errors.getvalue())
        if not ok:
            self.assertEqual(text, "")
        return http.call_args_list, text

    def packet(self, code):
        row = dict(company(code), industry_name="반도체 제조업", profile_url="/quote/" + code)
        if code == "0120G0":
            row.update(name="삼양바이오팜", industry_name="의약품 제조업", english_name=None)
        return dict(result=row, source_url=directory()["source_url"])

    def test_one_authenticated_request_keeps_selected_code(self):
        for code in ("000660", "0120G0"):
            calls, text = self.invoke(code, packet=self.packet(code))
            self.assertEqual(len(calls), 1)
            req = calls[0].args[0]
            self.assertEqual(req.get_method(), "GET")
            self.assertEqual(req.full_url, "https://kos-mos.kr/api/v1/reference/tickers/" + code)
            self.assertEqual(req.get_header("Authorization"), "Bearer local-test")
            name, industry = ("SK하이닉스", "반도체 제조업") if code == "000660" else ("삼양바이오팜", "의약품 제조업")
            for field in (code, name, "KOSPI", industry, "2026-09-30",
                          "https://kos-mos.kr/quote/" + code, directory()["source_url"]):
                self.assertIn(field, text)

    def test_requires_explicit_code_and_key(self):
        for args in ((), ("660",), ("005930.KS",), ("000660", "005930"), ("0120G0?",)):
            self.assertEqual(self.invoke(*args, ok=False)[0], [])
        self.assertEqual(self.invoke("000660", key="", ok=False)[0], [])

    def test_mismatched_or_incomplete_profile_is_not_success(self):
        packet = self.packet("000660")
        bad = [None, [], {}, dict(packet, result=None), dict(packet, source_url="https://example.invalid")]
        for field, value in (("code", "005930"), ("period_end", "2026-02-29"),
                             ("profile_url", "/quote/005930"), ("name", "Invalid\nname"),
                             ("market", "OTHER"), ("industry_name", None)):
            bad.append(dict(packet, result={**packet["result"], field: value}))
        for data in bad:
            self.assertEqual(len(self.invoke("000660", packet=data, ok=False)[0]), 1)
        self.assertEqual(len(self.invoke("000660", packet=packet, status=202, ok=False)[0]), 1)

class CompareTests(unittest.TestCase):
    def invoke(self, codes, data, ok=True, status=200):
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {"KOSMOS_API_KEY": "test-value"}, clear=True), \
                patch.object(sys, "argv", ["stocks.py", "compare", *codes]), \
                patch.object(OpenerDirector, "open", return_value=reply(data, status)) as http, \
                redirect_stdout(out), redirect_stderr(err):
            if ok:
                stocks.main()
            else:
                with self.assertRaises((ValueError, SystemExit)):
                    stocks.main()
                self.assertEqual(out.getvalue(), "")
        self.assertNotIn("test-value", out.getvalue() + err.getvalue())
        self.notices = err.getvalue()
        return out.getvalue(), [call.args[0].full_url for call in http.call_args_list]

    def packet(self, codes):
        rows = [dict(code=c, name="Test", period_end="2026-09-30", basis="separate",
                     currency="KRW", total_assets="1234", balance_check="matched")
                for c in reversed(codes)]
        return dict(results=rows, count=len(rows), total=len(rows), outside_directory=[], next_cursor=None)

    def test_compare_separates_exchange_directory_from_balance_checks(self):
        codes = ["0120G0", "000660", "005930", "99999Z", "99998Z"]
        payload = self.packet(codes[:3])
        payload["outside_directory"] = codes[3:]
        expected, _ = self.invoke(codes, payload)
        items = [dict(code=c, status=t) for c, t in zip(codes, [
            "matched", "different", "filing_only", "listing_only", "unknown"])]
        payload["directory_check"] = dict(checked_on="2026-12-17", companies=items)
        table, calls = self.invoke(codes, payload)
        self.assertEqual(len(calls), 1)
        self.assertEqual(table, expected)
        self.assertEqual(table.count(" | matched"), 3)
        self.assertNotIn("0120G0", self.notices)
        for code, check in zip(codes[1:], items[1:]):
            self.assertIn(code + " " + check["status"], self.notices)
        self.assertIn("2026-12-17", self.notices)
        self.assertIn("name or market", self.notices)
        self.assertIn("회사명", self.notices)
        items[1]["status"] = "matched"
        self.invoke(codes, payload)
        self.assertNotIn("000660", self.notices)

    def test_unavailable_or_broken_directory_never_implies_a_match(self):
        codes = ["0120G0", "000660"]
        packet = self.packet(codes)
        expected, _ = self.invoke(codes, packet)
        companies = [dict(code=c, status="matched") for c in codes]
        for check in [
            dict(checked_on=None, companies=[dict(code=c, status="unverified") for c in codes]),
            dict(checked_on="2026-12-17", companies=companies[:1] * 2),
            dict(checked_on="invalid", companies=companies),
            dict(checked_on="2026-12-17", companies=[companies[0], dict(code=codes[1], status="unexpected")]),
        ]:
            actual, calls = self.invoke(codes, dict(packet, directory_check=check))
            self.assertEqual(len(calls), 1)
            self.assertEqual(actual, expected)
            self.assertIn("unverified", self.notices)
            self.assertNotIn("unexpected", self.notices)
        self.invoke(codes, dict(packet, directory_check=dict(checked_on="2026-12-17", companies=companies)))
        self.assertEqual(self.notices, "")

    def test_financial_edition_is_separate_from_the_statement_period(self):
        codes = ["0120G0", "005930"]
        packet = self.packet(codes)
        table, _ = self.invoke(codes, packet)
        for state in ("last_verified", "partial", "verified"):
            actual, calls = self.invoke(codes, dict(packet, refresh_state=state, published_on="2026-12-03"))
            self.assertEqual(len(calls), 1)
            self.assertEqual(actual, table)
            self.assertIn("2026-09-30", table)
            self.assertIn("2026-12-03", self.notices)
            self.assertIn("Financials", self.notices)
            self.assertIn("재무", self.notices)
            self.assertIn(state, self.notices)
            self.assertEqual("마지막 확인본" in self.notices, state == "last_verified")
            self.assertEqual("일부" in self.notices, state == "partial")
        self.invoke(codes, dict(packet, refresh_state="unexpected", published_on="bad\ndate"))
        self.assertIn("unconfirmed", self.notices)
        self.assertNotIn("unexpected", self.notices)
        self.assertNotIn("bad", self.notices)

    def test_default_and_watchlist(self):
        codes = ["0120G0", "000660"] + [f"{i:06d}" for i in range(18)]
        for selected in ([], codes[:1], codes[:10], codes[:11], codes):
            expected = selected or ["005930", "000660"]
            table, requests = self.invoke(selected, self.packet(expected))
            path = "https://kos-mos.kr/api/v1/research/fundamentals?symbols=" + ",".join(expected)
            self.assertEqual(requests, [path + (f"&limit={len(expected)}" if len(expected) > 10 else "")])
            self.assertEqual([r[:6] for r in table.splitlines()[1:]], expected)

    def test_missing_amount_and_unknown_issuer_are_distinct(self):
        packet = self.packet(["0120G0"])
        packet["results"][0].update(total_assets=None, balance_check="incomplete")
        packet["outside_directory"] = ["99999Z"]
        table, requests = self.invoke(["0120G0", "99999Z"], packet)
        self.assertIn("N/A | incomplete", table)
        self.assertIn("99999Z | Outside this edition", table)
        self.assertEqual(len(requests), 1)

    def test_stop_before_printing_bad_or_partial_data(self):
        codes = ["000660", "0120G0"]
        self.invoke(codes, self.packet(codes), False, status=206)
        for change in ({"balance_check": "invalid"}, {"total_assets": 0},
                       {"period_end": "2026-02-30"}, {"name": "broken\nrow"}):
            payload = self.packet(codes)
            payload["results"][0].update(change)
            self.invoke(codes, payload, False)
        packet = self.packet(codes)
        packet["results"][0].update(total_assets="0", balance_check="source_mismatch")
        self.assertIn("0 | source_mismatch", self.invoke(codes, packet)[0])

    def test_no_partial_table_or_accidental_fallback(self):
        for codes in (["660"], ["0120G0", "0120G0"], [f"{i:06d}" for i in range(21)]):
            self.assertEqual(self.invoke(codes, {}, False)[1], [])
        codes = ["0120G0", "000660"]
        for change in ({"next_cursor": "more"}, {"total": 3}, {"count": 1}, {"outside_directory": codes},
                       {"results": self.packet(["0120G0", "0120G0"])["results"]},
                       {"results": self.packet(["0120G0", "005930"])["results"]}):
            self.assertEqual(len(self.invoke(codes, {**self.packet(codes), **change}, False)[1]), 1)


    def test_incomplete_response_stops_without_printing_partial_or_sensitive_text(self):
        import runpy
        from http.client import IncompleteRead

        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {"KOSMOS_API_KEY": "test-value"}, clear=True), \
                patch.object(sys, "argv", ["stocks.py", "compare"]), \
                patch.object(OpenerDirector, "open", side_effect=IncompleteRead(b"private")) as http, \
                redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            runpy.run_path(stocks.__file__, run_name="__main__")
        http.assert_called_once()
        self.assertEqual(out.getvalue() + err.getvalue(), "")
        self.assertIn("incomplete", str(caught.exception.code).lower())
        for token in ("test-value", "private"):
            self.assertNotIn(token, str(caught.exception.code))


class FilingsTest(unittest.TestCase):
    def invoke(self, args, data, status=200, error=None):
        out = io.StringIO()
        with patch.object(OpenerDirector, "open", return_value=reply(data, status)) as http, \
                patch.dict(os.environ, KOSMOS_API_KEY="offline"), \
                patch.object(sys, "argv", ["stocks.py", "filings", *args]), \
                redirect_stdout(out), redirect_stderr(io.StringIO()):
            if error:
                with self.assertRaises(error):
                    stocks.main()
                self.assertEqual(out.getvalue(), "")
            else:
                stocks.main()
        if error is SystemExit:
            http.assert_not_called()
            return
        http.assert_called_once()
        req = http.call_args.args[0]
        self.assertEqual(req.get_header("Authorization"), "Bearer offline")
        self.assertTrue(req.full_url.startswith("https://kos-mos.kr/api/v1/filings/index?"))
        return out.getvalue(), req.full_url.split("?")[1]

    def page(self, *rows, pending=0):
        return dict(publication_day="2026-12-02", pending_ticker_companies=pending,
                    refresh_state="ticker_lookup_pending" if pending else "published",
                    results=rows, count=len(rows), total=len(rows), next_cursor=None)

    def row(self, code=None, source="pending_profile"):
        return dict(ticker=code, ticker_source=source, issuer_name="가상상장사",
                    report_name="공시", receipt_number="20261202000001",
                    filing_url="https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261202000001")

    def test_pending_then_verified(self):
        args = ["009220"]
        for state in ("ticker_lookup_pending", "last_verified"):
            page = dict(self.page(pending=1), refresh_state=state)
            output, query = self.invoke(args, page)
            self.assertEqual(query, "ticker=009220")
            self.assertIn("No confirmed ticker matches", output)
            self.assertIn("--name", output)
            self.assertNotIn("No matches on this publication day.", output)
            if state == "last_verified":
                self.assertIn("Last verified edition", output)
        found, _ = self.invoke(args, self.page(self.row("009220", "dart_company_profile")))
        self.assertIn("009220 20261202000001", found)
        self.assertNotIn("--name", found)
        self.assertIn("No matches on this publication day.", self.invoke(args, self.page())[0])

    def test_name_is_separate_and_not_proof_of_a_code(self):
        from urllib.parse import parse_qs
        args = ["--name", "가상 & 기업"]
        text, query = self.invoke(args, self.page(self.row(), pending=1))
        self.assertEqual(parse_qs(query), {"q": ["가상 & 기업"]})
        self.assertIn("report titles", text)
        self.assertIn("가상상장사 code pending", text)
        blank, _ = self.invoke(args, self.page(self.row(None, "dart_company_profile")))
        self.assertIn("no code listed", blank)
        self.assertNotIn("pending", blank)

    def test_keep_verified_rows_and_explain_pagination(self):
        row = self.row("005930", "quarterly_name_and_market")
        data = dict(self.page(row, pending=2), total=2, next_cursor="next")
        output, query = self.invoke([], data)
        self.assertEqual(query, "ticker=005930")
        self.assertIn("005930 20261202000001", output)
        self.assertIn("across both markets", output)
        self.assertIn("first page", output)

    def test_no_partial_answer_or_unintended_lookup(self):
        for args in (["005930", "--name", "삼성"], ["--name", ""], ["--name", "km_example"],
                     ["--name", "a@b"], ["--name", "가"*101], ["5930"]):
            self.invoke(args, {}, error=SystemExit)
        row = self.row("005930", "dart_company_profile")
        for change in (dict(ticker="000660"), dict(filing_url="https://example.org/"),
                       dict(report_name="broken\nline")):
            self.invoke([], self.page(row, dict(row, **change)), error=ValueError)
        self.invoke([], self.page(), 206, ValueError)
        self.invoke([], dict(self.page(), total=2), error=ValueError)
        self.invoke([], dict(self.page(), pending_ticker_companies=-1), error=ValueError)


if __name__ == "__main__":
    unittest.main()
