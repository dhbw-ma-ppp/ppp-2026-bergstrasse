from pathlib import Path
import re
import pandas as pd

HAUPTORDNER = Path("daten")  # <- Pfad zum Hauptordner anpassen
TYPEN = ("1", "2", "3")

# --- Muster für die Zeilen der TXT-Dateien ---------------------------------
RE_LIGA = re.compile(r"^=\s*(.+?)\s*$")
RE_SPIELTAG = re.compile(r"Matchday\s+(\d+)", re.IGNORECASE)
RE_DATUM = re.compile(
    r"^\s+(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Za-z]{3})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$"
)
RE_SPIEL = re.compile(
    r"^\s+(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)\s+"
    r"(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?"
)


def parse_datei(pfad, saison_start):
    """Liest eine TXT-Datei und gibt eine Liste von Spiel-Dictionaries zurück."""
    liga, spieltag, datum, zeit = None, None, None, None
    spiele = []

    for zeile in Path(pfad).read_text(encoding="utf-8").splitlines():
        if liga is None and (m := RE_LIGA.match(zeile)):
            liga = m.group(1)
            continue

        if m := RE_SPIELTAG.search(zeile):
            spieltag = int(m.group(1))
            continue

        if m := RE_DATUM.match(zeile):
            monat, tag, jahr = m.group(1), m.group(2), m.group(3)
            if jahr is None:  # Jahr fehlt: ab Juli = Startjahr, sonst Folgejahr
                monat_nr = pd.to_datetime(monat, format="%b").month
                jahr = saison_start if monat_nr >= 7 else saison_start + 1
            datum = pd.to_datetime(f"{tag} {monat} {jahr}", format="%d %b %Y")
            zeit = None
            continue

        if m := RE_SPIEL.match(zeile):
            if m.group(1):  # Uhrzeit gilt auch für die Folgezeilen
                zeit = m.group(1)
            spiele.append(
                {
                    "liga": liga,
                    "spieltag": spieltag,
                    "datum": datum,
                    "uhrzeit": zeit,
                    "heim": m.group(2).strip(),
                    "auswaerts": m.group(3).strip(),
                    "tore_heim": int(m.group(4)),
                    "tore_auswaerts": int(m.group(5)),
                    "ht_heim": int(m.group(6)) if m.group(6) else None,
                    "ht_auswaerts": int(m.group(7)) if m.group(7) else None,
                }
            )
    return spiele


def ergebnis_spalten(df):
    """Ergänzt Sieger, Tordifferenz und Heimvorteil pro Spiel."""
    df["tordifferenz"] = df["tore_heim"] - df["tore_auswaerts"]  # >0: Heim vorn
    df["ergebnis"] = df["tordifferenz"].apply(
        lambda d: "Heimsieg" if d > 0 else ("Auswärtssieg" if d < 0 else "Remis")
    )
    df["sieger"] = df.apply(
        lambda r: (
            r["heim"]
            if r["tordifferenz"] > 0
            else (r["auswaerts"] if r["tordifferenz"] < 0 else "Remis")
        ),
        axis=1,
    )
    df["siegmarge"] = df["tordifferenz"].abs()  # wie hoch gewonnen
    df["punkte_heim"] = df["tordifferenz"].apply(lambda d: 3 if d > 0 else (1 if d == 0 else 0))
    df["punkte_auswaerts"] = df["tordifferenz"].apply(
        lambda d: 3 if d < 0 else (1 if d == 0 else 0)
    )
    return df


