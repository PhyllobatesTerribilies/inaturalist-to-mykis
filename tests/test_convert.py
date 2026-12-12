# -*- coding: utf-8 -*-
"""Unit-Tests für die reinen Funktionen der Konvertierung."""

from __future__ import annotations

import math

import pandas as pd
import pytest
from shapely.geometry import Point

from src.convert import (
    _build_reference_map,
    _compute_mtbq,
    _nearest_reference,
    _reference_value,
    assign_gemeinde_from_coordinates,
    build_name_lookup,
    build_wirt_series,
    dedupe_name_changes,
    extract_basis_ort,
    extract_name,
    filter_by_erfassung,
    filter_by_geoprivacy,
    map_coordinates,
    map_locations,
    normalize_german_states,
    parse_coord_no_separator,
    resolve_erfasser,
)
from src.io_validate import read_any_table

# ==============================================================================
# _compute_mtbq – 8x8-Rastermathematik (bounds = (0,0,8,8) → Zellgröße 1)
# ==============================================================================

BOUNDS = (0.0, 0.0, 8.0, 8.0)


@pytest.mark.parametrize(
    "ost, nord, expected64, expected16",
    [
        (0.5, 7.5, "1234,111", "1234,11"),  # oben links
        (7.5, 0.5, "1234,444", "1234,44"),  # unten rechts
        (5.5, 4.5, "1234,234", "1234,23"),  # Mitte
    ],
)
def test_compute_mtbq_quadranten(ost, nord, expected64, expected16):
    mtbq64, mtbq16 = _compute_mtbq(BOUNDS, ost, nord, 1234)
    assert mtbq64 == expected64
    assert mtbq16 == expected16


def test_compute_mtbq_clamp_am_rand():
    # Punkt exakt auf xmax/ymax darf nicht auf grid-Index 8 laufen
    mtbq64, mtbq16 = _compute_mtbq(BOUNDS, 8.0, 8.0, 1234)
    assert mtbq64 == "1234,222"


def test_compute_mtbq_sheet_id_als_string():
    mtbq64, _ = _compute_mtbq(BOUNDS, 0.5, 7.5, "3647")
    assert mtbq64.startswith("3647,")


# ==============================================================================
# _build_reference_map – 16tel-Schlüssel, Granularitäten, Spaltenerkennung
# ==============================================================================


def _ref_df(mtb_values, mtb_col="mtb"):
    return pd.DataFrame(
        {
            mtb_col: mtb_values,
            "ostwert2": [1.0] * len(mtb_values),
            "nordwert2": [2.0] * len(mtb_values),
        }
    )


@pytest.mark.parametrize(
    "mtb, expected_key",
    [
        ("3647,243", "3647,24"),  # 64tel → auf 16tel gekürzt
        ("3647,24", "3647,24"),  # 16tel bleibt
        ("3647", "3647"),  # ohne Quadrant
        ("3647.24", "3647,24"),  # Punkt wird zu Komma normalisiert
    ],
)
def test_build_reference_map_schluessel(mtb, expected_key):
    ref_map, mtb_col = _build_reference_map(_ref_df([mtb]), lambda m: None)
    assert mtb_col == "mtb"
    assert expected_key in ref_map


def test_build_reference_map_gleicher_16tel_topf():
    # Zeuthen (64tel) und Schmöckwitz (16tel) landen im selben Topf
    ref_map, _ = _build_reference_map(_ref_df(["3647,243", "3647,24"]), lambda m: None)
    assert list(ref_map.keys()) == ["3647,24"]
    assert len(ref_map["3647,24"]) == 2


def test_build_reference_map_spalte_case_insensitive():
    _, mtb_col = _build_reference_map(
        _ref_df(["3647,24"], mtb_col="MTB"), lambda m: None
    )
    assert mtb_col == "MTB"


def test_build_reference_map_ohne_mtb_spalte():
    df = pd.DataFrame({"foo": ["x"], "ostwert2": [1.0], "nordwert2": [2.0]})
    ref_map, mtb_col = _build_reference_map(df, lambda m: None)
    assert mtb_col is None
    assert ref_map == {}


def test_build_reference_map_warnt_bei_fehlendem_quadrant():
    logs: list[str] = []
    _build_reference_map(_ref_df(["3647", "3648", "3649,12"]), logs.append)
    warnungen = [m for m in logs if "ohne Quadrant" in m]
    assert len(warnungen) == 1
    assert "2 Referenz-Einträge" in warnungen[0]


