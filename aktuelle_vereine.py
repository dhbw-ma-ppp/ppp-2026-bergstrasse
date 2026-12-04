"""Offizielle Tabellennamen der Saison 2026/27, Stand 04.12.2026."""

import re
import unicodedata

AKTUELLE_LIGEN = {
    "1": [
        "1. FC Köln",
        "1. FC Union Berlin",
        "1. FSV Mainz 05",
        "Bayer 04 Leverkusen",
        "Borussia Dortmund",
        "Borussia Mönchengladbach",
        "Eintracht Frankfurt",
        "FC Augsburg",
        "FC Bayern München",
        "FC Schalke 04",
        "Hamburger SV",
        "RB Leipzig",
        "SC Paderborn 07",
        "Sport-Club Freiburg",
        "SV Elversberg",
        "SV Werder Bremen",
        "TSG Hoffenheim",
        "VfB Stuttgart",
    ],
    "2": [
        "1. FC Heidenheim 1846",
        "1. FC Kaiserslautern",
        "1. FC Magdeburg",
        "1. FC Nürnberg",
        "DSC Arminia Bielefeld",
        "Eintracht Braunschweig",
        "FC Energie Cottbus",
        "FC St. Pauli",
        "Hannover 96",
        "Hertha BSC",
        "Holstein Kiel",
        "Karlsruher SC",
        "SG Dynamo Dresden",
        "SpVgg Greuther Fürth",
        "SV Darmstadt 98",
        "VfL Bochum 1848",
        "VfL Osnabrück",
        "VfL Wolfsburg",
    ],
    "3": [
        "1. FC Saarbrücken",
        "Alemannia Aachen",
        "FC Ingolstadt",
        "FC Viktoria Köln",
        "FC Würzburger Kickers",
        "Fortuna Düsseldorf",
        "Fortuna Köln",
        "Hansa Rostock",
        "Jahn Regensburg",
        "MSV Duisburg",
        "Preußen Münster",
        "Rot-Weiss Essen",
        "SC Verl",
        "SG Sonnenhof Großaspach",
        "SV Meppen",
        "SV Waldhof Mannheim",
        "SV Wehen Wiesbaden",
        "TSG Hoffenheim II",
        "TSV Havelse",
        "VfB Stuttgart II",
    ],
}

# Nur explizite, eindeutige Varianten; niemals die erste und zweite Mannschaft mischen.
ALIAS = {
    "Sport-Club Freiburg": ["SC Freiburg", "Sport Club Freiburg", "Freiburg"],
    "SV Elversberg": ["SV 07 Elversberg", "SV Elversberg 07", "Elversberg"],
    "SV Werder Bremen": ["Werder Bremen", "SV Werder"],
    "TSG Hoffenheim": ["TSG 1899 Hoffenheim", "1899 Hoffenheim", "Hoffenheim"],
    "FC Bayern München": ["Bayern München", "Bayern Munich", "FC Bayern Munich"],
    "Bayer 04 Leverkusen": ["Bayer Leverkusen"],
    "FC Schalke 04": ["Schalke 04"],
    "1. FC Köln": ["FC Köln", "FC Cologne", "1. FC Cologne"],
    "1. FC Union Berlin": ["Union Berlin"],
    "1. FSV Mainz 05": ["FSV Mainz 05", "Mainz 05"],
    "SC Paderborn 07": ["SC Paderborn", "Paderborn"],
    "Borussia Mönchengladbach": [
        "Borussia M'gladbach",
        "Borussia M Gladbach",
        "Bor. Mönchengladbach",
    ],
    "1. FC Heidenheim 1846": ["1. FC Heidenheim", "FC Heidenheim", "Heidenheim"],
    "1. FC Kaiserslautern": ["FC Kaiserslautern", "Kaiserslautern"],
    "1. FC Magdeburg": ["FC Magdeburg", "Magdeburg"],
    "1. FC Nürnberg": ["FC Nürnberg", "1. FCN"],
    "DSC Arminia Bielefeld": ["Arminia Bielefeld", "Bielefeld"],
    "FC Energie Cottbus": ["Energie Cottbus"],
    "SG Dynamo Dresden": ["Dynamo Dresden"],
    "VfL Bochum 1848": ["VfL Bochum", "Bochum"],
    "FC St. Pauli": ["St. Pauli", "FC St Pauli"],
    "Hertha BSC": ["Hertha Berlin", "Hertha BSC Berlin"],
    "SV Darmstadt 98": ["Darmstadt 98"],
    "SpVgg Greuther Fürth": ["Greuther Fürth"],
    "1. FC Saarbrücken": ["FC Saarbrücken", "Saarbrücken"],
    "FC Ingolstadt": ["FC Ingolstadt 04", "Ingolstadt 04"],
    "FC Viktoria Köln": ["Viktoria Köln", "FC Viktoria Köln 1904", "Viktoria Köln 1904"],
    "FC Würzburger Kickers": ["Würzburger Kickers", "FC Würzburger Kickers 1907"],
    "Hansa Rostock": ["FC Hansa Rostock", "F.C. Hansa Rostock"],
    "Jahn Regensburg": ["SSV Jahn Regensburg", "SSV Jahn"],
    "Preußen Münster": ["SC Preußen Münster", "SC Preussen Münster"],
    "Fortuna Düsseldorf": ["Fortuna Düsseldorf 1895", "Düsseldorfer TuS Fortuna 1895"],
    "Fortuna Köln": ["SC Fortuna Köln"],
    "Rot-Weiss Essen": ["Rot-Weiß Essen", "Rot Weiss Essen"],
    "SV Waldhof Mannheim": ["Waldhof Mannheim", "SV Waldhof Mannheim 07"],
    "SV Wehen Wiesbaden": ["Wehen Wiesbaden"],
    "TSG Hoffenheim II": [
        "TSG 1899 Hoffenheim II",
        "1899 Hoffenheim II",
        "Hoffenheim II",
        "TSG Hoffenheim U23",
    ],
    "VfB Stuttgart II": ["VfB Stuttgart U23", "VfB Stuttgart 1893 II"],
}


def schluessel(name):
    name = unicodedata.normalize("NFKC", str(name)).casefold()
    name = name.translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"}))
    return re.sub(r"[^a-z0-9]", "", name)


INDEX = {}
for vereine in AKTUELLE_LIGEN.values():
    for verein in vereine:
        for variante in [verein, *ALIAS.get(verein, [])]:
            key = schluessel(variante)
            if key in INDEX and INDEX[key] != verein:
                raise ValueError(f"Mehrdeutiger Vereinsname: {variante}")
            INDEX[key] = verein


def verein_normalisieren(name):
    """Verein bei bekannter Schreibweise auf offiziellen Namen abbilden."""
    name = " ".join(str(name).split())
    return INDEX.get(schluessel(name), name)


def aktuelle_teams(ratings):
    """Nur heutige Vereine mit tatsächlich trainiertem Elo anbieten."""
    teams = {}
    for liga, vereine in AKTUELLE_LIGEN.items():
        teams[liga] = sorted((v for v in vereine if v in ratings), key=str.casefold)
        fehlend = [v for v in vereine if v not in ratings]
        print(f"Liga {liga}: {len(teams[liga])}/{len(vereine)} aktuelle Vereine gefunden")
        if fehlend:
            print("  Keine Trainingsdaten/Schreibweise prüfen: " + ", ".join(fehlend))
    return teams
