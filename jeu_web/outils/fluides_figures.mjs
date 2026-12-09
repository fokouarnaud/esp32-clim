// Figures des questions du jeu « Fluides, huiles et moteurs » (G42), dessinées avec le kit anatomy (vendor/anatomy, MIT).
// 1. Bouteille de fluide frigorigène sur sa balance de charge : pied, corps, épaule, collerette de protection, robinet double
//    liquide / vapeur à volants moletés, flexible de charge ; l'étiquette porte le numéro du fluide (texte vivant).
// 2. Tube d'évaporateur à ailettes entre deux pinces thermométriques (entrée côté capillaire, sortie côté aspiration),
//    afficheurs vivants : la page n'y écrit jamais la réponse avant le choix.
// Statiques, un SVG par thème (enquetes/static/enquetes/fluides/<figure>-<theme>.svg) ; ancrages du calque dans
// donnees/fluides_figures.json. --verifier échoue si un fichier est périmé.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../vendor/anatomy/iso-kit.mjs";
import * as G from "../vendor/anatomy/lathe.mjs";
import { atelier } from "./vignettes.mjs";

const ici = dirname(fileURLToPath(import.meta.url));
const LARGEUR = 480, HAUTEUR = 300;
const LISSE = { steps: 64, smooth: { rows: 3, error: 0.9 } };
const DEG = Math.PI / 180;
const Z = [0, 0, 1];
const matrice = (svg) => /transform="([^"]+)"/.exec(svg)[1];

