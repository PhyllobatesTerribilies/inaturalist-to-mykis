#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Erzeugt assets/vg250_gemeinden.gpkg aus dem BKG-Datensatz VG250.

Quelle (Open Data, Lizenz dl-de/by-2.0, Quellenvermerk „© GeoBasis-DE / BKG"):
    https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/
    → vg250_01-01.utm32s.gpkg.ebenen.zip, entpackt: vg250_ebenen_0101/DE_VG250.gpkg

Übernommen wird nur die Gemeinde-Ebene (VG250_GEM) mit AGS und Gemeindename,
ohne Vereinfachung der Grenzen, umprojiziert nach WGS84 (EPSG:4326) – dem
Koordinatensystem der iNaturalist-Daten.

Aufruf:
    python scripts/build_gemeinden.py data/vg250/vg250_ebenen_0101/DE_VG250.gpkg
"""

from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd

TARGET = Path(__file__).resolve().parent.parent / "assets" / "vg250_gemeinden.gpkg"


def main(source: Path) -> None:
    gem = gpd.read_file(source, layer="VG250_GEM")
    # GF 4 = Landfläche, GF 2 = Gewässerfläche (beide mit Gemeindestruktur)
    gem = gem[gem["GF"].isin([2, 4])][["AGS", "GEN", "geometry"]]
    gem = gem.to_crs(epsg=4326).reset_index(drop=True)
    TARGET.unlink(missing_ok=True)
    gem.to_file(TARGET, driver="GPKG", layer="gemeinden")
    print(f"{len(gem)} Gemeindeflächen -> {TARGET} ({TARGET.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
