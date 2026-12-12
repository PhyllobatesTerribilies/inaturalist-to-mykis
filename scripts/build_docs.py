# -*- coding: utf-8 -*-
"""
Exportiert docs/documentation.md als eigenständige HTML-Datei.

Wird von build_exe.bat automatisch ausgeführt, geht aber auch einzeln:

    python scripts/build_docs.py

Alle Bilder werden in die HTML-Datei eingebettet, damit sie auch auf anderen
Rechnern sichtbar sind. Version und Datum im Kopf kommen aus src/version.py.
"""

from __future__ import annotations

import base64
import html
import mimetypes
import re
import runpy
import sys
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "documentation.md"
TARGET = ROOT / "docs" / "documentation.html"
VERSION_FILE = ROOT / "src" / "version.py"

STYLE = """
:root { color-scheme: light; }
body { margin: 0; background: #fff; color: #1f2933;
  font: 16px/1.6 "Segoe UI", system-ui, -apple-system, Arial, sans-serif; }
main { max-width: 960px; margin: 0 auto; padding: 32px 24px 64px; }
h1, h2, h3, h4, h5, h6 { line-height: 1.25; margin: 1.6em 0 .6em; }
h1 { font-size: 2em; margin-top: 0; }
h2 { font-size: 1.5em; padding-bottom: .3em; border-bottom: 1px solid #d5dbe1; }
h3 { font-size: 1.2em; }
h4, h5, h6 { font-size: 1em; }
a { color: #1a5fb4; }
img { max-width: 100%; height: auto; }
hr { border: 0; border-top: 1px solid #d5dbe1; margin: 2em 0; }
code { font: .88em Consolas, "Courier New", monospace; background: #f1f4f6;
  padding: .15em .35em; border-radius: 4px; overflow-wrap: anywhere; }
pre { background: #f1f4f6; padding: 12px 16px; border-radius: 6px; overflow-x: auto; }
pre code { padding: 0; background: none; overflow-wrap: normal; }
blockquote { margin: 1em 0; padding: .1em 1em; border-left: 4px solid #b9c4ce;
  background: #f8fafb; }
.table { overflow-x: auto; margin: 1em 0; }
table { border-collapse: collapse; }
th, td { border: 1px solid #d5dbe1; padding: 6px 12px; text-align: left;
  vertical-align: top; }
th { background: #f1f4f6; }
@media print { main { max-width: none; padding: 0; }
  pre, img, tr { break-inside: avoid; } }
"""


def slugify(text: str) -> str:
    """Sprungmarke wie auf GitHub: "4.4 Fundort Zuordnung" → "44-fundort-zuordnung"."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def embed_image(src: str, base_dir: Path) -> str | None:
    """Bilddatei als data-URI (None, wenn es sie nicht gibt)."""
    path = base_dir / unquote(src)  # absolute Pfade ersetzen base_dir
    if not path.is_file():
        return None
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def render(markdown: str, base_dir: Path) -> tuple[str, list[str]]:
    """
    Wandelt Markdown in eine vollständige HTML-Seite um.

    Returns:
        (HTML, Liste der nicht gefundenen Bilder)
    """
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = md.parse(markdown)
    missing: list[str] = []
    used_slugs: dict[str, int] = {}
    title = "Dokumentation"

    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            text = "".join(
                t.content
                for t in tokens[i + 1].children or []
                if t.type in ("text", "code_inline")
            )
            if token.tag == "h1":
                title = text
            slug = slugify(text)
            count = used_slugs.get(slug, 0)
            used_slugs[slug] = count + 1
            token.attrSet("id", f"{slug}-{count}" if count else slug)
        for child in token.children or []:
            src = str(child.attrGet("src") or "") if child.type == "image" else ""
            if src and not src.startswith(("http:", "https:")):
                data_uri = embed_image(src, base_dir)
                if data_uri is None:
                    missing.append(unquote(src))
                else:
                    child.attrSet("src", data_uri)

    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="table"><table>')
    body = body.replace("</table>", "</table></div>")
    page = (
        '<!DOCTYPE html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html.escape(title)}</title>\n<style>{STYLE}</style>\n</head>\n"
        f"<body>\n<main>\n{body}</main>\n</body>\n</html>\n"
    )
    return page, missing


def set_version(markdown: str, version: str, date: str) -> str:
    """Trägt Version und Datum in den Kopf der Dokumentation ein."""
    markdown = re.sub(
        r"(?m)^(\*\*Version:\*\*) \S+", rf"\g<1> {version}", markdown, count=1
    )
    return re.sub(r"(?m)^(\*\*Datum:\*\*) \S+", rf"\g<1> {date}", markdown, count=1)


def main() -> None:
    version = runpy.run_path(str(VERSION_FILE))
    markdown = set_version(
        SOURCE.read_text(encoding="utf-8"), version["__version__"], version["__date__"]
    )
    page, missing = render(markdown, SOURCE.parent)
    TARGET.write_text(page, encoding="utf-8", newline="\n")
    print(f"{TARGET} (v{version['__version__']}, {len(page) / 1e6:.1f} MB)")
    for src in missing:
        print(f"WARNUNG: Bild nicht gefunden: {src}", file=sys.stderr)


if __name__ == "__main__":
    main()