function bouteille() {
  const BANC = { x: -70, y: -46, w: 140, d: 92, r: 6 };
  const BX = -14, BY = -4, RB = 18;
  const extremes = [...k.boxCorners(BANC, -11, 0), [BX, BY, 112]];
  const A = atelier(extremes, { largeur: LARGEUR, hauteur: HAUTEUR, pad: 12 });
  const { P, at, put, S, L, D, tube, banc } = A;
  const V = G.viewOf(P), vue = Math.atan2(V[1], V[0]) / DEG;
  const vivant = { viewBox: [LARGEUR, HAUTEUR], textes: {} };
  // balance de charge : plateau caoutchouté sur quatre pieds, afficheur relié par un cordon spiralé
  const PLAT = { x: BX - 26, y: BY - 26, w: 52, d: 52, r: 4 };
  put([BX, BY, 2], S(k.slabOf(PLAT, 0.6, 5, P, 4, 0.8), { tone: "mid" })
    + L(k.planOutline(k.insetPlan(PLAT, 4), 5.6, P), { tone: "faint" }) + D(k.corners(PLAT, 3).map(([x, y]) => at([x, y, 5.6])), { size: 0.45 }), -40);
  const rainures = [];
  for (let y = PLAT.y + 8; y <= PLAT.y + PLAT.d - 8; y += 4) rainures.push(k.segment([PLAT.x + 6, y, 5.6], [PLAT.x + PLAT.w - 6, y, 5.6], P));
  put([BX, BY, 5.7], L(rainures.join(""), { tone: "faint" }), -39);
  const AFF = { x: 30, y: 14, w: 28, d: 16, r: 2 };
  put([AFF.x + 14, AFF.y + 8, 6], S(k.slabOf(AFF, 0, 11, P, 3, 0.8), { tone: "mid" })
    + S(k.slabOf({ x: AFF.x + 4, y: AFF.y + AFF.d, w: 20, d: 0.4, r: 0.4 }, 4.5, 4.5, P, 2), { tone: "lo", flat: true })
    + D([at([AFF.x + 6, AFF.y + AFF.d + 0.5, 2.5]), at([AFF.x + 22, AFF.y + AFF.d + 0.5, 2.5])], { size: 0.6 }), 10);
  tube([[PLAT.x + PLAT.w, BY + 8, 3], [AFF.x - 6, BY + 10, 2], [AFF.x - 4, AFF.y + 8, 2], [AFF.x, AFF.y + 8, 5]], 0.9, { rayon: 5, tone: "lo", bias: -5, maxLength: 8 });
  // bouteille : pied, corps, épaule et col (un seul profil tourné)
  const Fb = G.frameAlong([BX, BY, 5.6], Z);
  put([BX, BY, 8], S(G.solidOf([[0, RB - 3], [1, RB - 2, 1], [6, RB - 2, 1], [6.6, RB - 3]], Fb, P, { steps: 56 }), { tone: "lo" }), 1);
  const Fc = G.frameAlong([BX, BY, 12], Z);
  put([BX, BY, 44], S(G.solidOf([[0, RB - 6], [1.6, RB - 1, 1], [4, RB, 1], [58, RB, 1], [66, RB - 3, 1], [72, RB - 9, 1], [75, 6, 1], [77, 5.4, 1]], Fc, P, LISSE),
    { tone: "hi", inner: L(G.arcOf(Fc, 4, RB, P), { tone: "faint" }) }), 2);
  // étiquette collée : bande autour du corps, numéro du fluide écrit face à l'œil
  put([BX, BY, 42], L(G.arcOf(Fc, 20, RB + 0.2, P) + G.arcOf(Fc, 46, RB + 0.2, P), { tone: "lo" })
    + L(G.arcOf(Fc, 30.5, RB + 0.2, P), { tone: "faint" }), 3);
  const face = (z) => { const n = [Math.cos(vue * DEG), Math.sin(vue * DEG), 0]; return [BX + n[0] * (RB + 0.4), BY + n[1] * (RB + 0.4), z]; };
  const tangente = (p) => { const t = [Math.cos((vue - 90) * DEG), Math.sin((vue - 90) * DEG), 0]; const o = at(p), x = at([p[0] + t[0], p[1] + t[1], p[2]]), d = at([p[0], p[1], p[2] - 1]);
    const m = (v) => Math.round(v * 1000) / 1000; return `matrix(${m(x[0] - o[0])} ${m(x[1] - o[1])} ${m(d[0] - o[0])} ${m(d[1] - o[1])} ${m(o[0])} ${m(o[1])})`; };
  vivant.textes.etiquette = { transform: tangente(face(46.5)), size: 9, anchor: "middle" };
  vivant.textes.etiquette2 = { transform: tangente(face(38)), size: 3.6, anchor: "middle" };
  // collerette de protection et robinet double
  const Fk = G.frameAlong([BX, BY, 86], Z);
  put([BX, BY, 92], S(G.ringBand(0, 12, 11, 12.4, Fk, P, { steps: 56 }), { tone: "mid", inner: L(G.arcOf(Fk, 9, 12.4, P), { tone: "faint" }) }), 6);
  const Fr = G.frameAlong([BX, BY, 89], Z);
  put([BX, BY, 93], S(G.solidOf([[0, 3.6], [6, 3.6, 1], [6.6, 4.4], [9, 4.4, 1], [9.6, 2]], Fr, P, { steps: 32 }), { tone: "mid" }), 7);
  for (const [ang, h] of [[vue - 60, 0], [vue + 60, 0]]) {
    const d = [Math.cos(ang * DEG), Math.sin(ang * DEG), 0];
    const F = G.frameAlong([BX + d[0] * 3.6, BY + d[1] * 3.6, 93 + h], d);
    put([BX + d[0] * 8, BY + d[1] * 8, 93], S(G.solidOf([[0, 1.6], [4, 1.6, 1], [4.4, 4.6], [6.2, 4.6, 1], [6.6, 1.2]], F, P, { steps: 28 }), { tone: "hi", inner: L(G.ribsOf(F, 4.5, 6.1, 4.62, 18, P, { seams: true }), { tone: "lo" }) }), 8);
  }
  // flexible de charge : de la sortie vapeur au bord du banc
  const sortie = [BX + Math.cos((vue + 150) * DEG) * 6, BY + Math.sin((vue + 150) * DEG) * 6, 92];
  tube([sortie, [sortie[0] - 8, sortie[1] + 4, 96], [-56, 30, 60], [-60, 34, 6], [-60, 44, 2]], 1.4, { rayon: 10, tone: "mid", bias: -8, maxLength: 14 });
  const svg = A.rendre(banc(BANC, "Charge"),
    "Bouteille de fluide frigorigène sur une balance de charge : étiquette du fluide, collerette de protection, robinet double liquide et vapeur, flexible de charge.");
  return { svg, vivant };
}