def lade_daten(hauptordner, encoding="utf-8"):
    """
    Liest alle Jahresordner und gibt drei DataFrames (df1, df2, df3) zurück,
    je einer pro Dateityp (Dateiname beginnt mit 1, 2 oder 3).
    Jede Zeile ist ein Spiel.
    """
    teile = {typ: [] for typ in TYPEN}

    for ordner in sorted(Path(hauptordner).iterdir()):
        if not ordner.is_dir() or not ordner.name[:4].isdigit():
            continue
        jahr = int(ordner.name[:4])

        for datei in sorted(ordner.glob("*.txt")):
            typ = datei.name[0]
            if typ not in TYPEN:
                continue
            spiele = parse_datei(datei, jahr)
            if spiele:
                df = pd.DataFrame(spiele)
                df["jahr"] = jahr
                df["ordner"] = ordner.name
                df["datei"] = datei.name
                teile[typ].append(df)

    ergebnis = []
    for typ in TYPEN:
        if teile[typ]:
            df = pd.concat(teile[typ], ignore_index=True)
            ergebnis.append(ergebnis_spalten(df))
        else:
            ergebnis.append(pd.DataFrame())
    return tuple(ergebnis)


def heimvorteil_pro_saison(df):
    """Heimvorteil je Saison: Quoten, Torschnitt und Punkteschnitt Heim vs. Auswärts."""
    if df.empty:  # Typ existiert in keiner Saison
        return pd.DataFrame()
    g = df.groupby("jahr")
    out = pd.DataFrame(
        {
            "spiele": g.size(),
            "heimsiegquote": g["ergebnis"].apply(lambda s: (s == "Heimsieg").mean()),
            "remisquote": g["ergebnis"].apply(lambda s: (s == "Remis").mean()),
            "auswaertssiegquote": g["ergebnis"].apply(lambda s: (s == "Auswärtssieg").mean()),
            "tore_heim_schnitt": g["tore_heim"].mean(),
            "tore_auswaerts_schnitt": g["tore_auswaerts"].mean(),
            "punkte_heim_schnitt": g["punkte_heim"].mean(),
            "punkte_auswaerts_schnitt": g["punkte_auswaerts"].mean(),
        }
    )
    out["heimvorteil_tore"] = out["tore_heim_schnitt"] - out["tore_auswaerts_schnitt"]
    out["heimvorteil_punkte"] = out["punkte_heim_schnitt"] - out["punkte_auswaerts_schnitt"]
    return out.round(3)


def heimvorteil_pro_team(df):
    """Heimvorteil je Team: Punkte/Tore zu Hause minus auswärts."""
    if df.empty:  # Typ existiert in keiner Saison
        return pd.DataFrame()
    heim = df.groupby("heim").agg(
        heimspiele=("heim", "size"),
        punkte_heim=("punkte_heim", "mean"),
        tordiff_heim=("tordifferenz", "mean"),
    )
    ausw = df.groupby("auswaerts").agg(
        auswaertsspiele=("auswaerts", "size"),
        punkte_ausw=("punkte_auswaerts", "mean"),
        tordiff_ausw=("tordifferenz", lambda s: -s.mean()),  # aus Sicht des Gastes
    )
    out = heim.join(ausw, how="inner")
    out["heimvorteil_punkte"] = out["punkte_heim"] - out["punkte_ausw"]
    out["heimvorteil_tordiff"] = out["tordiff_heim"] - out["tordiff_ausw"]
    return out.round(3).sort_values("heimvorteil_punkte", ascending=False)


if __name__ == "__main__":
    df1, df2, df3 = lade_daten(HAUPTORDNER)

    for name, df in (("df1", df1), ("df2", df2), ("df3", df3)):
        if df.empty:
            print(f"\n{name}: keine Dateien/Spiele gefunden")
            continue
        print(f"\n{name}: {len(df)} Spiele, Jahre {df['jahr'].min()}-{df['jahr'].max()}")
        print(
            df[
                [
                    "jahr",
                    "spieltag",
                    "datum",
                    "heim",
                    "auswaerts",
                    "tore_heim",
                    "tore_auswaerts",
                    "sieger",
                    "siegmarge",
                ]
            ].head()
        )
        print(f"\nHeimvorteil pro Saison ({name}):")
        print(heimvorteil_pro_saison(df))
        print(f"\nHeimvorteil pro Team ({name}):")
        print(heimvorteil_pro_team(df).head())
