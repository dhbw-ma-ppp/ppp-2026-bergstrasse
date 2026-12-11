"""
Elo-basierte Fußball-Vorhersage
===============================
Trainiert ein Elo-System auf den Daten aus lade_daten.py, speichert die
Elo-Werte und gibt für ein Spiel die Wahrscheinlichkeiten für
Heimsieg / Remis / Auswärtssieg aus.

Aufbau:
  - Standardmäßig werden 100 % der Spiele zum Training genutzt
    (TRAIN_ANTEIL < 1.0 hebt die neuesten Spiele als Testdaten auf)
  - Beim Start: weiter trainieren ODER aktiv vorhersagen
"""

import json
import math
import os
import re
from difflib import get_close_matches
from pathlib import Path

import pandas as pd

from DatenSammlung.Datenverarbeitung import lade_daten, HAUPTORDNER  # eigenes Einlese-Skript

# ============================================================
# EINSTELLUNGEN
# ============================================================
GENERATIONEN = 20  # Standard-n (beim Training kann ein anderes n eingegeben werden)
DATEN_ORDNER = HAUPTORDNER  # Standard aus lade_daten.py; bei Bedarf eigenen Pfad eintragen
DATEI_TYPEN = [1]  # welche Dateitypen genutzt werden: 1, 2 und/oder 3
ELO_DATEI = Path(__file__).resolve().parent / "elo_modell.json"

TRAIN_JAHRE = 3  # nur die letzten n Saisons zum Training nutzen (None = alle Saisons)
NEUESTE_AUSLASSEN = 1  # so viele neueste Saisons (Ordner) NICHT trainieren; sie dienen stattdessen als Test (0 = keine auslassen)
TRAIN_ANTEIL = 1.0  # 1.0 = alle Daten fürs Training; sonst Rest = Testdaten (die neuesten)

DATENBASIS = [
    TRAIN_JAHRE,
    NEUESTE_AUSLASSEN,
]  # wird im Modell gespeichert, um Änderungen zu erkennen

START_ELO = 1500.0
K = 24.0  # konstante Lernrate (kein Zerfall)
TOR_MARGE = True  # höhere Siege verändern Elo stärker
START_HEIMVORTEIL = 60.0  # in Elo-Punkten, wird mitgelernt
START_REMIS_PARAM = 0.9  # Remis-Neigung (Davidson-Modell), wird mitgelernt


# ============================================================
# Hilfsfunktionen
# ============================================================
def norm(name: str) -> str:
    """Einfache Vereinheitlichung der Teamnamen (Leerzeichen, Groß/Klein)."""
    return re.sub(r"\s+", " ", str(name)).strip()


def wahrscheinlichkeiten(r_heim, r_ausw, heimvorteil, nu):
    """Gibt (P_Heimsieg, P_Remis, P_Auswaertssieg) zurück (Davidson-Modell auf Elo-Basis)."""
    x = r_heim + heimvorteil - r_ausw
    g_h = 10 ** (x / 800.0)
    g_a = 1.0 / g_h
    nenner = g_h + g_a + nu
    return g_h / nenner, nu / nenner, g_a / nenner


def ergebnis_index(tore_h, tore_a):
    """0 = Heimsieg, 1 = Remis, 2 = Auswärtssieg."""
    if tore_h > tore_a:
        return 0
    if tore_h == tore_a:
        return 1
    return 2