def _ref(ost, nord):
    return pd.Series({"ostwert2": ost, "nordwert2": nord})


def test_nearest_reference_misst_echte_entfernung():
    # Ost: 0,014° = 952 m, Nord: 0,012° = 1336 m → in Grad gewänne der falsche
    refs = [(0, _ref(13.614, 52.36)), (1, _ref(13.60, 52.372)), (2, _ref(None, None))]
    nearest = _nearest_reference(refs, Point(13.60, 52.36))
    assert nearest is not None and nearest[0] == 0


def test_nearest_reference_ohne_koordinaten():
    assert _nearest_reference([(0, _ref(None, None))], Point(13.6, 52.36)) is None


# ==============================================================================
# parse_coord_no_separator – Dezimaltrennzeichen & Robustheit
# ==============================================================================


def _parse_one(value):
    # object-dtype wie eine gemischte Roh-Spalte; in Produktion float64, aber
    # die Parse-Logik ist identisch (nur das Zurückschreiben braucht object,
    # damit der Test Strings und Floats gleich behandeln kann).
    df = pd.DataFrame(
        {
            "ostwert2": pd.Series([value], dtype=object),
            "nordwert2": pd.Series([value], dtype=object),
        }
    )
    parse_coord_no_separator(df, lambda m: None)
    return df["ostwert2"].iloc[0]


@pytest.mark.parametrize(
    "value, expected",
    [
        ("51232", 51.232),  # ohne Trennzeichen, erste Ziffer < 6
        ("7232", 7.232),  # ohne Trennzeichen, erste Ziffer >= 6
        ("51.232", 51.232),  # bereits mit Punkt
        ("13,5", 13.5),  # deutsches Komma
        (-3.0, -3.0),  # negative Ganzzahl darf nicht crashen (Bugfix)
    ],
)
def test_parse_coord(value, expected):
    assert _parse_one(value) == pytest.approx(expected)


def test_parse_coord_nan_bleibt_leer():
    result = _parse_one(float("nan"))
    assert result is None or (isinstance(result, float) and math.isnan(result))


def test_map_coordinates_private_pair_and_public_fallback():
    df_in = pd.DataFrame(
        {
            "latitude": [52.1, 52.2],
            "longitude": [13.1, 13.2],
            "private_latitude": [48.1, 48.2],
            "private_longitude": [7.1, None],
        }
    )
    out_df = pd.DataFrame(index=df_in.index, columns=["nordwert2", "ostwert2"])

    map_coordinates(df_in, out_df, lambda message: None)

    assert list(out_df["nordwert2"]) == pytest.approx([48.1, 52.2])
    assert list(out_df["ostwert2"]) == pytest.approx([7.1, 13.2])


# ==============================================================================
# extract_basis_ort – adaptive Ortslogik aus place_guess
# ==============================================================================


def _basis_ort(value):
    return extract_basis_ort(pd.DataFrame({"place_guess": [value]})).iloc[0]


@pytest.mark.parametrize(
    "place_guess, expected",
    [
        ("Kiel", "Kiel"),
        ("Bosau, Deutschland", "Bosau"),
        ("Berlin, Brandenburg, Deutschland", "Berlin"),
        ("Meilwald, Erlangen, Bayern, DE", "Erlangen"),  # 4 Teile → 2. Teil
    ],
)
def test_extract_basis_ort(place_guess, expected):
    assert _basis_ort(place_guess) == expected


def test_extract_basis_ort_nan_und_fehlende_spalte():
    assert _basis_ort(float("nan")) == ""
    leer = extract_basis_ort(pd.DataFrame({"anders": [1]}))
    assert list(leer) == [""]


# ==============================================================================
# extract_name – "Nachname, Vorname"
# ==============================================================================


@pytest.mark.parametrize(
    "row, expected",
    [
        ({"user_name": "Max Mustermann"}, "Mustermann, Max"),
        ({"user_name": "Hans Peter Müller"}, "Müller, Hans Peter"),  # Bugfix
        ({"user_name": "Cher"}, "Cher"),
        ({"user_login": "maxm"}, "maxm"),  # login unverändert
    ],
)
def test_extract_name(row, expected):
    assert extract_name(pd.Series(row)) == expected


