# Datenablage: Fußball-Ergebnisse

Dieses Dokument beschreibt, wie die Rohdaten gespeichert sind und wie sie eingelesen werden.

## 1. Ordnerstruktur

```
daten/
├── 2012-13/
│   ├── 1_<beliebig>.txt      (immer vorhanden)
│   ├── 2_<beliebig>.txt      (optional)
│   └── 3_<beliebig>.txt      (optional)
├── 2013-14/
│   ├── 1_<beliebig>.txt
│   └── 2_<beliebig>.txt
└── ...
```

### Ordnernamen

- Ein Ordner pro Saison, benannt nach der Saison, z. B. `2012-13`.
- **Maßgeblich sind nur die ersten 4 Zeichen.** Sie ergeben das Startjahr der Saison (`2012-13` → `2012`).
- Ordner, deren Name nicht mit einer Jahreszahl beginnt, werden ignoriert.

### Dateinamen

- Dateien sind einfache Textdateien (`.txt`, UTF-8).
- **Maßgeblich ist nur das erste Zeichen** des Dateinamens. Der Rest ist frei wählbar.

| Erstes Zeichen | Bedeutung  | Vorhanden             |
| -------------- | ---------- | --------------------- |
| `1`            | Dateityp 1 | immer                 |
| `2`            | Dateityp 2 | nicht in jeder Saison |
| `3`            | Dateityp 3 | nicht in jeder Saison |

Dateien mit anderem ersten Zeichen werden ignoriert.

## 2. Aufbau einer TXT-Datei

Jede Datei enthält die Spiele einer Saison, gegliedert in Kopfzeilen, Spieltage, Datumszeilen und Spielzeilen.

```
= Deutsche Bundesliga 2012/13

# Date       Fri Aug 24 2012 - Sat May 18 2013 (267d)
# Teams      18
# Matches    306

▪ Matchday 1
  Fri Aug 24 2012
    20:30  Borussia Dortmund       v Werder Bremen            2-1 (1-0)
  Sat Aug 25
    15:30  Bor. Mönchengladbach    v 1899 Hoffenheim          2-1 (1-0)
           SC Freiburg             v 1. FSV Mainz 05          1-1 (0-0)
           Fortuna Düsseldorf      v Bor. Mönchengladbach     0-0
```

### Zeilentypen

| Zeile     | Beispiel                               | Bedeutung                                                             |
| --------- | -------------------------------------- | --------------------------------------------------------------------- |
| Titel     | `= Deutsche Bundesliga 2012/13`        | Name von Liga und Saison                                              |
| Metadaten | `# Teams      18`                      | Zeitraum, Anzahl Teams, Anzahl Spiele (nur informativ)                |
| Spieltag  | `▪ Matchday 1`                         | Beginn eines neuen Spieltags                                          |
| Datum     | `Sat Aug 25`                           | Spieltag-Datum, gilt für alle folgenden Spiele bis zum nächsten Datum |
| Spiel     | `15:30  Heim   v Auswärts   2-1 (1-0)` | ein einzelnes Spiel                                                   |

### Aufbau einer Spielzeile

```
<Uhrzeit>  <Heimteam>  v  <Auswärtsteam>  <Tore Heim>-<Tore Auswärts>  (<Halbzeit Heim>-<Halbzeit Auswärts>)
```

- **Uhrzeit** steht nur beim ersten Spiel eines Zeitblocks. Folgende Zeilen ohne Uhrzeit haben dieselbe Anstoßzeit.
- Das Trennzeichen zwischen den Teams ist ein einzelnes **`v`**.
- Das **Endergebnis** steht immer als `Heim-Auswärts`.
- Der **Halbzeitstand** in Klammern ist optional und fehlt z. B. bei `0-0`.

### Besonderheiten

- **Jahr im Datum:** Nur die erste Datumszeile enthält oft das Jahr (`Fri Aug 24 2012`), spätere nicht (`Sat Aug 25`). Das fehlende Jahr wird aus dem Ordnernamen abgeleitet: Monate ab Juli gehören zum Startjahr, Januar bis Juni zum Folgejahr.
- **Teamnamen** sind nicht normiert (z. B. `Bor. Mönchengladbach`, `1899 Hoffenheim`). Sie können sich zwischen Saisons oder Quellen unterscheiden und müssen vor Vergleichen ggf. vereinheitlicht werden.
- **Leerzeilen** und Zeilen mit `#` werden ignoriert.
- Spielzeilen ohne Ergebnis (abgesagt, noch nicht gespielt) werden übersprungen.

## 3. Einlesen in Pandas

Das Skript `lade_daten.py` liest alle Ordner ein und liefert **drei DataFrames**, je einen pro Dateityp:

```python
from lade_daten import lade_daten, heimvorteil_pro_saison, heimvorteil_pro_team

df1, df2, df3 = lade_daten("daten")
```

- `df1` enthält die Spiele aller Dateien mit Präfix `1`, `df2` die mit `2`, `df3` die mit `3`.
- Gibt es einen Typ gar nicht, ist der zugehörige DataFrame leer (`df.empty`).
- Eine Zeile entspricht einem Spiel.

### Spalten der DataFrames

| Spalte                            | Beschreibung                                         |
| --------------------------------- | ---------------------------------------------------- |
| `liga`                            | Titel aus der Kopfzeile der Datei                    |
| `spieltag`                        | Nummer des Spieltags                                 |
| `datum`                           | Spieldatum (`datetime`)                              |
| `uhrzeit`                         | Anstoßzeit (`HH:MM`)                                 |
| `heim`, `auswaerts`               | Teamnamen                                            |
| `tore_heim`, `tore_auswaerts`     | Endergebnis                                          |
| `ht_heim`, `ht_auswaerts`         | Halbzeitstand (leer, falls nicht angegeben)          |
| `tordifferenz`                    | Heimtore minus Auswärtstore (positiv: Heimteam vorn) |
| `ergebnis`                        | `Heimsieg`, `Auswärtssieg` oder `Remis`              |
| `sieger`                          | Name des Siegerteams oder `Remis`                    |
| `siegmarge`                       | Betrag der Tordifferenz (wie hoch gewonnen wurde)    |
| `punkte_heim`, `punkte_auswaerts` | Punkte (3 / 1 / 0)                                   |
| `jahr`                            | Startjahr der Saison (aus Ordnername)                |
| `ordner`, `datei`                 | Herkunft des Spiels                                  |

## 4. Heimvorteil

Der Heimvorteil wird als Differenz zwischen Heim- und Auswärtsleistung berechnet. Positive Werte bedeuten, dass Heimteams im Schnitt besser abschneiden.

```python
heimvorteil_pro_saison(df1)   # Entwicklung über die Jahre
heimvorteil_pro_team(df1)     # Heimvorteil je Verein
```

| Kennzahl             | Berechnung                            |
| -------------------- | ------------------------------------- |
| `heimvorteil_tore`   | Ø Heimtore − Ø Auswärtstore           |
| `heimvorteil_punkte` | Ø Heimpunkte − Ø Auswärtspunkte       |
| `heimsiegquote`      | Anteil der Heimsiege an allen Spielen |

## 5. Bekannte Einschränkungen

- Das Skript wurde mit Beispieldaten getestet. Zeilen, die vom beschriebenen Muster abweichen (z. B. Verlängerung, Elfmeterschießen), werden möglicherweise nicht erkannt.
- Die Teamnamen sind nicht vereinheitlicht.
- Die Bedeutung der Dateitypen 1 bis 3 (z. B. Liga-Ebene) ist hier nicht festgelegt und sollte ergänzt werden: `1 = ...`, `2 = ...`, `3 = ...`.
