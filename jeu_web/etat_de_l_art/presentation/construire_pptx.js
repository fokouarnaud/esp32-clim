// Présentation : fonctionnalités Kotza intégrées au jeu « Enquêtes au capillaire » et apports du jeu.
const pptxgen = require("pptxgenjs");
const path = require("path");
const { imageSize } = (() => {
  // lecture de la taille d'un PNG (en-tête IHDR) sans dépendance
  const fs = require("fs");
  return { imageSize: f => { const b = fs.readFileSync(f); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; } };
})();

const THEME = {
  name: "Capillaire",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F1D", lt1: "FFFFFF", dk2: "0B5D3B", lt2: "EEF2EF",
    accent1: "0B7A4B", accent2: "D9901A", accent3: "2F6FB5", accent4: "C0392B",
    accent5: "5E6B65", accent6: "8FB9A3", hlink: "0B7A4B", folHlink: "5E6B65",
  },
};
const HEX = THEME.colors;
const IMG = n => path.join(__dirname, "img", n + ".png");

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13,33 × 7,5 po
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Jeu capillaire : apports de Kotza et améliorations";
pres.author = "Fokou Arnaud, Naoussi Leonel";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITRE",
  background: { color: C.text2 },
  objects: [],
  placeholders: [],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: C.text2 },
  slideNumber: { x: 12.4, y: 6.95, w: 0.6, h: 0.35, color: C.background1, fontSize: 11 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.6, w: 11.7, h: 1.2, fontSize: 40, bold: true, color: C.background1, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.8, w: 11.7, h: 1.2, fontSize: 18, color: C.background1, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: C.background1 },
  slideNumber: { x: 12.4, y: 6.95, w: 0.6, h: 0.35, color: C.accent5, fontSize: 11 },
  objects: [
    { text: { text: "Enquêtes au capillaire · CFP La Vocation · 2026-2027", options: { x: 0.6, y: 6.95, w: 8, h: 0.35, fontSize: 10, color: C.accent5, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 30, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
});

// image contenue dans une boîte, centrée, posée sur une carte ombrée
function carte(slide, nom, x, y, w, h, opts = {}) {
  const { w: iw, h: ih } = imageSize(IMG(nom));
  const r = Math.min(w / iw, h / ih);
  const W = iw * r, H = ih * r, X = x + (w - W) / 2, Y = opts.haut ? y : y + (h - H) / 2;
  slide.addShape(pres.shapes.RECTANGLE, {
    x: X - 0.04, y: Y - 0.04, w: W + 0.08, h: H + 0.08, fill: { color: C.background1 },
    line: { color: C.background2, width: 1 },
    shadow: { type: "outer", color: "1B1F1D", opacity: 0.18, blur: 8, offset: 2, angle: 90 }, objectName: "cadre " + nom,
  });
  slide.addImage({ path: IMG(nom), x: X, y: Y, w: W, h: H, altText: opts.alt || nom, objectName: "capture " + nom });
  if (opts.legende) slide.addText(opts.legende, { x: X, y: Y + H + 0.1, w: W, h: 0.3, fontSize: 11, italic: true, color: C.accent5, margin: 0, isTextBox: true, align: "center" });
  return { X, Y, W, H };
}

// étiquette d'origine Kotza (pastille)
function origine(slide, texte, x, y, w = 5.4) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.42, rectRadius: 0.21, fill: { color: C.background2 }, line: { color: C.accent2, width: 1 }, objectName: "origine" });
  slide.addText([{ text: "Inspiré de Kotza  ", options: { bold: true, color: C.accent2 } }, { text: texte, options: { color: C.text1 } }],
    { x: x + 0.18, y, w: w - 0.3, h: 0.42, fontSize: 12, valign: "middle", margin: 0, isTextBox: true, objectName: "origine texte" });
}

// colonne de texte : « Dans le jeu » puis « Avantage pour l'élève »
function colonne(slide, jeu, avantage, x = 0.6, y = 1.95, w = 5.4) {
  const runs = [];
  runs.push({ text: "Dans le jeu", options: { bold: true, fontSize: 18, color: C.accent1, breakLine: true, paraSpaceAfter: 4 } });
  jeu.forEach(t => runs.push({ text: t, options: { bullet: true, fontSize: 15, color: C.text1, breakLine: true, paraSpaceAfter: 6 } }));
  runs.push({ text: " ", options: { fontSize: 8, breakLine: true } });
  runs.push({ text: "Avantage pour l'élève", options: { bold: true, fontSize: 18, color: C.accent2, breakLine: true, paraSpaceAfter: 4 } });
  avantage.forEach((t, i) => runs.push({ text: t, options: { bullet: true, fontSize: 15, color: C.text1, breakLine: i < avantage.length - 1, paraSpaceAfter: 6 } }));
  slide.addText(runs, { x, y, w, h: 4.85, valign: "top", margin: 0, isTextBox: true, objectName: "texte" });
}