# ==============================================================================
# normalize_german_states – nur deutsche Bundesländer, sonst ""
# ==============================================================================


def _state(value):
    return normalize_german_states(pd.Series([value])).iloc[0]


@pytest.mark.parametrize(
    "value, expected",
    [
        ("Bayern", "Bayern"),
        ("bavaria", "Bayern"),
        ("NRW", "Nordrhein-Westfalen"),
        ("  Baden-Württemberg  ", "Baden-Württemberg"),
        ("Wien", ""),  # nicht deutsch → leer
        (float("nan"), ""),
    ],
)
def test_normalize_german_states(value, expected):
    assert _state(value) == expected


@pytest.mark.parametrize(
    "place_guess, staat, provinz",
    [
        ("Wald, Erlangen, Bayern, DE", "Deutschland", "Bayern"),
        ("Mitte, BE, Germany", "Deutschland", "Berlin"),
        ("Wald, Bern, BE, Schweiz", "Schweiz", ""),  # Kanton Bern, nicht Berlin
        ("Stein, SH, CH", "CH", ""),  # Schaffhausen, nicht Schleswig-Holstein
    ],
)
def test_bundesland_nur_in_deutschland(place_guess, staat, provinz):
    df_in = pd.DataFrame({"place_guess": [place_guess]})
    out_df = pd.DataFrame(index=df_in.index, columns=["name_staat", "name_provinz"])
    map_locations(df_in, out_df)
    assert out_df.iloc[0].tolist() == [staat, provinz]


@pytest.mark.parametrize(
    "column, value, expected",
    [
        ("BASIS_ortslage", 113, "113"),
        ("BASIS_ortslage", 113.0, "113"),  # Zahlenspalte mit leeren Zellen
        ("BASIS_ort", "Kiel", "Kiel"),
        ("hoehenstufe", 2, 2),  # kein Textfeld → unverändert
    ],
)
def test_reference_value(column, value, expected):
    assert _reference_value(pd.Series({column: value}, dtype=object), column) == expected


# ==============================================================================
# read_any_table / build_name_lookup – Referenzlisten inkl. BOM-Toleranz
# ==============================================================================


def test_read_any_table_bom_toleranz(tmp_path):
    # Excel "CSV UTF-8" schreibt ein BOM – der erste Spaltenname darf es nicht behalten.
    p = tmp_path / "ref.csv"
    p.write_text("user_login;mykis-name\nmaxm;Mustermann, Max\n", encoding="utf-8-sig")
    df = read_any_table(p, min_columns=2)
    assert list(df.columns) == ["user_login", "mykis-name"]


def test_build_name_lookup_case_insensitiv_und_leer():
    df = pd.DataFrame(
        {"User_Login": ["maxm", "   "], "MYKIS-NAME": ["Mustermann, Max", "x"]}
    )
    assert build_name_lookup(df) == {"maxm": "Mustermann, Max"}


def test_build_name_lookup_login_kleingeschrieben():
    df = pd.DataFrame({"user_login": ["InkenL"], "mykis-name": ["Lebold, Inken"]})
    assert build_name_lookup(df) == {"inkenl": "Lebold, Inken"}


def test_resolve_erfasser_login_case_insensitiv(tmp_path):
    # iNaturalist liefert "inkenl", die Namensliste enthält "InkenL"
    ref = tmp_path / "namen.csv"
    ref.write_text(
        "user_login;mykis-name\nInkenL;Lebold, Inken\n", encoding="utf-8-sig"
    )
    df_in = pd.DataFrame({"user_name": ["InkenL"], "user_login": ["inkenl"]})
    result = resolve_erfasser(df_in, str(ref), False, lambda m: None, lambda m: None)
    assert list(result) == ["Lebold, Inken"]


# ==============================================================================
# resolve_erfasser – Namenskonvertierung + Änderungs-Datensätze
# ==============================================================================