function tubeEvaporateur() {
  const BANC = { x: -110, y: -40, w: 220, d: 80, r: 6 };
  const ZT = 34, Y0 = -6;
  const extremes = [...k.boxCorners(BANC, -11, 0), [-98, Y0, ZT + 6], [98, Y0, ZT + 6], [0, Y0 - 9, 54], [0, Y0 + 9, 54]];
  const A = atelier(extremes, { largeur: LARGEUR, hauteur: HAUTEUR, pad: 12 });
  const { P, at, put, S, L, D, tube, fil, banc } = A;
  const vivant = { viewBox: [LARGEUR, HAUTEUR], textes: {} };
  // bloc d'ailettes sur deux équerres
  const AIL = { x: -40, y: Y0 - 9, w: 80, d: 18, r: 1 }, AZ = [18, 52];
  for (const x of [AIL.x + 4, AIL.x + AIL.w - 8]) put([x + 2, Y0, 9], S(k.slabOf({ x, y: Y0 - 6, w: 4, d: 12, r: 0.6 }, 0, AZ[0], P, 2, 0.3), { tone: "lo" }) + D([at([x + 2, Y0 + 6, 4])], { size: 0.45 }), -10);
  const lames = [];
  for (let x = AIL.x + 2; x <= AIL.x + AIL.w - 2; x += 2.5) lames.push(k.segment([x, AIL.y + AIL.d, AZ[0] + 0.8], [x, AIL.y + AIL.d, AZ[1] - 0.8], P));
  put([0, Y0, 35], S(k.slabOf(AIL, AZ[0], AZ[1] - AZ[0], P, 3, 0.5), { tone: "mid" }) + L(lames.join(""), { tone: "faint" }), 0);
  // tube nu de part et d'autre : entrée (capillaire brasé) à gauche, sortie (aspiration) à droite
  tube([[-96, Y0, ZT], [-40, Y0, ZT]], 2.4, { rayon: 0, tone: "hi", bias: 4, maxLength: 14 });
  tube([[40, Y0, ZT], [96, Y0, ZT]], 2.4, { rayon: 0, tone: "hi", bias: 4, maxLength: 14 });
  const Fe = G.frameAlong([-98, Y0, ZT], [1, 0, 0]);
  put([-97, Y0, ZT], S(G.disc(0, 2, 3.2, Fe, P, { steps: 28 }), { tone: "mid" }), 5);
  fil([[-98, Y0, ZT], [-103, Y0, ZT], [-105, Y0, ZT - 4], [-105, Y0 + 2, 6], [-104, Y0 + 12, 1]], [-102, Y0, ZT - 6], { tone: "hi", bias: 6, largeur: 1 });
  // pinces thermométriques : mâchoire autour du tube, sonde, cordon vers le thermomètre posé sur le banc
  for (const [x, nom] of [[-70, "entree"], [70, "sortie"]]) {
    const Fj = G.frameAlong([x - 3, Y0, ZT], [1, 0, 0]);
    put([x, Y0, ZT], S(G.ringBand(0, 6, 2.5, 4.4, Fj, P, { steps: 28 }), { tone: "lo" }), 6);
    put([x, Y0, ZT - 7], S(k.slabOf({ x: x - 2, y: Y0 - 2, w: 4, d: 4, r: 1 }, ZT - 16, 11, P, 2, 0.3), { tone: "lo" }), 5);
    const TH = { x: x - 14, y: 14, w: 28, d: 10, r: 2 };
    tube([[x, Y0, ZT - 16], [x, Y0 + 4, 8], [x, TH.y - 2, 6], [x, TH.y, 6]], 0.8, { rayon: 4, tone: "lo", bias: -2, maxLength: 10 });
    const fTh = TH.y + TH.d;
    put([x, TH.y + 5, 9], S(k.slabOf(TH, 0, 20, P, 3, 0.8), { tone: "mid" })
      + S(k.slabOf({ x: TH.x + 3, y: fTh, w: TH.w - 6, d: 0.4, r: 0.4 }, 9, 8, P, 2), { tone: "lo", flat: true })
      + D([at([x - 6, fTh + 0.4, 4]), at([x + 6, fTh + 0.4, 4])], { size: 0.6 }), 12);
    vivant.textes[nom] = { transform: matrice(k.faceTextSvg(k.sideMatrix([x, fTh + 0.5, 11.2], 11.2, P, "left"), "x", {})), size: 5, anchor: "middle" };
  }
  const svg = A.rendre(banc(BANC, "Évaporateur"),
    "Tube d'évaporateur à ailettes, entrée côté capillaire à gauche, sortie côté aspiration à droite, une pince thermométrique sur chaque extrémité.");
  return { svg, vivant };
}

export function construire() {
  return { bouteille: bouteille(), tube: tubeEvaporateur() };
}

const sorties = (r) => ({
  ...Object.fromEntries(Object.entries(r).flatMap(([nom, f]) => [
    [join(ici, `../enquetes/static/enquetes/fluides/${nom}-clair.svg`), f.svg.clair],
    [join(ici, `../enquetes/static/enquetes/fluides/${nom}-sombre.svg`), f.svg.sombre]])),
  [join(ici, "../donnees/fluides_figures.json")]: JSON.stringify(Object.fromEntries(Object.entries(r).map(([n, f]) => [n, f.vivant])), null, 1) + "\n",
});
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const verifier = process.argv.includes("--verifier");
  const lf = (t) => t.replace(/\r\n/g, "\n").trimEnd();
  let perimes = 0;
  mkdirSync(join(ici, "../enquetes/static/enquetes/fluides"), { recursive: true });
  for (const [chemin, contenu] of Object.entries(sorties(construire()))) {
    if (verifier) { if (!existsSync(chemin) || lf(readFileSync(chemin, "utf8")) !== lf(contenu)) { console.error(`périmé : ${chemin}`); perimes++; } }
    else writeFileSync(chemin, contenu);
  }
  if (perimes) process.exit(1);
  console.log(verifier ? "figures des fluides à jour" : "figures des fluides exportées");
}
