"use strict";

/* ===================== Einstellungen ===================== */

// Ordner mit den Vereinswappen (Dateiname = Vereinsname als slug + ".jpg",
// z. B. "fc_bayern_muenchen.jpg"). Fehlt ein Bild, erscheint ein Platzhalter.
// Mit Flask: "/static/wappen/"
const WAPPEN_ORDNER = "static/wappen/";
const WAPPEN_ENDUNG = ".jpg";

// Alle vorhandenen Wappen-Dateien (ohne Endung). So findet die Seite das
// passende Bild auch dann, wenn der Vereinsname leicht anders geschrieben ist
// (z. B. "SV Elversberg" statt "SV 07 Elversberg").
const WAPPEN_DATEIEN = [
  "1_fc_heidenheim_1846",
  "1_fc_kaiserslautern",
  "1_fc_koeln",
  "1_fc_magdeburg",
  "1_fc_nuernberg",
  "1_fc_saarbruecken",
  "1_fc_schweinfurt_05",
  "1_fc_union_berlin",
  "1_fsv_mainz_05_ii",
  "1_fsv_mainz_05",
  "alemannia_aachen",
  "bayer_04_leverkusen",
  "borussia_dortmund_ii",
  "borussia_dortmund",
  "borussia_moenchengladbach",
  "chemnitzer_fc",
  "dsc_arminia_bielefeld",
  "dynamo_dresden",
  "eintracht_braunschweig",
  "eintracht_frankfurt",
  "energie_cottbus",
  "fc_augsburg",
  "fc_bayern_muenchen_ii",
  "fc_bayern_muenchen",
  "fc_carl_zeiss_jena",
  "fc_erzgebirge_aue",
  "fc_ingolstadt_04",
  "fc_rot_weiss_erfurt",
  "fc_schalke_04",
  "fc_st_pauli",
  "fc_viktoria_1889_berlin",
  "fsv_frankfurt",
  "fsv_zwickau",
  "fortuna_duesseldorf",
  "fortuna_koeln",
  "hallescher_fc",
  "hamburger_sv",
  "hannover_96_ii",
  "hannover_96",
  "hansa_rostock",
  "hertha_bsc",
  "holstein_kiel",
  "jahn_regensburg",
  "kfc_uerdingen_05",
  "karlsruher_sc",
  "kickers_offenbach",
  "msv_duisburg",
  "preussen_muenster",
  "rb_leipzig",
  "rot_weiss_ahlen",
  "rot_weiss_essen",
  "rot_weiss_oberhausen",
  "sc_freiburg_ii",
  "sc_freiburg",
  "sc_paderborn_07",
  "sc_verl",
  "sg_sonnenhof_grossaspach",
  "ssv_ulm_1846",
  "sv_07_elversberg",
  "sv_babelsberg_03",
  "sv_darmstadt_98",
  "sv_meppen",
  "sv_sandhausen",
  "sv_waldhof_mannheim",
  "sv_wehen_wiesbaden",
  "sv_werder_bremen",
  "spvgg_bayreuth",
  "spvgg_greuther_fuerth",
  "spvgg_unterhaching",
  "sportfreunde_lotte",
  "stuttgarter_kickers",
  "tsg_1899_hoffenheim_ii",
  "tsg_hoffenheim",
  "tsv_1860_muenchen",
  "tsv_havelse",
  "tus_koblenz",
  "tuerkguecue_muenchen",
  "vfb_luebeck",
  "vfb_oldenburg",
  "vfb_stuttgart_ii",
  "vfb_stuttgart",
  "vfl_bochum",
  "vfl_osnabrueck",
  "vfl_wolfsburg",
  "vfr_aalen",
  "viktoria_koeln",
  "wacker_burghausen",
  "werder_bremen_ii",
  "wuerzburger_kickers",
];

const API_TEAMS = "/api/teams"; // GET  -> {"1": [...], "2": [...], "3": [...]}
const API_PLAY = "/api/play"; // POST -> {"sieger": "heim" | "auswaerts" | "remis"}

