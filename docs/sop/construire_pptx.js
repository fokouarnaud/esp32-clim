// Présentations des deux guides (SOP-FW-01 firmware et velxio.dev, SOP-FW-02 démonstrations).
// Contenu repris des sources Markdown de docs/ (même chiffres, relevés le 11/12/2026).
// Usage (depuis la racine) : NODE_PATH=<dossier contenant pptxgenjs> node docs/sop/construire_pptx.js
const pptxgen = require("pptxgenjs");
const path = require("path");

const THEME = {
  name: "CF-DDF guides",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F1D", lt1: "FFFFFF", dk2: "1B4D1F", lt2: "EEF3EE",
    accent1: "2E7D32", accent2: "D9901A", accent3: "2F6FB5", accent4: "C0392B",
    accent5: "5E6B65", accent6: "A5D6A7", hlink: "2E7D32", folHlink: "5E6B65",
  },
};
const ICI = __dirname;
let applyTheme = null;
try { ({ applyTheme } = require(process.env.APPLY_THEME || "apply_theme.js")); } catch (_) { /* thème facultatif */ }

function deck(code, titreCourt) {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13,33 × 7,5 po
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.author = "Fokou Arnaud, Naoussi Leonel";
  const C = pres.SchemeColor;
  pres.defineSlideMaster({ title: "TITRE", background: { color: C.text2 }, objects: [] });
  pres.defineSlideMaster({
    title: "SECTION", background: { color: C.text2 },
    slideNumber: { x: 12.4, y: 6.95, w: 0.6, h: 0.35, color: C.background1, fontSize: 11 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.7, w: 11.7, h: 1.2, fontSize: 40, bold: true, color: C.background1, valign: "middle", align: "left" }, text: "" } }],
  });
  pres.defineSlideMaster({
    title: "CONTENU", background: { color: C.background1 },
    slideNumber: { x: 12.4, y: 6.95, w: 0.6, h: 0.35, color: C.accent5, fontSize: 11 },
    objects: [
      { text: { text: `${code} · ${titreCourt} · CFP La Vocation · 2026-2027`, options: { x: 0.6, y: 6.95, w: 9, h: 0.35, fontSize: 10, color: C.accent5, margin: 0 } } },
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 30, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    ],
  });
  return { pres, C };
}

// --------------------------------------------------------------------------- briques de diapositive
function titre(d, section, surtitre, gros, lignes, notes) {
  const { pres, C } = d;
  pres.addSection({ title: section });
  const s = pres.addSlide({ masterName: "TITRE", sectionTitle: section });
  s.addText(surtitre, { x: 0.8, y: 1.3, w: 11, h: 0.5, fontSize: 18, bold: true, color: C.accent6, margin: 0, isTextBox: true });
  s.addText(gros, { x: 0.8, y: 1.9, w: 11.8, h: 2.2, fontSize: 36, bold: true, color: C.background1, margin: 0, valign: "top", isTextBox: true });
  s.addText(lignes.map((t, i) => ({ text: t, options: { breakLine: i < lignes.length - 1 } })),
    { x: 0.8, y: 4.7, w: 11, h: 1.5, fontSize: 16, color: C.background1, margin: 0, valign: "top", isTextBox: true });
  s.addNotes(notes);
}

function section(d, nom, texte) {
  const s = d.pres.addSlide({ masterName: "SECTION", sectionTitle: nom });
  s.addText(texte, { placeholder: "title" });
  return s;
}

function contenu(d, sec, t) {
  const s = d.pres.addSlide({ masterName: "CONTENU", sectionTitle: sec });
  s.addText(t, { placeholder: "title" });
  return s;
}

// cartes numérotées en grille : [{t, d}] ; rond coloré + titre + texte
function cartes(d, s, items, { x = 0.6, y = 1.5, w = 12.1, h = 5.2, cols = 3, gap = 0.3 } = {}) {
  const { pres, C } = d;
  const rows = Math.ceil(items.length / cols);
  const cw = (w - gap * (cols - 1)) / cols, ch = (h - gap * (rows - 1)) / rows;
  items.forEach((it, i) => {
    const cx = x + (i % cols) * (cw + gap), cy = y + Math.floor(i / cols) * (ch + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx, y: cy, w: cw, h: ch, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: `carte ${i + 1}` });
    s.addShape(pres.shapes.OVAL, { x: cx + 0.25, y: cy + 0.25, w: 0.55, h: 0.55, fill: { color: it.couleur || C.accent1 }, line: { color: it.couleur || C.accent1 }, objectName: `pastille ${i + 1}` });
    s.addText(it.n || String(i + 1), { x: cx + 0.25, y: cy + 0.25, w: 0.55, h: 0.55, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(it.t, { x: cx + 0.95, y: cy + 0.22, w: cw - 1.15, h: 0.6, fontSize: 17, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
    s.addText(it.d, { x: cx + 0.25, y: cy + 0.95, w: cw - 0.5, h: ch - 1.1, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 4 });
  });
}

// tableau sobre : en-tête vert, lignes alternées
function tableau(d, s, entete, lignes, { x = 0.6, y = 1.45, w = 12.1, colW, fontSize = 13, rowH = 0.38 } = {}) {
  const { C } = d;
  const head = entete.map(t => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: THEME.colors.dk2 } } }));
  const corps = lignes.map((l, i) => l.map(c => (typeof c === "string"
    ? { text: c, options: { fill: { color: i % 2 ? "FFFFFF" : THEME.colors.lt2 } } }
    : { text: c.text, options: { fill: { color: i % 2 ? "FFFFFF" : THEME.colors.lt2 }, ...c.options } })));
  s.addTable([head, ...corps], { x, y, w, colW, fontSize, color: THEME.colors.dk1, rowH, valign: "middle", border: { type: "solid", pt: 0.5, color: "C8D3CB" }, margin: 0.06, autoPage: false });
}

