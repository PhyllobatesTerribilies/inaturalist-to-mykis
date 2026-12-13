# -*- coding: utf-8 -*-
"""Tests für Ziel-Datei, Anhänge-Modus und Einstellungen (ohne Fenster)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd
import pytest
import xlrd
import xlwt

import src.gui as gui
from src.config import AppConfig
from src.settings import ALLOWED_KEYS

EXPORT = Path(__file__).parent / "testdatein" / "TEST_iNaturalist.csv"


class FakeMessagebox:
    """Merkt sich die Dialoge und beantwortet Rückfragen mit ``answer``."""

    def __init__(self, answer: bool = True) -> None:
        self.answer = answer
        self.calls: list[tuple[str, str]] = []

    def askyesno(self, title: str, *_: Any, **__: Any) -> bool:
        self.calls.append(("askyesno", title))
        return self.answer

    def __getattr__(self, name: str) -> Any:
        return lambda title, *_, **__: self.calls.append((name, title))


class FakeVar:
    def __init__(self, value: Any) -> None:
        self.value = value

    def get(self) -> Any:
        return self.value


class FakeApp:
    """Nur das, was run_convert/_convert_worker von der App brauchen."""

    cfg = AppConfig()

    def __init__(self, logs: Path) -> None:
        self.logs = logs
        self.messages: list[str] = []
        self.started: list[tuple[Any, ...]] = []

    def log(self, msg: str) -> None:
        self.messages.append(msg)

    def _run_on_main(self, func: Any) -> Any:
        return func()

    def _logs_dir(self) -> Path:
        return self.logs

    _confirm_inat_references = gui.App._confirm_inat_references
    _reference_hints = staticmethod(gui.App._reference_hints)

    def _convert_worker(self, *args: Any) -> None:
        self.started.append(args)


@pytest.fixture
def box(monkeypatch: pytest.MonkeyPatch) -> FakeMessagebox:
    fake = FakeMessagebox()
    monkeypatch.setattr(gui, "messagebox", fake)
    return fake


def _export(tmp_path: Path, rows: int = 1, **columns: Any) -> Path:
    df = pd.read_csv(EXPORT, dtype=str).head(rows)
    for name, value in columns.items():
        df[name] = value
    path = tmp_path / "export.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    return path


def _convert(
    tmp_path: Path, inp: Path, out: Path, append: bool = False, **kw
) -> list[str]:
    app = FakeApp(tmp_path)
    gui.App._convert_worker(app, inp, out, append, **kw)  # type: ignore
    return app.messages


# ==============================================================================
# Ziel-Datei darf nicht unbemerkt ersetzt werden
# ==============================================================================


@pytest.mark.parametrize("append", [False, True])
def test_alles_gefiltert_laesst_ziel_datei_unveraendert(tmp_path, box, append):
    out = tmp_path / "gesamt.xls"
    out.write_bytes(b"Bestand")
    inp = _export(tmp_path, 2, **{"field:mykis-erfassung": "Ja"})
    _convert(tmp_path, inp, out, append)
    assert out.read_bytes() == b"Bestand"
    assert box.calls == [("showwarning", "Nichts zu konvertieren")]


def _run_convert(tmp_path, out: Path, append: bool) -> list[tuple[Any, ...]]:
    app: Any = FakeApp(tmp_path)
    app.var_input = FakeVar("export.csv")
    app.var_output = FakeVar(str(out))
    app.var_enable_append = FakeVar(append)
    app.var_ref = app.var_name_ref = FakeVar("")
    app.var_use_login_as_erfasser = app.var_filter_obscured = FakeVar(False)
    app.var_ort_from_gemeinde = FakeVar(False)
    gui.App.run_convert(app)
    return app.started


@pytest.fixture
def direct_thread(monkeypatch: pytest.MonkeyPatch) -> None:
    class DirectThread:
        def __init__(self, target: Any, args: Any, daemon: bool) -> None:
            self.run = lambda: target(*args)

        def start(self) -> None:
            self.run()

    monkeypatch.setattr(gui.threading, "Thread", DirectThread)


@pytest.mark.parametrize(
    "exists, append, answer, fragt, startet",
    [
        (True, False, False, True, False),  # Nein → nichts passiert
        (True, False, True, True, True),  # Ja → überschreiben
        (True, True, False, False, True),  # Anhängen fragt nicht
        (False, False, False, False, True),  # neue Datei fragt nicht
    ],
)
def test_rueckfrage_vor_dem_ueberschreiben(
    tmp_path, box, direct_thread, exists, append, answer, fragt, startet
):
    out = tmp_path / "ziel.xls"
    if exists:
        out.write_bytes(b"Bestand")
    box.answer = answer
    started = _run_convert(tmp_path, out, append)
    assert bool(box.calls) is fragt
    assert bool(started) is startet


def test_anhaenge_modus_wird_gemerkt():
    # Ziel-Datei und Haken gehören zusammen (sonst Überschreiben nach Neustart)
    assert {"output", "enable_append"} <= ALLOWED_KEYS


# ==============================================================================
# Anhängen lässt die alten Zeilen unverändert
# ==============================================================================


def _existing_rows() -> dict[str, list[Any]]:
    columns = pd.read_excel(AppConfig().resolve_template_path(), nrows=0).columns
    values = {
        "BASIS_datum1": datetime(2021, 5, 1),
        "beleg_nr": "00123",
        "art_bemerkung": "NA",
        "MTB": 5142.23,
        "ostwert2": "12,7708",
        "art_nr": 11234,
    }
    return {c: [values.get(c, "")] for c in columns}


def test_anhaengen_xls_erhaelt_zelltypen(tmp_path, box):
    out = tmp_path / "mykdaten.xls"
    rows = _existing_rows()
    book = xlwt.Workbook()
    sheet = book.add_sheet("Sheet1")
    date_style = xlwt.easyxf(num_format_str="DD.MM.YYYY")
    for col, (name, (value,)) in enumerate(rows.items()):
        sheet.write(0, col, name)
        if isinstance(value, datetime):
            sheet.write(1, col, value, date_style)
        elif value != "":
            sheet.write(1, col, value)
    book.save(str(out))

    _convert(tmp_path, _export(tmp_path), out, append=True)

    assert box.calls == [("showinfo", "Fertig")]
    result = xlrd.open_workbook(str(out), formatting_info=True)
    ws = result.sheet_by_index(0)
    assert ws.nrows == 3
    cell = {ws.cell_value(0, c): ws.cell(1, c) for c in range(ws.ncols)}
    assert cell["beleg_nr"].value == "00123"
    assert cell["art_bemerkung"].value == "NA"
    assert cell["ostwert2"].value == "12,7708"
    assert cell["MTB"].value == pytest.approx(5142.23)
    assert cell["art_nr"].value == 11234
    assert cell["BASIS_datum1"].ctype == xlrd.XL_CELL_DATE
    assert xlrd.xldate_as_datetime(
        cell["BASIS_datum1"].value, result.datemode
    ) == datetime(2021, 5, 1)


def test_anhaengen_xlsx_erhaelt_zelltypen(tmp_path, box):
    out = tmp_path / "mykdaten.xlsx"
    pd.DataFrame(_existing_rows()).to_excel(out, index=False)
    _convert(tmp_path, _export(tmp_path), out, append=True)

    ws = openpyxl.load_workbook(out).active
    cell = {ws.cell(1, c).value: ws.cell(2, c).value for c in range(1, 58)}
    assert ws.max_row == 3
    assert cell["beleg_nr"] == "00123"
    assert cell["art_bemerkung"] == "NA"
    assert cell["art_nr"] == 11234
    assert cell["BASIS_datum1"] == datetime(2021, 5, 1)


def test_anhaengen_csv_laesst_alte_zeilen_zeichengleich(tmp_path, box):
    out = tmp_path / "mykdaten.csv"
    rows = _existing_rows() | {"BASIS_datum1": ["01.05.2021"]}
    pd.DataFrame(rows).to_csv(out, sep=";", index=False, encoding="utf-8-sig")
    before = out.read_text(encoding="utf-8-sig").splitlines()
    _convert(tmp_path, _export(tmp_path), out, append=True)
    after = out.read_text(encoding="utf-8-sig").splitlines()
    assert after[:2] == before
    assert len(after) == 3


# ==============================================================================
# Referenzliste mit Zahlen in Textfeldern
# ==============================================================================


def test_referenz_mit_zahl_als_ortslage(tmp_path, box):
    ref = tmp_path / "ref.xlsx"
    pd.DataFrame(
        {
            "mtb": [3647.23, 1000.11],
            "ostwert2": [13.6, 13.6],
            "nordwert2": [52.3, 52.3],
            "BASIS_ort": ["Zeuthen", "X"],
            "BASIS_ortslage": [113, "Y"],
        }
    ).to_excel(ref, index=False)
    out = tmp_path / "ziel.xlsx"
    _convert(tmp_path, _export(tmp_path), out, ref=ref)
    assert box.calls == [("showinfo", "Fertig")]
    row = pd.read_excel(out, dtype=str).iloc[0]
    assert (row["BASIS_ort"], row["BASIS_ortslage"]) == ("Zeuthen", "113")


# ==============================================================================
# Warnung bei iNaturalist-Einträgen in der Referenzliste
# ==============================================================================

INAT_DIALOG = ("askyesno", "iNaturalist-Einträge in der Fundort-Referenzliste")


def _referenz(tmp_path: Path, ortslage: str) -> Path:
    ref = tmp_path / "ref.xlsx"
    pd.DataFrame(
        {
            "mtb": [3647.23, 1000.11],
            "ostwert2": [13.6, 13.6],
            "nordwert2": [52.3, 52.3],
            "BASIS_ort": ["Brandenburg", "X"],
            "BASIS_ortslage": [ortslage, None],
        }
    ).to_excel(ref, index=False)
    return ref


def test_inat_eintraege_nein_bricht_ab(tmp_path, box):
    out = tmp_path / "ziel.xls"
    out.write_bytes(b"Bestand")
    box.answer = False
    messages = _convert(
        tmp_path, _export(tmp_path), out, ref=_referenz(tmp_path, " inaturalist ")
    )
    assert box.calls == [INAT_DIALOG]
    assert out.read_bytes() == b"Bestand"
    # Die Liste für die Überarbeitung entsteht auch bei Abbruch
    (liste,) = tmp_path.glob("*_fundortliste_pruefen.csv")
    rows = pd.read_csv(liste, sep=";", dtype=str)
    assert rows[
        ["Zeile", "BASIS_ort", "Vorschlag_BASIS_ort", "MTB"]
    ].values.tolist() == [["2", "Brandenburg", "Königs Wusterhausen", "3647,23"]]
    assert any(liste.name in m for m in messages)


def test_inat_eintraege_ja_konvertiert_und_steht_im_log(tmp_path, box):
    out = tmp_path / "ziel.xlsx"
    _convert(tmp_path, _export(tmp_path), out, ref=_referenz(tmp_path, "iNaturalist"))
    assert box.calls == [INAT_DIALOG, ("showinfo", "Fertig")]
    assert pd.read_excel(out, dtype=str).iloc[0]["BASIS_ort"] == "Brandenburg"
    (log,) = tmp_path.glob("*.log")
    assert "1 iNaturalist-Einträge" in log.read_text(encoding="utf-8")


def test_ganze_referenzliste_wird_auf_koordinaten_geprueft(tmp_path, box):
    ref = tmp_path / "ref.xlsx"
    pd.DataFrame(
        {
            "mtb": [3647.23, 1215.121, 1000.11],
            "ostwert2": [13.6, 8.2175, None],
            "nordwert2": [52.3, 54.7974, None],
            "BASIS_ort": ["Zeuthen", "Sylt", "X"],
            "BASIS_ortslage": ["Seeufer", "Strand", "Y"],
        }
    ).to_excel(ref, index=False)
    messages = _convert(tmp_path, _export(tmp_path), tmp_path / "ziel.xlsx", ref=ref)

    # Nur ein Hinweis, keine Rückfrage
    assert box.calls == [("showinfo", "Fertig")]
    (liste,) = tmp_path.glob("*_fundortliste_pruefen.csv")
    rows = pd.read_csv(liste, sep=";", dtype=str, keep_default_na=False)
    assert rows["Zeile"].tolist() == ["3", "4"]
    assert rows["Hinweis"].tolist() == [
        "Koordinaten in keiner deutschen Gemeinde",
        "Keine Koordinaten",
    ]
    (log,) = tmp_path.glob("*.log")
    for text in ("\n".join(messages), log.read_text(encoding="utf-8")):
        assert "keiner deutschen Gemeinde, bitte prüfen – Zeile 3" in text
        assert "Keine Koordinaten, bitte prüfen – Zeile 4" in text


def test_inat_eintrag_im_meer_steht_einmal_mit_beiden_gruenden(tmp_path, box):
    ref = tmp_path / "ref.xlsx"
    pd.DataFrame(
        {
            "mtb": [1215.121],
            "ostwert2": [8.2175],
            "nordwert2": [54.7974],
            "BASIS_ort": ["Germany"],
            "BASIS_ortslage": ["iNaturalist"],
        }
    ).to_excel(ref, index=False)
    _convert(tmp_path, _export(tmp_path), tmp_path / "ziel.xlsx", ref=ref)
    assert box.calls[0] == INAT_DIALOG
    (liste,) = tmp_path.glob("*_fundortliste_pruefen.csv")
    rows = pd.read_csv(liste, sep=";", dtype=str)
    assert rows["Hinweis"].tolist() == [
        "iNaturalist-Eintrag, Koordinaten in keiner deutschen Gemeinde"
    ]


def test_saubere_referenzliste_fragt_nicht(tmp_path, box):
    out = tmp_path / "ziel.xlsx"
    _convert(tmp_path, _export(tmp_path), out, ref=_referenz(tmp_path, "Seeufer"))
    assert box.calls == [("showinfo", "Fertig")]
    assert not list(tmp_path.glob("*_fundortliste_pruefen.csv"))


def test_protokoll_nennt_alle_gespeicherten_log_dateien(tmp_path, box):
    names = tmp_path / "namen.csv"
    login = pd.read_csv(EXPORT, dtype=str).at[0, "user_login"]
    pd.DataFrame({"user_login": [login], "mykis-name": ["Muster, Max"]}).to_csv(
        names, sep=";", index=False
    )
    messages = _convert(
        tmp_path,
        _export(tmp_path),
        tmp_path / "ziel.xlsx",
        ref=_referenz(tmp_path, "iNaturalist"),
        name_ref=names,
    )
    text = "\n".join(messages)
    created = list(tmp_path.glob("inat_to_mykis_*"))
    assert len(created) == 5
    assert all(text.count(f": {path.name}") == 1 for path in created)