// POST -> Prognose für das nächste Spiel (kommt vom Machine-Learning-Teil in Python)
//   Anfrage:  {"heim": {"name": "FC Bayern München", "liga": "1"},
//              "auswaerts": {"name": "Borussia Dortmund", "liga": "1"}}
//   Antwort:  {
//     "wahrscheinlichkeiten": {"heim": 0.48, "remis": 0.25, "auswaerts": 0.27},   // Pflicht
//     "tore_erwartet": {"heim": 1.6, "auswaerts": 1.1},                           // optional
//     "top_ergebnisse": [{"heim": 2, "auswaerts": 1, "wahrscheinlichkeit": 0.11}] // optional
//   }
//   Wahrscheinlichkeiten als Anteil (0..1) oder in Prozent (0..100).
//   Optionale Teile, die fehlen, werden auf der Seite einfach ausgeblendet.
//   Bei einem Fehler: HTTP-Status >= 400 und {"fehler": "Text"}.
//   Die Seite rechnet selbst nichts aus, sie zeigt nur an, was der Server liefert.
const API_PROGNOSE = "/api/prognose";

const DREH_DAUER_MS = 1400;

/* ===================== Demo-Daten (nur ohne Server) ===================== */

const DEMO_TEAMS = {
  1: [
    "FC Bayern München",
    "Borussia Dortmund",
    "RB Leipzig",
    "Bayer 04 Leverkusen",
    "VfB Stuttgart",
    "Eintracht Frankfurt",
    "SC Freiburg",
    "Werder Bremen",
  ],
  2: [
    "Hamburger SV",
    "FC Schalke 04",
    "Hannover 96",
    "1. FC Nürnberg",
    "Fortuna Düsseldorf",
    "Hertha BSC",
    "1. FC Kaiserslautern",
    "Karlsruher SC",
  ],
  3: [
    "1. FC Saarbrücken",
    "Dynamo Dresden",
    "Arminia Bielefeld",
    "FC Hansa Rostock",
    "SV Waldhof Mannheim",
    "MSV Duisburg",
    "TSV 1860 München",
    "SV Elversberg",
  ],
};

function hash(text) {
  let h = 0;
  for (const c of text) h = (h * 31 + c.charCodeAt(0)) % 1000003;
  return h;
}

// Platzhalter-Prognose, nur ohne Server (Demo-Modus). Der echte Wert kommt
// aus dem ML-Teil über API_PROGNOSE.
function demoPrognose(heimName, auswaertsName) {
  const sh = (hash(heimName) % 1000) / 1000;
  const sa = (hash(auswaertsName) % 1000) / 1000;
  const heim = 0.3 + 0.4 * sh + 0.1;
  const ausw = 0.2 + 0.4 * sa;
  const remis = 0.25;
  const summe = heim + ausw + remis;
  return {
    wahrscheinlichkeiten: {
      heim: heim / summe,
      remis: remis / summe,
      auswaerts: ausw / summe,
    },
    tore_erwartet: { heim: 1.6, auswaerts: 1.1 },
    top_ergebnisse: [
      { heim: 1, auswaerts: 1, wahrscheinlichkeit: 0.12 },
      { heim: 2, auswaerts: 1, wahrscheinlichkeit: 0.1 },
      { heim: 1, auswaerts: 0, wahrscheinlichkeit: 0.09 },
      { heim: 2, auswaerts: 0, wahrscheinlichkeit: 0.08 },
      { heim: 0, auswaerts: 1, wahrscheinlichkeit: 0.07 },
    ],
  };
}

/* ===================== Zustand ===================== */

let teamsProLiga = {};
let demoModus = false;
let laeuft = false; // true, solange ein Spiel "gespielt" wird

const seiten = {
  heim: { liga: "1", team: null },
  auswaerts: { liga: "1", team: null },
};

let prognoseAnfrage = 0; // zum Verwerfen veralteter Antworten

function blockRefs(id) {
  const b = document.getElementById(id);
  return {
    wurzel: b,
    titel: b.querySelector(".block-titel"),
    wappen: b.querySelector(".block-wappen"),
    name: b.querySelector(".block-name"),
  };
}

const el = {
  play: document.getElementById("play"),
  status: document.getElementById("status"),
  anzeige: document.getElementById("anzeige"),
  gewinner: blockRefs("block-gewinner"),
  verlierer: blockRefs("block-verlierer"),
  demoHinweis: document.getElementById("demo-hinweis"),
};