# ============================================================
# Modell
# ============================================================
class Statistik:
    """Sammelt Log-Loss und Genauigkeit über eine Folge von Spielen."""

    def __init__(self):
        self.n = 0
        self.loss = 0.0
        self.richtig = 0
        self.n_sieg = 0
        self.richtig_sieg = 0

    def add(self, p, idx):
        self.n += 1
        self.loss += -math.log(max(p[idx], 1e-12))
        self.richtig += max(range(3), key=lambda i: p[i]) == idx
        if idx != 1:  # nur Spiele mit Sieger: wurde der richtige Sieger vorhergesagt?
            self.n_sieg += 1
            self.richtig_sieg += (p[0] > p[2]) == (idx == 0)

    def ergebnis(self):
        return {
            "loss": self.loss / max(self.n, 1),
            "acc": self.richtig / max(self.n, 1),  # Sieg/Remis/Niederlage getroffen
            "acc_sieger": self.richtig_sieg
            / max(self.n_sieg, 1),  # richtiger Sieger (ohne Remis-Spiele)
        }


class EloModell:
    def __init__(self):
        self.ratings = {}
        self.heimvorteil = START_HEIMVORTEIL
        self.nu = START_REMIS_PARAM
        self.generationen_gesamt = 0
        self.verlauf = []  # Genauigkeit je Generation
        self.datenbasis = DATENBASIS  # mit welcher Datenmenge trainiert wurde

    def rating(self, team):
        return self.ratings.get(team, START_ELO)

    # ---------- Speichern / Laden ----------
    def speichern(self, pfad=ELO_DATEI):
        with open(pfad, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "ratings": self.ratings,
                    "heimvorteil": self.heimvorteil,
                    "nu": self.nu,
                    "generationen_gesamt": self.generationen_gesamt,
                    "verlauf": self.verlauf,
                    "datenbasis": self.datenbasis,
                },
                f,
                ensure_ascii=False,
                indent=2,
            )

    @classmethod
    def laden(cls, pfad=ELO_DATEI):
        m = cls()
        if os.path.exists(pfad):
            with open(pfad, encoding="utf-8") as f:
                d = json.load(f)
            m.ratings = d["ratings"]
            m.heimvorteil = d["heimvorteil"]
            m.nu = d["nu"]
            m.generationen_gesamt = d.get("generationen_gesamt", 0)
            m.verlauf = d.get("verlauf", [])
            m.datenbasis = d.get("datenbasis")
        return m

    # ---------- Training ----------
    def update_spiel(self, heim, ausw, tg_h, tg_a, p, idx):
        """Aktualisiert die Elo-Werte nach einem Spiel. Gibt (tatsächlich, erwartet) aus Heimsicht zurück."""
        s_ = (1.0, 0.5, 0.0)[idx]  # tatsächliches Ergebnis (Heimsicht)
        e = p[0] + 0.5 * p[1]  # erwartetes Ergebnis
        mult = 1.0 + math.log(1 + abs(tg_h - tg_a)) if TOR_MARGE else 1.0
        delta = K * mult * (s_ - e)
        self.ratings[heim] = self.rating(heim) + delta
        self.ratings[ausw] = self.rating(ausw) - delta
        return s_, e

    def eine_generation(self, spiele):
        """
        Ein chronologischer Durchlauf über die Trainingsspiele.
        Jedes Spiel wird VOR seinem Update vorhergesagt; daraus ergeben sich
        Log-Loss und Genauigkeit dieser Generation.
        """
        stat = Statistik()
        summe_s = summe_e = summe_remis_tats = summe_remis_pred = 0.0

        for heim, ausw, tg_h, tg_a in spiele:
            r_h, r_a = self.rating(heim), self.rating(ausw)
            p = wahrscheinlichkeiten(r_h, r_a, self.heimvorteil, self.nu)
            idx = ergebnis_index(tg_h, tg_a)
            stat.add(p, idx)

            s_, e = self.update_spiel(heim, ausw, tg_h, tg_a, p, idx)

            summe_s += s_
            summe_e += e
            summe_remis_tats += idx == 1
            summe_remis_pred += p[1]

        # Heimvorteil und Remis-Parameter an die Daten angleichen (gedämpft)
        n = len(spiele)
        if n:
            self.heimvorteil += 0.5 * 700.0 * (summe_s - summe_e) / n
            self.heimvorteil = min(max(self.heimvorteil, -50.0), 200.0)
            if summe_remis_pred > 0 and summe_remis_tats > 0:
                self.nu *= (summe_remis_tats / summe_remis_pred) ** 0.5

        self.generationen_gesamt += 1
        return stat.ergebnis()

    # ---------- Auswertung (Ratings bleiben eingefroren) ----------
    def evaluieren(self, spiele):
        stat = Statistik()
        for heim, ausw, tg_h, tg_a in spiele:
            p = wahrscheinlichkeiten(
                self.rating(heim), self.rating(ausw), self.heimvorteil, self.nu
            )
            stat.add(p, ergebnis_index(tg_h, tg_a))
        return stat.ergebnis()


