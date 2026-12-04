"""Lokaler HTTP-Server: verbindet die bestehende Oberfläche mit dem Elo-Modell."""
import argparse
import json
import math
import random
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
from DatenSammlung.Datenverarbeitung import lade_daten, HAUPTORDNER
from Elomodell import EloModell, wahrscheinlichkeiten, norm, als_spiele, GENERATIONEN

INTERFACE = Path(__file__).resolve().parent / "Interface"
# True: gewichtete Spielsimulation. False: immer das wahrscheinlichste Ergebnis.
SIMULATION = True
ERGEBNISSE = ("heim", "remis", "auswaerts")


def vorbereiten(datenordner, generationen):
    """Historische Daten aller drei Ligen einmal beim Start trainieren."""
    dfs = lade_daten(datenordner)
    teile, teams = [], {}
    for liga, df in enumerate(dfs, 1):
        if df.empty:
            teams[str(liga)] = []
            continue
        df = df.dropna(subset=["heim", "auswaerts", "tore_heim",
                               "tore_auswaerts", "datum"]).copy()
        df["heim"] = df["heim"].map(norm)
        df["auswaerts"] = df["auswaerts"].map(norm)
        df = df[(df["heim"] != df["auswaerts"]) &
                (df["heim"] != "") & (df["auswaerts"] != "")]
        df = df.drop_duplicates(subset=["jahr", "datum", "heim", "auswaerts",
                                        "tore_heim", "tore_auswaerts"])
        teams[str(liga)] = sorted(set(df["heim"]) | set(df["auswaerts"]),
                                  key=str.casefold)
        if not df.empty:
            teile.append(df)
    if not teile:
        raise ValueError("Keine datierten Spiele gefunden. Datenordner und TXT-Format prüfen.")
    daten = pd.concat(teile, ignore_index=True).sort_values(
        ["datum", "spieltag", "uhrzeit"], kind="stable", na_position="last")
    spiele = als_spiele(daten)
    modell = EloModell()
    for i in range(generationen):
        statistik = modell.eine_generation(spiele)
        print(f"Training {i+1}/{generationen}: {statistik['acc']:.1%}", flush=True)
    print(f"{len(spiele)} Spiele | {len(modell.ratings)} Teams trainiert.")
    return modell, teams


class API(SimpleHTTPRequestHandler):
    def __init__(self, *args, modell, teams, **kwargs):
        self.modell = modell
        self.teams = teams
        super().__init__(*args, directory=str(INTERFACE), **kwargs)

    def json_antwort(self, daten, status=200):
        body = json.dumps(daten, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        pfad = urlsplit(self.path).path
        if pfad == "/api/teams":
            self.json_antwort(self.teams)
        elif pfad.startswith("/api/"):
            self.json_antwort({"fehler": "Unbekannter API-Pfad."}, 404)
        else:
            super().do_GET()

    def do_POST(self):
        pfad = urlsplit(self.path).path
        if pfad not in ("/api/prognose", "/api/play"):
            self.json_antwort({"fehler": "Unbekannter API-Pfad."}, 404)
            return
        try:
            laenge = int(self.headers.get("Content-Length", "0"))
            if not 0 < laenge <= 16384:
                raise ValueError("Ungültige Anfragegröße.")
            daten = json.loads(self.rfile.read(laenge))
            heim, ausw = daten["heim"], daten["auswaerts"]
            liga = str(heim["liga"])
            h, a = heim["name"], ausw["name"]
            if liga != str(ausw["liga"]) or liga not in self.teams:
                raise ValueError("Beide Mannschaften müssen aus derselben Liga stammen.")
            if h == a:
                raise ValueError("Bitte zwei verschiedene Mannschaften wählen.")
            if h not in self.teams[liga] or a not in self.teams[liga]:
                raise ValueError("Mannschaft nicht in der Ligadatenbank gefunden.")
            p = wahrscheinlichkeiten(self.modell.rating(h), self.modell.rating(a),
                                       self.modell.heimvorteil, self.modell.nu)
            if any(not math.isfinite(x) or x < 0 for x in p):
                raise ValueError("Ungültige Modellwahrscheinlichkeiten.")
            antwort = {"wahrscheinlichkeiten": dict(zip(ERGEBNISSE, p))}
            if pfad == "/api/play":
                antwort["sieger"] = (random.choices(ERGEBNISSE, weights=p, k=1)[0]
                                     if SIMULATION else ERGEBNISSE[max(range(3), key=p.__getitem__)])
            self.json_antwort(antwort)
        except (ValueError, KeyError, TypeError, AttributeError) as fehler:
            self.json_antwort({"fehler": str(fehler)}, 400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--daten", type=Path, default=HAUPTORDNER)
    parser.add_argument("--generationen", type=int, default=GENERATIONEN)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.generationen < 1:
        parser.error("--generationen muss mindestens 1 sein.")
    if not args.daten.is_dir():
        parser.error(f"Datenordner fehlt: {args.daten}")
    modell, teams = vorbereiten(args.daten, args.generationen)
    handler = partial(API, modell=modell, teams=teams)
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        print(f"Interface: http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
