
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))

from DatenSammlung.Datenverarbeitung import (
    ergebnis_spalten,
    heimvorteil_pro_saison,
    lade_daten,
    parse_datei,
)


BEISPIEL = """\
= Deutsche Bundesliga 2012/13

▪ Matchday 1
  Fri Aug 24 2012
    20:30  Borussia Dortmund  v Werder Bremen  2-1 (1-0)
  Sat Aug 25
    15:30  SC Freiburg  v 1. FSV Mainz 05  1-1 (0-0)
"""


def schreibe(pfad, text):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(text, encoding="utf-8")
    return pfad


def test_spiele_einlesen(tmp_path):
    datei = schreibe(tmp_path / "spiele.txt", BEISPIEL)
    spiele = parse_datei(datei, 2012)

    assert len(spiele) == 2

    s = spiele[0]
    assert s["heim"] == "Borussia Dortmund"
    assert s["auswaerts"] == "Werder Bremen"
    assert s["tore_heim"] == 2
    assert s["tore_auswaerts"] == 1
    assert s["ht_heim"] == 1
    assert s["ht_auswaerts"] == 0


@pytest.mark.parametrize(
    "th, ta, erwartet",
    [
        (2, 1, "Heimsieg"),
        (0, 3, "Auswärtssieg"),
        (1, 1, "Remis"),
    ]
)
def test_ergebnisarten(th, ta, erwartet):
    df = pd.DataFrame({
        "heim": ["H"],
        "auswaerts": ["G"],
        "tore_heim": [th],
        "tore_auswaerts": [ta],
    })

    result = ergebnis_spalten(df)

    assert result.iloc[0]["ergebnis"] == erwartet


def test_lade_daten(datenordner):
    df1, df2, df3 = lade_daten(datenordner)

    assert len(df1) == 2
    assert len(df2) == 2
    assert len(df3) == 2

    assert all(
        isinstance(df, pd.DataFrame)
        for df in [df1, df2, df3]
    )


def test_fehlende_dateien(tmp_path):
    d = tmp_path / "daten"

    schreibe(
        d / "2012-13" / "1_liga.txt",
        BEISPIEL
    )

    df1, df2, df3 = lade_daten(d)

    assert len(df1) == 2
    assert df2.empty
    assert df3.empty


# 5. Saison-Auswertung funktioniert
def test_saison_auswertung(datenordner):
    df1, _, _ = lade_daten(datenordner)

    ergebnis = heimvorteil_pro_saison(df1)

    assert len(ergebnis) == 1
    assert ergebnis["spiele"].iloc[0] == 2
    assert "heimvorteil_punkte" in ergebnis.columns