const pel = {
  leer: document.getElementById("prognose-leer"),
  meldung: document.getElementById("prognose-meldung"),
  inhalt: document.getElementById("prognose-inhalt"),
  heim: document.getElementById("prognose-heim"),
  auswaerts: document.getElementById("prognose-auswaerts"),
  tendenz: document.getElementById("prognose-tendenz"),
  balken: {
    heim: document.getElementById("balken-heim"),
    remis: document.getElementById("balken-remis"),
    auswaerts: document.getElementById("balken-auswaerts"),
  },
  kennzahlen: document.getElementById("kennzahlen"),
  toreBox: document.getElementById("kz-tore-box"),
  ergebnisBox: document.getElementById("kz-ergebnis-box"),
  tore: document.getElementById("kz-tore"),
  ergebnis: document.getElementById("kz-ergebnis"),
  topBox: document.getElementById("top-box"),
  liste: document.getElementById("ergebnis-liste"),
};

/* ===================== Hilfsfunktionen ===================== */

function slug(name) {
  return name
    .toLowerCase()
    .replace(/ä/g, "ae")
    .replace(/ö/g, "oe")
    .replace(/ü/g, "ue")
    .replace(/ß/g, "ss")
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

// Vereinsname auf den Kern reduzieren ("SV 07 Elversberg" -> "elversberg"),
// damit unterschiedliche Schreibweisen zum selben Wappen führen.
const NAMENS_FUELLER = new Set([
  "fc",
  "sv",
  "vfl",
  "vfb",
  "vfr",
  "tsg",
  "tsv",
  "sc",
  "fsv",
  "ssv",
  "msv",
  "bsc",
  "dsc",
  "kfc",
  "spvgg",
  "sg",
  "tus",
  "1",
  "04",
  "05",
  "07",
  "96",
  "98",
  "03",
  "1846",
  "1899",
]);

function kernname(name) {
  return slug(name)
    .split("_")
    .filter((w) => w && !NAMENS_FUELLER.has(w))
    .join("_");
}

const WAPPEN_INDEX = (() => {
  const index = new Map();
  for (const datei of WAPPEN_DATEIEN) {
    const kern = kernname(datei);
    if (!index.has(kern)) index.set(kern, datei);
  }
  return index;
})();

// Passende Wappen-Datei zum Vereinsnamen finden (oder null)
function wappenDatei(name) {
  const s = slug(name);
  if (WAPPEN_DATEIEN.includes(s)) return s;
  return WAPPEN_INDEX.get(kernname(name)) || null;
}

function initialen(name) {
  const woerter = name
    .split(/\s+/)
    .filter((w) => !NAMENS_FUELLER.has(w.toLowerCase().replace(/\./g, "")));
  const basis = woerter.length ? woerter : name.split(/\s+/);
  return basis
    .slice(0, 2)
    .map((w) => w[0])
    .join("")
    .toUpperCase();
}

function farbe(name) {
  let h = 0;
  for (const c of name) h = (h * 31 + c.charCodeAt(0)) % 360;
  return `hsl(${h}, 55%, 38%)`;
}

// Wappen-Element: echtes Bild, falls vorhanden, sonst farbiger Platzhalter
function wappenElement(name) {
  const box = document.createElement("span");
  box.className = "wappen platzhalter";
  box.style.background = farbe(name);
  box.textContent = initialen(name);

  const datei = WAPPEN_ORDNER ? wappenDatei(name) : null;
  if (datei) {
    const img = new Image();
    img.alt = name;
    img.onload = () => {
      box.className = "wappen mit-bild";
      box.style.background = "";
      box.textContent = "";
      box.appendChild(img);
    };
    img.src = `${WAPPEN_ORDNER}${datei}${WAPPEN_ENDUNG}`; // schlägt es fehl, bleibt der Platzhalter
  }
  return box;
}

async function holeJson(url, optionen) {
  const antwort = await fetch(url, optionen);
  if (!antwort.ok) {
    let text = "HTTP " + antwort.status;
    try {
      const daten = await antwort.json();
      if (daten && daten.fehler) text = daten.fehler;
    } catch (e) {
      /* keine JSON-Fehlermeldung */
    }
    throw new Error(text);
  }
  return antwort.json();
}

function schliesseAlleDropdowns() {
  document.querySelectorAll(".dropdown").forEach((d) => {
    d.hidden = true;
  });
  document
    .querySelectorAll(".team-auswahl")
    .forEach((k) => k.setAttribute("aria-expanded", "false"));
}

/* ===================== Daten laden ===================== */

async function ladeTeams() {
  try {
    teamsProLiga = await holeJson(API_TEAMS);
  } catch (fehler) {
    if (location.protocol === "file:") {
      demoModus = true;
      teamsProLiga = DEMO_TEAMS;
    } else {
      teamsProLiga = {};
      el.demoHinweis.textContent = "Keine Daten vom Python-Server: " + fehler.message;
    }
    el.demoHinweis.hidden = false;
  }
}

/* ===================== Vereinsauswahl (Spielfeld) ===================== */

// Beide Seiten müssen immer in derselben Liga spielen
function setzeLiga(liga) {
  if (liga === seiten.heim.liga) return; // Liga unverändert

  for (const key of ["heim", "auswaerts"]) {
    const wurzel = document.querySelector(`.seite[data-side="${key}"]`);
    seiten[key].liga = liga;
    seiten[key].team = null;

    // Tab auf beiden Seiten umschalten
    wurzel.querySelectorAll(".liga-tab").forEach((t) => {
      t.classList.toggle("aktiv", t.dataset.liga === liga);
    });

    // Auswahlfeld zurücksetzen
    const knopf = wurzel.querySelector(".team-auswahl");
    knopf.classList.add("leer");
    const platz = document.createElement("span");
    platz.className = "wappen-platz";
    knopf.querySelector(".wappen-platz, .wappen").replaceWith(platz);
    knopf.querySelector(".team-name").textContent = "Verein wählen";
  }

  setzeErgebnisZurueck();
  aktualisiereStatus();
}

function initSeite(key) {
  const wurzel = document.querySelector(`.seite[data-side="${key}"]`);
  const zustand = seiten[key];
  const knopf = wurzel.querySelector(".team-auswahl");
  const dropdown = wurzel.querySelector(".dropdown");
  const suche = wurzel.querySelector(".suche");
  const liste = wurzel.querySelector(".teamliste");
  const ligaTabs = wurzel.querySelectorAll(".liga-tab");

  knopf.classList.add("leer");

  function schliessen() {
    dropdown.hidden = true;
    knopf.setAttribute("aria-expanded", "false");
  }

  function oeffnen() {
    if (laeuft) return;
    schliesseAlleDropdowns();
    dropdown.hidden = false;
    knopf.setAttribute("aria-expanded", "true");
    suche.value = "";
    zeichneListe();
    suche.focus();
  }

  function waehle(name) {
    if (laeuft) return;
    zustand.team = name;
    knopf.classList.remove("leer");
    knopf
      .querySelector(".wappen-platz, .wappen")
      .replaceWith(wappenElement(name));
    knopf.querySelector(".team-name").textContent = name;
    schliessen();
    setzeErgebnisZurueck();
    aktualisiereStatus();
  }

  function zeichneListe() {
    const filter = suche.value.trim().toLowerCase();
    const teams = (teamsProLiga[zustand.liga] || []).filter((t) =>
      t.toLowerCase().includes(filter),
    );
    liste.replaceChildren();

    if (teams.length === 0) {
      const li = document.createElement("li");
      li.className = "leer-hinweis";
      li.textContent = "Keine Vereine gefunden";
      liste.appendChild(li);
      return;
    }

    for (const name of teams) {
      const li = document.createElement("li");
      li.setAttribute("role", "option");
      li.tabIndex = 0;
      if (name === zustand.team) li.classList.add("gewaehlt");
      li.appendChild(wappenElement(name));
      const text = document.createElement("span");
      text.textContent = name;
      li.appendChild(text);
      li.addEventListener("click", () => waehle(name));
      li.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          waehle(name);
        }
      });
      liste.appendChild(li);
    }
  }

  knopf.addEventListener("click", () =>
    dropdown.hidden ? oeffnen() : schliessen(),
  );
  suche.addEventListener("input", zeichneListe);

  ligaTabs.forEach((knopfTab) => {
    knopfTab.addEventListener("click", () => {
      if (laeuft) return;
      setzeLiga(knopfTab.dataset.liga); // beide Seiten wechseln zusammen
      oeffnen(); // Liste der gewählten Liga direkt anzeigen
    });
  });
}