function contenu(section, titre) {
  const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: section });
  s.addText(titre, { placeholder: "title" });
  return s;
}

// ---------------------------------------------------------------- 1. Titre
pres.addSection({ title: "Introduction" });
{
  const s = pres.addSlide({ masterName: "TITRE", sectionTitle: "Introduction" });
  s.addText("Jeu « Enquêtes au capillaire »", { x: 0.7, y: 1.2, w: 6.3, h: 0.5, fontSize: 18, color: C.accent6, bold: true, margin: 0, isTextBox: true });
  s.addText("Ce que nous avons repris de Kotza, et ce que nous apportons en plus", { x: 0.7, y: 1.8, w: 5.6, h: 2.4, fontSize: 34, bold: true, color: C.background1, margin: 0, valign: "top", isTextBox: true });
  s.addText([
    { text: "Armoire frigorifique négative à capillaire, R404A", options: { breakLine: true } },
    { text: "CFP « La Vocation », Froid et climatisation, 2026-2027", options: { breakLine: true } },
    { text: "Fokou Arnaud · Naoussi Leonel · Encadreur : M. Junior", options: {} },
  ], { x: 0.7, y: 4.6, w: 6.2, h: 1.3, fontSize: 15, color: C.background1, margin: 0, valign: "top", isTextBox: true });
  const { w: iw, h: ih } = imageSize(IMG("carte"));
  const H = 4.9, W = iw * H / ih;
  s.addImage({ path: IMG("carte"), x: 13.33 - W - 0.5, y: 1.3, w: W, h: H, altText: "Carte des niveaux du jeu", objectName: "capture carte" });
  s.addNotes("Présentation du jeu de dépannage : les fonctionnalités reprises des logiciels Kotza, puis les apports propres du jeu. Captures prises sur le serveur local le 09/12/2026, version déployée le même jour.");
}

