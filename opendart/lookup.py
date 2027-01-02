"""Look up exact identifiers in a local OpenDART directory. Python 3.9+.

    python3 lookup.py CORPCODE.xml --stock 005930 000660 --corp 00126380
    python3 lookup.py corpCode.zip --name 삼성전자 "SK hynix Inc."

Read only a trusted download. No network requests or XML extraction to disk.
"""
import argparse
import json
import re
import sys
import zipfile
import zlib
from pathlib import Path
from xml.etree.ElementTree import ParseError, XMLParser


def digits(value):
    if not re.fullmatch(r"[0-9]{8}", value):
        raise ValueError("Expected eight digits for corp_code.")
    return value


def ticker(value):
    if not re.fullmatch(r"[0-9A-Z]{6}", value):
        raise ValueError("Expected six uppercase letters or digits for stock_code.")
    return value


def name(value):
    if not value.strip():
        raise ValueError("Expected a company name.")
    return value.strip()


class Directory:
    """Keep only requested rows. Do not assume a name identifies one company."""

    def __init__(self, queries):
        self.hits = {query: [] for query in queries}
        self.stack = []
        self.count = 0

    def doctype(self, *args):
        raise ValueError("Doctype declarations are not supported.")

    def start(self, tag, attributes):
        level = len(self.stack)
        if level == 0:
            if tag != "result":
                raise ValueError("Expected an OpenDART result.")
        elif level == 1:
            if tag != "list":
                raise ValueError("Expected directory rows. Check for an API error.")
            self.row = {}
        elif level == 2 and tag not in self.row:
            self.parts = []
        else:
            raise ValueError("Nested or duplicate directory field.")
        self.stack.append(tag)

    def data(self, text):
        if len(self.stack) == 3:
            self.parts.append(text)
        elif text.strip():
            raise ValueError("Unexpected directory text.")

    def end(self, tag):
        self.stack.pop()
        if len(self.stack) == 2:
            self.row[tag] = "".join(self.parts).strip()
        elif len(self.stack) == 1:
            row = self.row
            if not {"corp_code", "corp_name", "stock_code", "modify_date"} <= row.keys():
                raise ValueError("Missing directory field.")
            corp = digits(row["corp_code"])
            stock = ticker(row["stock_code"]) if row["stock_code"] else None
            title = name(row["corp_name"])
            changed = row["modify_date"]
            if not re.fullmatch(r"[0-9]{8}", changed):
                raise ValueError("Unexpected modify_date.")
            keys = {("corp", corp), ("stock", stock), ("name", title),
                    ("name", row.get("corp_eng_name"))}
            for key in keys:
                if key in self.hits:
                    self.hits[key].append(dict(corp_code=corp, corp_name=title,
                                               stock_code=stock, modify_date=changed))
            self.count += 1

    def close(self):
        if not self.count:
            raise ValueError("No company rows found.")
        return self.hits


def lookup(path, queries):
    """Each query is ('stock' | 'corp' | 'name', exact_text)."""
    queries = list(queries)
    for kind, value in queries:
        if kind not in ("stock", "corp", "name"):
            raise ValueError("Unknown lookup field.")
        {"corp": digits, "stock": ticker, "name": name}[kind](value)

    parser = XMLParser(target=Directory(queries))

    def read(stream):
        for block in iter(lambda: stream.read(65536), b""):
            parser.feed(block)
        return parser.close()

    with Path(path).open("rb") as source:
        if zipfile.is_zipfile(source):
            source.seek(0)
            with zipfile.ZipFile(source) as archive:
                files = [item for item in archive.infolist() if not item.is_dir()]
                if len(files) != 1 or not files[0].filename.lower().endswith(".xml"):
                    raise ValueError("Expected a ZIP containing one XML file.")
                with archive.open(files[0]) as stream:
                    hits = read(stream)
        else:
            source.seek(0)
            hits = read(source)

    output = []
    for kind, value in queries:
        rows = hits[kind, value]
        status = "not_found" if not rows else "unique" if len(rows) == 1 else "ambiguous"
        output.append(dict(field=kind, query=value, status=status, matches=rows))
    return output


def main():
    cli = argparse.ArgumentParser(description="OpenDART local company lookup")
    cli.add_argument("directory", help="Your OpenDART XML or ZIP file")
    for kind, check in [("stock", ticker), ("corp", digits), ("name", name)]:
        cli.add_argument("--" + kind, nargs="+", action="extend", type=check, default=[])
    args = cli.parse_args()
    queries = [(k, v) for k in ("stock", "corp", "name") for v in getattr(args, k)]
    if not queries:
        cli.error("Supply --stock, --corp or --name.")
    try:
        results = lookup(args.directory, queries)
    except (OSError, ParseError, ValueError, RuntimeError, EOFError, LookupError,
            zipfile.BadZipFile, zlib.error) as exc:
        cli.error("Check your OpenDART XML or ZIP file. " + type(exc).__name__)
    sys.stdout.buffer.write((json.dumps(results, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