/* ===================== Status & Play ===================== */

function aktualisiereStatus() {
  const { heim, auswaerts } = seiten;
  let bereit = false;

  if (!heim.team || !auswaerts.team) {
    el.status.textContent = "Bitte beide Vereine wählen.";
  } else if (heim.team === auswaerts.team) {
    el.status.textContent = "Bitte zwei verschiedene Vereine wählen.";
  } else {
    el.status.textContent = `${heim.team} gegen ${auswaerts.team}`;
    bereit = true;
  }
  el.play.disabled = !bereit;
  aktualisierePrognose(bereit);
}

// Anzeige in der Mitte: Block füllen (Titel, Wappen, Name)
function fuelleBlock(block, art, titel, name) {
  block.wurzel.className = "ergebnis-block" + (art ? " " + art : "");
  block.titel.textContent = titel;
  block.name.textContent = name || "?";
  block.wappen.replaceChildren(name ? wappenElement(name) : "");
}

function setzeHervorhebung(heimArt, auswaertsArt) {
  const heim = document.querySelector('.seite[data-side="heim"]');
  const ausw = document.querySelector('.seite[data-side="auswaerts"]');
  heim.classList.toggle("ist-gewinner", heimArt === "gewinner");
  heim.classList.toggle("ist-verlierer", heimArt === "verlierer");
  ausw.classList.toggle("ist-gewinner", auswaertsArt === "gewinner");
  ausw.classList.toggle("ist-verlierer", auswaertsArt === "verlierer");
}

