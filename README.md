# <Bergstrasse>: <Historische Tabellen und Prognossen >

## What it does

Fußballfans können zwei Vereine derselben deutschen Liga auswählen, die Wahrscheinlichkeiten für Heimsieg, Unentschieden und Auswärtssieg vergleichen und ein Spiel simulieren. In der Spieltagsübersicht sehen sie die Ergebnisse einer Runde und den Tabellenstand bis einschließlich des akutellen Spieltags. Die historischen Ergebnisse stammen aus dem mitgelieferten Archiv. Die Prognosen der Offline-Demo dienen zur Veranschaulichung.

## How to start it 

python server.py ausführen
Beim Start trainiert der Server das Modell einmal auf allen historischen Spielen (Fortschritt im Terminal) 
Ausgegebene Adresse kopieren und im Browser öffnen


Bei der Prognosen können 2 Vereine aus der gleichen Liga verglichen werden, nach
Sieg-, Unentschieden- und Niederlagenwarscheinlichkeit, dadurch wird dann ein zufälliger Sieger entschieden aufgrund der Warscheinlichkeiten. Heimteams haben dabei noch auf Vergangenheitsdaten bestimmten Heimspielvorteil.

Bei den historischen Tabellen können verschiedene Saisons ausgewählt werden und ein jeweiliger Spieltag aus der Saison.

## The data

Quelle: openfootball/deutschland. Die Dateien in DatenSammlung/deutschland/ stammen von dort
Umfang: ca. 2,7 MB Textdateien im Repository. Nach dem Einlesen sind es 13.281 Spiele:
Liga	          |      Saisons	          | Spiele
1. Bundesliga	|2010/11 bis 2026/27	| 4.932
2. Bundesliga	|2012/13 bis 2025/26	| 4.077
3. Liga	     |2014/15 bis 2025/26	| 4.272

Einlesen: DatenSammlung/Datenverarbeitung.py
Das Dateiformat steht in DatenSammlung/ReadMeDataStructure.md.
Vereinswappen (Interface/static/wappen/, 89 JPG-Dateien)


### What the data reflects, and what it doesn't

Die Daten zeigen nur Mannschaften und Spielergebnisse pro Spiel. In der Prognose wird nur ein SIEG, UNENTSCHIEDEN oder NIEDERLAGE gezeigt. Keine Ergebnisse.

Die Daten zeigen keine Wechsel oder Aufstellungen, Statistiken zum Spiel oder Transfers
  


## Team

| Member | GitHub        | Main work packages |
| Marc   | MarcSchaefer1 | Elo-Modell + Datenverarbeitung                              | 
| Luca   | Ruppe4        | Interface + server + aktuelle_Vereine                       |
| Flo    | florire23-prog| Historische Tabellen Berechnung + Interface + Datensammlung |