# ============================================================
# Daten
# ============================================================
def lade_df():
    """Alle Spiele der gewählten Dateitypen, chronologisch sortiert, Teamnamen bereinigt."""
    dfs = lade_daten(DATEN_ORDNER)  # (df1, df2, df3)

    teile = [dfs[t - 1] for t in DATEI_TYPEN if not dfs[t - 1].empty]
    if not teile:
        raise SystemExit("Keine Daten gefunden – Ordner/Dateityp prüfen.")
    df = pd.concat(teile, ignore_index=True)
    df = df.dropna(subset=["tore_heim", "tore_auswaerts", "datum"])
    df = df.sort_values(
        ["datum", "spieltag", "uhrzeit"], kind="stable", na_position="last"
    ).reset_index(drop=True)
    df["heim"] = df["heim"].map(norm)
    df["auswaerts"] = df["auswaerts"].map(norm)
    return df


def als_spiele(df):
    return [
        (h, a, int(th), int(ta))
        for h, a, th, ta in zip(df["heim"], df["auswaerts"], df["tore_heim"], df["tore_auswaerts"])
    ]


def letzte_saisons(df, bis_jahr=None, auslassen=0):
    """
    Wählt die Trainings-Saisons: die letzten TRAIN_JAHRE Saisons, optional nur vor bis_jahr
    und ohne die neuesten `auslassen` Saisons. Gibt (DataFrame, Saisonliste) zurück.
    """
    jahre = sorted(int(j) for j in df["jahr"].unique())
    if bis_jahr is not None:
        jahre = [j for j in jahre if j < bis_jahr]
    if auslassen:
        jahre = jahre[:-auslassen]
    if TRAIN_JAHRE:
        jahre = jahre[-TRAIN_JAHRE:]
    return df[df["jahr"].isin(jahre)], jahre


def lade_spiele():
    """Gibt (train, test, train_saisons, test_saisons) zurück."""
    df = lade_df()
    train_df, jahre = letzte_saisons(df, auslassen=NEUESTE_AUSLASSEN)
    spiele = als_spiele(train_df)
    if NEUESTE_AUSLASSEN:  # die ausgelassenen neuesten Saisons sind der Testdatensatz
        alle = sorted(int(j) for j in df["jahr"].unique())
        test_jahre = alle[-NEUESTE_AUSLASSEN:]
        return spiele, als_spiele(df[df["jahr"].isin(test_jahre)]), jahre, test_jahre
    schnitt = int(len(spiele) * TRAIN_ANTEIL)
    return spiele[:schnitt], spiele[schnitt:], jahre, []


# ============================================================
# Modi
# ============================================================
def frage_generationen():
    eingabe = input(f"Wie viele Generationen trainieren? (Enter = {GENERATIONEN}): ").strip()
    if not eingabe:
        return GENERATIONEN
    try:
        return max(1, int(eingabe))
    except ValueError:
        print(f"Ungültige Zahl, nutze {GENERATIONEN}.")
        return GENERATIONEN