function setzeErgebnisZurueck() {
  el.anzeige.classList.add("leer");
  el.anzeige.classList.remove("dreht");
  fuelleBlock(el.gewinner, "", "Gewinner", null);
  fuelleBlock(el.verlierer, "", "Verlierer", null);
  setzeHervorhebung(null, null);
}

function zeigeErgebnis(sieger, heimName, auswaertsName) {
  el.anzeige.classList.remove("leer", "dreht");

  if (sieger === "remis") {
    fuelleBlock(el.gewinner, "remis", "Unentschieden", heimName);
    fuelleBlock(el.verlierer, "remis", "Unentschieden", auswaertsName);
    setzeHervorhebung(null, null);
    return;
  }

  const heimGewinnt = sieger === "heim";
  fuelleBlock(
    el.gewinner,
    "gewinner",
    "Gewinner",
    heimGewinnt ? heimName : auswaertsName,
  );
  fuelleBlock(
    el.verlierer,
    "verlierer",
    "Verlierer",
    heimGewinnt ? auswaertsName : heimName,
  );
  setzeHervorhebung(
    heimGewinnt ? "gewinner" : "verlierer",
    heimGewinnt ? "verlierer" : "gewinner",
  );
}

// Antwort des Servers vereinheitlichen: bevorzugt "sieger", sonst aus Toren ableiten
function normalisiereSieger(antwort) {
  if (["heim", "auswaerts", "remis"].includes(antwort.sieger))
    return antwort.sieger;
  if (
    Number.isFinite(antwort.tore_heim) &&
    Number.isFinite(antwort.tore_auswaerts)
  ) {
    if (antwort.tore_heim > antwort.tore_auswaerts) return "heim";
    if (antwort.tore_heim < antwort.tore_auswaerts) return "auswaerts";
    return "remis";
  }
  throw new Error("Unerwartete Antwort des Servers");
}

async function holeErgebnis() {
  if (demoModus) {
    const w = demoPrognose(
      seiten.heim.team,
      seiten.auswaerts.team,
    ).wahrscheinlichkeiten;
    const r = Math.random();
    return {
      sieger:
        r < w.heim ? "heim" : r < w.heim + w.remis ? "remis" : "auswaerts",
    };
  }

  return holeJson(API_PLAY, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      heim: { name: seiten.heim.team, liga: seiten.heim.liga },
      auswaerts: { name: seiten.auswaerts.team, liga: seiten.auswaerts.liga },
    }),
  });
}

