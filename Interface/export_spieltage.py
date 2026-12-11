"""Aufruf: python export_spieltage.py /Pfad/zum/Projekt"""

import json
import sys

from DatenSammlung import Datenverarbeitung
from pathlib import Path

ziel = Path(__file__).resolve().parent
projekt = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ziel.parent
sys.path.insert(0, str(projekt))


archiv = {}
for liga, daten in enumerate(
    Datenverarbeitung.lade_daten(projekt / "DatenSammlung" / "deutschland"), 1
):
    if daten.empty:
        continue
    for jahr, saison in daten.groupby("jahr"):
        runden = {}
        for tag, spiele in saison.groupby("spieltag"):
            spalten = [
                "heim",
                "auswaerts",
                "tore_heim",
                "tore_auswaerts",
                "punkte_heim",
                "punkte_auswaerts",
            ]
            runden[int(tag)] = json.loads(spiele[spalten].to_json(orient="values"))
        if runden:
            archiv.setdefault(liga, {})[int(jahr)] = runden
if not archiv:
    raise ValueError("Keine Spieltage gefunden.")
(ziel / "saisons.js").write_text(
    "window.saisons = " + json.dumps(archiv, ensure_ascii=False) + ";\n", encoding="utf-8"
)
print("Exportiert:", sum(map(len, archiv.values())), "Liga-Saisons")