// ---------------------------------------------------------------- 2. Contexte
{
  const s = contenu("Introduction", "Kotza : la référence étudiée");
  s.addText([
    { text: "Logiciels pédagogiques de froid de Kotza, étudiés dans l'état de l'art du 07/12/2026 :", options: { breakLine: true, paraSpaceAfter: 8 } },
    { text: "FrigoBase 4.6 : petite climatisation, questions courtes sur une scène", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "FrigoDep (RefRepair 4.5) : dépannage, montage pièce par pièce", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "FrigoDiag (RefriDiag 3.5) : chaque mesure coûte du temps", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "FrigoLec : décrit par ses sources (archive corrompue)", options: { bullet: true, breakLine: true, paraSpaceAfter: 14 } },
    { text: "Règle suivie : on reprend des fonctionnalités, jamais le contenu (textes, images, exercices).", options: { bold: true, color: C.accent1 } },
  ], { x: 0.6, y: 1.5, w: 6.4, h: 4.9, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  const stats = [["2", "démos jouées\n(FrigoBase, FrigoDep)"], ["18", "limites du jeu\nrelevées"], ["31", "propositions\n(P-01 à P-31)"]];
  stats.forEach(([n, l], i) => {
    const y = 1.5 + i * 1.65;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.7, y, w: 5.0, h: 1.4, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: "chiffre " + n });
    s.addText(n, { x: 7.9, y, w: 1.7, h: 1.4, fontSize: 54, bold: true, color: C.accent1, valign: "middle", margin: 0, isTextBox: true });
    s.addText(l, { x: 9.7, y, w: 2.9, h: 1.4, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  });
  s.addNotes("Source : jeu_web/etat_de_l_art/etat_de_l_art.pdf. Exigence NJ8 : aucun texte, image, son ou exercice de FrigoBase dans le jeu ; seules ses fonctionnalités inspirent le jeu.");
}

// ---------------------------------------------------------------- Section A
pres.addSection({ title: "Fonctionnalités reprises" });
{
  const s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Fonctionnalités reprises" });
  s.addText("1. Fonctionnalités de Kotza intégrées", { placeholder: "title" });
  s.addText("Pour chacune : ce qu'elle devient dans le jeu, et ce qu'elle apporte à l'élève", { placeholder: "body" });
}

const F = "Fonctionnalités reprises";
{
  const s = contenu(F, "Une tournée en étapes, corrigée à chaque étape");
  origine(s, "retour immédiat (FrigoBase)", 0.6, 1.35);
  colonne(s, ["Regarder, toucher, mesurer, calculer, comparer, conclure : une étape à la fois", "Chaque étape validée est corrigée tout de suite, ligne par ligne", "Les organes regardés ou touchés sont repérés sur la figure"],
    ["Il sait tout de suite où il se trompe, sans attendre la fin", "Il suit l'ordre du terrain : le manifold se raccorde en dernier"]);
  carte(s, "regarder", 6.4, 1.35, 6.4, 5.3);
}
{
  const s = contenu(F, "Les instruments du technicien");
  origine(s, "manifold et thermomètres (FrigoBase, FrigoDep)", 0.6, 1.35);
  colonne(s, ["Manomètres BP et HP en bar relatif, avec l'échelle de température du R404A", "Pinces thermométriques et ampèremétrique, multimètre", "La valeur affichée est celle de la série tirée"],
    ["Il reconnaît les appareils qu'il aura en main", "Il apprend à lire une aiguille, pas seulement un nombre"]);
  carte(s, "pinces", 6.4, 1.35, 3.1, 5.3);
  carte(s, "manos", 9.75, 1.35, 3.1, 5.3);
}
{
  const s = contenu(F, "La réglette P/T devient une appli P/T");
  origine(s, "réglette P/T (FrigoBase, FrigoDep)", 0.6, 1.35);
  colonne(s, ["Choisir le fluide, saisir la pression lue, choisir rosée ou bulle", "Une Tsat n'est juste que si le bon point a été consulté", "Quiz « P/T éclair » sur 6 fluides pour s'entraîner"],
    ["Même geste qu'avec l'appli du fabricant sur le terrain", "Il comprend pourquoi on lit la rosée côté BP et la bulle côté HP"]);
  carte(s, "appli", 6.4, 1.35, 3.0, 5.3, { legende: "Appli P/T dans la tournée" });
  carte(s, "pt", 9.7, 1.35, 3.1, 5.0, { legende: "Quiz P/T éclair" });
}
{
  const s = contenu(F, "Le tableau des symptômes, comparé à la mise en service");
  origine(s, "tableau des 4 symptômes (FrigoBase)", 0.6, 1.35);
  colonne(s, ["L'élève coche ↑, = ou ↓ pour chaque grandeur", "Il compare à la fiche de mise en service de cette armoire, avec l'écart toléré", "Chaque flèche porte aussi un mot : jamais la couleur seule"],
    ["Il raisonne par écart au sain, comme le boîtier de surveillance", "Il croise plusieurs grandeurs au lieu d'un indice isolé"]);
  carte(s, "comparer", 6.4, 1.35, 6.4, 5.3);
}
{
  const s = contenu(F, "Les repères de terrain");
  origine(s, "ordres de grandeur de terrain (FrigoBase)", 0.6, 1.35);
  colonne(s, ["Écarts usuels d'une armoire négative saine, affichés dans la correction", "La valeur de la manche est située par rapport au repère", "Chaque repère est sourcé et marqué « à valider par l'encadreur »"],
    ["Il juge une mesure sans appareil de référence", "Il retient des chiffres utiles sur le chantier"]);
  carte(s, "reperes", 6.4, 1.6, 6.4, 4.6);
}
{
  const s = contenu(F, "Questions éclair, série et efficacité");
  origine(s, "questions courtes, points en série (FrigoBase)", 0.6, 1.35);
  colonne(s, ["Questions de 20 s générées depuis les données du jeu", "Série de bonnes réponses et efficacité en %", "Une erreur est expliquée en une phrase"],
    ["Il révise vite entre deux tournées", "La série donne envie de continuer, sans classement entre élèves"]);
  carte(s, "eclair", 6.4, 1.6, 6.4, 4.6);
}
{
  const s = contenu(F, "L'explication à la demande, intégrée au jeu");
  origine(s, "explication et idées reçues (FrigoDep)", 0.6, 1.35);
  colonne(s, ["Fiche en 5 blocs : ce qui se passe, symptômes face au défaut voisin, comment trancher, dépannage, idée reçue", "L'idée reçue devient une question vrai / faux"],
    ["La correction est sur l'écran, pas dans un manuel papier", "Il apprend à départager deux pannes qui se ressemblent"]);
  carte(s, "fiche", 6.4, 1.35, 6.4, 5.3);
}
{
  const s = contenu(F, "L'intervention, geste par geste");
  origine(s, "procédures : azote, vide, charge (FrigoDep)", 0.6, 1.35);
  colonne(s, ["Après un bon diagnostic, l'élève répare dans l'ordre", "Un geste hors ordre est refusé et expliqué", "Trois difficultés : guidée, aidée, autonome"],
    ["Il apprend à réparer, pas seulement à reconnaître la panne", "Il retient pourquoi on tire au vide avant de recharger"]);
  carte(s, "interv", 6.4, 1.6, 6.4, 4.6);
}
{
  const s = contenu(F, "Le temps du technicien remplace les points");
  origine(s, "chaque mesure coûte du temps (FrigoDiag)", 0.6, 1.35);
  colonne(s, ["Dans les paires et l'examen, chaque geste coûte des minutes", "Regarder 1 min, toucher 2 min, pince 3 min, raccorder le manifold 10 min", "Budget de 60 min ; 3 étoiles sous 20 min"],
    ["Il choisit la mesure utile au lieu de tout ouvrir", "Le coût parle au terrain, pas des points abstraits"]);
  carte(s, "paire", 6.4, 1.35, 6.4, 5.3);
  s.addNotes("Durées provisoires, à valider par l'encadreur (G33).");
}
{
  const s = contenu(F, "Une gamme graduée de jeux et de quiz");
  origine(s, "progression graduée (FrigoBase)", 0.6, 1.35);
  colonne(s, ["Catalogue : enquêtes, quiz du technicien, fluides et moteurs, détendeur", "Les jeux s'ouvrent au fil de la progression", "Quiz : P/T, mise en service, écran, électricité, pose du boîtier"],
    ["Il sait toujours quoi faire ensuite", "Il va des bases au diagnostic, puis aux sujets voisins"]);
  carte(s, "quiz", 6.4, 1.35, 6.4, 5.3);
}

// ---------------------------------------------------------------- Section B
pres.addSection({ title: "Améliorations" });
{
  const s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Améliorations" });
  s.addText("2. Ce que le jeu apporte par rapport à Kotza", { placeholder: "title" });
  s.addText("Mêmes idées pédagogiques, sur une base plus juste, plus accessible et mesurable", { placeholder: "body" });
}
const A = "Améliorations";
{
  const s = contenu(A, "Kotza et notre jeu, point par point");
  const tete = { bold: true, color: C.background1, fill: { color: C.text2 }, fontSize: 14 };
  const L = (a, b, c) => [{ text: a, options: { bold: true, fontSize: 13 } }, { text: b, options: { fontSize: 13 } }, { text: c, options: { fontSize: 13, color: C.accent1, bold: true } }];
  const rows = [
    [{ text: "Point", options: tete }, { text: "Logiciels Kotza", options: tete }, { text: "Enquêtes au capillaire", options: tete }],
    L("Plateforme", "Windows, fenêtre fixe ≈ 790 × 590 px", "Navigateur, du téléphone (360 px) au bureau"),
    L("Valeurs", "≈ 400 questions écrites à la main", "Séries simulées R404A, même diagnostic que le boîtier"),
    L("Correction", "Renvoi au manuel papier ; aide WinHelp hors d'usage", "Fiche en 5 blocs et calcul pas à pas à l'écran"),
    L("Accessibilité", "Flèches en couleur seule, peu de clavier", "Icône + texte, clavier, animations réduites"),
    L("Langues", "Français, anglais séparés", "Français / anglais d'un appui"),
    L("Hors ligne", "Installé sur le poste", "Installable, pages vues gardées sans réseau"),
    L("Suivi", "Points et efficacité", "7 compétences notées, révision espacée, pré / post-test"),
    L("Coût", "Licence par poste", "Gratuit, compte élève avec e-mail vérifié"),
  ];
  s.addTable(rows, { x: 0.6, y: 1.4, w: 12.1, colW: [2.0, 4.6, 5.5], rowH: 0.5, border: { type: "solid", pt: 0.75, color: "D5DDD8" }, fill: { color: C.background1 }, color: C.text1, valign: "middle", margin: 0.08, objectName: "tableau comparatif" });
  s.addNotes("Constats de l'état de l'art (section 2, « ce qu'il fait moins bien ») et du jeu livré au 09/12/2026.");
}
{
  const s = contenu(A, "Une physique juste, calculée, jamais inventée");
  s.addText([
    { text: "Les valeurs viennent du modèle", options: { bold: true, fontSize: 18, color: C.accent1, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Chaque manche lit une série simulée de l'armoire R404A", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Le défaut attendu est celui que trouve le boîtier de surveillance", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Le diagramme enthalpique compare le cycle sain et la panne", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "Avantage", options: { bold: true, fontSize: 18, color: C.accent2, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Le jeu n'enseigne jamais autre chose que ce que l'armoire fait vraiment", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Même graine, même manche : une correction se rejoue", options: { bullet: true } },
  ], { x: 0.6, y: 1.5, w: 5.4, h: 4.9, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  carte(s, "diagramme", 6.4, 1.35, 6.4, 5.3);
}
{
  const s = contenu(A, "Le terrain, dans l'ordre et sur la figure");
  s.addText([
    { text: "Plus proche du chantier", options: { bold: true, fontSize: 18, color: C.accent1, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Regarder, puis toucher, puis mesurer : sur une armoire à capillaire, chaque raccordement du manifold perd du fluide", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "La figure montre le liquide et la vapeur dans l'évaporateur, le givre, les ventilateurs", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Panne de sonde : l'élève lit l'écran de surveillance avant de conclure", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "Avantage", options: { bold: true, fontSize: 18, color: C.accent2, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Il relie les chiffres à ce qui se passe dans les tubes", options: { bullet: true } },
  ], { x: 0.6, y: 1.5, w: 5.6, h: 4.9, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  carte(s, "figure", 6.6, 1.35, 6.2, 5.3);
}
{
  const s = contenu(A, "Partout : téléphone, thème sombre, deux langues");
  s.addText([
    { text: "Accessible", options: { bold: true, fontSize: 18, color: C.accent1, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Pensé pour un Android d'entrée de gamme et une data chère : pages légères", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Thème clair ou sombre selon le téléphone", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Français et anglais d'un appui", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Jouable au clavier ; un état n'est jamais codé par la couleur seule", options: { bullet: true } },
  ], { x: 0.6, y: 1.5, w: 4.3, h: 4.9, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  carte(s, "tel_carte", 5.1, 1.35, 2.2, 5.3);
  carte(s, "tel_manche", 7.45, 1.35, 2.2, 5.3);
  carte(s, "en", 9.85, 1.35, 3.0, 5.3, { legende: "En anglais" });
}
{
  const s = contenu(A, "Un apprentissage qui se mesure");
  s.addText([
    { text: "Suivre et retenir", options: { bold: true, fontSize: 18, color: C.accent1, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Note sur 7 compétences : regarder, toucher, 4 calculs, comparer", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Une panne ratée revient à J+1, J+3 puis J+7 (« À revoir aujourd'hui »)", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Pré-test et post-test datés, exportables en CSV pour le rapport", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Progression gardée dans le compte de l'élève", options: { bullet: true } },
  ], { x: 0.6, y: 1.5, w: 5.4, h: 4.9, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  carte(s, "carte", 6.4, 1.35, 6.4, 5.3);
}

// ---------------------------------------------------------------- Conclusion
pres.addSection({ title: "Conclusion" });
{
  const s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Conclusion" });
  s.addText("Limites et suite", { x: 0.8, y: 0.6, w: 11.7, h: 0.9, fontSize: 36, bold: true, color: C.background1, margin: 0, isTextBox: true });
  const col = (x, titre, items) => s.addText([
    { text: titre, options: { bold: true, fontSize: 20, color: C.accent6, breakLine: true, paraSpaceAfter: 8 } },
    ...items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 8 } })),
  ], { x, y: 1.8, w: 5.6, h: 4.6, fontSize: 16, color: C.background1, valign: "top", margin: 0, isTextBox: true });
  col(0.8, "Pas encore fait", ["Relecture des indices, fiches et durées par l'encadreur", "Essai avec au moins 5 élèves (avant / après)", "Suivi par le formateur : attend la validation de l'encadreur", "Thermomètres le long de la ligne liquide : reporté"]);
  col(6.9, "Prochaines étapes", ["Faire relire le contenu et dater la relecture", "Organiser le pré-test et le post-test en classe", "Reporter les résultats au chapitre 5 du rapport", "Terminer le jeu Fluides, huiles et moteurs, puis le détendeur"]);
}

(async () => {
  const sortie = path.join(__dirname, "Jeu_capillaire_Kotza.pptx");
  await pres.writeFile({ fileName: sortie });
  const { applyTheme } = require("./apply_theme.js");
  await applyTheme(sortie, THEME);
  console.log("écrit", sortie);
})();