async function spielen() {
  laeuft = true;
  schliesseAlleDropdowns();
  el.play.disabled = true;
  setzeErgebnisZurueck();
  el.anzeige.classList.remove("leer");
  el.anzeige.classList.add("dreht");
  el.status.textContent = "Das Spiel läuft …";

  // Namen merken, falls sich die Auswahl ändert
  const heimName = seiten.heim.team;
  const auswaertsName = seiten.auswaerts.team;

  // Während der Berechnung wechseln die Namen schnell hin und her
  let zaehler = 0;
  const takt = setInterval(() => {
    zaehler++;
    const erster = zaehler % 2 === 0 ? heimName : auswaertsName;
    const zweiter = zaehler % 2 === 0 ? auswaertsName : heimName;
    el.gewinner.name.textContent = erster;
    el.verlierer.name.textContent = zweiter;
  }, 110);

  try {
    const [antwort] = await Promise.all([
      holeErgebnis(),
      new Promise((r) => setTimeout(r, DREH_DAUER_MS)),
    ]);
    clearInterval(takt);
    zeigeErgebnis(normalisiereSieger(antwort), heimName, auswaertsName);
    el.status.textContent =
      "Spiel beendet. Nochmal spielen oder Vereine ändern.";
  } catch (fehler) {
    clearInterval(takt);
    setzeErgebnisZurueck();
    el.status.textContent = "Fehler bei der Berechnung. Läuft der Server?";
  } finally {
    laeuft = false;
    el.play.disabled = false;
  }
}

/* ===================== Prognose nächstes Spiel ===================== */

// Antwort des Servers prüfen und vereinheitlichen
function normalisierePrognose(antwort) {
  const w = antwort && antwort.wahrscheinlichkeiten;
  if (
    !w ||
    !Number.isFinite(w.heim) ||
    !Number.isFinite(w.remis) ||
    !Number.isFinite(w.auswaerts)
  ) {
    throw new Error("Unerwartete Antwort des Servers");
  }
  const summe = w.heim + w.remis + w.auswaerts || 1; // Anteile oder Prozent
  const wahrscheinlichkeiten = {
    heim: w.heim / summe,
    remis: w.remis / summe,
    auswaerts: w.auswaerts / summe,
  };

  const t = antwort.tore_erwartet;
  const tore =
    t && Number.isFinite(t.heim) && Number.isFinite(t.auswaerts) ? t : null;

  let top = [];
  if (Array.isArray(antwort.top_ergebnisse)) {
    const roh = antwort.top_ergebnisse.filter(
      (e) =>
        Number.isFinite(e.heim) &&
        Number.isFinite(e.auswaerts) &&
        Number.isFinite(e.wahrscheinlichkeit),
    );
    const prozentWerte = roh.some((e) => e.wahrscheinlichkeit > 1);
    top = roh
      .map((e) => ({
        ...e,
        wahrscheinlichkeit: prozentWerte
          ? e.wahrscheinlichkeit / 100
          : e.wahrscheinlichkeit,
      }))
      .sort((x, y) => y.wahrscheinlichkeit - x.wahrscheinlichkeit)
      .slice(0, 5);
  }

  return { w: wahrscheinlichkeiten, tore, top };
}

async function holePrognose(heimName, auswaertsName) {
  if (demoModus) return demoPrognose(heimName, auswaertsName);
  return holeJson(API_PROGNOSE, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      heim: { name: heimName, liga: seiten.heim.liga },
      auswaerts: { name: auswaertsName, liga: seiten.auswaerts.liga },
    }),
  });
}

function prozent(p) {
  return `${Math.round(p * 100)} %`;
}

function zeigePrognoseAnsicht(modus, text) {
  // modus: "leer" | "fehler" | "inhalt"
  pel.leer.hidden = modus !== "leer";
  pel.meldung.hidden = modus !== "fehler";
  pel.inhalt.hidden = modus !== "inhalt";
  if (modus === "fehler") pel.meldung.textContent = text;
}

function teamKarte(ziel, name, rolle) {
  const titel = document.createElement("span");
  titel.className = "prognose-rolle";
  titel.textContent = rolle;
  const text = document.createElement("span");
  text.className = "prognose-name";
  text.textContent = name;
  ziel.replaceChildren(wappenElement(name), titel, text);
}