// commande dans un encadré façon terminal
function commande(d, s, lignes, { x = 0.6, y, w = 12.1, h } = {}) {
  const { pres } = d;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: "1E2A22" }, line: { color: "1E2A22" }, objectName: "terminal" });
  s.addText(lignes.map((t, i) => ({ text: t, options: { breakLine: i < lignes.length - 1, color: t.startsWith("#") ? "A5D6A7" : "F1F5F2" } })),
    { x: x + 0.25, y: y + 0.1, w: w - 0.5, h: h - 0.2, fontFace: "Consolas", fontSize: 14, valign: "middle", margin: 0, isTextBox: true });
}

// flux horizontal de boîtes reliées par des flèches
function flux(d, s, etapes, { x = 0.6, y = 1.7, w = 12.1, h = 1.3, couleurs = [] } = {}) {
  const { pres, C } = d;
  const gap = 0.45, bw = (w - gap * (etapes.length - 1)) / etapes.length;
  etapes.forEach((t, i) => {
    const bx = x + i * (bw + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: bx, y, w: bw, h, rectRadius: 0.1, fill: { color: couleurs[i] || C.accent1 }, line: { color: couleurs[i] || C.accent1 }, objectName: `étape ${i + 1}` });
    s.addText(t, { x: bx + 0.1, y, w: bw - 0.2, h, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
    if (i < etapes.length - 1)
      s.addShape(pres.shapes.RIGHT_ARROW, { x: bx + bw + 0.07, y: y + h / 2 - 0.15, w: 0.31, h: 0.3, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: `flèche ${i + 1}` });
  });
}

function texte(d, s, runs, opts) {
  s.addText(runs.map((r, i) => {
    const o = typeof r === "string" ? { text: r, options: {} } : r;
    return { text: o.text, options: { breakLine: i < runs.length - 1, paraSpaceAfter: 8, ...o.options } };
  }), { fontSize: 16, color: d.C.text1, valign: "top", margin: 0, isTextBox: true, ...opts });
}

async function ecrire(d, nom) {
  const f = path.join(ICI, nom);
  await d.pres.writeFile({ fileName: f });
  if (applyTheme) await applyTheme(f, THEME);
  console.log(`${path.relative(path.join(ICI, "..", ".."), f)} construit${applyTheme ? "" : " (thème non appliqué)"}`);
}

// =========================================================================== SOP-FW-01
async function sop() {
  const d = deck("SOP-FW-01", "Firmware et velxio.dev");
  const { pres, C } = d;
  pres.title = "SOP firmware CF-DDF et velxio.dev";
  titre(d, "Introduction", "SOP-FW-01 · version du 11/12/2026",
    "Comprendre, tester et simuler le firmware CF-DDF",
    ["Organisation du code, tests unitaires, simulation de chaque défaut dans velxio.dev",
      "Armoire négative R404A à capillaire · CFP La Vocation, Froid et climatisation",
      "Fokou Arnaud · Naoussi Leonel · Encadreur : M. Junior"],
    "Procédure pour reprendre le firmware : où est quoi, comment prouver qu'il marche sur PC, puis dans l'ESP32 émulé de velxio.dev, défaut par défaut. Source : docs/SOP_firmware_velxio.md (PDF : docs/sop/SOP_firmware_velxio.pdf).");

  { const s = contenu(d, "Introduction", "Le parcours en quatre procédures");
    cartes(d, s, [
      { t: "Lire le code", d: "Cœur ddf_core sans Arduino, une source de mesures par environnement, matrice symptômes → défauts." },
      { t: "A · Tests unitaires", d: "pio test -e native : 386 tests sur PC, sûreté comprise.", couleur: C.accent3 },
      { t: "B · Campagne native", d: "Le vrai contrôleur sur 11 scénarios × 20 graines, moins d'une minute.", couleur: C.accent3 },
      { t: "C · velxio.dev", d: "Le firmware de l'armoire dans un ESP32 émulé : NORMAL puis F1 à F10, un par un.", couleur: C.accent2 },
    ], { cols: 2, y: 1.5, h: 4.4 });
    texte(d, s, [{ text: "Règle absolue : aucun identifiant, mot de passe ni numéro dans le dépôt ni dans un projet velxio.dev (projets publics). Chacun se connecte lui-même.", options: { bold: true, color: C.accent4 } }], { x: 0.6, y: 6.1, w: 12.1, h: 0.7, fontSize: 14 });
    s.addNotes("Les procédures A et B se font sans matériel et sans compte. La procédure C demande un compte velxio.dev gratuit.");
  }

  pres.addSection({ title: "Organisation du code" });
  section(d, "Organisation du code", "1 · Organisation du code");
  { const s = contenu(d, "Organisation du code", "Un cœur sans matériel, des points d'entrée par cible");
    tableau(d, s, ["Dossier ddf/…", "Rôle"], [
      ["controleur", "Orchestration d'un cycle"],
      ["hal/", "Interfaces matérielles abstraites (SPI, I2C, UART, ADC, GPIO)"],
      ["modele/", "Vocabulaire PRD-4, tables de saturation des fluides, paramètres, NVS"],
      ["acquisition/", "Capteurs, DS18B20, tout-ou-rien, sources de mesures (scénario, capteurs)"],
      ["diagnostic/", "Référence saine, matrice, persistance, fiches de dépannage"],
      ["surete/", "Coupure HP / I / U, anti-court-cycle, verrouillage, relais fail-safe"],
      ["alertes/", "SMS et appels SIM800L, buzzer, voyant, OLED, SMS « ETAT »"],
      ["journal/", "CSV PRD-4, historique, export, microSD"],
      ["web/", "Page du smartphone, routes, login, portail captif, WiFi"],
    ], { w: 7.6, colW: [1.9, 5.7], fontSize: 13, rowH: 0.5 });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.6, y: 1.45, w: 4.1, h: 4.95, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: "points d'entrée" });
    texte(d, s, [
      { text: "firmware/src/", options: { bold: true, color: C.accent1, fontFace: "Consolas" } },
      { text: "main_real.cpp : armoire, et banc velxio.dev avec CF_DDF_VELXIO", options: { bullet: true, fontSize: 14 } },
      { text: "main_sim.cpp : scénario rejoué seul", options: { bullet: true, fontSize: 14 } },
      { text: "hal_real/ : SPI, Wire, Serial2, analogRead", options: { bullet: true, fontSize: 14 } },
      { text: "Preuve : le cœur est identique au bit près entre simulation et armoire (39 objets, 0 différent).", options: { bold: true, fontSize: 14 } },
    ], { x: 8.85, y: 1.7, w: 3.6, h: 4.5 });
    s.addNotes("Seuls src/ et hal_real/ incluent Arduino. Le script firmware/outils/verifier_ddf_identique.sh compile chaque fichier du cœur pour sim et pour real et compare les empreintes.");
  }
  { const s = contenu(d, "Organisation du code", "Un cycle de diagnostic");
    flux(d, s, ["Mesures\n(jamais 0 si invalide)", "Grandeurs\nTsat, SH, SC, approche", "Symptômes ↑ = ↓\nmax(3σ, plancher)", "Score par défaut\nmatrice", "Persistance\n30 cycles ≈ 5 min", "CONFIRME\nalertes"],
      { y: 1.7, h: 1.4, couleurs: [C.accent5, C.accent1, C.accent1, C.accent1, C.accent1, C.accent2] });
    cartes(d, s, [
      { n: "!", t: "Inhibitions", d: "5 min après le démarrage du compresseur, pendant le dégivrage et l'égouttage ; porte ouverte : F8 seul possible.", couleur: C.accent5 },
      { n: "F10", t: "Capteur d'abord", d: "Une voie invalide désactive les règles qui l'utilisent et lève F10 avant tout autre défaut (US-B3).", couleur: C.accent3 },
      { n: "⚡", t: "Sûreté à part", d: "Elle ne lit que HP, courant et tension : un défaut F1 à F8 ou F10 n'ouvre jamais le relais.", couleur: C.accent4 },
    ], { y: 3.6, h: 2.9 });
    s.addNotes("Le diagnostic et la sûreté sont deux chaînes séparées. Seuils dans diagnostic.h : kSigma = 3, persistanceCycles = 30, inhibitionDemarrageS = 300.");
  }
  { const s = contenu(d, "Organisation du code", "La matrice symptômes → défauts (matrice.cpp)");
    const H = "↑", B = "↓", N = "=", X = "·";
    const lignes = [
      ["F1 manque de fluide", B, B, H, B, B, H, B, N, H, N], ["F2 surcharge", H, H, B, H, H, B, H, N, X, N],
      ["F3 mauvaise condensation", H, H, X, X, H, H, H, N, H, N], ["F4 évaporateur givré", B, B, B, X, X, B, B, N, H, N],
      ["F5 ventilateur évap. HS", B, B, B, X, X, B, B, B, H, N], ["F6 capillaire obstrué", B, X, H, H, X, H, B, N, H, N],
      ["F7 compresseur inefficace", H, B, X, B, B, H, B, N, H, N], ["F8 isolation / porte", H, X, H, X, X, X, X, N, H, N],
      ["F9 sous-tension", X, X, X, X, X, X, H, X, X, B],
    ].map(l => l.map((c, j) => (j === 0 ? c : { text: c, options: { align: "center", bold: c === H || c === B, color: c === H ? THEME.colors.accent4 : c === B ? THEME.colors.accent3 : THEME.colors.accent5 } })));
    tableau(d, s, ["Défaut", "BP", "HP", "SH", "SC", "APP", "ΔT ref", "I cmp", "I vev", "T amb", "U sec"], lignes,
      { colW: [3.3, 0.88, 0.88, 0.88, 0.88, 0.88, 0.88, 0.88, 0.88, 0.88, 0.88], fontSize: 13, rowH: 0.44 });
    texte(d, s, ["↑ hausse · ↓ baisse · = normal · · indifférent. F10 : dès qu'une voie est invalide. La matrice ne se recopie jamais : le jeu et le rapport la régénèrent depuis le C++."], { x: 0.6, y: 6.1, w: 12.1, h: 0.6, fontSize: 13, color: C.accent5 });
    s.addNotes("Écart à la référence saine au-delà de max(k·σ, plancher) avec k = 3. Score = concordance avec la ligne ; diagnostic = meilleur score au-dessus du seuil.");
  }

  pres.addSection({ title: "Tests sur PC" });
  section(d, "Tests sur PC", "2 · Tests sur PC (procédures A et B)");
  { const s = contenu(d, "Tests sur PC", "A · Tests unitaires : 386 sur 386");
    commande(d, s, ["# Windows : g++ de PlatformIO dans le PATH", "$env:PATH = \"$env:USERPROFILE\\.platformio\\packages\\toolchain-gccmingw32\\bin;$env:PATH\"",
      "cd firmware", "pio test -e native", "# attendu : 386 test cases: 386 succeeded  (≈ 1 min 40 s)"], { y: 1.45, h: 2.1 });
    tableau(d, s, ["Contrôle", "Commande", "Attendu"], [
      ["Un module", "pio test -e native -f test_matrice -v", "la ligne FAIL donne fichier, ligne, valeur"],
      ["Sûreté", "-f test_surete -f test_controleur -f test_source_capteurs", "12/12, 21/21, 20/20"],
      ["Compilations", "pio run -e real puis pio run -e velxio", "SUCCESS, aucun avertissement"],
    ], { y: 3.85, colW: [1.9, 6.0, 4.2], fontSize: 13, rowH: 0.5 });
    texte(d, s, [{ text: "Toute modification de la sûreté commence par un test qui échoue.", options: { bold: true } }], { x: 0.6, y: 6.0, w: 12.1, h: 0.5, fontSize: 15 });
    s.addNotes("Un dossier de test par module dans firmware/test/. Relevé le 11/12/2026.");
  }
  { const s = contenu(d, "Tests sur PC", "B · Campagne native et cœur identique");
    commande(d, s, ["python simulation/campagne/lancer_campagne.py", "cd firmware && sh outils/verifier_ddf_identique.sh"], { y: 1.45, h: 1.1 });
    const stats = [["200/200", "défauts bien classés"], ["0", "alarme sur NORMAL"], ["290–380 s", "délai de confirmation"], ["0", "fausse alarme sur 140 jours sains"]];
    stats.forEach(([v, l], i) => {
      const x = 0.6 + i * 3.1;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.9, w: 2.85, h: 2.0, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: `chiffre ${i + 1}` });
      s.addText(v, { x, y: 3.0, w: 2.85, h: 1.0, fontSize: 36, bold: true, color: C.accent1, align: "center", valign: "middle", margin: 0, isTextBox: true });
      s.addText(l, { x: x + 0.2, y: 4.0, w: 2.45, h: 0.8, fontSize: 14, color: C.text1, align: "center", valign: "top", margin: 0, isTextBox: true });
    });
    texte(d, s, ["Seul F9 coupe le compresseur (U_MIN). git diff simulation/resultats reste vide : la campagne est déterministe. Le script de comparaison donne « 39 objets compares, 0 differents »."], { x: 0.6, y: 5.3, w: 12.1, h: 1.2, fontSize: 15 });
    s.addNotes("11 scénarios × 20 graines, 7 jours sains par graine, 3 vitesses d'apparition. Délai maximal 550 s avec une rampe de 900 s.");
  }

  pres.addSection({ title: "velxio.dev" });
  section(d, "velxio.dev", "3 · Simuler chaque défaut dans velxio.dev");
  { const s = contenu(d, "velxio.dev", "C · Générer puis lancer un scénario");
    commande(d, s, ["cd firmware && pio run -e velxio && cd ..", "python simulation/preparer_velxio.py tout    # 11 scénarios + banc capteurs"], { y: 1.45, h: 1.1 });
    flux(d, s, ["Se connecter\nsoi-même", "Import\n.vlx", "Compile\n1 à 3 min", "Run\nmoniteur série", "Ligne\nattendue", "Capture\npreuve", "Stop"],
      { y: 2.9, h: 1.3, couleurs: [C.accent5, C.accent1, C.accent1, C.accent1, C.accent2, C.accent3, C.accent5] });
    texte(d, s, [
      { text: "Démarrage attendu : DS18B20 trouvees : 5 · WiFi Velxio-GUEST connecté · serveur web démarré.", options: { bullet: true } },
      { text: "Ligne série : t=…s etat=… defaut=… T_AMB HP BP SH I U porte degiv relais ; 10 s simulées toutes les 200 ms.", options: { bullet: true } },
      { text: "Preuve : docs/preuves/US-G2/velxio_dev_scenario_<n>.png et simulation/resultats/velxio_dev.csv.", options: { bullet: true } },
    ], { x: 0.6, y: 4.6, w: 12.1, h: 2.0, fontSize: 15 });
    s.addNotes("Fichier : simulation/velxio/cf-ddf-scenario<n>.vlx, n = 0 pour NORMAL, 1 à 10 pour F1 à F10. Même banc et même firmware que l'armoire. Avec Claude Code, le skill velxio-sim fait l'import, la compilation et la capture ; la connexion reste faite par l'utilisateur.");
  }
  { const s = contenu(d, "velxio.dev", "Résultat attendu pour chaque scénario (défaut injecté à 3600 s)");
    tableau(d, s, ["n", "Scénario", "Ce qui bouge", "Ligne attendue", "Instant (délai)", "Relais"], [
      ["0", "NORMAL", "rien (HP ≈ 18,1 bar, BP ≈ 1,0 bar)", "etat=AUCUN jusqu'à 5400 s", "—", "OK"],
      ["1", "F1 manque de fluide", "BP ↓ HP ↓ SH ↑ I ↓", "CONFIRME F1", "3970 s (370 s)", "OK"],
      ["2", "F2 surcharge", "BP ↑ HP ↑ SH ↓ I ↑", "CONFIRME F2", "3970 s (370 s)", "OK"],
      ["3", "F3 mauvaise condensation", "HP ↑ (≈ 23 bar) I ↑", "CONFIRME F3", "3940 s (340 s)", "OK"],
      ["4", "F4 évaporateur givré", "BP ↓ HP ↓ SH ↓ I ↓", "CONFIRME F4", "3970 s (370 s)", "OK"],
      ["5", "F5 ventilateur évap. HS", "comme F4 + I ventilateur ↓", "CONFIRME F5", "3970 s (370 s)", "OK"],
      ["6", "F6 capillaire obstrué", "BP ↓ SH ↑ SC ↑ I ↓", "CONFIRME F6", "3950 s (350 s)", "OK"],
      ["7", "F7 compresseur inefficace", "BP ↑ HP ↓ I ↓", "CONFIRME F7", "3970 s (370 s)", "OK"],
      ["8", "F8 isolation / porte", "BP ↑ SH ↑ T_AMB ↑", "CONFIRME F8", "3970 s (370 s)", "OK"],
      ["9", "F9 sous-tension", "U ↓ I ↑", "relais=COUPE puis CONFIRME F9", "3900 / 3940 s (340 s)", { text: "COUPE", options: { bold: true, color: THEME.colors.accent4 } }],
      ["10", "F10 défaut capteur", "BP = -999 (jamais 0)", "CONFIRME F10", "3890 s (290 s)", "OK"],
    ], { y: 1.3, colW: [0.5, 3.0, 3.1, 2.7, 1.9, 0.9], fontSize: 12, rowH: 0.4 });
    texte(d, s, [{ text: "Acceptation : 10/10 bonnes classes, aucune alarme sur NORMAL, délai ≤ 15 min, seul F9 ouvre le relais.", options: { bold: true, color: C.accent1 } }], { x: 0.6, y: 6.45, w: 12.1, h: 0.42, fontSize: 14 });
    s.addNotes("Référence : simulation/resultats/velxio_dev.csv, relevé du 29/11/2026, confirmé le 04/12/2026.");
  }
  { const s = contenu(d, "velxio.dev", "Banc de capteurs en direct : la sûreté");
    cartes(d, s, [
      { t: "Démarrage", d: "Après 300 s : etat=AUCUN, T_AMB −18,2 °C, HP ≈ 18,1 bar, BP ≈ 1,0 bar." },
      { t: "Haute pression", d: "Potentiomètre HP au-delà de 26,0 bar : relais=COUPE (HP_MAX), OLED COUPURE HP, buzzer, voyant.", couleur: C.accent4 },
      { t: "Réarmement", d: "Ramener le potentiomètre : relais=OK après l'anti-court-cycle de 5 min." },
      { t: "Verrouillage", d: "3 coupures en 1 h : COUPE_VERROUILLE ; taper REARMER dans « Send ». SILENCE coupe le buzzer 30 min.", couleur: C.accent2 },
      { t: "Porte", d: "Interrupteur en position 1 : porte=1, seul F8 reste possible.", couleur: C.accent3 },
      { t: "Dégivrage", d: "Interrupteur en position 1 : degiv=1, diagnostic inhibé puis égouttage.", couleur: C.accent3 },
    ], { y: 1.5, h: 5.2 });
    s.addNotes("Projet cf-ddf-capteurs.vlx. Limites de l'offre gratuite : page web de l'ESP32 émulé non consultable, panneau SIM800L limité à un SMS de test.");
  }

  pres.addSection({ title: "Conclusion" });
  { const s = contenu(d, "Conclusion", "Dépannage et limites");
    tableau(d, s, ["Symptôme", "Action"], [
      ["Tous les tests ERRORED (« gcc » inconnu)", "Ajouter le g++ de PlatformIO au PATH"],
      ["preparer_velxio.py : bibliothèque introuvable", "Lancer pio run -e velxio, puis régénérer"],
      ["DS18B20 trouvees : 0", "Régénérer et réimporter le .vlx"],
      ["Mauvaise classe confirmée", "Rejouer la campagne native, puis test_matrice et test_scenarios"],
      [{ text: "Relais COUPE sur un autre défaut que F9", options: { bold: true, color: THEME.colors.accent4 } }, { text: "Bloquant : test_surete, test_controleur ; ne rien publier", options: { bold: true } }],
    ], { w: 7.4, colW: [3.5, 3.9], fontSize: 13, rowH: 0.62 });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.3, y: 1.45, w: 4.4, h: 4.9, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: "limites" });
    texte(d, s, [
      { text: "Ce que la simulation ne prouve pas", options: { bold: true, color: C.accent4, fontSize: 17 } },
      { text: "Défauts provoqués F3, F5, F8, F9, F10 sur l'armoire (≥ 3 essais, ≥ 80 %)", options: { bullet: true, fontSize: 14 } },
      { text: "7 jours sains : ≤ 1 fausse alarme", options: { bullet: true, fontSize: 14 } },
      { text: "SMS reçu ≤ 2 min", options: { bullet: true, fontSize: 14 } },
      { text: "Sécurité positive : ESP32 débranché = compresseur autorisé", options: { bullet: true, fontSize: 14 } },
      { text: "Interventions 230 V hors tension, par l'encadreur.", options: { bold: true, fontSize: 14 } },
    ], { x: 8.55, y: 1.7, w: 3.9, h: 4.5 });
    s.addNotes("Avis à recueillir avec le questionnaire docs/relecture/questionnaires/technicien_firmware.pdf (partie A simulation, partie B réel).");
  }
  await ecrire(d, "SOP_firmware_velxio.pptx");
}

