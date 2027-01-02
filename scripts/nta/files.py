"""Turns the files NTA publishes (PDF, saved web page, text, CSV, JSON) into text or rows."""

import csv
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

TABLES = {".csv", ".tsv", ".json"}


class UnreadableFile(ValueError):
    pass


def read_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _pdf_text(path)
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    if suffix in (".html", ".htm"):
        raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
        raw = re.sub(r"(?i)</t[dh]>", "   ", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</(tr|p|div|li|h\d)>", "\n", raw)
        return html.unescape(re.sub(r"<[^>]+>", "", raw))
    if suffix in (".txt", ".md"):
        return raw
    raise UnreadableFile(f"{path.name}: use a PDF, HTML, TXT, CSV, TSV or JSON file")


def _pdf_text(path: Path) -> str:
    """Keeps the columns of a key apart: poppler's layout mode, or pypdf's when poppler isn't installed."""
    if shutil.which("pdftotext"):
        done = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True)
        if done.returncode:
            raise UnreadableFile(f"{path.name}: {done.stderr.decode(errors='replace').strip()}")
        text = done.stdout.decode("utf-8", errors="replace")
    else:
        try:
            import pypdf
        except ImportError:
            raise UnreadableFile("reading a PDF needs poppler's pdftotext, or: pip install -r requirements-dev.txt") from None
        text = "\n".join(page.extract_text(extraction_mode="layout") for page in pypdf.PdfReader(path).pages)
    if not text.strip():
        raise UnreadableFile(f"{path.name}: has no text layer (it is a scan), so it needs OCR first")
    return text


def read_rows(path: Path) -> list[tuple[int, dict[str, object]]]:
    """(line number, row) pairs, with header names reduced to lower-case words."""
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as e:
            raise UnreadableFile(f"{path.name}: not valid JSON, line {e.lineno}: {e.msg}") from None
        if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
            raise UnreadableFile(f"{path.name}: must hold a list of questions")
        return [(n, {_header(k): v for k, v in row.items()}) for n, row in enumerate(data, 1)]
    text = path.read_text(encoding="utf-8-sig")
    first = text.split("\n", 1)[0]
    delimiter = max(",\t;", key=first.count)
    lines = csv.reader(text.splitlines(keepends=True), delimiter=delimiter)
    headers = [_header(h) for h in next(lines, [])]
    rows = []
    for cells in lines:
        if any(c.strip() for c in cells):
            row: dict[str, object] = {h: c.strip() for h, c in zip(headers, cells)}
            if len(cells) != len(headers):
                row["#cells"] = f"{len(cells)} cells where the header has {len(headers)}"
            rows.append((lines.line_num, row))
    return rows


def _header(name: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", name.lower()))


def pick(row: dict[str, object], *names: str) -> str:
    for name in names:
        value = row.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""
