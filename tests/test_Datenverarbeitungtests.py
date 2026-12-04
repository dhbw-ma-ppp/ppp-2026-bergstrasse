"""
Tests für lade_daten.py

Ausführen:   pytest -v test_lade_daten.py
Benötigt:    pip install pytest pandas
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from DatenSammlung.Datenverarbeitung import (
    ergebnis_spalten,
    heimvorteil_pro_saison,
    heimvorteil_pro_team,
    lade_daten,
    parse_datei,
)

BEISPIEL = """\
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
           FC Augsburg             v Fortuna Düsseldorf       0-2 (0-0)
           SpVgg Greuther Fürth    v Bayern München           0-3 (0-1)
    18:30  Eintracht Frankfurt     v Bayer Leverkusen         2-1 (0-1)

▪ Matchday 2
  Sat Sep 1
    18:30  Fortuna Düsseldorf      v Bor. Mönchengladbach     0-0
"""


def schreibe(pfad: Path, text: str) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(text, encoding="utf-8")
    return pfad


def spiel_text(heim="A", ausw="B", tore="1-0"):
    return (
        f"= Liga 2000/01\n\n▪ Matchday 1\n  Sat Aug 12 2000\n    15:30  {heim}  v {ausw}  {tore}\n"
    )


@pytest.fixture
def beispiel_datei(tmp_path):
    return schreibe(tmp_path / "2012-13" / "1_bundesliga.txt", BEISPIEL)


@pytest.fixture
def spiele(beispiel_datei):
    return parse_datei(beispiel_datei, 2012)


# =============================================================================
# parse_datei: Grunddaten
# =============================================================================
class TestParseGrunddaten:
    def test_anzahl_spiele(self, spiele):
        assert len(spiele) == 7

    def test_liga_aus_kopfzeile(self, spiele):
        assert all(s["liga"] == "Deutsche Bundesliga 2012/13" for s in spiele)

    def test_erstes_spiel_komplett(self, spiele):
        s = spiele[0]
        assert s["heim"] == "Borussia Dortmund"
        assert s["auswaerts"] == "Werder Bremen"
        assert s["tore_heim"] == 2
        assert s["tore_auswaerts"] == 1
        assert s["ht_heim"] == 1
        assert s["ht_auswaerts"] == 0
        assert s["spieltag"] == 1
        assert s["uhrzeit"] == "20:30"

    def test_tore_sind_ganzzahlen(self, spiele):
        for s in spiele:
            assert isinstance(s["tore_heim"], int)
            assert isinstance(s["tore_auswaerts"], int)

    def test_teamnamen_ohne_leerzeichen_am_rand(self, spiele):
        for s in spiele:
            assert s["heim"] == s["heim"].strip()
            assert s["auswaerts"] == s["auswaerts"].strip()

    @pytest.mark.parametrize(
        "index, heim, ausw",
        [
            (1, "Bor. Mönchengladbach", "1899 Hoffenheim"),
            (2, "SC Freiburg", "1. FSV Mainz 05"),
            (3, "FC Augsburg", "Fortuna Düsseldorf"),
            (4, "SpVgg Greuther Fürth", "Bayern München"),
        ],
    )
    def test_teamnamen_mit_punkten_zahlen_umlauten(self, spiele, index, heim, ausw):
        assert spiele[index]["heim"] == heim
        assert spiele[index]["auswaerts"] == ausw


# =============================================================================
# parse_datei: Spieltage
# =============================================================================
class TestParseSpieltag:
    def test_spieltag_wechselt(self, spiele):
        assert [s["spieltag"] for s in spiele] == [1, 1, 1, 1, 1, 1, 2]

    def test_zweistelliger_spieltag(self, tmp_path):
        text = "= L\n\n▪ Matchday 34\n  Sat May 18 2013\n    15:30  A  v B  1-0\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert s[0]["spieltag"] == 34

    def test_spiel_vor_erstem_spieltag_hat_none(self, tmp_path):
        text = "= L\n  Sat Aug 12 2000\n    15:30  A  v B  1-0\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2000)
        assert s[0]["spieltag"] is None


# =============================================================================
# parse_datei: Datum
# =============================================================================
class TestParseDatum:
    def test_datum_mit_jahr(self, spiele):
        assert spiele[0]["datum"] == pd.Timestamp("2012-08-24")

    def test_datum_ohne_jahr_im_august(self, spiele):
        assert spiele[1]["datum"] == pd.Timestamp("2012-08-25")

    def test_datum_ohne_jahr_im_september(self, spiele):
        assert spiele[-1]["datum"] == pd.Timestamp("2012-09-01")

    def test_datum_gilt_fuer_folgespiele(self, spiele):
        assert spiele[1]["datum"] == spiele[2]["datum"] == spiele[3]["datum"]

    @pytest.mark.parametrize(
        "monat, erwartet_jahr",
        [
            ("Jul", 2012),
            ("Aug", 2012),
            ("Sep", 2012),
            ("Oct", 2012),
            ("Nov", 2012),
            ("Dec", 2012),
            ("Jan", 2013),
            ("Feb", 2013),
            ("Mar", 2013),
            ("Apr", 2013),
            ("May", 2013),
            ("Jun", 2013),
        ],
    )
    def test_jahr_wird_aus_saison_abgeleitet(self, tmp_path, monat, erwartet_jahr):
        text = f"= L\n▪ Matchday 1\n  Sat {monat} 10\n    15:30  A  v B  1-0\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert s[0]["datum"].year == erwartet_jahr

    def test_explizites_jahr_hat_vorrang(self, tmp_path):
        text = "= L\n▪ Matchday 1\n  Sat Jan 10 2020\n    15:30  A  v B  1-0\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert s[0]["datum"].year == 2020

    def test_einstelliger_tag(self, tmp_path):
        text = "= L\n▪ Matchday 1\n  Sat Sep 1\n    15:30  A  v B  1-0\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert s[0]["datum"] == pd.Timestamp("2012-09-01")

    def test_datum_ist_timestamp(self, spiele):
        assert all(isinstance(s["datum"], pd.Timestamp) for s in spiele)


# =============================================================================
# parse_datei: Uhrzeit
# =============================================================================
class TestParseUhrzeit:
    def test_uhrzeit_wird_an_folgezeilen_vererbt(self, spiele):
        assert [s["uhrzeit"] for s in spiele[1:5]] == ["15:30"] * 4

    def test_neue_uhrzeit_ueberschreibt(self, spiele):
        assert spiele[5]["uhrzeit"] == "18:30"

    def test_uhrzeit_wird_bei_neuem_datum_zurueckgesetzt(self, tmp_path):
        text = (
            "= L\n▪ Matchday 1\n"
            "  Fri Aug 24 2012\n    20:30  A  v B  1-0\n"
            "  Sat Aug 25\n           C  v D  2-2\n"
        )
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert s[0]["uhrzeit"] == "20:30"
        assert s[1]["uhrzeit"] is None

    def test_einstellige_stunde(self, tmp_path):
        text = "= L\n▪ Matchday 1\n  Sat Aug 25 2012\n    9:30  A  v B  1-0\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert s[0]["uhrzeit"] == "9:30"


# =============================================================================
# parse_datei: Ergebnis und Halbzeit
# =============================================================================
class TestParseErgebnis:
    def test_ohne_halbzeitstand(self, spiele):
        letztes = spiele[-1]
        assert letztes["tore_heim"] == 0 and letztes["tore_auswaerts"] == 0
        assert pd.isna(letztes["ht_heim"])
        assert pd.isna(letztes["ht_auswaerts"])

    def test_mit_halbzeitstand(self, spiele):
        assert spiele[5]["ht_heim"] == 0
        assert spiele[5]["ht_auswaerts"] == 1

    def test_zweistellige_tore(self, tmp_path):
        s = parse_datei(schreibe(tmp_path / "x.txt", spiel_text(tore="10-2")), 2000)
        assert s[0]["tore_heim"] == 10 and s[0]["tore_auswaerts"] == 2

    def test_auswaertssieg_wird_richtig_gelesen(self, spiele):
        assert (spiele[3]["tore_heim"], spiele[3]["tore_auswaerts"]) == (0, 2)

    def test_spiel_ohne_ergebnis_wird_uebersprungen(self, tmp_path):
        text = "= L\n▪ Matchday 1\n  Sat Aug 25 2012\n    15:30  A  v B  1-0\n           C  v D\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert len(s) == 1

    def test_metadaten_zeilen_werden_nicht_als_spiele_gelesen(self, spiele):
        assert not any("Teams" in s["heim"] or "Matches" in s["heim"] for s in spiele)


# =============================================================================
# parse_datei: Randfälle
# =============================================================================
class TestParseRandfaelle:
    def test_leere_datei(self, tmp_path):
        assert parse_datei(schreibe(tmp_path / "x.txt", ""), 2012) == []

    def test_nur_kopfzeile(self, tmp_path):
        assert parse_datei(schreibe(tmp_path / "x.txt", "= Liga 2012/13\n"), 2012) == []

    def test_datei_ohne_titel_liga_none(self, tmp_path):
        text = "▪ Matchday 1\n  Sat Aug 25 2012\n    15:30  A  v B  1-0\n"
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert s[0]["liga"] is None

    def test_viele_leerzeilen(self, tmp_path):
        text = "= L\n\n\n\n▪ Matchday 1\n\n\n  Sat Aug 25 2012\n\n    15:30  A  v B  1-0\n\n\n"
        assert len(parse_datei(schreibe(tmp_path / "x.txt", text), 2012)) == 1

    def test_utf8_umlaute(self, tmp_path):
        s = parse_datei(schreibe(tmp_path / "x.txt", spiel_text("1. FC Köln", "Fürth")), 2000)
        assert s[0]["heim"] == "1. FC Köln" and s[0]["auswaerts"] == "Fürth"

    def test_pfad_als_string(self, beispiel_datei):
        assert len(parse_datei(str(beispiel_datei), 2012)) == 7

    def test_nicht_existierende_datei(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            parse_datei(tmp_path / "gibt_es_nicht.txt", 2012)


# =============================================================================
# ergebnis_spalten
# =============================================================================
def mini_df(tore_heim, tore_ausw):
    return pd.DataFrame(
        {
            "heim": ["H"],
            "auswaerts": ["G"],
            "tore_heim": [tore_heim],
            "tore_auswaerts": [tore_ausw],
        }
    )


class TestErgebnisSpalten:
    @pytest.mark.parametrize(
        "th, ta, ergebnis, sieger, marge, ph, pa",
        [
            (2, 1, "Heimsieg", "H", 1, 3, 0),
            (0, 3, "Auswärtssieg", "G", 3, 0, 3),
            (1, 1, "Remis", "Remis", 0, 1, 1),
            (0, 0, "Remis", "Remis", 0, 1, 1),
            (6, 0, "Heimsieg", "H", 6, 3, 0),
            (0, 1, "Auswärtssieg", "G", 1, 0, 3),
        ],
    )
    def test_alle_ergebnisarten(self, th, ta, ergebnis, sieger, marge, ph, pa):
        r = ergebnis_spalten(mini_df(th, ta)).iloc[0]
        assert r["ergebnis"] == ergebnis
        assert r["sieger"] == sieger
        assert r["siegmarge"] == marge
        assert r["punkte_heim"] == ph
        assert r["punkte_auswaerts"] == pa
        assert r["tordifferenz"] == th - ta

    def test_punkte_summe_pro_spiel(self):
        df = ergebnis_spalten(
            pd.DataFrame(
                {
                    "heim": list("ABC"),
                    "auswaerts": list("DEF"),
                    "tore_heim": [2, 1, 0],
                    "tore_auswaerts": [0, 1, 4],
                }
            )
        )
        # Sieg = 3 Punkte gesamt, Remis = 2 Punkte gesamt
        assert list(df["punkte_heim"] + df["punkte_auswaerts"]) == [3, 2, 3]

    def test_siegmarge_nie_negativ(self):
        df = ergebnis_spalten(
            pd.DataFrame(
                {
                    "heim": list("AB"),
                    "auswaerts": list("CD"),
                    "tore_heim": [0, 5],
                    "tore_auswaerts": [5, 0],
                }
            )
        )
        assert (df["siegmarge"] >= 0).all()


# =============================================================================
# lade_daten: Ordner und Dateien
# =============================================================================
@pytest.fixture
def datenordner(tmp_path):
    d = tmp_path / "daten"
    schreibe(d / "2012-13" / "1_bundesliga.txt", spiel_text("A", "B", "2-0"))
    schreibe(d / "2012-13" / "2_zweite.txt", spiel_text("C", "D", "1-1"))
    schreibe(d / "2013-14" / "1_bundesliga.txt", spiel_text("E", "F", "0-1"))
    schreibe(d / "2013-14" / "2_zweite.txt", spiel_text("G", "H", "3-0"))
    schreibe(d / "2013-14" / "3_dritte.txt", spiel_text("I", "J", "2-2"))
    return d


class TestLadeDaten:
    def test_gibt_drei_dataframes_zurueck(self, datenordner):
        ergebnis = lade_daten(datenordner)
        assert len(ergebnis) == 3
        assert all(isinstance(df, pd.DataFrame) for df in ergebnis)

    def test_anzahl_zeilen_je_typ(self, datenordner):
        df1, df2, df3 = lade_daten(datenordner)
        assert (len(df1), len(df2), len(df3)) == (2, 2, 1)

    def test_jahr_aus_ersten_vier_zeichen(self, datenordner):
        df1, _, _ = lade_daten(datenordner)
        assert sorted(df1["jahr"]) == [2012, 2013]

    def test_jahr_ist_int(self, datenordner):
        df1, _, _ = lade_daten(datenordner)
        assert pd.api.types.is_integer_dtype(df1["jahr"])

    def test_typ_3_nur_in_einer_saison(self, datenordner):
        _, _, df3 = lade_daten(datenordner)
        assert list(df3["jahr"]) == [2013]

    def test_herkunftsspalten(self, datenordner):
        df1, _, _ = lade_daten(datenordner)
        zeile = df1[df1["jahr"] == 2012].iloc[0]
        assert zeile["ordner"] == "2012-13"
        assert zeile["datei"] == "1_bundesliga.txt"

    def test_typen_landen_im_richtigen_dataframe(self, datenordner):
        df1, df2, df3 = lade_daten(datenordner)
        assert set(df1["heim"]) == {"A", "E"}
        assert set(df2["heim"]) == {"C", "G"}
        assert set(df3["heim"]) == {"I"}

    def test_ergebnisspalten_vorhanden(self, datenordner):
        df1, _, _ = lade_daten(datenordner)
        for spalte in [
            "ergebnis",
            "sieger",
            "siegmarge",
            "tordifferenz",
            "punkte_heim",
            "punkte_auswaerts",
        ]:
            assert spalte in df1.columns

    def test_index_ist_fortlaufend(self, datenordner):
        df1, _, _ = lade_daten(datenordner)
        assert list(df1.index) == list(range(len(df1)))

    def test_pfad_als_string(self, datenordner):
        df1, _, _ = lade_daten(str(datenordner))
        assert len(df1) == 2

    def test_ordner_reihenfolge_sortiert(self, datenordner):
        df1, _, _ = lade_daten(datenordner)
        assert list(df1["jahr"]) == sorted(df1["jahr"])


# =============================================================================
# lade_daten: fehlende und ungültige Dateien/Ordner
# =============================================================================
class TestLadeDatenFehlendes:
    def test_ohne_datei_2_und_3(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2012-13" / "1_x.txt", spiel_text())
        df1, df2, df3 = lade_daten(d)
        assert len(df1) == 1 and df2.empty and df3.empty

    def test_datei_2_fehlt_in_einzelnen_saisons(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2010-11" / "1_x.txt", spiel_text())
        schreibe(d / "2011-12" / "1_x.txt", spiel_text())
        schreibe(d / "2011-12" / "2_x.txt", spiel_text())
        schreibe(d / "2012-13" / "1_x.txt", spiel_text())
        df1, df2, _ = lade_daten(d)
        assert sorted(df1["jahr"]) == [2010, 2011, 2012]
        assert list(df2["jahr"]) == [2011]

    def test_nur_datei_3_ohne_2(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2012-13" / "1_x.txt", spiel_text())
        schreibe(d / "2012-13" / "3_x.txt", spiel_text())
        _, df2, df3 = lade_daten(d)
        assert df2.empty and len(df3) == 1

    def test_leerer_hauptordner(self, tmp_path):
        d = tmp_path / "daten"
        d.mkdir()
        assert all(df.empty for df in lade_daten(d))

    def test_ordner_ohne_dateien(self, tmp_path):
        d = tmp_path / "daten"
        (d / "2012-13").mkdir(parents=True)
        assert all(df.empty for df in lade_daten(d))

    def test_ordner_ohne_jahreszahl_wird_ignoriert(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "backup" / "1_x.txt", spiel_text())
        schreibe(d / "2012-13" / "1_x.txt", spiel_text())
        df1, _, _ = lade_daten(d)
        assert len(df1) == 1 and df1["jahr"].iloc[0] == 2012

    def test_datei_im_hauptordner_wird_ignoriert(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "1_lose.txt", spiel_text())
        assert all(df.empty for df in lade_daten(d))

    def test_dateien_mit_anderem_praefix_ignoriert(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2012-13" / "1_x.txt", spiel_text())
        schreibe(d / "2012-13" / "4_x.txt", spiel_text())
        schreibe(d / "2012-13" / "notizen.txt", spiel_text())
        schreibe(d / "2012-13" / "x1.txt", spiel_text())
        dfs = lade_daten(d)
        assert sum(len(df) for df in dfs) == 1

    def test_andere_dateiendungen_ignoriert(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2012-13" / "1_x.csv", spiel_text())
        schreibe(d / "2012-13" / "1_y.md", spiel_text())
        assert all(df.empty for df in lade_daten(d))

    def test_datei_ohne_spiele_ergibt_keine_zeilen(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2012-13" / "1_x.txt", "= Liga\n\n# Teams 18\n")
        df1, _, _ = lade_daten(d)
        assert df1.empty

    def test_nicht_existierender_hauptordner(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            lade_daten(tmp_path / "gibt_es_nicht")

    def test_mehrere_dateien_gleichen_typs_in_einem_ordner(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2012-13" / "1_a.txt", spiel_text("A", "B"))
        schreibe(d / "2012-13" / "1_b.txt", spiel_text("C", "D"))
        df1, _, _ = lade_daten(d)
        assert len(df1) == 2

    def test_ordnername_nur_jahr(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2012" / "1_x.txt", spiel_text())
        df1, _, _ = lade_daten(d)
        assert df1["jahr"].iloc[0] == 2012

    def test_jahr_wird_fuer_datum_ohne_jahr_verwendet(self, tmp_path):
        d = tmp_path / "daten"
        text = "= L\n▪ Matchday 1\n  Sat Jan 12\n    15:30  A  v B  1-0\n"
        schreibe(d / "2012-13" / "1_x.txt", text)
        df1, _, _ = lade_daten(d)
        assert df1["datum"].iloc[0] == pd.Timestamp("2013-01-12")


# =============================================================================
# heimvorteil_pro_saison
# =============================================================================
@pytest.fixture
def df_heim():
    """2 Saisons: 2000 mit 4 Spielen, 2001 mit 2 Spielen."""
    zeilen = [
        # jahr, heim, ausw, th, ta
        (2000, "A", "B", 2, 0),  # Heimsieg
        (2000, "B", "A", 1, 1),  # Remis
        (2000, "A", "C", 0, 1),  # Auswärtssieg
        (2000, "C", "B", 3, 1),  # Heimsieg
        (2001, "A", "B", 1, 0),  # Heimsieg
        (2001, "B", "A", 0, 2),  # Auswärtssieg
    ]
    df = pd.DataFrame(zeilen, columns=["jahr", "heim", "auswaerts", "tore_heim", "tore_auswaerts"])
    return ergebnis_spalten(df)


class TestHeimvorteilSaison:
    def test_index_sind_jahre(self, df_heim):
        assert list(heimvorteil_pro_saison(df_heim).index) == [2000, 2001]

    def test_spielanzahl(self, df_heim):
        assert list(heimvorteil_pro_saison(df_heim)["spiele"]) == [4, 2]

    def test_quoten_2000(self, df_heim):
        r = heimvorteil_pro_saison(df_heim).loc[2000]
        assert r["heimsiegquote"] == 0.5
        assert r["remisquote"] == 0.25
        assert r["auswaertssiegquote"] == 0.25

    def test_quoten_summe_ist_eins(self, df_heim):
        r = heimvorteil_pro_saison(df_heim)
        s = r["heimsiegquote"] + r["remisquote"] + r["auswaertssiegquote"]
        assert s.round(2).eq(1.0).all()

    def test_torschnitt_2000(self, df_heim):
        r = heimvorteil_pro_saison(df_heim).loc[2000]
        assert r["tore_heim_schnitt"] == pytest.approx(1.5)
        assert r["tore_auswaerts_schnitt"] == pytest.approx(0.75)
        assert r["heimvorteil_tore"] == pytest.approx(0.75)

    def test_punkteschnitt_2000(self, df_heim):
        r = heimvorteil_pro_saison(df_heim).loc[2000]
        assert r["punkte_heim_schnitt"] == pytest.approx(1.75)  # 3+1+0+3 / 4
        assert r["punkte_auswaerts_schnitt"] == pytest.approx(1.0)  # 0+1+3+0 / 4
        assert r["heimvorteil_punkte"] == pytest.approx(0.75)

    def test_heimvorteil_ist_differenz(self, df_heim):
        r = heimvorteil_pro_saison(df_heim)
        diff = r["punkte_heim_schnitt"] - r["punkte_auswaerts_schnitt"]
        assert (r["heimvorteil_punkte"] - diff).abs().max() < 0.002

    def test_saison_2001_neutral(self, df_heim):
        r = heimvorteil_pro_saison(df_heim).loc[2001]
        assert r["heimvorteil_punkte"] == pytest.approx(0.0)  # 1 Heimsieg, 1 Auswärtssieg

    def test_negativer_heimvorteil(self):
        df = ergebnis_spalten(
            pd.DataFrame(
                {
                    "jahr": [2000, 2000],
                    "heim": ["A", "B"],
                    "auswaerts": ["B", "A"],
                    "tore_heim": [0, 0],
                    "tore_auswaerts": [2, 1],
                }
            )
        )
        r = heimvorteil_pro_saison(df).loc[2000]
        assert r["heimvorteil_punkte"] < 0 and r["heimvorteil_tore"] < 0

    def test_leerer_dataframe(self):
        assert heimvorteil_pro_saison(pd.DataFrame()).empty

    def test_werte_auf_drei_nachkommastellen_gerundet(self, df_heim):
        r = heimvorteil_pro_saison(df_heim)
        assert (r["heimsiegquote"] * 1000).round(6).mod(1).eq(0).all()

    def test_alle_erwarteten_spalten(self, df_heim):
        erwartet = {
            "spiele",
            "heimsiegquote",
            "remisquote",
            "auswaertssiegquote",
            "tore_heim_schnitt",
            "tore_auswaerts_schnitt",
            "punkte_heim_schnitt",
            "punkte_auswaerts_schnitt",
            "heimvorteil_tore",
            "heimvorteil_punkte",
        }
        assert erwartet <= set(heimvorteil_pro_saison(df_heim).columns)


# =============================================================================
# heimvorteil_pro_team
# =============================================================================
class TestHeimvorteilTeam:
    def test_enthaelt_nur_teams_mit_heim_und_auswaertsspielen(self, df_heim):
        assert set(heimvorteil_pro_team(df_heim).index) == {"A", "B", "C"}

    def test_spielanzahlen_team_a(self, df_heim):
        r = heimvorteil_pro_team(df_heim).loc["A"]
        assert r["heimspiele"] == 3 and r["auswaertsspiele"] == 2

    def test_punkte_team_a(self, df_heim):
        r = heimvorteil_pro_team(df_heim).loc["A"]
        # Heim: 3 (2-0), 0 (0-1), 3 (1-0) => 2.0 ; Auswärts: 1 (1-1), 3 (0-2) => 2.0
        assert r["punkte_heim"] == pytest.approx(2.0)
        assert r["punkte_ausw"] == pytest.approx(2.0)
        assert r["heimvorteil_punkte"] == pytest.approx(0.0)

    def test_tordifferenz_team_a_aus_sicht_des_teams(self, df_heim):
        r = heimvorteil_pro_team(df_heim).loc["A"]
        # Heim: +2, -1, +1 => 0.667 ; Auswärts: 0, +2 => 1.0
        assert r["tordiff_heim"] == pytest.approx(0.667, abs=0.001)
        assert r["tordiff_ausw"] == pytest.approx(1.0)

    def test_sortiert_absteigend_nach_heimvorteil(self, df_heim):
        werte = heimvorteil_pro_team(df_heim)["heimvorteil_punkte"]
        assert list(werte) == sorted(werte, reverse=True)

    def test_team_mit_nur_heimspielen_fehlt(self):
        df = ergebnis_spalten(
            pd.DataFrame(
                {
                    "jahr": [2000],
                    "heim": ["A"],
                    "auswaerts": ["B"],
                    "tore_heim": [1],
                    "tore_auswaerts": [0],
                }
            )
        )
        assert heimvorteil_pro_team(df).empty

    def test_leerer_dataframe(self):
        assert heimvorteil_pro_team(pd.DataFrame()).empty


# =============================================================================
# Integration: Beispieldatei -> DataFrame -> Auswertung
# =============================================================================
class TestIntegration:
    @pytest.fixture
    def df1(self, tmp_path):
        schreibe(tmp_path / "daten" / "2012-13" / "1_bundesliga.txt", BEISPIEL)
        df1, _, _ = lade_daten(tmp_path / "daten")
        return df1

    def test_anzahl_spiele(self, df1):
        assert len(df1) == 7

    def test_ergebnisverteilung(self, df1):
        # Heimsiege: Dortmund 2-1, Gladbach 2-1, Frankfurt 2-1
        assert (df1["ergebnis"] == "Heimsieg").sum() == 3
        assert (df1["ergebnis"] == "Remis").sum() == 2  # 1-1, 0-0
        assert (df1["ergebnis"] == "Auswärtssieg").sum() == 2  # 0-2, 0-3

    def test_hoechster_sieg(self, df1):
        top = df1.loc[df1["siegmarge"].idxmax()]
        assert top["sieger"] == "Bayern München" and top["siegmarge"] == 3

    def test_saison_auswertung_laeuft_durch(self, df1):
        r = heimvorteil_pro_saison(df1)
        assert len(r) == 1 and r["spiele"].iloc[0] == 7

    def test_keine_fehlenden_pflichtwerte(self, df1):
        pflicht = ["heim", "auswaerts", "tore_heim", "tore_auswaerts", "datum", "jahr"]
        assert not df1[pflicht].isna().any().any()

    def test_keine_selbstduelle(self, df1):
        assert (df1["heim"] != df1["auswaerts"]).all()


# =============================================================================
# Format B (Saison 2025/26): "Heim  2-1 (1-0)  Auswärts" mit Torschützenzeilen
# =============================================================================
BEISPIEL_B = """\
= Germany | Bundesliga 2025/26

