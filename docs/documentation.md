# Dokumentation – inaturalist-to-mykis

**Version:** 0.17.0  
**Datum:** 2026-12-13

---

## Das Wichtigste auf einen Blick

Das Programm geht jeden Fund aus dem iNaturalist-Export einzeln durch und beantwortet dabei zwei Fragen: Wird der Fund übernommen? Und welcher Ort wird eingetragen?

Überall steht dabei, welche Spalte des iNaturalist-Exports gemeint ist, z. B. `geoprivacy` oder `place_guess`. So lässt sich bei jedem Fund nachsehen, was dort eingetragen ist.

### Wird mein Fund übernommen?

![Entscheidungsweg: Wird mein Fund übernommen?](ueberblick_standort.svg)

**Was heißt „verdeckt (obscured)“?** In der Spalte `geoprivacy` steht `obscured`. iNaturalist zeigt dann öffentlich nur einen ungefähren Punkt (`latitude`, `longitude`), der viele Kilometer vom echten Fundort entfernt sein kann. Den echten Standort (`private_latitude`, `private_longitude`) sehen nur bestimmte Personen, z. B. der Beobachter selbst.

| Verdeckter (obscured) Fund       | „Versteckte Standorte aussortieren“ **aus**          | „Versteckte Standorte aussortieren“ **an** |
| -------------------------------- | ---------------------------------------------------- | ------------------------------------------ |
| **mit** privaten Koordinaten: `private_latitude` und `private_longitude` sind ausgefüllt | wird übernommen, Standort stimmt                     | wird übernommen, Standort stimmt           |
| **ohne** private Koordinaten: mindestens eine der beiden Spalten ist leer oder fehlt | wird übernommen, **Ort und MTB können falsch sein**  | wird nicht übernommen, steht im Log        |

**Empfehlung:** Die Option einschalten. Dann gelangen keine Funde mit bekannt ungenauem Standort nach MykIS, und es geht keiner verloren, dessen echter Standort vorliegt.

### Welcher Ort wird eingetragen?

![Entscheidungsweg: Welcher Ort wird eingetragen?](ueberblick_ort.svg)

Mit „Koordinaten des Fundes“ sind immer die privaten gemeint (`private_latitude`, `private_longitude`), wenn beide vorhanden sind, sonst die öffentlichen (`latitude`, `longitude`). Aus ihnen bestimmt das Programm auch den Quadranten.