def trainieren(modell):
    if modell.ratings and modell.datenbasis != DATENBASIS:
        print(
            "\nHinweis: Das gespeicherte Modell wurde mit einer anderen Datenmenge trainiert "
            "– es wird neu begonnen."
        )
        modell.__init__()
    train, test, jahre, test_jahre = lade_spiele()
    if not train:
        raise SystemExit(
            "Keine Trainingsspiele – zu wenige Saisons vorhanden oder zu viele ausgelassen."
        )
    n = frage_generationen()
    print(
        f"\nDatenbasis: Saisons {jahre[0]} bis {jahre[-1]}"
        if jahre
        else "\nKeine Saisons gefunden."
    )
    if test_jahre:
        bereich = (
            str(test_jahre[0]) if len(test_jahre) == 1 else f"{test_jahre[0]} bis {test_jahre[-1]}"
        )
        print(f"Nicht trainiert, nur als Test: Saison {bereich}")
    print(f"Training: {len(train)} Spiele | Test: {len(test)} Spiele")
    print(
        f"Starte bei Generation {modell.generationen_gesamt}, trainiere {n} weitere "
        f"(Strg+C stoppt und speichert).\n"
    )

    kopf = f"{'Gen':>5} | {'Train-Loss':>10} {'Treffer':>8} {'Sieger':>8}"
    if test:
        kopf += f" | {'Test-Loss':>9} {'Treffer':>8} {'Sieger':>8}"
    kopf += f" | {'Heimvorteil':>11}"
    print(kopf)
    print("-" * len(kopf))

    try:
        for _ in range(n):
            tr = modell.eine_generation(train)
            eintrag = {
                "generation": modell.generationen_gesamt,
                "train": {k: round(v, 4) for k, v in tr.items()},
            }
            zeile = f"{modell.generationen_gesamt:>5} | {tr['loss']:>10.4f} {tr['acc']:>8.1%} {tr['acc_sieger']:>8.1%}"
            if test:
                te = modell.evaluieren(test)
                eintrag["test"] = {k: round(v, 4) for k, v in te.items()}
                zeile += f" | {te['loss']:>9.4f} {te['acc']:>8.1%} {te['acc_sieger']:>8.1%}"
            zeile += f" | {modell.heimvorteil:>11.1f}"
            print(zeile)
            modell.verlauf.append(eintrag)
            modell.speichern()  # nach jeder Generation, damit nichts verloren geht
    except KeyboardInterrupt:
        print("\nAbgebrochen – bisheriger Stand ist gespeichert.")

    print(
        "\nTreffer = Heimsieg/Remis/Auswärtssieg richtig; Sieger = richtiger Sieger in Spielen ohne Remis."
    )
    if test:
        basis = sum(ergebnis_index(h, a) == 0 for _, _, h, a in test) / len(test)
        print(f"Referenz Test (immer Heimsieg tippen): {basis:.1%}")
    else:
        print(
            "Hinweis: Die Train-Werte werden vor dem Update jedes Spiels berechnet. Ab Generation 2 kennt "
            "das Modell die Spiele aber schon aus früheren Durchläufen, die Werte sind dann zu optimistisch."
        )
    modell.speichern()
    print(
        f"Elo-Werte gespeichert in '{ELO_DATEI}' ({len(modell.ratings)} Teams, "
        f"{modell.generationen_gesamt} Generationen gesamt)."
    )


def team_finden(eingabe, modell):
    namen = list(modell.ratings.keys())
    eingabe = norm(eingabe)
    if eingabe in modell.ratings:
        return eingabe
    treffer = [n for n in namen if eingabe.lower() in n.lower()]
    if len(treffer) == 1:
        return treffer[0]
    treffer = treffer or get_close_matches(eingabe, namen, n=5, cutoff=0.5)
    if not treffer:
        print(f"  Team '{eingabe}' unbekannt.")
        return None
    print(f"  Meintest du: {', '.join(treffer[:5])}?")
    return treffer[0] if len(treffer) == 1 else None


