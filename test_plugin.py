"""Offline checks for the files distributed to editor users."""
import base64
import json
import re
import unittest
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parent
URL = "https://kos-mos.kr/mcp/issuers"
PLUGIN = ROOT / "plugins/kosmos-korean-issuers"
SKILL = Path("skills/reconcile-korean-issuers")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class PluginDistributionTests(unittest.TestCase):
    def test_installed_skill_matches_standalone_workflow(self):
        market = load(ROOT / ".claude-plugin/marketplace.json")
        entry, = (p for p in market["plugins"] if p["name"] == PLUGIN.name)
        self.assertEqual(entry["source"], "./plugins/" + PLUGIN.name)
        manifest = load(PLUGIN / ".claude-plugin/plugin.json")
        self.assertEqual(manifest["name"], PLUGIN.name)
        self.assertEqual(manifest["mcpServers"], {"kosmos-issuers": {"type": "http", "url": URL}})
        for name in ("SKILL.md", "agents/openai.yaml", "references/rows.md"):
            copy = PLUGIN / SKILL / name
            with self.subTest(path=name):
                self.assertTrue(copy.is_file())
                self.assertIn(PLUGIN.resolve(), copy.resolve().parents)
                self.assertEqual(copy.read_bytes(), (ROOT / SKILL / name).read_bytes())

    def test_both_user_guides_reference_the_right_package(self):
        target = "kosmos-korean-issuers@kosmos-data"
        self.assertEqual(load(ROOT / ".claude-plugin/marketplace.json")["name"], "kosmos-data")
        for folder in (ROOT, PLUGIN):
            text = (folder / "README.md").read_text(encoding="utf-8")
            self.assertIn("/plugin marketplace add KosMosData/kosmos-korean-stocks-examples", text)
            self.assertIn("/plugin install " + target, text)
            self.assertIn(URL, text)
        self.assertIn("codex plugin add " + target, (PLUGIN / "README.md").read_text(encoding="utf-8"))
        self.assertIn("(plugins/kosmos-korean-issuers/README.md)", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_copilot_and_gemini_setup(self):
        home = (ROOT / "README.md").read_text(encoding="utf-8")
        guide = (PLUGIN / "README.md").read_text(encoding="utf-8")
        route = "plugins/kosmos-korean-issuers/README.md"
        self.assertTrue(any("GitHub Copilot CLI" in line and route in line
                            for line in home.splitlines()))
        market = load(ROOT / ".claude-plugin/marketplace.json")
        spec = PLUGIN.name + "@" + market["name"]
        source = "KosMosData/kosmos-korean-stocks-examples"
        commands = [
            "copilot plugin marketplace add " + source,
            "copilot plugin install " + spec,
            "copilot mcp get kosmos-issuers",
            "copilot skill list",
            "copilot plugin marketplace update " + market["name"],
            "copilot plugin update " + spec,
            "gemini extensions install https://github.com/" + source + ".git --ref main",
            "gemini extensions list",
            "gemini mcp list",
        ]
        for command in commands:
            with self.subTest(command=command):
                self.assertIn(command, guide.splitlines())
        server = load(ROOT / "gemini-extension.json")["mcpServers"]["kosmos-issuers"]
        self.assertEqual(server["url"], URL)
        self.assertEqual(set(server["includeTools"]), {"get_korean_issuer", "search_korean_issuers"})
        for prefix in ("", "/ko"):
            self.assertIn("https://kos-mos.kr" + prefix +
                          "/developers?utm_source=kosmos_github&utm_campaign=stock_starter#try-issuer", guide)

    def test_editor_links_match_manual_configuration_without_secrets(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        name = "kosmos-korean-stocks"
        vs, = re.findall(r"\(https://vscode\.dev/redirect\?([^)]*)\)", text)
        redirect, = parse_qs(vs, strict_parsing=True)["url"]
        scheme, sep, query = redirect.partition("?")
        self.assertEqual((scheme, sep), ("vscode:mcp/install", "?"))
        config = json.loads(unquote(query))
        self.assertEqual(config, {"name": name, "type": "http", "url": URL})
        self.assertEqual(config.pop("name"), name)
        self.assertEqual(load(ROOT / "mcp-vscode.json"), {"servers": {name: config}})
        cursor, = re.findall(r"\((https://cursor\.com/install-mcp\?[^)]*)\)", text)
        params = parse_qs(urlsplit(cursor).query, strict_parsing=True)
        self.assertEqual(set(params), {"name", "config"})
        self.assertEqual(params["name"], [name])
        value, = params["config"]
        config = json.loads(base64.b64decode(value, validate=True))
        self.assertEqual(config, {"url": URL})
        self.assertEqual(load(ROOT / "mcp-cursor.json"), {"mcpServers": {name: config}})


if __name__ == "__main__":
    unittest.main()
