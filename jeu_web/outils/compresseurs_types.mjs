// Types de compresseurs (US-H5.10, G43), dessinés avec le kit anatomy (vendor/anatomy, MIT). La coupe du compresseur
// hermétique à piston est celle de compresseur_figure.mjs ; ce fichier dessine les cinq autres, chacun sur son banc :
// 1. rotatif hermétique, coupé à hauteur de la pompe : cylindre, piston roulant sur l'excentrique, palette et son ressort,
//    clapet de refoulement, bouteille anti-coup de liquide sur le flanc ;
// 2. scroll hermétique, coupé à hauteur des spirales : spirale fixe et spirale orbitale imbriquées, orifice de refoulement
//    au centre, joint d'Oldham ;
// 3. vis semi-hermétique, carter ouvert : rotors mâle et femelle hélicoïdaux, paliers, moteur boulonné, brides ;
// 4. piston semi-hermétique : corps en fonte nervuré, deux culasses et couvercles boulonnés, voyant d'huile, vannes ;
// 5. piston ouvert : bloc, arbre qui sort par la garniture d'étanchéité, poulie, courroies, moteur séparé sur glissières.
// Statiques, un SVG par thème (enquetes/static/enquetes/compresseurs/<type>-<theme>.svg) ; les repères des organes
// distinctifs sont exportés dans donnees/compresseurs_figures.json pour le calque du serveur. --verifier échoue si un
// fichier est périmé.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../vendor/anatomy/iso-kit.mjs";
import * as G from "../vendor/anatomy/lathe.mjs";
import { atelier } from "./vignettes.mjs";

const ici = dirname(fileURLToPath(import.meta.url));
const LARGEUR = 480, HAUTEUR = 300;
const LISSE = { steps: 56, smooth: { rows: 3, error: 0.9 } };
const DEG = Math.PI / 180;
const Z = [0, 0, 1], X = [1, 0, 0];
const r1 = (v) => Math.round(v * 10) / 10;
const dir = (deg) => [Math.cos(deg * DEG), Math.sin(deg * DEG), 0];
const plus = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const fois = (a, s) => [a[0] * s, a[1] * s, a[2] * s];

/** Cadre commun : atelier, banc, repères ; `fini(gravure, label)` rend les deux thèmes. */
function cadre(BANC, haut) {
  const A = atelier([...k.boxCorners(BANC, -11, 0), ...haut], { largeur: LARGEUR, hauteur: HAUTEUR, pad: 12 });
  const reperes = {};
  const repere = (nom, p) => { reperes[nom] = A.at(p).map(r1); };
  const defs = [];
  const fini = (gravure, label) => ({ svg: A.rendre((defs.length ? `<defs>${defs.join("")}</defs>` : "") + A.banc(BANC, gravure), label),
    vivant: { viewBox: [LARGEUR, HAUTEUR], reperes } });
  return { ...A, repere, fini, defs, V: G.viewOf(A.P) };
}

/** Virole coupée net à la hauteur z1 : tôle du carter (anneau), fond embouti, bord de coupe éclairé. */
function virole(A, c, R, z0, z1, ep = 1.6, id = "vir") {
  const { P, put, S, L, at } = A;
  const F = G.frameAlong([c[0], c[1], z0], Z);
  put([c[0], c[1], z0], S(G.solidOf([[0, R - 5], [1, R - 1, 1], [2.4, R, 1]], F, P, LISSE), { tone: "mid" }), -200);
  // face intérieure du fond (sous la pompe)
  put([c[0], c[1], z0 + 2.4], S(G.disc(2.4, 2.8, R - ep, F, P, { steps: 64 }), { tone: "lo" }), -190);
  // tôle d'un seul tenant, masquée sur l'ouverture de coupe (sinon l'anneau se peint plein et cache la pompe)
  const ouverture = Array.from({ length: 97 }, (_, i) => at([c[0] + (R - ep) * Math.cos(i * 2 * Math.PI / 96), c[1] + (R - ep) * Math.sin(i * 2 * Math.PI / 96), z1]));
  A.defs.push(`<clipPath id="${id}" clipPathUnits="userSpaceOnUse"><path clip-rule="evenodd" d="M-10 -10H${LARGEUR + 10}V${HAUTEUR + 10}H-10Z${k.pathOf(ouverture, true)}"/></clipPath>`);
  put([c[0], c[1], (z0 + z1) / 2], `<g clip-path="url(#${id})">` + S(G.ringBand(2.4, z1 - z0, R - ep, R, F, P, { steps: 96 }), { tone: "mid", inner: L(G.arcOf(F, z1 - z0 - 3, R + 0.05, P), { tone: "faint" }) }) + "</g>"
    + L(G.circleOf(F, z1 - z0, R - ep / 2, P), { tone: "hi" }), 60);
}