function zeichnePrognose(p, heimName, auswaertsName) {
  teamKarte(pel.heim, heimName, "Heim");
  teamKarte(pel.auswaerts, auswaertsName, "Auswärts");

  // Tendenz
  const { heim, remis, auswaerts } = p.w;
  let tendenz;
  if (heim >= remis && heim >= auswaerts)
    tendenz = `Tendenz: Heimsieg ${heimName}`;
  else if (auswaerts >= remis)
    tendenz = `Tendenz: Auswärtssieg ${auswaertsName}`;
  else tendenz = "Tendenz: Unentschieden";
  pel.tendenz.textContent = tendenz;

  // Wahrscheinlichkeitsbalken
  for (const [key, wert] of Object.entries(p.w)) {
    const seg = pel.balken[key];
    seg.style.width = `${wert * 100}%`;
    seg.textContent = wert >= 0.08 ? prozent(wert) : "";
    seg.title = `${{ heim: "Heimsieg", remis: "Unentschieden", auswaerts: "Auswärtssieg" }[key]}: ${prozent(wert)}`;
  }
  pel.balken.heim.parentElement.setAttribute(
    "aria-label",
    `Heimsieg ${prozent(heim)}, Unentschieden ${prozent(remis)}, Auswärtssieg ${prozent(auswaerts)}`,
  );

  // Optionale Teile nur anzeigen, wenn der Server sie geliefert hat
  const f = (x) => x.toFixed(1).replace(".", ",");
  pel.toreBox.hidden = !p.tore;
  if (p.tore)
    pel.tore.textContent = `${f(p.tore.heim)} : ${f(p.tore.auswaerts)}`;

  pel.ergebnisBox.hidden = p.top.length === 0;
  pel.topBox.hidden = p.top.length === 0;
  pel.kennzahlen.hidden = !p.tore && p.top.length === 0;
  pel.liste.replaceChildren();
  if (p.top.length === 0) return;

  pel.ergebnis.textContent = `${p.top[0].heim} : ${p.top[0].auswaerts}`;
  const maximum = p.top[0].wahrscheinlichkeit || 1;
  for (const e of p.top) {
    const li = document.createElement("li");
    const label = document.createElement("span");
    label.className = "ergebnis-label";
    label.textContent = `${e.heim} : ${e.auswaerts}`;
    const spur = document.createElement("span");
    spur.className = "ergebnis-spur";
    const fuell = document.createElement("span");
    fuell.className = "ergebnis-fuellung";
    fuell.style.width = `${(e.wahrscheinlichkeit / maximum) * 100}%`;
    spur.appendChild(fuell);
    const wert = document.createElement("span");
    wert.className = "ergebnis-wert";
    wert.textContent = `${(e.wahrscheinlichkeit * 100).toFixed(1).replace(".", ",")} %`;
    li.append(label, spur, wert);
    pel.liste.appendChild(li);
  }
}

async function aktualisierePrognose(bereit) {
  const id = ++prognoseAnfrage;
  if (!bereit) {
    zeigePrognoseAnsicht("leer");
    return;
  }

  const heimName = seiten.heim.team;
  const auswaertsName = seiten.auswaerts.team;

  try {
    const p = normalisierePrognose(await holePrognose(heimName, auswaertsName));
    if (id !== prognoseAnfrage) return; // veraltete Antwort verwerfen
    zeichnePrognose(p, heimName, auswaertsName);
    zeigePrognoseAnsicht("inhalt");
  } catch (fehler) {
    if (id !== prognoseAnfrage) return;
    zeigePrognoseAnsicht(
      "fehler",
      "Prognose konnte nicht geladen werden: " + fehler.message,
    );
  }
}

/* ===================== Start ===================== */

document.addEventListener("click", (e) => {
  if (!e.target.closest(".seite")) schliesseAlleDropdowns();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") schliesseAlleDropdowns();
});

el.play.addEventListener("click", spielen);

async function start() {
  await ladeTeams();
  initSeite("heim");
  initSeite("auswaerts");
  setzeErgebnisZurueck();
  aktualisiereStatus();
}

start();