# Dates    Fri Aug 22 2025 - Sat May 16 2026 (267d)
# Teams    18
# Matches  306


▪ Regular Season - 1
Fri Aug 22 2025
  20:30   FC Bayern München  6-0 (3-0)  RB Leipzig
                  (Michael OLISE 27', 42', Luis DIAZ 32', Harry KANE 64', 74', 77')
Sat Aug 23
  15:30   Heidenheim  1-3 (1-1)  Wolfsburg
                  (Léo Scienza 29';
                   Andreas SKOV OLSEN 20', Mattias SVANBERG 66', Mohamed AMOURA 87'(p))
  15:30   Union Berlin  2-1 (2-0)  VfB Stuttgart
                  (Ilyas Ansah 18', 45+4';
                   Tiago Tomás 86')
  18:30   St. Pauli  3-3 (0-1)  Borussia Dortmund
                  (Andreas HOUNTONDJI 50', Danel Sinani 86'(p), Eric SMITH 89';
                   Serhou GUIRASSY 34', Waldemar ANTON 67', Julian BRANDT 74')
Sun Aug 24
  17:30   Borussia M'gladbach  0-0 (0-0)  Hamburger SV

▪ Regular Season - 19
Sun Jan 25
  17:30   SC Freiburg  2-1 (2-1)  1. FC Köln
                  (Derry Scherhant 11', Igor MATANOVIC 44';
                   Max Rosenfelder 10'(og))

▪ Regular Season - 16
Tue Jan 27
  20:30   Werder Bremen  0-2 (0-1)  TSG 1899 Hoffenheim
                  (Alexander PRASS 44', Grischa PROEMEL 54')
"""


@pytest.fixture
def spiele_b(tmp_path):
    return parse_datei(schreibe(tmp_path / "2025-26" / "1-bundesliga-full.txt", BEISPIEL_B), 2025)


class TestFormatB:
    def test_anzahl_spiele_ohne_torschuetzenzeilen(self, spiele_b):
        assert len(spiele_b) == 7

    def test_erstes_spiel(self, spiele_b):
        s = spiele_b[0]
        assert (s["heim"], s["auswaerts"]) == ("FC Bayern München", "RB Leipzig")
        assert (s["tore_heim"], s["tore_auswaerts"]) == (6, 0)
        assert (s["ht_heim"], s["ht_auswaerts"]) == (3, 0)
        assert s["datum"] == pd.Timestamp("2025-08-22")
        assert s["uhrzeit"] == "20:30"

    def test_liga_aus_titel(self, spiele_b):
        assert spiele_b[0]["liga"] == "Germany | Bundesliga 2025/26"

    def test_spieltag_regular_season(self, spiele_b):
        assert [s["spieltag"] for s in spiele_b] == [1, 1, 1, 1, 1, 19, 16]

    def test_nachgeholte_spiele_behalten_ihre_spieltagsnummer(self, spiele_b):
        assert spiele_b[-1]["spieltag"] == 16
        assert spiele_b[-1]["datum"] == pd.Timestamp("2026-01-27")

    def test_datum_ohne_einrueckung_und_ohne_jahr(self, spiele_b):
        assert spiele_b[1]["datum"] == pd.Timestamp("2025-08-23")
        assert spiele_b[5]["datum"] == pd.Timestamp("2026-01-25")

    def test_teamnamen_mit_zahlen_und_apostroph(self, spiele_b):
        assert spiele_b[4]["heim"] == "Borussia M'gladbach"
        assert spiele_b[5]["auswaerts"] == "1. FC Köln"
        assert spiele_b[6]["auswaerts"] == "TSG 1899 Hoffenheim"

    def test_ergebnis_ohne_torschuetzen_nur_mit_ergebnis(self, spiele_b):
        s = spiele_b[4]
        assert (s["tore_heim"], s["tore_auswaerts"]) == (0, 0)

    def test_auswaertssieg(self, spiele_b):
        s = spiele_b[1]
        assert (s["tore_heim"], s["tore_auswaerts"]) == (1, 3)

    def test_torschuetzen_mit_bindestrich_werden_nicht_als_spiel_gelesen(self, tmp_path):
        text = (
            "= L\n▪ Regular Season - 1\nSat Aug 23 2025\n"
            "  15:30   A  1-0 (1-0)  B\n"
            "                  (Jean-Luc Dompé 52', Grant-Leon RANOS 90+9')\n"
        )
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2025)
        assert len(s) == 1

    def test_beide_formate_in_einer_datei(self, tmp_path):
        text = (
            "= L\n▪ Matchday 1\n  Sat Aug 25 2012\n"
            "    15:30  A  v B  1-0 (0-0)\n"
            "    15:30  C  2-2 (1-1)  D\n"
        )
        s = parse_datei(schreibe(tmp_path / "x.txt", text), 2012)
        assert [(x["heim"], x["auswaerts"]) for x in s] == [("A", "B"), ("C", "D")]


class TestFullDateien:
    def test_full_datei_wird_ignoriert_wenn_normale_existiert(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2025-26" / "1-bundesliga.txt", spiel_text("A", "B", "1-0"))
        schreibe(d / "2025-26" / "1-bundesliga-full.txt", spiel_text("A", "B", "1-0"))
        df1, _, _ = lade_daten(d)
        assert len(df1) == 1
        assert df1["datei"].iloc[0] == "1-bundesliga.txt"

    def test_full_datei_wird_gelesen_wenn_sie_die_einzige_ist(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2025-26" / "1-bundesliga-full.txt", BEISPIEL_B)
        df1, _, _ = lade_daten(d)
        assert len(df1) == 7

    def test_andere_typen_bleiben_unberuehrt(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2025-26" / "1-bundesliga.txt", spiel_text())
        schreibe(d / "2025-26" / "1-bundesliga-full.txt", spiel_text())
        schreibe(d / "2025-26" / "2-bundesliga2.txt", spiel_text("C", "D"))
        schreibe(d / "2025-26" / "3-liga3.txt", spiel_text("E", "F"))
        df1, df2, df3 = lade_daten(d)
        assert (len(df1), len(df2), len(df3)) == (1, 1, 1)

    def test_nicht_bundesliga_dateien_im_format_a_funktionieren_weiter(self, tmp_path):
        d = tmp_path / "daten"
        schreibe(d / "2025-26" / "1-bundesliga-full.txt", BEISPIEL_B)
        schreibe(d / "2025-26" / "2-bundesliga2.txt", BEISPIEL)
        _, df2, _ = lade_daten(d)
        assert len(df2) == 7