/** Pieds du carter : quatre pattes soudées et leurs silentblocs. */
function pattes(A, c, R, z = 0) {
  const { P, put, S, L, V } = A;
  for (const a of [45, 135, 225, 315]) {
    const n = dir(a), x = c[0] + n[0] * (R + 4), y = c[1] + n[1] * (R + 4);
    const cote = G.dot3(n, V) > 0 ? 70 : -210;
    put([x, y, z + 2], S(k.cylinder(x, y, 3.6, z, 3, P, 24, 0.5), { tone: "lo" }) + L(k.ring(x, y, 3.6, 2.8, P, 24), { tone: "faint" })
      + S(k.cylinder(x, y, 1.4, z + 3, 1.4, P, 6), { tone: "hi" }), cote);
  }
}

// ------------------------------------------------------------------ 1. rotatif à piston roulant, hermétique
function rotatif() {
  const BANC = { x: -78, y: -62, w: 156, d: 112, r: 6 };
  const C = [-6, -2], R = 34, ZC = 26;           // carter, coupe à la hauteur de la pompe
  const A = cadre(BANC, [[C[0], C[1], ZC + 6], [26, -46, 66]]);
  const { P, at, put, S, L, D, tube, repere } = A;
  virole(A, C, R, 4, ZC, 1.6, "vir-rot");
  pattes(A, C, R, 0);
  const F0 = G.frameAlong([C[0], C[1], 8], Z);
  // bloc cylindre (fonte) : anneau épais boulonné, alésage
  const RC = 22, RA = 14;
  put([C[0], C[1], 16], S(G.ringBand(0, ZC - 8 - 0.6, RA, RC, F0, P, { steps: 72 }), { tone: "mid" })
    + D(G.dotsOf(F0, ZC - 8 - 0.6, RC - 3.5, 6, P, { phase: 0.1, all: true }), { size: 0.55 }), 20);
  // piston roulant sur l'excentrique : en contact avec l'alésage du côté de la palette
  const EXC = 3.6, AP = 75;                      // excentricité, angle de la palette
  const cr = plus([C[0], C[1], 8], fois(dir(AP + 180), 0));
  const cRoul = plus([C[0], C[1], 8], fois(dir(AP + 180 - 180), EXC));
  const Fr = G.frameAlong(cRoul, Z);
  put(plus(cRoul, [0, 0, 8]), S(G.ringBand(0.4, ZC - 8 - 1, 6, RA - EXC - 0.1, Fr, P, { steps: 64 }), { tone: "hi" }), 24);
  // excentrique et arbre au centre
  const Fa = G.frameAlong(cRoul, Z);
  put(plus(cRoul, [0, 0, 9]), S(G.disc(0.4, ZC - 8 - 0.4, 6, Fa, P, { steps: 40 }), { tone: "mid" }), 25);
  const Fs = G.frameAlong([C[0], C[1], 8], Z);
  put([C[0], C[1], ZC], S(G.solidOf([[0, 3.4], [ZC - 8 + 0.4, 3.4, 1], [ZC - 8 + 0.8, 2.6]], Fs, P, { steps: 32 }), { tone: "mid" }), 27);
  repere("piston_roulant", plus(cRoul, [0, 0, ZC - 8]));
  // palette dans sa fente, appuyée sur le piston roulant, et son ressort
  const n = dir(AP), t = dir(AP + 90);
  const contact = plus(cRoul, fois(n, RA - EXC - 0.1));
  const Fp = G.frameOf(plus(contact, [0, 0, 8.4]), Z, n, t);
  put(plus(contact, fois(n, 4)), S(G.prismOf(Fp, [[-0.2, -1.2], [9, -1.2], [9, 1.2], [-0.2, 1.2]], 0, ZC - 8 - 1.2, P), { tone: "lit" }), 26);
  const ressort = [];
  for (let i = 0; i <= 40; i++) { const s = 9 + (i / 40) * 6; ressort.push(at(plus(plus(contact, fois(n, s)), plus(fois(t, Math.sin(i * Math.PI / 2.5) * 1.3), [0, 0, 8 + (ZC - 8) / 2])))); }
  put(plus(contact, fois(n, 12)), `<path class="iso-line" data-tone="hi" style="stroke-width:0.8" d="${k.pathOf(ressort)}"/>`, 27);
  repere("palette", plus(contact, [0, 0, ZC - 8]));
  // orifice d'aspiration dans le bloc et clapet de refoulement (lamelle sur sa butée)
  const asp = plus([C[0], C[1], 8], fois(dir(AP + 28), (RA + RC) / 2));
  put(asp, L(k.ring(asp[0], asp[1], 2.4, ZC - 8 - 0.5, P, 24), { tone: "hi" }), 28);
  const ref = plus([C[0], C[1], 8], fois(dir(AP - 26), (RA + RC) / 2));
  const Fv = G.frameOf(plus(ref, [0, 0, ZC - 0.6]), Z, dir(AP - 26 + 90), dir(AP - 26 + 180));
  put(plus(ref, [0, 0, ZC - 7]), S(G.prismOf(Fv, [[-1.4, -2], [1.4, -2], [1.4, 6], [-1.4, 6]], 0, 0.5, P), { tone: "hi" })
    + D([at(plus(ref, [0, 0, ZC - 7.4]))], { size: 0.45 }), 29);
  // bouteille anti-coup de liquide sur le flanc, bride, tube d'aspiration qui entre dans le bloc
  const B = [26, -46], RB = 8;
  const Fb = G.frameAlong([B[0], B[1], 10], Z);
  put([B[0], B[1], 34], S(G.solidOf([[0, 2], [2, RB - 1, 1], [4, RB, 1], [44, RB, 1], [47, RB - 2, 1], [49, 3, 1], [53, 2.4, 1]], Fb, P, LISSE), { tone: "hi" })
    + L(G.arcOf(Fb, 24, RB + 0.05, P), { tone: "faint" }), 30);
  const brid = { x: B[0] - 2, y: B[1] + RB - 2, w: 4, d: 12, r: 0.5 };
  put([B[0], B[1] + RB + 3, 30], S(k.slabOf(brid, 26, 6, P, 2, 0.3), { tone: "mid" }), 31);
  tube([[B[0], B[1], 10], [B[0], B[1], 6], [B[0] - 6, B[1] + 10, 6], [C[0] + 10, C[1] - R - 0.4 + 2.2, 6]], 2, { rayon: 4, tone: "hi", bias: 32, maxLength: 10 });
  tube([[B[0], B[1], 63], [B[0], B[1], 68], [B[0] + 10, B[1] + 6, 68]], 1.6, { rayon: 3, tone: "hi", bias: 33, maxLength: 10 });
  repere("bouteille", [B[0], B[1], 40]);
  // boîte à bornes collée sur le flanc gauche
  const bb = plus([C[0], C[1], 18], fois(dir(110), R));
  put(bb, S(k.slabOf({ x: bb[0] - 5, y: bb[1] - 1, w: 10, d: 4, r: 1 }, 12, 10, P, 3, 0.4), { tone: "lo" }) + D([at([bb[0] - 3, bb[1] + 3, 22]), at([bb[0] + 3, bb[1] + 3, 22])], { size: 0.45 }), 80);
  return A.fini("Compresseur", "Compresseur rotatif à piston roulant, hermétique, coupé à hauteur de la pompe : cylindre, piston roulant sur l'excentrique, palette et son ressort, clapet de refoulement ; bouteille anti-coup de liquide sur le flanc.");
}