Verglichen wird der 16tel-Quadrant, also das MTB mit zwei Stellen nach dem Komma (z. B. `1626,34`). Gibt es darin mehrere Fundorte aus der Liste, gilt der nächstgelegene (Details in [Kapitel 4.4](#44-fundort-zuordnung)).

### Was bewirkt welche Einstellung?

| Einstellung                            | Nicht gesetzt                                       | Gesetzt                                                                                      | Felder im iNaturalist-Export                                                                   |
| -------------------------------------- | --------------------------------------------------- | -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| **Fundort-Referenzliste**              | Es wird nicht mit vorhandenen Fundorten abgeglichen | Passende Funde bekommen Ort, Ortslage, Kreis usw. aus der Liste                              | `private_latitude`, `private_longitude`, sonst `latitude`, `longitude`                         |
| **Namensliste**                        | Der Erfasser kommt aus iNaturalist                  | Wer in der Liste steht, bekommt den Namen aus der Liste                                      | `user_login`                                                                                   |
| **An bestehende Mykis-Datei anhängen** | Es entsteht eine neue Datei                         | Die Funde werden unten an die gewählte Datei angehängt (vorher eine Sicherungskopie machen!) | keine                                                                                          |
| **Erfasser = user_login**              | Erfasser ist der Klarname, z. B. „Mustermann, Max“  | Erfasser ist der iNaturalist-Login, z. B. „maxm“. Die Namensliste hat trotzdem Vorrang       | aus: `user_name` (wenn leer: `user_login`); an: `user_login`                                   |
| **Versteckte Standorte aussortieren**  | Alle verdeckten (obscured) Funde werden übernommen             | Verdeckte (obscured) Funde ohne private Koordinaten werden nicht übernommen                               | `geoprivacy`, `private_latitude`, `private_longitude`                                          |
| **Ort = Gemeinde aus Koordinaten**     | Der Ort kommt aus dem Ortstext von iNaturalist      | Der Ort ist die Gemeinde, in der der Fundpunkt liegt                                         | aus: `place_guess`; an: `private_latitude`, `private_longitude`, sonst `latitude`, `longitude` |

---

## 1. Einleitung

Das Programm inaturalist-to-mykis konvertiert Pilzbeobachtungen von iNaturalist in ein Format, das direkt in MykIS importiert werden kann. Dabei werden vordefinierte Spalten aus dem iNaturalist-Export in das kompatible MykIS-Dateiformat überführt.

Funktionen:

- Konvertierung der Daten
- Erfassungs-Filter: bereits erfasste Funde werden aussortiert (`field:mykis-erfassung`)
- Standort-Filter: verdeckte (obscured) Funde ohne private Koordinaten werden auf Wunsch aussortiert
- Umwandlung der Koordinaten in MTB mit 64tel-Quadrant (z. B. `1626,342`)
- Namenszuordnung
- Fundort-Zuordnung
- Log-Datei

### Details zum Dateiformat

Das Format entspricht der Datei `mykdaten.xls` aus MykIS. Die verwendete Vorlage findet man unter [2026-02-07_layout_mykdaten.xls](https://github.com/PhyllobatesTerribilies/inaturalist-to-mykis/tree/master/assets).

### Konvertierung

1. Neue Datei erstellen: \
   Das Programm liest den iNaturalist-Export und erstellt eine neue Ziel-Datei mit den neuen Datensätzen.
2. An bestehende Datei anhängen: \
   Die neuen Datensätze werden an eine bestehende Datei angehängt, z. B. `mykdaten.xls`. Sie muss dieselben Spalten haben wie `mykdaten.xls`.
3. Fundort-Zuordnung: \
   Neue Funde werden bestehenden Fundorten zugeordnet. Dafür braucht das Programm eine Fundort-Referenzliste.

Weitere Informationen stehen in den folgenden Kapiteln.

### Unterstützte Formate

- **iNaturalist-Export:** CSV, XLSX, XLS
- **Ziel-Datei:** XLS, XLSX, CSV

## 2. Start

### 2.1 Programmstart

![Programmordner mit der EXE-Datei](bilder/programmordner.png)

```
Doppelklick auf: inaturalist-to-mykis.exe
```

### 2.2 Hauptfenster

Nach dem Start des Programms öffnet sich folgendes Fenster:

![Hauptfenster mit farbig markierten Bereichen](bilder/hauptfenster.png)

**Legende:**

- GRÜN **iNaturalist-Export:** Datei aus dem iNaturalist-Export
- ROT **Ziel-Datei:** neue Datei oder bestehende Datei zum Anhängen (z. B. `mykdaten.xls`)
- ROSA **Fundort-Referenzliste:** Liste bestehender Fundorte für die Fundort-Zuordnung
- SCHWARZ **Namensliste:** Liste mit `user_login` und MykIS-Namen
- GELB **Optionen:** Einstellungen für die Konvertierung
- BLAU **Protokoll:** Live-Status und Meldungen, am Ende die gespeicherten Log-Dateien

> **Zuletzt verwendete Pfade merken:** Das Programm merkt sich automatisch die
> Ziel-Datei, die Fundort-Referenzliste, die Namensliste sowie die Optionen
> (auch „An bestehende Mykis-Datei anhängen“) und füllt sie beim nächsten Start wieder aus. Der **iNaturalist-Export**
> wird bewusst *nicht* gemerkt, da er bei jedem Lauf ein anderer ist.
> 
> Solange im Feld „Ziel-Datei“ schon eine Datei steht, wird sie durch die Auswahl eines
> neuen iNaturalist-Exports **nicht ersetzt**. Ein automatischer Vorschlag entsteht
> nur, wenn das Feld leer ist – zum Zurücksetzen den Text im Feld markieren und
> löschen (einen eigenen ✕-Knopf haben nur die beiden Listen-Felder).
> 
> Gespeichert wird das in der Datei `settings.json` neben dem Programm; sie kann
> jederzeit gelöscht werden, um wieder mit leeren Feldern zu starten.

## 3. Bedienung

### 3.1 Einfache Konvertierung (Neue Datei)

**Schritt 1:** iNaturalist-Export wählen

- Klick auf **Durchsuchen…** (bei iNaturalist-Export)
- Datei wählen (z. B. `observations-527425.csv`)

**Schritt 2:** Ziel-Datei wählen

- Nachdem der iNaturalist-Export gewählt wurde, schlägt das Programm eine Ziel-Datei im selben Ordner vor.
  Beispiel: `observations-527425_mykis.xls`
- Ordner und Name können jederzeit geändert werden.
- Gibt es die Datei schon, fragt das Programm vor dem Konvertieren nach. Bei **Ja** wird ihr bisheriger Inhalt vollständig ersetzt.

**Schritt 3:** Konvertieren

- Klick auf **Konvertieren**
- Weitere Informationen zur Konvertierung stehen im Protokoll-Fenster

**Protokoll-Ausgabe (Beispiel):**

```
📂 Lese observations-527425.csv...
INFO: Tabelle eingelesen
- Zeilen:  216
- Spalten: 58

🔄 Konvertiere nach Mykis-Format...
✅ Mapping abgeschlossen: 216 Zeilen

💾 Speichere observations-527425_mykis.xls...

==================================================
✅ Konvertierung erfolgreich!
==================================================
Zeilen: 216
Datei: C:\...\observations-527425_mykis.xls
==================================================

📝 Gespeicherte Log-Dateien in C:\...\logs:
   - Log-Datei: inat_to_mykis_2026-12-13_14-45-51.log
```

### 3.2 Anhängen an bestehende Datei

**Schritt 1:** iNaturalist-Export wählen

- Klick auf **Durchsuchen…** (bei iNaturalist-Export)
- Datei wählen (z. B. `observations-527425.csv`)

**Schritt 2:** Anhänge-Modus aktivieren

- Checkbox aktivieren: **„An bestehende Mykis-Datei anhängen“**
- Der Button bei der Ziel-Datei heißt dann: **„Datei zum Anhängen wählen…“**
  ![Anhänge-Modus: Haken gesetzt, Button „Datei zum Anhängen wählen…“](bilder/anhaengen.png)

**Schritt 3:** Bestehende Datei wählen

- Klick auf **Datei zum Anhängen wählen…**
- Bestehende MykIS-Datei wählen (z. B. `mykdaten.xls`)

**Schritt 4:** Konvertieren

- Neue Daten werden **unten an** die bestehende Datei angehängt
- Die Werte der vorhandenen Zeilen bleiben unverändert (z. B. Beleg-Nr. `00123`, Datumsfelder)
- Zur Sicherheit vorher eine Kopie der bestehenden Datei machen.

**Protokoll-Ausgabe (Beispiel):**

```
📂 Lese observations-week2.csv...
INFO: Tabelle eingelesen
- Zeilen:  30

🔄 Konvertiere nach Mykis-Format...
✅ Mapping abgeschlossen: 30 Zeilen

📎 Anhänge-Modus: Lade bestehende Datei 2026-02_mykdaten.xls
   📊 Bestehende Datei: 150 Zeilen, 57 Spalten
   ✅ Erfolgreich angehängt
   📊 Vorher: 150 Zeilen
   📊 Hinzugefügt: 30 Zeilen
   📊 Gesamt: 180 Zeilen

💾 Speichere 2026-02_mykdaten.xls...

==================================================
✅ Konvertierung erfolgreich!
==================================================
```

**Spalten-Kompatibilitätsprüfung**

Beim Anhängen prüft das Programm automatisch, ob die bestehende Datei dieselben Spalten hat wie die Vorlage.

Szenario: Spalten stimmen NICHT überein:

```
⚠️  WARNUNG: Spalten stimmen nicht überein!
   Fehlen in bestehender Datei (2):
      - BASIS_datum1
      - sammler

   Fehlen in neuen Daten (1):
      - alte_spalte

┌────────────────────────────────────────────┐
│ Spalten unterschiedlich                    │
├────────────────────────────────────────────┤
│ Die Spalten stimmen nicht überein!         │
│                                            │
│ Bestehende Datei: 56 Spalten               │
│ Neue Daten: 57 Spalten                     │
│                                            │
│ Fehlende Spalten in neuen Daten: 1         │
│ Zusätzliche Spalten in neuen Daten: 2      │
│                                            │
│ Trotzdem fortfahren?                       │
│ (Details siehe Protokoll)                  │
│                                            │
│         [Ja]           [Nein]              │
└────────────────────────────────────────────┘
```

**Was passiert bei „Ja“?**

- Fehlende Spalten in neuen Daten: bleiben leer in neuen Zeilen
- Zusätzliche Spalten in neuen Daten: werden zur Datei hinzugefügt
- Alte Zeilen: neue Spalten bleiben leer

---

### 3.3 Fundort-Zuordnung

**Schritt 1:** iNaturalist-Export und Ziel-Datei wählen

- Wie in 3.1 (neue Datei) oder 3.2 (anhängen) beschrieben

**Schritt 2:** Fundort-Referenzliste wählen

- Klick auf **Durchsuchen…** (bei Fundort-Referenzliste)

**Schritt 3:** Konvertieren

- Jeder neue Fund wird mit der Referenzliste verglichen. Liegt darin ein Fundort im selben 16tel-Quadranten, werden dessen Ortsfelder in den neuen Datensatz übernommen.
- Enthält die Referenzliste noch Einträge mit der Ortslage „iNaturalist“, fragt das Programm vorher nach:

```
┌──────────────────────────────────────────────────────────┐
│ iNaturalist-Einträge in der Fundort-Referenzliste        │
├──────────────────────────────────────────────────────────┤
│ Die Fundort-Referenzliste enthält 98 Einträge mit der    │
│ Ortslage „iNaturalist“:                                  │
│                                                          │
│ Zeile 11: Aasbütteler Weg (MTB 1922,223)                 │
│ …                                                        │
│                                                          │
│ Trotzdem mit der Konvertierung fortfahren?               │
│                                                          │
│                [Ja]           [Nein]                     │
└──────────────────────────────────────────────────────────┘
```

- Empfohlen ist **Nein**: zuerst die Einträge in der Referenzliste korrigieren oder löschen, dann neu konvertieren. Alle betroffenen Einträge stehen in einer CSV-Datei im Ordner `logs` (Details in [Kapitel 4.4](#44-fundort-zuordnung)).
- Mehr dazu in [Kapitel 4.4](#44-fundort-zuordnung).

### 3.4 Namenszuordnung

**Schritt 1:** iNaturalist-Export und Ziel-Datei wählen

- Wie in 3.1 (neue Datei) oder 3.2 (anhängen) beschrieben

**Schritt 2:** Namensliste wählen

- Die Liste braucht die Spalten `user_login` und `mykis-name` (Groß- und Kleinschreibung ist egal).
  
  ![Beispiel einer Namensliste](bilder/namensliste.png)

**Schritt 3:** Konvertieren

- Steht ein `user_login` in der Namensliste, wird dessen MykIS-Name als Erfasser eingetragen.
- Mehr dazu in [Kapitel 4.5](#45-namenszuordnung).

## 4. Spalten-Mapping: iNaturalist → MykIS

### 4.1 Übersicht der Spalten

Die Tabelle zeigt, aus welchen iNaturalist-Feldern die MykIS-Spalten befüllt werden. Stehen mehrere Felder da, gilt das erste, das ausgefüllt ist.\
Beispiel Gattung: Ist `scientific_name` ausgefüllt, wird es verwendet, sonst `species_guess`.

| MykIS-Spalte    | iNaturalist-Feld                          | Beschreibung                                                                                                                            |
| --------------- | ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Gattung         | scientific_name \ species_guess           | 1. Wort wird verwendet z. B. Amanita muscaria --> "Amanita"                                                                              |
| ART             | scientific_name \ species_guess           | Alle Wörter nach dem 1. werden verwendet z. B. Amanita muscaria --> "muscaria"                                                             |
| BASIS_datum1    | observed_on \ observed_on_string          | Datum Format wird extrahiert (JJJJ-MM-DD) und als TT.MM.JJJJ ausgegeben                                                                 |
| datum2          | observed_on \ observed_on_string          | Datum Format wird extrahiert (JJJJ-MM-DD) und als TT.MM.JJJJ ausgegeben                                                                 |
| erfasser        | user_name \ user_login                    | Letztes Wort ist der Nachname, der Rest der Vorname - Formatausgabe: Nachname, Vorname z. B. Max Mustermann --> Mustermann, Max |
| sammler         | field:mykis-leg. \ user_name \ user_login | Letztes Wort ist der Nachname, der Rest der Vorname - Formatausgabe: Nachname, Vorname z. B. Max Mustermann --> Mustermann, Max |
| bestimmer       | field:mykis-det. \ user_name \ user_login | Letztes Wort ist der Nachname, der Rest der Vorname - Formatausgabe: Nachname, Vorname z. B. Max Mustermann --> Mustermann, Max |
| nachweisquelle  | -                                         | "iNaturalist" wird fix hinterlegt                                                                                                       |
| nordwert2       | private_latitude \ latitude   | Ortskoordinaten                                                                                                                         |
| ostwert2        | private_longitude \ longitude | Ortskoordinaten                                                                                                                         |
| Foto_Zeichnung  | id                                        | "iNNr: id"  z. B. iNNr:260724269                                                                                                     |
| art_bemerkung   | field:mykis-bemerkung                     |                                                                                                                                         |
| organ_substrat  | field:mykis-substrat_organ                |                                                                                                                                         |
| substratzustand | field:mykis-substrat_zustand              |                                                                                                                                         |
| substrat_text   | description                               |                                                                                                                                         |
| wuchsstelle     | field:mykis-wuchsstelle                   |                                                                                                                                         |
| stadium         | field:mykis-stadium                       |                                                                                                                                         |
| sonderstandort  | field:mykis-pflanzengesellschaft          |                                                                                                                                         |
| Wirt            | field:mykis-substrat/-wirt                |                                                                                                                                         |
| name_staat      | place_country_name / place_guess          | Land                                                                                                                                    |
| name_provinz    | place_state_name / place_guess            | Bundesland                                                                                                                              |
| BASIS_ort       | place_guess                               | Ort                                                                                                                                     |
| BASIS_ortslage  | -                                         | "iNaturalist" wird fix hinterlegt                                                                                                       |
| MTB             | -                                         | MTB-Q64 wird berechnet aus nordwert2 und ostwert2                                                                                       |
| Ungenauigkeit   | positional_accuracy                       |                                                                                                                                         |
| verbleib        | field:mykis-verbleib                      | |
| beleg_nr        | field:mykis-beleg-nr.                     | |
| Qualität        | field:mykis-qualität                      | Umwandlung in die MykIS-ID, siehe 4.7 |

### 4.2 Ortsdaten

Das Programm nutzt die iNaturalist-Felder `place_country_name`, `place_state_name` und `place_guess`.

Wenn die Felder `place_country_name`, `place_state_name` fehlen oder leer sind, wird stattdessen `place_guess` verwendet.

#### Land (name_staat)

```
Primär:   place_country_name → "Germany"
          ↓ Normalisierung
          "Deutschland"

Fallback: place_guess (letzter Teil bei 2+ Teilen)
          "Berlin, Deutschland" → "Deutschland"
          "Wald, Bayern, DE" → "DE" → "Deutschland"

Minimum:  2 Teile erforderlich
          "Kiel" → "" (zu wenig Information)
```

Die Ländernamen Germany, de, deu und deutschland werden alle in „Deutschland“ umgewandelt (Normalisierung).

#### Bundesland (name_provinz)

```
Primär:   place_state_name
          "Bayern", "Schleswig-Holstein"

Fallback: place_guess (vorletzter Teil bei 3+ Teilen)
          "Berlin, Brandenburg, Deutschland" → "Brandenburg"
          "Wald, Erlangen, Bayern, DE" → "Bayern"

Minimum:  3 Teile erforderlich
```

Das Bundesland wird nur eingetragen, wenn als Land (`name_staat`) Deutschland erkannt wurde. Sonst bleibt das Feld leer, auch wenn kein Land bekannt ist. So wird z. B. der Kanton Bern („Bern, BE, Schweiz“) nicht zu Berlin.

#### Ort (BASIS_ort)

```
Adaptive Logik basierend auf Anzahl der Teile in place_guess:

1-3 Teile: Erster Teil
  "Kiel" → "Kiel"
  "Bosau, Deutschland" → "Bosau"
  "Berlin, Brandenburg, Deutschland" → "Berlin"

4+ Teile: Zweiter Teil
  "Meilwald, Erlangen, Bayern, DE" → "Erlangen"
```

**Option „Ort = Gemeinde aus Koordinaten (amtliche Gemeindegrenzen)“**

`place_guess` enthält oft einen Ortsteil oder den nächstgelegenen Ort statt der Gemeinde, auf deren Gebiet der Fund tatsächlich liegt. Ist die Option aktiviert, bestimmt das Programm `BASIS_ort` stattdessen aus den Koordinaten: Eingetragen wird der amtliche Name der Gemeinde, in deren Fläche der Fundpunkt liegt.

```
place_guess        Koordinate liegt in   → BASIS_ort
"Cottbus"          Gemeinde Jänschwalde  → "Jänschwalde"
"Müggelheim"       Berlin                → "Berlin"
"Schwedt"          Schwedt/Oder          → "Schwedt/Oder"
```

- Bei verdeckten (obscured) Beobachtungen werden die privaten Koordinaten verwendet, sofern sie im Export enthalten sind.
- Funde außerhalb der deutschen Gemeinden (Ausland, Meer) oder ohne Koordinate behalten den Ort aus `place_guess`.
- Ist eine Fundort-Referenzliste gewählt und wird ein Fund einem Referenz-Fundort zugeordnet, haben die Ortsfelder der Referenzliste weiterhin Vorrang.
- Jede Änderung gegenüber `place_guess` wird in der Log-Datei vermerkt (siehe Kapitel 5).
- Die Zuordnung läuft vollständig offline, es werden keine Koordinaten an externe Dienste gesendet.

**Datengrundlage:** Verwaltungsgebiete 1:250 000 (VG250), Gemeindegrenzen, Stand 01.01.2026, unvereinfacht.
Quelle: © GeoBasis-DE / BKG (2026), Lizenz [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0).
Die Datei `assets/vg250_gemeinden.gpkg` wird mit `scripts/build_gemeinden.py` aus dem [BKG-Download](https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/) erzeugt und kann so jährlich aktualisiert werden.

#### Ortslage (BASIS_ortslage)

Hier steht immer „iNaturalist“, außer der Fund wurde einem Fundort aus der Referenzliste zugeordnet. Dann gilt dessen Ortslage (siehe 4.4).

### 4.3 Filter

Bereits erfasste Funde werden aussortiert. Das sind alle Zeilen, bei denen in `field:mykis-erfassung` eines dieser Wörter steht:

| Wörter |
| ------ |
| yes    |
| ja     |

**Option „Versteckte Standorte aussortieren“**

Bei verdeckten (obscured) Beobachtungen verschleiert iNaturalist die öffentlichen Koordinaten. Ist die Option aktiviert, gilt:

| Private Koordinaten (`private_latitude` und `private_longitude`) | Ergebnis                                                                                           |
| ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| beide vorhanden                                                  | Beobachtung bleibt erhalten, die privaten Koordinaten werden für Fundort und MTB verwendet          |
| nicht oder nur teilweise vorhanden                               | Beobachtung wird aussortiert und in der Log-Datei vermerkt (siehe Kapitel 5)                       |

### 4.4 Fundort-Zuordnung

Die Fundort-Zuordnung ist nur aktiv, wenn eine Fundort-Referenzliste ausgewählt ist. Diese Liste braucht die Spalten `mtb`, `ostwert2` und `nordwert2`.

**So funktioniert es:** Für jeden neuen Fundort wird aus den Koordinaten der **16tel-Quadrant** bestimmt (z. B. `1626,34`). Liegt in der Referenzliste ein Fundort im selben 16tel-Quadranten, werden dessen Daten übernommen. Passen mehrere, gewinnt der **nächstgelegene** (tatsächliche Entfernung, berechnet aus `ostwert2`/`nordwert2`).

**Referenz-Fundorte ohne Koordinaten:** Ob sie verwendet werden, hängt davon ab, wie viele Referenz-Fundorte im selben 16tel-Quadranten liegen.

| Referenz-Fundorte im 16tel-Quadranten | Ergebnis                                                                             |
| ------------------------------------- | ------------------------------------------------------------------------------------ |
| genau einer                           | wird übernommen, **auch ohne** Koordinaten                                           |
| mehrere, mindestens einer mit Koordinaten | der nächstgelegene wird übernommen, Einträge ohne Koordinaten bleiben unberücksichtigt |
| mehrere, alle ohne Koordinaten        | keiner wird übernommen, Meldung im Log                                               |

> ⚠️ Die Referenzliste sollte deshalb möglichst immer `ostwert2`/`nordwert2` enthalten.

Gibt es **mehrere** Referenz-Einträge im 16tel-Quadranten, aber **keiner davon hat Koordinaten**, erscheint in der Log-Datei z. B.:

`Fundort-Zuordnung [Zeile 27, iNat ID: 4711] Error: Keiner der Referenz 16tel Quadranten [3647,24] hat Geokoordinaten (ostwert2,nordwert2)`

Das bedeutet: Für diese Beobachtung (Excel-Zeile 27) konnte im Quadranten `3647,24` kein Referenz-Fundort ausgewählt werden – es wird nichts übertragen.

**iNaturalist-Einträge in der Referenzliste:** Einträge mit der Ortslage „iNaturalist“ stammen aus früheren Importen. Ihr Ort ist ungeprüft und oft keine Gemeinde (z. B. „Schleswig-Holstein“ oder „Rieseby Krieseby“). Beim Abgleich würde er auf neue Funde im selben 16tel-Quadranten übertragen, auch bei aktiver Option „Ort = Gemeinde aus Koordinaten“.

Enthält die Liste solche Einträge, fragt das Programm vor der Konvertierung nach:

| Antwort | Ergebnis                                                                                                         |
| ------- | ---------------------------------------------------------------------------------------------------------------- |
| Nein    | Abbruch, die Ziel-Datei bleibt unverändert. Die Einträge können jetzt in der Referenzliste korrigiert oder gelöscht werden. |
| Ja      | Die Konvertierung läuft weiter, die Einträge werden wie alle anderen verwendet und in der Log-Datei vermerkt.      |

In beiden Fällen stehen die betroffenen Einträge in der Datei `…_fundortliste_pruefen.csv` im Ordner `logs`.

**Liste überarbeiten:** Für jeden Eintrag einen richtigen Ort **und** eine eigene Ortslage eintragen oder den Eintrag löschen. Bleibt die Ortslage „iNaturalist“ stehen, fragt das Programm beim nächsten Mal wieder nach. Beim Löschen von unten nach oben arbeiten, sonst stimmen die Excel-Zeilen der CSV-Datei nicht mehr.

> ⚠️ Der Vorschlag ist nur so genau wie die Koordinaten. Stammt ein Eintrag von einer verdeckten (obscured) Beobachtung, kann die vorgeschlagene Gemeinde falsch sein. Ein Hinweis darauf ist ein Ort wie „Schleswig-Holstein“.

**Liste zum Prüfen:** Das Programm prüft bei jeder Konvertierung die ganze Referenzliste. Die Datei `…_fundortliste_pruefen.csv` enthält alle Einträge, die zu prüfen sind. Die Spalte `Hinweis` nennt den Grund:

- **iNaturalist-Eintrag:** Die Ortslage ist „iNaturalist“.
- **Koordinaten in keiner deutschen Gemeinde:** Der Punkt liegt z. B. im Meer oder im Ausland. An der Küste und im Ausland kann das richtig sein.
- **Keine Koordinaten**

`Zeile` ist die Excel-Zeile in der Referenzliste, `Vorschlag_BASIS_ort` die amtliche Gemeinde an den Koordinaten. Nur bei iNaturalist-Einträgen fragt das Programm nach, die anderen meldet es im Protokoll-Fenster und in der Log-Datei.

Folgende Daten werden übertragen:

- BASIS_ort
- BASIS_ortslage
- name_staat
- name_provinz
- MTB
- name_kreis
- hoehenstufe
- ozeanitaet
- zonalitaet

Die originalen Geokoordinaten des neuen Fundortes (`ostwert2`/`nordwert2`) werden dabei gelöscht – der Fundort wird stattdessen über das MTB verortet. Die gelöschten Werte bleiben in der `…_changes.csv` als `ostwert2_original`/`nordwert2_original` erhalten.

#### MTB-Wert in der Referenzliste

Der `mtb`-Wert muss den Quadranten enthalten – mindestens den 16tel-Quadranten. Ein Wert **ohne Komma** (nur die Blatt-Nummer) wird aktuell **nicht** zugeordnet. Ein Punkt (`.`) zählt wie ein Komma.

| `mtb`                         | Wird zugeordnet? |
| ----------------------------- | ---------------- |
| `1626,342` (64tel-Quadrant)   | ✅ ja             |
| `1626,34` (16tel-Quadrant)    | ✅ ja             |
| `1626.34` (Punkt statt Komma) | ✅ ja             |
| `1626` (ohne Komma)           | ❌ nein           |

### 4.5 Namenszuordnung

Die Namenszuordnung ist nur aktiv, wenn eine Namensliste ausgewählt ist. Die Liste braucht diese Spalten (Groß- und Kleinschreibung ist egal):

- `user_login`
- `mykis-name`

Beispiel einer Namensliste:

![Beispiel einer Namensliste](bilder/namensliste.png)

Dazu gibt es noch eine Option:

![Option „Erfasser = user_login“](bilder/option_erfasser.png)

**Option aus (Standard):** Der Erfasser wird aus `user_name` gebildet („Nachname, Vorname“). Ist `user_name` leer, gilt der `user_login`.

**Option an:** Als Erfasser wird der `user_login` eingetragen.

In beiden Fällen hat ein Eintrag in der Namensliste Vorrang.

### 4.6 Wirt

Das Feld **Wirt** wird aus der iNaturalist-Spalte `field:mykis-substrat/-wirt` übernommen. 

Bekannte lateinische Begriffe (Gattungen, Arten, höhere Taxa) werden automatisch in deutsche Bezeichnungen (MykIS) übersetzt – unabhängig von der Groß-/Kleinschreibung im Original. 

Beispiele: `Angiospermae` → `LAUBHOLZ/LAUBBAUM`, `Cervus elaphus` → `Rothirsch`.

 Einträge, die nach der Übersetzung noch immer ein einzelnes Wort ohne Leerzeichen sind (d. h. nur ein Gattungsname, keine Art), erhalten automatisch den Zusatz **` sp.`** (z. B. `Quercus` → `Quercus sp.`). Bereits übersetzte Werte sind davon ausgenommen.

| Lateinisch             | Deutsch                 |
| ---------------------- | ----------------------- |
| Angiospermae           | LAUBHOLZ/LAUBBAUM       |
| Pinopsida              | NADELHOLZ/NADELBAUM     |
| Gliridae               | Bilch                   |
| Harmonia axyridis      | Asiatischer Marienkäfer |
| Capreolus capreolus    | Reh                     |
| Castoridae             | Biber                   |
| Dama dama              | Damwild                 |
| Carnivore              | Fleischfresser          |
| Bos taurus             | Hausrind                |
| Sus scrofa             | Wildschwein             |
| Sus scrofa domestica   | Hausschwein             |
| Capra aegagrus hircus  | Hausziege               |
| Canis lupus familiaris | Hund, Haushund          |
| Coleoptera             | KÄFER                   |
| Coccinellidae          | MARIENKÄFER             |
| Ovis orientalis        | Mufflon                 |
| Equus caballus         | Pferd                   |
| Vulpes vulpes          | Rotfuchs                |
| Cervus elaphus         | Rothirsch               |
| Lepidoptera            | SCHMETTERLINGE          |
| Heteroptera            | WANZEN                  |
| Bubalus arnee          | Wasserbüffel            |
| Oryctolagus cuniculus  | Wildkaninchen           |

> **💡 Eigene Wirte ergänzen:** Die Übersetzungstabelle ist eine bearbeitbare Datei – `assets/wirt_uebersetzungen.csv` (in der gepackten App unter `…\_internal\assets\`). Einfach in Excel öffnen, neue Zeilen im Format `iNaturalist-Name;Mykis-Bezeichnung` ergänzen und speichern. Die Änderungen greifen beim nächsten Konvertieren – ohne Code-Anpassung und ohne Neustart. Fehlt die Datei, verwendet das Programm die oben gezeigten Standardwerte.

### 4.7 Qualität

Das Feld `field:mykis-qualität` aus dem iNaturalist-Export wird über folgende Tabelle in die MykIS-Qualitäts-ID umgewandelt:

| iNaturalist-Wert            | MykIS-ID |
| --------------------------- | -------- |
| unsicher                    | 1        |
| mikroskopiert               | 2        |
| gesichert                   | 4        |
| plausibel                   | 5        |
| Literaturdaten              | 6        |
| sequenziert                 | 7        |
| mikroskopiert + sequenziert | 8        |

**Fallback:** Ist `field:mykis-qualität` leer, aber `field:mykis-its-sequenz` oder `field:dna barcode its:` gefüllt, wird automatisch ID `7` (sequenziert) gesetzt.

**Unbekannte Werte:** Steht ein nicht gelisteter Text im Feld (z. B. Tippfehler), bleibt die Zelle leer und es wird eine Zeile ins Log geschrieben (`Qualität[idx]: unbekannter Wert '...' wird ignoriert`).

## 5. Log

Bei jeder Konvertierung erstellt das Programm automatisch eine **Log-Datei** mit Zeitstempel (z. B. `inat_to_mykis_2026-07-07_14-05-33.log`) im Ordner `logs/`. Sie dient der Qualitätssicherung und zeigt im Detail, wie die Daten gefiltert, umgewandelt und zugeordnet wurden. Das Protokoll-Fenster nennt am Ende den Ordner und alle gespeicherten Dateien.

Die Datei enthält:

- **Statistiken** zur Fundort-Referenzliste (Anzahl Einträge, gefundene `mtb`-Spalte, Anzahl der 16tel-Quadranten) und zum geladenen Shapefile.
- **Einzelzeilen** zu jeder Umwandlung und jedem aussortierten oder fehlerhaften Datensatz.

Die meisten Einzelzeilen nennen den Schritt, die Excel-Zeile im iNaturalist-Export und die iNaturalist-ID. Steht stattdessen nur eine Zahl in Klammern, z. B. `[12]`, gilt: **Excel-Zeile = Zahl + 2**. Die Pfeile (`→`) zeigen jeweils *alt → neu*.

### Log-Einträge

| Eintrag (Beispiel)                                                                                          | Bedeutung                                                                                         |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `Fundort-Zuordnung [Zeile 2, iNat ID: 4711] 1626,342 → 1626.342: BASIS_ortslage: 'iNaturalist' → 'OT …'`    | Der Fund wurde einem Referenz-Fundort zugeordnet (je Feld alt → neu).                          |
| `Fundort[12] Fehler: Koordinate (...) liegt nicht in Deutschland (außerhalb der TK25)`                      | Die Koordinaten liegen außerhalb der deutschen TK25-Karte – keine MTB-Zuordnung.                  |
| `Fundort[7] Fehler: keine gültige Koordinate (...)`                                                         | Der Datensatz hat keine (gültigen) Koordinaten.                                                   |
| `Fundort-Zuordnung [Zeile 27, iNat ID: 4711] Error: Keiner der Referenz 16tel Quadranten [3647,24] hat Geokoordinaten (...)` | Im Quadranten liegen mehrere Referenzeinträge, aber keiner davon hat Koordinaten (siehe 4.4).     |
| `Warnung: 2 Referenz-Einträge ohne Quadrant werden keinem Fund zugeordnet (z.B. 1626)`                      | Referenzeinträge mit MTB ohne Komma/Quadrant werden ignoriert (siehe 4.4).                        |
| `Erfassungs-Filter (bereits erfasst) [Zeile 27, iNat ID: 4711]: Amanita muscaria`                                     | Aussortiert, weil `field:mykis-erfassung` = Ja/Yes ist.                                           |
| `Standort-Filter (obscured) [Zeile 9, iNat ID: 4711]: Boletus edulis`                                       | Aussortiert, weil `geoprivacy` = obscured ist und keine privaten Koordinaten vorliegen (nur wenn die Option aktiv ist, siehe 4.3). |
| `Gemeinde-Zuordnung [iNat ID: 4711] 'Cottbus' → 'Jänschwalde'`                                              | Der Ort wurde über die Gemeindegrenzen ersetzt (nur wenn die Option aktiv ist, siehe 4.2).        |
| `Wirt-Konvertierung [Zeile 5, iNat ID: 4711]: 'coleoptera' → 'KÄFER'`                                                           | Der Wirt-Wert wurde übersetzt bzw. um „ sp." ergänzt.                                             |
| `Namenskonvertierung:[3] user_login 'maxm': 'M, Max' → 'Mustermann, Max'`                                   | Der Erfasser wurde über die Namensliste ersetzt.                                                  |
| `Qualität[9]: unbekannter Wert '...' wird ignoriert`                                                        | Im Feld `field:mykis-qualität` stand ein nicht gelisteter Wert; die Zelle bleibt leer.            |

**Beispiel (Auszug):**

```
Info: Referenzdatei geladen: 5808 Spalten
Info: MTB-Spalte gefunden als 'mtb'
Shapefile geladen: 2980 MTB-Blätter
Referenz Datei Einträge: 5808
Referenz Datei verschiedene 16tel Quadranten: 1778
Fundort-Zuordnung [Zeile 2, iNat ID: 4711] 1626,342 → 1626.342: BASIS_ortslage: 'iNaturalist' → 'OT Hasseldieksdamm Hofholz', BASIS_ort: 'Kiel' → 'Kiel', name_provinz: '' → 'Schleswig-Holstein', name_kreis: 'nan' → 'Kiel', …
```

### Zusätzliche CSV-Dateien

Zusätzlich zur `.log`-Datei erzeugt das Programm – je nach gewählten Listen – strukturierte CSV-Dateien mit demselben Zeitstempel (`;`-getrennt, direkt in Excel zu öffnen).

| Datei                | Wird erstellt             | Inhalt                                                                                                                                                                                                 |
| -------------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `…_changes.csv`      | mit Fundort-Referenzliste | Eine Zeile je zugeordnetem Fundort mit den originalen Geokoordinaten (`ostwert2_original`/`nordwert2_original`) und allen Feldänderungen (`MTB_alt`/`MTB_neu` und je Ortsfeld ein `_alt`/`_neu`-Paar). |
| `…_fundortliste_pruefen.csv` | mit Fundort-Referenzliste, wenn sie Einträge enthält, die zu prüfen sind | Alle diese Einträge mit Excel-Zeile, Ort, Vorschlag für den Ort, Hinweis, MTB und Koordinaten (siehe 4.4). |
| `…_namen.csv`        | mit Namensliste           | Eine Zeile je ersetztem Erfasser: `id`, `user_id`, `user_login`, `user_name`, `erfasser_alt`, `erfasser_neu`.                                                                                          |
| `…_namen_unique.csv` | mit Namensliste           | Wie oben, aber jeder Name nur **einmal**, mit Spalte `anzahl` (wie oft er vorkam).                                                                                                                     |

**Achtung bei der Spalte `id`:** Sie ist in den beiden Dateien unterschiedlich gezählt. Wer Zeilen aus beiden vergleichen will, muss umrechnen.

| Datei           | Bedeutung von `id`                                   | Excel-Zeile im iNaturalist-Export |
| --------------- | ---------------------------------------------------- | --------------------------------- |
| `…_changes.csv` | Excel-Zeile (`ref_id` ebenso, in der Referenzliste)  | `id`                              |
| `…_namen.csv`   | Datensatz-Index, beginnt bei 0                       | `id` + 2                          |

## 6. Best Practices

### 6.1 Vorbereitung des iNaturalist-Exports

[Beobachtungen exportieren · iNaturalist](https://www.inaturalist.org/observations/export?projects%5B%5D=mykis-kartierung) 

![MykIS-Felder im iNaturalist-Export](bilder/export_mykis_felder.png)

In der Standardauswahl werden die MykIS-Felder nicht mitexportiert. Empfehlung: alle MykIS-Felder auswählen.

Diese Felder verwendet die Konvertierung:

- field:mykis-leg.
- field:mykis-det.
- field:mykis-stadium
- field:mykis-substrat_zustand
- field:mykis-substrat/-wirt
- field:mykis-substrat_organ
- field:mykis-wuchsstelle
- field:mykis-pflanzengesellschaft
- field:mykis-bemerkung
- field:mykis-verbleib
- field:mykis-beleg-nr.
- field:mykis-qualität
- field:mykis-its-sequenz
- field:mykis-erfassung

Diese Felder sind wichtig, damit Land und Bundesland richtig eingetragen werden:

- place_country_name
- place_state_name

Am besten unter „Geo“ alle Felder auswählen:

![Geo-Felder im iNaturalist-Export](bilder/export_geo.png)

### 6.2 Backup-Strategie

Vor jedem Anhängen eine Kopie der bestehenden Datei machen.

## 7. Fehlerbehebung

#### Spalten stimmen nicht überein

**Problem:** Beim Anhängen haben die Dateien unterschiedliche Spalten

**Ursache:**

- Die bestehende Datei hat ein veraltetes Format

**Lösung:**

1. Im Protokoll-Fenster prüfen, welche Spalten fehlen
2. Entscheiden, ob fortgefahren werden soll (neue Spalten werden hinzugefügt)
3. Alternativ: den alten iNaturalist-Export neu konvertieren

---

## 8. Versions-Historie

### v0.17.0 (2026-12-13)

- Neu: Warnung, wenn die Fundort-Referenzliste alte iNaturalist-Einträge enthält, mit CSV-Liste und Ortsvorschlag (siehe 4.4)
- Neu: Rückfrage, bevor eine vorhandene Ziel-Datei überschrieben wird
- „Versteckte Standorte aussortieren“ behält verdeckte (obscured) Funde, wenn die privaten Koordinaten vorhanden sind (siehe 4.3)
- Größeres Protokoll-Fenster, das am Ende alle gespeicherten Log-Dateien nennt
- Bugfix: Der nächstgelegene Fundort wird nach tatsächlicher Entfernung bestimmt, einige Funde bekommen dadurch einen anderen Fundort als bisher
- Bugfix: Beim Anhängen bleiben die vorhandenen Zeilen unverändert (z. B. Beleg-Nr. `00123`)

### v0.16.0 (2026-11-30)

- Neue Option „Ort = Gemeinde aus Koordinaten“: `BASIS_ort` wird über die amtlichen Gemeindegrenzen (BKG VG250) aus den Koordinaten bestimmt statt aus `place_guess` (siehe 4.2)
- Bugfix: Bei verdeckten Beobachtungen (geoprivacy = obscured) wurden die privaten Originalkoordinaten nicht übernommen
- Bugfix Namensliste: `user_login` wird jetzt ohne Groß-/Kleinschreibung abgeglichen
- 

### v0.15.0 (2026-08-26)

- Ausgabe Logs verbessert. Nun stehen Excel Zeilen und Inaturlist Id vorne, um einen bessere nachvollziebarkeit zu haben.

### v0.14.0 (2026-07-15)

- bugfix iNaturalist Spaltennamen nur mit korrekter Groß-&Kleinschreibung wurde der das Feld konvertiert, umgeändert so dass Groß & Kleinschreibung nicht beachtet wird.
- Bugfix bei bereits übersetzten Wirt z.b LAUBHOLZ/LAUBBAUM wurde in LAUBHOLZ/LAUBBAUM sp. konvertiert

### v0.13.0 (2026-07-08)

- bugfix bei Name field:mykis-Beleg-Nr. --> darum wurde nicht auf das Feld beleg_nr kopiert
- Speicher der Datei Files (Ziel-Datei, Fundort-referenz, Namensliste)

### v0.12.0 (2026-07-07)

- bugfix: Übersetzung "sus scrofa" : "Wildschwein"
- field:mykis-qualität das Feld gelesen und mit einer Mapping Tabelle umgewandelt (z.b: unsicher --> 1) und auf das Feld Qualität geschrieben
- Wirt Übersetzungen kann man selber anpassen
  - Pfad: inaturalist-to-mykis\_internal\assets\wirt_uebersetzungen.csv
- Log:
  - Mehr ausgaben in .log
  - xxx_changes.csv hinzugefügt --> zeigt Details zur Fundort Zuordnung
  - xxx_namen.csv hinzugefügt --> zeigt Details zur Namens Zuordnung
  - xxx_name_unique.csv hinzugefügt --> zeigt Details zur Namens Zurodnung
- Auf das Mykis -Feld verbleib wird jetzt das iNaturalist Feld: field:mykis-verbleib kopiert
- Auf das Mykis -Feld beleg_nr wird jetzt das iNaturalist Feld: field:mykis-beleg-nr kopiert
- Standort Filter (geoprivacy = obscured) hinzugefügt (Versteckte Fundorte werden nicht konvertiert)
- GUI Option Standort Filter aktivieren/deaktivieren
- Feld Ungenauigkeit Ausgabe von Punkt auf Komma geändert

### v0.11.0 (2026-05-21)

- Wirt: Übersetzung taxonomischer Begriffe (z. B. „Angiospermae" → „LAUBHOLZ/LAUBBAUM")

#### v0.10.0 (2026-05-18)

- Auf das Mykis Feld "Qualität" wird jetzt "sequenziert" geschrieben, wenn etwas in den iNaturalist Felder  "field:mykis-its-sequenz" , "field:dna barcode its:" steht

- Namenkonvertierungsdatei: user_login wird konvertiert zu mykis-name

- Option "Erfasser = user_login": Neue Checkbox übernimmt den user_login unverändert als Erfasser. Einträge aus der Namenskonvertierungs-Datei werden weiterhin angewendet.

- Koordinaten-Normalisierung: Ganzzahlige Koordinaten ohne Dezimaltrennzeichen werden automatisch korrekt geparst (z.B. "51232" → 51.232). Erkennung erfolgt automatisch anhand der ersten Ziffer (Deutschland: Breite 47–55°N, Länge 6–15°O).

- Wirtsnamen:  Gattungsnamen werden automatisch mit "sp." ergänzt (z.B. "Quercus" → "Quercus sp.").

#### v0.9.0 (2026-04-13)

- Auf das Mykis -Feld Foto_Zeichnung wird jetzt "iNNr: + INaturlist ID" geschrieben z.b: iNNr:260724269
- Auf das Mykis -Feld art_bemerkung wird jetzt das iNaturalist Feld: field:mykis-bemerkung kopiert
- Auf das Mykis -Feld Ungenauigkeit wird jetzt das iNaturalist Feld: positional_accuracy kopiert
- bugfix log File
  - Fundort ID Anzeige bei Fehler
  - Fundort ID Anzeige, wenn Referenz Fundort keine Geokoordinaten haben
- bugfix Feld ART --> es wurde bisher nur das zweite Wort als Art verwendet 
  - alt: Fuligo    septica rufa --> septica    
  - jetzt: Fuligo    septica rufa --> septica rufa

#### v0.8.0 (2026-03-26)

- Namen und Kommentare Änderung

#### v0.7.0 (2026-03-15)

- Berechnung 64tel Quadrant MTB (1626,232) anstatt 16tel Quadrant MTB (1626,23)

- Fundort Zuordnung mithilfe einer Referenzliste, die man auswählen kann. Nur bei ausgehählter Liste wird die Fundort Zuordnung aktiviert

#### v0.6.0 ( 2026-03-11)

- bugfix: feld von iNaturalist "description" wird nun in das mykdaten Feld "substrat_text" kopiert anstatt 

- bugfix: feld von iNaturalist "field:mykis-substrat/-wirt" wird nun in das mykdaten Feld "Wirt" kopiert anstatt

- Namefeld angepasst: Wenn user_name aus mehreren Teilen besteht (z.b: Max Mustermann), wird der  erste Teil nach hinten geschoben und davor ein Beistrich eingefügt --> Mustermann, Max (Festlegung laut DFGM)

- 16tel Quadrant  MTB Konvertierung hinzugefügt in Feld mykdaten "MTB"

### v0.5.0 (2026-02-23)

- Bugfix: iNaturalist Datei kompatibiltät verbessert: Fehler beim Einlesen gefixed

- Bugfix: Fehler beim öffnen der exportierten Datei in Excel 

#### v0.4.0 (2026-02-21)

- mykdaten Spalte "Nachweisquelle" --> Ausgabe:  "iNaturalist"

- mykdaten Spalte "Foto_Zeichnung" --> Ausgabe "D"

- mykddaten Spalte "art_bemerkung" --> Ausgabe Spalte "url" von iNaturalist Export

- mykddaten Spalte "sonderstandort" --> Ausgabe Spalte "field:mykis-pflanzengesellschaft" von iNaturalist Export

- mykdaten Spalte "Basis_ortslage" --> Ausgabe: "iNaturalist"

- mykdaten Spalte "name_provinz" --> Ausgabe Bundesländer mit Filterung & Normalisierung

- iNaturalist Datei wird gefilter durch das Feld "field:mykis-erfassung"

#### v0.3.0 (2026-02-16) – Anhänge-Funktion & Ortsdaten-Verbesserungen

**Neue Features:**

- **xls Datei export**

- **Anhängen an bestehende Dateien**
  
  - Neue Checkbox-Option in der GUI
  - Ausgabedatei-Feld dient als Anhänge-Datei im Anhänge-Modus
  - Button-Text passt sich automatisch an ("Datei zum Anhängen wählen…")
  - Intelligente Spalten-Kompatibilitätsprüfung
  - Warnung bei unterschiedlichen Spalten mit Benutzer-Bestätigung
  - Detaillierte Protokoll-Ausgabe (Vorher/Hinzugefügt/Gesamt)

- **Ortsdaten-Extraktion**
  
  - Strukturierte iNaturalist-Felder haben Vorrang
  - Automatischer Fallback auf `place_guess` bei fehlenden Daten
  - Ländernamen-Normalisierung ("Germany" / "DE" → "Deutschland")
  - `name_staat`: Fallback auf letzten Teil bei 2+ Teilen
  - `name_provinz`: Fallback auf vorletzten Teil bei 3+ Teilen
  - `BASIS_ort`: Adaptive Logik (1-3 Teile → 1. Teil, 4+ Teile → 2. Teil)
  - `BASIS_ortslage`: Fallback auf ersten Teil bei 4+ Teilen

---

#### v0.2.0

**Neue Features:**

- Sammler/Bestimmer aus `user_name` / `user_login`
- Output XLSX/CSV
- Input: CSV, XLSX,
- Init Konvertierung iNaturalist → Mykis
- Datum-Formatierung (TT.MM.JJJJ)
- Koordinaten-Export

---