def test_resolve_erfasser_name_change(tmp_path):
    ref = tmp_path / "namen.csv"
    ref.write_text(
        "user_login;mykis-name\nmaxm;Mustermann, Max\n", encoding="utf-8-sig"
    )
    df_in = pd.DataFrame(
        {"user_name": ["Max M", "Anna Schmidt"], "user_login": ["maxm", "nobody"]}
    )
    records: list[dict] = []
    result = resolve_erfasser(
        df_in, str(ref), False, lambda m: None, lambda m: None, records.append
    )
    # nobody bleibt beim Fallback, maxm wird ersetzt
    assert list(result) == ["Mustermann, Max", "Schmidt, Anna"]
    assert records == [
        {
            "id": 0,
            "user_id": "",  # Spalte fehlt im Test-DataFrame → leer
            "user_login": "maxm",
            "user_name": "Max M",
            "erfasser_alt": "M, Max",
            "erfasser_neu": "Mustermann, Max",
        }
    ]


def test_resolve_erfasser_falsche_spalten(tmp_path):
    # Namensliste vorhanden, aber ohne die benötigten Spalten → Meldung + Fallback
    ref = tmp_path / "namen.csv"
    ref.write_text("login;klarname\nmaxm;Mustermann, Max\n", encoding="utf-8-sig")
    df_in = pd.DataFrame({"user_name": ["Max Mustermann"], "user_login": ["maxm"]})
    logs: list[str] = []
    result = resolve_erfasser(df_in, str(ref), False, logs.append, logs.append)
    assert list(result) == ["Mustermann, Max"]  # unveränderter Fallback
    assert any("benötigten Spalten" in m for m in logs)


def test_filter_by_erfassung_nur_ja():
    df = pd.DataFrame(
        {
            "field:mykis-erfassung": ["", "ja", "nein", "vielleicht", "Yes"],
            "id": [1, 2, 3, 4, 5],
            "scientific_name": ["A", "B", "C", "D", "E"],
        }
    )
    gui: list[str] = []
    datei: list[str] = []
    result = filter_by_erfassung(df, gui.append, datei.append)

    # nur Ja/Yes raus (id 2 und 5); leer, Nein, sonstiges bleiben
    assert list(result["id"]) == [1, 3, 4]

    # Log-Datei listet jede übersprungene Zeile einzeln auf
    prefix = "Erfassungs-Filter (bereits erfasst)"
    per_row = [m for m in datei if m.startswith(prefix)]
    assert len(per_row) == 2
    assert any("[Zeile 3, iNat ID: 2]: B" in m for m in per_row)
    assert any("[Zeile 6, iNat ID: 5]: E" in m for m in per_row)

    # GUI-Protokoll bekommt nur die Zusammenfassung, keine Einzelzeilen
    assert not any(m.startswith(prefix) for m in gui)


def test_build_wirt_series_logging():
    # coleoptera → KÄFER (übersetzt); "Boletus" → "Boletus sp." (Gattung);
    # "Quercus robur" bleibt unverändert (zwei Wörter, nicht in Tabelle)
    df = pd.DataFrame(
        {
            "id": [11, 12, 13, 14],
            "field:mykis-substrat/-wirt": ["coleoptera", "Boletus", "Quercus robur", ""],
        }
    )
    datei: list[str] = []
    result = build_wirt_series(df, datei.append)

    assert list(result) == ["KÄFER", "Boletus sp.", "Quercus robur", ""]

    log_lines = [m for m in datei if m.startswith("Wirt-Konvertierung")]
    assert len(log_lines) == 2  # nur die 2 geänderten Zeilen
    assert any("[Zeile 2, iNat ID: 11]: 'coleoptera' → 'KÄFER'" in m for m in log_lines)
    assert any("[Zeile 3, iNat ID: 12]: 'Boletus' → 'Boletus sp.'" in m for m in log_lines)


def test_filter_by_geoprivacy_nur_obscured():
    df = pd.DataFrame(
        {
            "geoprivacy": ["open", "obscured", "", "private", "Obscured"],
            "id": [1, 2, 3, 4, 5],
            "scientific_name": ["A", "B", "C", "D", "E"],
        }
    )
    gui: list[str] = []
    datei: list[str] = []
    result = filter_by_geoprivacy(df, gui.append, datei.append)

    # nur obscured raus (id 2 und 5, case-insensitiv); Rest bleibt
    assert list(result["id"]) == [1, 3, 4]

    per_row = [m for m in datei if m.startswith("Standort-Filter (obscured)")]
    assert len(per_row) == 2
    assert any("[Zeile 3, iNat ID: 2]: B" in m for m in per_row)
    assert any("[Zeile 6, iNat ID: 5]: E" in m for m in per_row)
    # GUI bekommt nur die Zusammenfassung
    assert not any(m.startswith("Standort-Filter (obscured)") for m in gui)