// ------------------------------------------------------------------ 2. scroll, hermétique
function scroll() {
  const BANC = { x: -66, y: -50, w: 132, d: 100, r: 6 };
  const C = [0, 0], R = 36, ZC = 24;
  const A = cadre(BANC, [[0, 0, ZC + 8]]);
  const { P, at, put, S, L, D, tube, repere, V } = A;
  virole(A, C, R, 4, ZC, 1.6, "vir-scr");
  pattes(A, C, R, 0);
  // plateau de la spirale fixe (fond), joint d'Oldham dessous en anneau
  const F0 = G.frameAlong([0, 0, 8], Z);
  put([0, 0, 9], S(G.disc(0, 2, 31, F0, P, { steps: 72 }), { tone: "lo" }) + L(G.circleOf(F0, 2, 28, P), { tone: "faint" }), -100);
  // spirales en développante : murs découpés en courts tronçons peints par profondeur
  const H0 = 10, H1 = ZC - 0.8, EPW = 1.5, PAS = 6.2;
  const mur = (decal, phase, ton, nom) => {
    const a = PAS / (2 * Math.PI);
    for (let th = 1.4 * Math.PI; th < 5.6 * Math.PI; th += 0.22) {
      const pts = [th, th + 0.23].map((u) => { const r = a * u + decal; return [r * Math.cos(u + phase), r * Math.sin(u + phase)]; });
      const [p0, p1] = pts, dx = p1[0] - p0[0], dy = p1[1] - p0[1], l = Math.hypot(dx, dy), nx = -dy / l, ny = dx / l;
      const poly = [[p0[0] - nx * EPW / 2, p0[1] - ny * EPW / 2], [p1[0] - nx * EPW / 2, p1[1] - ny * EPW / 2], [p1[0] + nx * EPW / 2, p1[1] + ny * EPW / 2], [p0[0] + nx * EPW / 2, p0[1] + ny * EPW / 2]];
      const Fm = G.frameOf([0, 0, H0], Z, X, [0, 1, 0]);
      const m = [(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (H0 + H1) / 2];
      put(m, S(G.prismOf(Fm, poly, 0, H1 - H0, P), { tone: ton, crease: "none" }), 0);
      if (nom && Math.abs(th - 4.2 * Math.PI) < 0.12) repere(nom, [m[0], m[1], H1]);
    }
  };
  mur(0, 0, "mid", "spirale_fixe");
  mur(PAS / 2, Math.PI, "lit", "spirale_orbitale");
  // orifice de refoulement au centre, plateau de l'orbitale vu dans l'axe
  const Fc = G.frameAlong([0, 0, H0], Z);
  put([0, 0, H0 + 0.2], S(G.disc(0, 0.4, 2.6, Fc, P, { steps: 32 }), { tone: "lo" }) + L(G.circleOf(Fc, 0.4, 1.6, P), { tone: "hi" }), -50);
  // piquages d'aspiration (flanc) et de refoulement (haut, déposé) ; plaque et boîte à bornes
  for (const [deg, z, r] of [[120, 14, 3.2], [150, 18, 2.4]]) {
    const p = plus(fois(dir(deg), R - 0.3), [0, 0, z]), F = G.frameAlong(p, dir(deg));
    put(plus(p, fois(dir(deg), 5)), S(G.solidOf([[0, r + 1.6], [1, r + 1.6, 1], [1.6, r + 0.4], [9, r + 0.4, 1], [9.6, r]], F, P, { steps: 28 }), { tone: "hi" }), 90);
  }
  const bb = plus(fois(dir(-20), R), [0, 0, 14]);
  const n = dir(-20), t = dir(70);
  const Fb = G.frameOf(bb, n, t, Z);
  put(plus(bb, fois(n, 2)), S(G.prismOf(Fb, [[-7, -6], [7, -6], [7, 6], [-7, 6]], 0, 3, P), { tone: "lo" })
    + D([-5, 5].flatMap((u) => [-4, 4].map((v) => at(plus(plus(bb, fois(n, 3.1)), plus(fois(t, u), [0, 0, v]))))), { size: 0.4 }), 92);
  return A.fini("Compresseur", "Compresseur scroll hermétique coupé à hauteur des spirales : spirale fixe et spirale orbitale imbriquées, orifice de refoulement au centre, piquages et boîte à bornes.");
}

// ------------------------------------------------------------------ 3. vis, semi-hermétique
function vis() {
  const BANC = { x: -100, y: -44, w: 200, d: 88, r: 6 };
  const ZA = 26;                                   // axe des rotors
  const A = cadre(BANC, [[-90, 0, ZA + 22], [90, 0, ZA + 22]]);
  const { P, at, put, S, L, D, repere } = A;
  // carter des rotors ouvert en haut : fond et parois en fonte, brides boulonnées
  const CAR = { x: -40, y: -20, w: 70, d: 40, r: 3 };
  put([CAR.x + CAR.w / 2, 0, 10], S(k.slabOf(CAR, 6, 6, P, 4, 0.6), { tone: "lo" }), -80);
  for (const [y, b, h] of [[CAR.y, -60, ZA + 6 - 12], [CAR.y + CAR.d - 3, 40, ZA - 16]]) put([CAR.x + CAR.w / 2, y + 1.5, 24], S(k.slabOf({ x: CAR.x, y, w: CAR.w, d: 3, r: 0.6 }, 12, h, P, 2, 0.4), { tone: "mid" }), b);
  // deux rotors hélicoïdaux : mâle (4 lobes, plus gros) et femelle (6 creux)
  for (const [y, rr, nb, tw, ton, nom] of [[-8, 9.5, 4, 1.6, "lit", "rotor_male"], [9, 8, 6, -1.1, "hi", "rotor_femelle"]]) {
    const F = G.frameAlong([CAR.x + 2, y, ZA], X);
    put([CAR.x + 36, y, ZA], S(G.solidOf([[0, rr - 1.5], [1.2, rr, 1], [CAR.w - 5.2, rr, 1], [CAR.w - 4, rr - 1.5]], F, P, LISSE), { tone: ton })
      + L(G.ribsOf(F, 1.4, CAR.w - 5.4, rr + 0.05, nb * 2, P, { twist: tw * Math.PI, seams: true }), { tone: "mid" }), 0);
    repere(nom, G.pointOf(F, CAR.w / 2, rr, G.angleToward(F, A.V)));
    // arbres et paliers aux deux bouts
    for (const s of [-4, CAR.w]) put([CAR.x + 2 + s, y, ZA], S(G.solidOf([[0, 3], [4, 3, 1]], G.frameAlong([CAR.x + 2 + s, y, ZA], X), P, { steps: 24 }), { tone: "mid" }), 1);
  }
  // paliers : flasques aux deux bouts du carter, boulonnés
  for (const x of [CAR.x - 4, CAR.x + CAR.w]) {
    const plan = { x, y: CAR.y, w: 4, d: CAR.d, r: 1 };
    put([x + 2, 0, ZA], S(k.slabOf(plan, 8, ZA + 12, P, 3, 0.6), { tone: "mid" })
      + D([-14, 0, 14].map((y) => at([x + 4.1 > 0 ? x + 4 : x + 4, y, ZA + 14])), { size: 0.5 }), x < 0 ? -2 : 40);
  }
  // moteur semi-hermétique boulonné à gauche : cloche nervurée, couvercle et boîte à bornes
  const Fm = G.frameAlong([CAR.x - 46, 0, ZA], X);
  put([CAR.x - 24, 0, ZA], S(G.solidOf([[0, 12], [2, 16, 1], [3, 18, 1], [38, 18, 1], [40, 20], [42, 20, 1]], Fm, P, LISSE), { tone: "mid" })
    + L(G.ribsOf(Fm, 6, 36, 18.05, 10, P, { phase: 0.2 }), { tone: "faint" })
    + D(G.dotsOf(Fm, 41, 19, 10, P, { phase: 0.15 }), { size: 0.55 }), -5);
  const bb = { x: CAR.x - 30, y: -7, w: 14, d: 14, r: 1.5 };
  put([bb.x + 7, 0, ZA + 22], S(k.slabOf(bb, ZA + 17, 7, P, 3, 0.5), { tone: "lo" }) + D(k.corners(bb, 2).map(([x, y]) => at([x, y, ZA + 24])), { size: 0.45 }), 20);
  repere("boulons", G.pointOf(Fm, 41, 19, G.angleToward(Fm, A.V)));
  // brides d'aspiration (côté moteur, en haut) et de refoulement (bout, en bas)
  for (const [p, ax] of [[[CAR.x - 12, 0, ZA + 20], Z], [[CAR.x + CAR.w + 6, 0, ZA - 6], X]]) {
    const F = G.frameAlong(p, ax);
    put(plus(p, fois(ax, 3)), S(G.solidOf([[0, 4], [4, 4, 1], [4.4, 7], [6.4, 7, 1]], F, P, { steps: 32 }), { tone: "hi" }) + D(G.dotsOf(F, 6.4, 5.6, 4, P, { phase: 0.125, all: true }), { size: 0.45 }), 30);
  }
  // pieds
  for (const x of [CAR.x - 40, CAR.x + CAR.w - 8]) put([x + 6, 0, 4], S(k.slabOf({ x, y: -16, w: 12, d: 32, r: 1 }, 0, 8, P, 3, 0.5), { tone: "lo" }), -150);
  return A.fini("Compresseur", "Compresseur à vis semi-hermétique, carter ouvert : rotors mâle et femelle hélicoïdaux, paliers aux deux bouts, moteur boulonné, brides d'aspiration et de refoulement.");
}

// ------------------------------------------------------------------ 4. piston semi-hermétique
function semi() {
  const BANC = { x: -84, y: -48, w: 168, d: 96, r: 6 };
  const A = cadre(BANC, [[0, 0, 70]]);
  const { P, at, put, S, L, D, repere } = A;
  // corps en fonte : carter moteur (cylindre horizontal nervuré) et bloc des cylindres en V au-dessus
  const Fm = G.frameAlong([-50, 0, 24], X);
  put([-24, 0, 24], S(G.solidOf([[0, 14], [2, 18, 1], [4, 20], [6, 20, 1], [44, 20, 1], [46, 18]], Fm, P, LISSE), { tone: "mid" })
    + L(G.ribsOf(Fm, 8, 42, 20.05, 12, P, { phase: 0.25 }), { tone: "faint" }) + D(G.dotsOf(Fm, 5, 18, 10, P, { phase: 0.1 }), { size: 0.55 }), -10);
  repere("couvercle", G.pointOf(Fm, 3, 18, G.angleToward(Fm, A.V)));
  const BLOC = { x: -4, y: -18, w: 40, d: 36, r: 3 };
  put([16, 0, 20], S(k.slabOf(BLOC, 4, 32, P, 4, 1.2), { tone: "mid" }), 0);
  // carter d'huile et voyant
  const Fv = G.frameAlong([16, BLOC.y + BLOC.d, 10], [0, 1, 0]);
  put([16, BLOC.y + BLOC.d + 1, 10], S(G.disc(0, 1.4, 4.6, Fv, P, { steps: 32 }), { tone: "hi", inner: L(G.circleOf(Fv, 1.4, 3, P), { tone: "lo" }) })
    + D(G.dotsOf(Fv, 1.4, 3.8, 4, P, { phase: 0.125, all: true }), { size: 0.35 }), 12);
  repere("voyant", [16, BLOC.y + BLOC.d + 2, 10]);
  // deux culasses boulonnées inclinées (ailettes), plaques à clapets
  for (const [y, s] of [[-9, -1], [9, 1]]) {
    const plan = { x: 0, y: y - 8, w: 32, d: 16, r: 2 };
    put([16, y, 40], S(k.slabOf({ ...plan, x: -1, w: 34, y: plan.y - 1, d: 18 }, 36, 1.4, P, 3, 0.3), { tone: "hi" })
      + S(k.slabOf(plan, 37.4, 8, P, 4, 1), { tone: "mid" }), 20 + s);
    const ail = [];
    for (let x = 4; x <= 28; x += 4) ail.push(k.segment([x, plan.y + 0.5, 45.4], [x, plan.y + plan.d - 0.5, 45.4], P));
    put([16, y, 45.5], L(ail.join(""), { tone: "lo" }) + D(k.corners(plan, 2.4).map(([x, yy]) => at([x, yy, 45.4])), { size: 0.6 }), 21 + s);
  }
  repere("culasse", [16, 9, 45.4]);
  // vannes de service rotalock (aspiration sur le carter moteur, refoulement sur une culasse)
  for (const [p, ax] of [[[-30, -20, 34], [0, -1, 0]], [[30, -17, 46], Z]]) {
    const F = G.frameAlong(p, ax);
    put(plus(p, fois(ax, 4)), S(G.solidOf([[0, 4], [3, 4, 1], [3.6, 3], [8, 3, 1], [8.6, 2]], F, P, { steps: 6 }), { tone: "hi" }), 30);
  }
  // boîte à bornes sur le carter moteur, pattes
  const bb = { x: -40, y: -8, w: 16, d: 16, r: 1.5 };
  put([-32, 0, 47], S(k.slabOf(bb, 42, 7, P, 3, 0.5), { tone: "lo" }) + D(k.corners(bb, 2).map(([x, y]) => at([x, y, 49])), { size: 0.45 }), 22);
  for (const x of [-46, 26]) put([x + 6, 0, 3], S(k.slabOf({ x, y: -20, w: 12, d: 40, r: 1 }, 0, 6, P, 3, 0.5), { tone: "lo" }), -150);
  return A.fini("Compresseur", "Compresseur à piston semi-hermétique : carter moteur nervuré et son couvercle boulonné, bloc des cylindres, deux culasses à ailettes boulonnées, voyant d'huile, vannes de service, boîte à bornes.");
}

// ------------------------------------------------------------------ 5. piston ouvert, entraîné par courroies
function ouvert() {
  const BANC = { x: -100, y: -50, w: 200, d: 100, r: 6 };
  const A = cadre(BANC, [[0, 0, 70]]);
  const { P, at, put, S, L, D, tube, repere } = A;
  // châssis commun : deux longerons
  for (const y of [-26, 20]) put([0, y + 3, 2], S(k.slabOf({ x: -90, y, w: 180, d: 6, r: 0.8 }, 0, 4, P, 2, 0.3), { tone: "lo" }), -160);
  // compresseur ouvert : bloc, culasse, arbre sortant côté y négatif par la garniture
  const BLOC = { x: 10, y: -16, w: 36, d: 32, r: 3 };
  put([28, 0, 22], S(k.slabOf(BLOC, 4, 30, P, 4, 1.2), { tone: "mid" }), 0);
  put([28, 0, 38], S(k.slabOf({ x: 12, y: -14, w: 32, d: 28, r: 2 }, 34, 8, P, 4, 1), { tone: "mid" })
    + D(k.corners({ x: 12, y: -14, w: 32, d: 28 }, 2.4).map(([x, y]) => at([x, y, 42])), { size: 0.6 }), 2);
  // garniture d'étanchéité d'arbre (boîtier rond) et arbre
  const AX = [0, -1, 0], ZA = 18;
  const Fg = G.frameAlong([28, BLOC.y, ZA], AX);
  put([28, BLOC.y - 3, ZA], S(G.solidOf([[0, 8], [2, 8, 1], [2.6, 6], [6, 6, 1]], Fg, P, { steps: 40 }), { tone: "hi" }) + D(G.dotsOf(Fg, 2, 7, 4, P, { phase: 0.125 }), { size: 0.5 }), 10);
  repere("garniture", [28, BLOC.y - 5, ZA + 6]);
  put([28, BLOC.y - 8, ZA], S(G.solidOf([[6, 2], [11, 2, 1]], Fg, P, { steps: 24 }), { tone: "lit" }), 11);
  // volant-poulie à gorges
  const Fp = G.frameAlong([28, BLOC.y - 11, ZA], AX);
  put([28, BLOC.y - 15, ZA], S(G.solidOf([[0, 16], [1, 17, 1], [5, 17, 1], [6, 16]], Fp, P, { steps: 64 }), { tone: "mid" })
    + L(G.circleOf(Fp, 2, 16.6, P) + G.circleOf(Fp, 4, 16.6, P), { tone: "lo" }) + S(G.disc(6, 6.5, 4, Fp, P, { steps: 24 }), { tone: "hi" }), 12);
  repere("poulie", [28, BLOC.y - 18, ZA + 17]);
  // moteur électrique séparé sur glissières de tension, poulie motrice
  const XM = -52;
  for (const y of [-26, 20]) put([XM, y + 3, 5], S(k.slabOf({ x: XM - 16, y, w: 32, d: 6, r: 0.6 }, 4, 2, P, 2, 0.2), { tone: "mid" }), -150);
  const Fmo = G.frameAlong([XM, 22, 18], AX);
  put([XM, 0, 18], S(G.solidOf([[0, 9], [2, 14, 1], [4, 15, 1], [36, 15, 1], [38, 13, 1], [40, 9]], Fmo, P, LISSE), { tone: "mid" })
    + L(G.ribsOf(Fmo, 6, 34, 15.05, 16, P, { phase: 0.1 }), { tone: "faint" }), 0);
  put([XM, 0, 36], S(k.slabOf({ x: XM - 6, y: -4, w: 12, d: 10, r: 1 }, 32, 6, P, 3, 0.4), { tone: "lo" }), 4);
  put([XM, -22, 18], S(G.solidOf([[0, 2], [10, 2, 1]], G.frameAlong([XM, -18, 18], AX), P, { steps: 24 }), { tone: "lit" }), 11);
  const Fpm = G.frameAlong([XM, -27, 18], AX);
  put([XM, -30, 18], S(G.solidOf([[0, 6], [1, 6.6, 1], [5, 6.6, 1], [6, 6]], Fpm, P, { steps: 40 }), { tone: "mid" }), 12);
  // courroies trapézoïdales : deux brins tangents haut et bas
  for (const s of [-29.4, -31.6]) {
    for (const [za, zb] of [[18 + 6.6, ZA + 17], [18 - 6.6, ZA - 17]]) tube([[XM, s, za], [28, s, zb]], 0.9, { rayon: 0, tone: "lo", bias: 14, maxLength: 20 });
  }
  return A.fini("Compresseur", "Compresseur à piston ouvert : bloc et culasse boulonnée, arbre qui sort par la garniture d'étanchéité, volant-poulie, courroies, moteur électrique séparé sur glissières de tension.");
}

export function construire() {
  return { rotatif: rotatif(), scroll: scroll(), vis: vis(), semi: semi(), ouvert: ouvert() };
}

const sorties = (r) => ({
  ...Object.fromEntries(Object.entries(r).flatMap(([nom, f]) => [
    [join(ici, `../enquetes/static/enquetes/compresseurs/${nom}-clair.svg`), f.svg.clair],
    [join(ici, `../enquetes/static/enquetes/compresseurs/${nom}-sombre.svg`), f.svg.sombre]])),
  [join(ici, "../donnees/compresseurs_figures.json")]: JSON.stringify(Object.fromEntries(Object.entries(r).map(([n, f]) => [n, f.vivant])), null, 1) + "\n",
});
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const verifier = process.argv.includes("--verifier");
  const lf = (t) => t.replace(/\r\n/g, "\n").trimEnd();
  let perimes = 0;
  mkdirSync(join(ici, "../enquetes/static/enquetes/compresseurs"), { recursive: true });
  for (const [chemin, contenu] of Object.entries(sorties(construire()))) {
    if (verifier) { if (!existsSync(chemin) || lf(readFileSync(chemin, "utf8")) !== lf(contenu)) { console.error(`périmé : ${chemin}`); perimes++; } }
    else writeFileSync(chemin, contenu);
  }
  if (perimes) process.exit(1);
  console.log(verifier ? "types de compresseurs à jour" : "types de compresseurs exportés");
}