def vorhersagen(modell):
    if not modell.ratings:
        print("Kein trainiertes Modell vorhanden – bitte zuerst trainieren.")
        return
    print(
        f"\nModell geladen: {len(modell.ratings)} Teams, {modell.generationen_gesamt} Generationen."
    )
    if modell.datenbasis != DATENBASIS:
        print(
            "Hinweis: Das Modell wurde mit einer anderen Datenmenge trainiert als jetzt eingestellt – "
            "bitte neu trainieren (Option 1)."
        )
    print("Leere Eingabe beendet die Vorhersage.\n")
    while True:
        h = input("Heimteam: ").strip()
        if not h:
            break
        a = input("Auswärtsteam: ").strip()
        if not a:
            break
        heim, ausw = team_finden(h, modell), team_finden(a, modell)
        if not heim or not ausw:
            continue
        p = wahrscheinlichkeiten(
            modell.rating(heim), modell.rating(ausw), modell.heimvorteil, modell.nu
        )
        print(
            f"\n  {heim} (Elo {modell.rating(heim):.0f})  vs  {ausw} (Elo {modell.rating(ausw):.0f})"
        )
        print(f"  Sieg {heim}: {p[0]:.1%}")
        print(f"  Remis: {p[1]:.1%}")
        print(f"  Sieg {ausw}: {p[2]:.1%}\n")