def test_filter_by_geoprivacy_behaelt_obscured_mit_privaten_koordinaten():
    df = pd.DataFrame(
        {
            "id": [1, 2, 3, 4],
            "geoprivacy": ["obscured", "obscured", "obscured", "open"],
            "scientific_name": ["A", "B", "C", "D"],
            "latitude": ["52.5", "52.5", "52.5", "52.5"],
            "longitude": ["13.4", "13.4", "13.4", "13.4"],
            # vollständiges Paar / nur Breite / leer / leer
            "private_latitude": ["49.5897", "49.5897", "", None],
            "private_longitude": ["11.0040", None, "", None],
        }
    )
    gui: list[str] = []
    datei: list[str] = []
    result = filter_by_geoprivacy(df, gui.append, datei.append)

    assert list(result["id"]) == [1, 4]
    assert any("davon 1 verdeckt" in m for m in gui)
    per_row = [m for m in datei if m.startswith("Standort-Filter (obscured)")]
    assert len(per_row) == 2
    assert not any("iNat ID: 1]" in m for m in per_row)

    # Die behaltene Beobachtung bekommt die privaten, nicht die verschleierten Werte
    out_df = pd.DataFrame(index=result.index, columns=["nordwert2", "ostwert2"])
    map_coordinates(result, out_df, lambda message: None)
    assert list(out_df["nordwert2"]) == pytest.approx([49.5897, 52.5])
    assert list(out_df["ostwert2"]) == pytest.approx([11.0040, 13.4])


def test_filter_by_geoprivacy_ohne_spalte():
    df = pd.DataFrame({"id": [1, 2]})
    logs: list[str] = []
    result = filter_by_geoprivacy(df, logs.append, logs.append)
    assert len(result) == 2  # nichts gefiltert
    assert any("nicht gefunden" in m for m in logs)


def test_dedupe_name_changes():
    records = [
        {
            "id": 0,
            "user_id": "1",
            "user_login": "maxm",
            "user_name": "Max M",
            "erfasser_alt": "M, Max",
            "erfasser_neu": "Mustermann, Max",
        },
        {
            "id": 5,
            "user_id": "1",
            "user_login": "maxm",
            "user_name": "Max M",
            "erfasser_alt": "M, Max",
            "erfasser_neu": "Mustermann, Max",
        },
        {
            "id": 2,
            "user_id": "9",
            "user_login": "julia",
            "user_name": "Julia G",
            "erfasser_alt": "G, Julia",
            "erfasser_neu": "Grausgruber, Julia",
        },
    ]
    assert dedupe_name_changes(records) == [
        {
            "user_id": "1",
            "user_login": "maxm",
            "user_name": "Max M",
            "erfasser_alt": "M, Max",
            "erfasser_neu": "Mustermann, Max",
            "anzahl": 2,
        },
        {
            "user_id": "9",
            "user_login": "julia",
            "user_name": "Julia G",
            "erfasser_alt": "G, Julia",
            "erfasser_neu": "Grausgruber, Julia",
            "anzahl": 1,
        },
    ]


# ==============================================================================
# assign_gemeinde_from_coordinates – Gemeinde aus Koordinaten (VG250)
# ==============================================================================


def test_assign_gemeinde_from_coordinates():
    df_in = pd.DataFrame({"id": ["1", "2", "3", "4"]})
    out_df = pd.DataFrame(
        {
            # Erlangen Zentrum, Berlin Brandenburger Tor, Zürich, ohne Koordinate
            "ostwert2": [11.0040, 13.3777, 8.5417, None],
            "nordwert2": [49.5897, 52.5163, 47.3769, None],
            "BASIS_ort": ["Altstadt", "Mitte", "Zürich", "Irgendwo"],
        }
    )
    messages: list[str] = []
    file_lines: list[str] = []
    assign_gemeinde_from_coordinates(
        df_in, out_df, messages.append, file_lines.append
    )
    # Deutschland → amtlicher Gemeindename, sonst bleibt place_guess stehen
    assert out_df["BASIS_ort"].tolist() == ["Erlangen", "Berlin", "Zürich", "Irgendwo"]
    assert any("2 Fundort(e) einer Gemeinde" in m for m in messages)
    assert any("1 außerhalb Deutschlands, 1 ohne Koordinate" in l for l in file_lines)
