# -*- coding: utf-8 -*-
"""Unit-Tests für den HTML-Export der Dokumentation."""

from __future__ import annotations

import re

from scripts.build_docs import ROOT, SOURCE, render, set_version, slugify


def test_slugify_wie_github():
    assert slugify("4.4 Fundort Zuordnung") == "44-fundort-zuordnung"


def test_render_bettet_bilder_ein_und_meldet_fehlende(tmp_path):
    (tmp_path / "mein bild.png").write_bytes(b"abc")
    page, missing = render(
        "# Titel\n\n## 1. Start\n\n![](mein%20bild.png)\n\n![](fehlt.png)\n", tmp_path
    )
    assert "<title>Titel</title>" in page
    assert '<h2 id="1-start">' in page
    assert 'src="data:image/png;base64,YWJj"' in page
    assert missing == ["fehlt.png"]


def test_set_version():
    text = "**Version:** 0.1.0  \n**Datum:** 2026-01-01\n"
    assert (
        set_version(text, "1.2.3", "2026-12-12")
        == "**Version:** 1.2.3  \n**Datum:** 2026-12-12\n"
    )


def test_interne_links_der_doku_haben_ein_ziel():
    text = SOURCE.read_text(encoding="utf-8")
    page, _ = render(text, ROOT / "docs")
    for anchor in re.findall(r"\]\(#([^)]+)\)", text):
        assert f'id="{anchor}"' in page