// =========================================================================== SOP-FW-02
async function demos() {
  const d = deck("SOP-FW-02", "Reproduire les démonstrations");
  const { pres, C } = d;
  pres.title = "Reproduire les démonstrations CF-DDF";
  titre(d, "Introduction", "SOP-FW-02 · version du 11/12/2026",
    "Reproduire les démonstrations CF-DDF",
    ["Refaire les démonstrations de la soutenance et retrouver les chiffres du chapitre 5",
      "Dépôt github.com/fokouarnaud/esp32-clim (branche main) · velxio.dev/fokouarnaud/esp32clim",
      "Fokou Arnaud · Naoussi Leonel · Encadreur : M. Junior"],
    "Guide pour le jury, l'encadreur ou le binôme. Source : docs/reproduire_demos.md (PDF : docs/sop/reproduire_demos.pdf).");

  { const s = contenu(d, "Introduction", "Les démonstrations en un coup d'œil");
    tableau(d, s, ["Démo", "Ce qu'elle montre", "Où", "Compte"], [
      ["1", "Tests unitaires du cœur : 386 / 386", "PC", "aucun"],
      ["2", "Campagne native : 200 / 200, 0 fausse alarme", "PC", "aucun"],
      ["3 à 13", "NORMAL et F1 à F10 dans l'ESP32 émulé", "velxio.dev", "velxio.dev gratuit"],
      ["14", "Cas de test de sûreté", "PC", "aucun"],
      ["15", "Banc de capteurs en direct, coupure HP", "velxio.dev (projet public)", "aucun"],
      ["16", "Tableau de bord sur smartphone", "PC ou ESP32 réel", "aucun"],
      ["17", "Alertes et interrogation par SMS", "PC (modem simulé)", "aucun"],
    ], { colW: [1.2, 6.2, 2.9, 1.8], fontSize: 14, rowH: 0.55 });
    texte(d, s, ["Prérequis : Git, Python ≥ 3.10, PlatformIO, matplotlib et numpy, un navigateur récent."], { x: 0.6, y: 6.0, w: 12.1, h: 0.5, fontSize: 14, color: C.accent5 });
    s.addNotes("Chacun se connecte lui-même à velxio.dev ; aucun identifiant ne figure dans le dépôt.");
  }

  pres.addSection({ title: "Sur PC" });
  section(d, "Sur PC", "Démos 1, 2 et 14 : sur PC");
  { const s = contenu(d, "Sur PC", "Démo 1 et démo 14 : tests unitaires et sûreté");
    commande(d, s, ["cd firmware", "pio test -e native", "# attendu : 386 test cases: 386 succeeded",
      "pio test -e native -f test_surete -f test_controleur -f test_source_capteurs -v", "# attendu : 12/12, 21/21, 20/20"], { y: 1.45, h: 2.4 });
    cartes(d, s, [
      { t: "Coupure limitée", d: "Haute pression, surintensité ou sous-tension sévère seulement ; jamais F1 à F8 ni F10.", couleur: C.accent4 },
      { t: "Anti-court-cycle", d: "5 min avant de réautoriser ; verrouillage après 3 coupures en 1 h ; bypass." },
      { t: "Capteur débranché", d: "Voie invalide, F10, jamais de coupure U_MIN ; une vraie sous-tension reste mesurée.", couleur: C.accent3 },
    ], { y: 4.15, h: 2.5 });
    s.addNotes("Windows : g++ de PlatformIO dans le PATH, sinon tous les tests finissent en ERRORED. Relevé le 11/12/2026.");
  }
  { const s = contenu(d, "Sur PC", "Démo 2 : campagne de simulation native");
    commande(d, s, ["python simulation/campagne/lancer_campagne.py      # moins d'une minute"], { y: 1.45, h: 0.75 });
    const stats = [["200/200", "défauts bien classés"], ["357 s", "délai moyen (290 à 380 s)"], ["0", "fausse alarme sur 140 jours"], ["F9", "seul défaut qui coupe"]];
    stats.forEach(([v, l], i) => {
      const x = 0.6 + i * 3.1;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.6, w: 2.85, h: 2.0, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: `chiffre ${i + 1}` });
      s.addText(v, { x, y: 2.7, w: 2.85, h: 1.0, fontSize: 36, bold: true, color: C.accent1, align: "center", valign: "middle", margin: 0, isTextBox: true });
      s.addText(l, { x: x + 0.2, y: 3.7, w: 2.45, h: 0.8, fontSize: 14, color: C.text1, align: "center", valign: "top", margin: 0, isTextBox: true });
    });
    texte(d, s, ["Le vrai contrôleur du firmware sur 11 scénarios × 20 graines, 7 jours sains par graine, 3 vitesses d'apparition. Sorties : simulation/resultats/, figures rapport/img/sim_*.png. git diff simulation/resultats doit rester vide."], { x: 0.6, y: 5.0, w: 12.1, h: 1.4, fontSize: 15 });
    s.addNotes("Délai maximal 550 s avec une rampe de 900 s.");
  }

  pres.addSection({ title: "velxio.dev" });
  section(d, "velxio.dev", "Démos 3 à 15 : l'ESP32 émulé");
  { const s = contenu(d, "velxio.dev", "Démos 3 à 13 : NORMAL puis F1 à F10");
    commande(d, s, ["cd firmware && pio run -e velxio && cd ..", "python simulation/preparer_velxio.py tout   # 11 scénarios + banc capteurs"], { y: 1.45, h: 1.1 });
    flux(d, s, ["velxio.dev/editor\nse connecter", "File → Import\ncf-ddf-scenario<n>.vlx", "Compile\npuis Run", "Lire\nla ligne série"], { y: 2.85, h: 1.2 });
    tableau(d, s, ["Scénario", "Ligne à observer", "Instant"], [
      ["NORMAL (0)", "etat=AUCUN jusqu'à la fin, aucun CONFIRME", "5400 s"],
      ["F1, F2, F4, F5, F7, F8", "CONFIRME Fx", "3970 s"],
      ["F3 · F6", "CONFIRME F3 · CONFIRME F6", "3940 s · 3950 s"],
      [{ text: "F9", options: { bold: true, color: THEME.colors.accent4 } }, "relais=COUPE puis CONFIRME F9, voyant RELAIS", "3900 / 3940 s"],
      ["F10", "CONFIRME F10, BP = -999 (jamais 0)", "3890 s"],
    ], { y: 4.3, colW: [3.0, 6.6, 2.5], fontSize: 13, rowH: 0.42 });
    s.addNotes("Défaut injecté à t = 3600 s. Une ligne par cycle de 60 s en temps accéléré. Relevé du 29/11/2026, confirmé le 04/12/2026.");
  }
  { const s = contenu(d, "velxio.dev", "Démo 15 : banc de capteurs en direct");
    cartes(d, s, [
      { t: "Démarrer", d: "Importer cf-ddf-capteurs.vlx, Compile, Run : 5 DS18B20, WiFi Velxio-GUEST, puis etat=AUCUN après 300 s." },
      { t: "Haute pression", d: "Potentiomètre HP au-delà de 26,0 bar : la sûreté coupe (HP_MAX), le diagnostic reste normal.", couleur: C.accent4 },
      { t: "Verrouiller", d: "3 coupures en 1 h : COUPE_VERROUILLE ; REARMER dans le moniteur série lève le verrou.", couleur: C.accent2 },
      { t: "Porte et dégivrage", d: "Interrupteurs en position 1 : porte=1 (F8 seul), degiv=1 (diagnostic inhibé).", couleur: C.accent3 },
    ], { cols: 2, y: 1.5, h: 4.6 });
    texte(d, s, ["Offre gratuite : la page web de l'ESP32 émulé n'est pas consultable ; le tableau de bord se montre avec la démo 16."], { x: 0.6, y: 6.25, w: 12.1, h: 0.5, fontSize: 14, color: C.accent5 });
    s.addNotes("Projet public : velxio.dev/fokouarnaud/esp32clim, aucun compte nécessaire pour l'exécuter.");
  }

  pres.addSection({ title: "Tableau de bord et SMS" });
  section(d, "Tableau de bord et SMS", "Démos 16 et 17 : smartphone et SMS");
  { const s = contenu(d, "Tableau de bord et SMS", "Démo 16 : tableau de bord sur smartphone");
    commande(d, s, ["python simulation/tableau_web/serveur_banc.py 3 3500 1.0   # F3 rejoué dès 3500 s", "# navigateur : http://localhost:8080   ·   Android en USB : adb reverse tcp:8080 tcp:8080"], { y: 1.45, h: 1.1 });
    flux(d, s, ["Fonctionnement normal\nHP ≈ 18,2 bar", "≈ 3700 s\nDéfaut suspecté F3", "≈ 3940 s\nDéfaut confirmé F3", "Fiche « Que faire ? »\nHP ≈ 23 bar"], { y: 2.9, h: 1.3, couleurs: [C.accent1, C.accent2, C.accent4, C.accent3] });
    texte(d, s, [
      { text: "Sur l'armoire : QR « WiFi » de l'étiquette du coffret, portail captif, ou http://192.168.4.1.", options: { bullet: true } },
      { text: "Mise à jour chaque seconde (WebSocket /ws), aucune application à installer, aucun internet.", options: { bullet: true } },
      { text: "Preuves : docs/preuves/US-E1/ et US-E2/smartphone_*.png.", options: { bullet: true } },
    ], { x: 0.6, y: 4.6, w: 12.1, h: 2.0, fontSize: 15 });
    s.addNotes("Le PC joue l'armoire avec le même cœur (vrai ControleurDdf, même page).");
  }
  { const s = contenu(d, "Tableau de bord et SMS", "Démo 17 : alertes par SMS, sans internet");
    commande(d, s, ["python simulation/alertes/lancer_banc_alertes.py 3 600   # F3, appel si non acquitté après 600 s"], { y: 1.45, h: 0.75 });
    tableau(d, s, ["t simulé", "Événement"], [
      ["3 300 s", "« ETAT » du technicien : réponse avec T, HP, BP, SH, SC, approche, U"],
      ["3 360 s", "« ETAT » d'un numéro hors liste : ignoré"],
      ["3 940 s", "F3 confirmé : SMS d'alerte au contact 1 avec l'action conseillée"],
      ["4 540 s", "Pas d'acquittement : appel au contact 1, SMS au contact 2"],
      ["5 140 s", "Toujours rien : appel au contact 2, SMS au contact 3"],
      ["5 260 s", "L'exploitant répond « OK » : acquitté, fin des appels"],
    ], { y: 2.45, colW: [1.8, 10.3], fontSize: 14, rowH: 0.5 });
    texte(d, s, ["Sur site : SIM réelle, contacts en NVS (jamais dans le dépôt), SMS reçu en ≤ 2 min."], { x: 0.6, y: 6.05, w: 12.1, h: 0.5, fontSize: 14, color: C.accent5 });
    s.addNotes("Vrai contrôleur, vraie gestion des notifications, vrai pilote AT ; seul le module SIM800L est simulé, numéros factices. Sortie : docs/preuves/US-D3/banc_alertes_F3.txt.");
  }

  pres.addSection({ title: "Conclusion" });
  { const s = contenu(d, "Conclusion", "Limites à garder en tête");
    cartes(d, s, [
      { t: "Ce qui est prouvé", d: "La chaîne logicielle : mesures, diagnostic, sûreté, alertes, journal, page web, en simulation." },
      { t: "Ce qui reste à faire", d: "Sur l'armoire : F3, F5, F8, F9, F10 provoqués, 7 jours sains, délai des SMS, sécurité positive.", couleur: C.accent2 },
      { t: "Pourquoi", d: "Les signatures de défaut du générateur viennent de la même connaissance que la matrice.", couleur: C.accent5 },
    ], { y: 1.5, h: 3.2 });
    texte(d, s, ["Rapport : cd rapport && latexmk -pdf main.tex · guides PDF : python docs/sop/construire.py"], { x: 0.6, y: 6.15, w: 12.1, h: 0.5, fontSize: 14, color: C.accent5 });
    s.addNotes("Voir le chapitre 5, § « Discussion et limites ».");
  }
  await ecrire(d, "reproduire_demos.pptx");
}

(async () => { await sop(); await demos(); })().catch(e => { console.error(e); process.exit(1); });