def saison_auswerten():
    """
    Spielt eine komplette Saison nach (Walk-forward): Das Modell kennt nur Spiele VOR dieser Saison,
    sagt jedes Spiel der Saison vorher und lernt erst danach daraus. Die Zahlen sind daher ehrlich,
    auch wenn die Saison sonst im Training liegt.
    """
    df = lade_df()
    jahre = sorted(int(j) for j in df["jahr"].unique())
    print(f"\nVerfügbare Saisons (Startjahr): {jahre[0]} bis {jahre[-1]}")
    eingabe = input("Welches Jahr auswerten? (z. B. 2023): ").strip()
    try:
        jahr = int(eingabe[:4])
    except ValueError:
        print("Ungültige Eingabe.")
        return
    if jahr not in jahre:
        print(f"Keine Daten für {jahr}.")
        return
    n = frage_generationen()

    vorher_df, vorher_jahre = letzte_saisons(df, jahr)
    vorher = als_spiele(vorher_df)
    saison = als_spiele(df[df["jahr"] == jahr])

    modell = EloModell()
    for _ in range(n if vorher else 0):
        modell.eine_generation(vorher)  # Vorlauf nur auf früheren Saisons
    vorher_teams = set(modell.ratings)

    gesamt = Statistik()
    teams = {}
    heimsiege = remis = tore = 0
    summe_ph = summe_pd = 0.0

    def team(name):
        return teams.setdefault(
            name,
            {
                "spiele": 0,
                "pkt": 0,
                "erw": 0.0,
                "tordiff": 0,
                "treffer": 0,
                "start": modell.rating(name),
            },
        )

    for heim, ausw, tg_h, tg_a in saison:
        th, ta = team(heim), team(ausw)
        p = wahrscheinlichkeiten(
            modell.rating(heim), modell.rating(ausw), modell.heimvorteil, modell.nu
        )
        idx = ergebnis_index(tg_h, tg_a)
        gesamt.add(p, idx)
        treffer = int(max(range(3), key=lambda i: p[i]) == idx)

        pkt_h, pkt_a = ((3, 0), (1, 1), (0, 3))[idx]
        th["spiele"] += 1
        ta["spiele"] += 1
        th["pkt"] += pkt_h
        ta["pkt"] += pkt_a
        th["erw"] += 3 * p[0] + p[1]
        ta["erw"] += 3 * p[2] + p[1]
        th["tordiff"] += tg_h - tg_a
        ta["tordiff"] += tg_a - tg_h
        th["treffer"] += treffer
        ta["treffer"] += treffer

        heimsiege += idx == 0
        remis += idx == 1
        tore += tg_h + tg_a
        summe_ph += p[0]
        summe_pd += p[1]
        modell.update_spiel(heim, ausw, tg_h, tg_a, p, idx)  # erst nach der Vorhersage lernen

    tab = (
        pd.DataFrame(
            [
                {
                    "Team": name,
                    "Spiele": d["spiele"],
                    "Punkte": d["pkt"],
                    "Tordiff": d["tordiff"],
                    "Erw. Punkte": round(d["erw"], 1),
                    "Diff": round(d["pkt"] - d["erw"], 1),
                    "Elo Start": round(d["start"]),
                    "Elo Ende": round(modell.rating(name)),
                    "Treffer": f"{d['treffer'] / d['spiele']:.0%}",
                }
                for name, d in teams.items()
            ]
        )
        .sort_values(["Punkte", "Tordiff"], ascending=False)
        .reset_index(drop=True)
    )
    tab.insert(0, "Rang", range(1, len(tab) + 1))
    tab["Rang Elo"] = tab["Erw. Punkte"].rank(ascending=False, method="min").astype(int)

    erg = gesamt.ergebnis()
    ns = max(gesamt.n, 1)
    label = f"{jahr}/{str(jahr + 1)[2:]}"
    print(f"\n=== Saison {label} ===")
    saisons = (
        f"Saisons {vorher_jahre[0]} bis {vorher_jahre[-1]}"
        if vorher_jahre
        else "keine früheren Saisons"
    )
    print(
        f"Vorlauf: {len(vorher)} Spiele ({saisons}), {n if vorher else 0} Generationen"
        f" | Teams ohne Vorgeschichte (starten bei {START_ELO:.0f}): {len(set(teams) - vorher_teams)}"
    )
    print(f"Spiele: {gesamt.n} | Teams: {len(teams)} | Ø Tore pro Spiel: {tore / ns:.2f}")
    print(
        f"Treffer (Heimsieg/Remis/Auswärtssieg): {erg['acc']:.1%}   (immer Heimsieg tippen: {heimsiege / ns:.1%})"
    )
    print(f"Sieger-Treffer (Spiele ohne Remis):     {erg['acc_sieger']:.1%}")
    print(f"Log-Loss: {erg['loss']:.4f}")
    print(f"Heimsiegquote: real {heimsiege / ns:.1%} | Modell {summe_ph / ns:.1%}")
    print(f"Remisquote:    real {remis / ns:.1%} | Modell {summe_pd / ns:.1%}")
    korr = tab["Rang"].corr(tab["Rang Elo"])
    abw = (tab["Rang"] - tab["Rang Elo"]).abs().mean()
    print(
        f"Tabelle: Rangkorrelation Elo-Erwartung vs. Realität {korr:.2f} | Ø Rangabweichung {abw:.1f} Plätze\n"
    )

    print(tab.to_string(index=False))
    print(
        "\nErw. Punkte = Summe der vor jedem Spiel erwarteten Punkte; Diff = Punkte minus Erwartung "
        "(positiv = besser als erwartet). Rang Elo = Tabellenplatz nach erwarteten Punkten."
    )

    csv = Path(__file__).resolve().parent / f"saison_{jahr}_statistik.csv"
    tab.to_csv(csv, index=False, encoding="utf-8-sig")
    print(f"Tabelle gespeichert in '{csv}'.")


def main():
    print("=== Elo-Fußballvorhersage ===")
    print("1 = Weiter trainieren")
    print("2 = Aktiv vorhersagen")
    print("3 = Saison auswerten (alle Teams eines Jahres + Statistik)")
    wahl = input("Auswahl: ").strip()

    modell = EloModell.laden()
    if wahl == "1":
        trainieren(modell)
    elif wahl == "2":
        vorhersagen(modell)
    elif wahl == "3":
        saison_auswerten()
    else:
        print("Ungültige Auswahl.")


if __name__ == "__main__":
    main()
