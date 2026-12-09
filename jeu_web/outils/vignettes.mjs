// Vignettes du catalogue des jeux (G39), dessinées avec le kit anatomy (vendor/anatomy, licence MIT).
// Une vignette = un objet réel posé sur un petit banc, statique (aucune animation : fluidité d'abord, NJ14).
// Exportée en deux fichiers autonomes (styles du kit inclus), un par thème : enquetes/static/enquetes/vignettes/
// <nom>-clair.svg et <nom>-sombre.svg. La page les charge en différé (<picture>, loading="lazy") : l'accueil
// ne grossit pas, le navigateur ne télécharge que le thème de l'appareil et les garde en cache.
// --verifier échoue si un fichier est périmé.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../vendor/anatomy/iso-kit.mjs";
import * as G from "../vendor/anatomy/lathe.mjs";
import { tubePieces, tubeSvg } from "../vendor/anatomy/tube.mjs";

const LARGEUR = 480;
// vignette de 480 px : ombrage lisse allégé (poids de la page d'accueil, NJ14)
const LEGER = { steps: 36, smooth: { rows: 3, error: 0.9 } };
const HAUTEUR = 300;

/** Atelier de dessin d'une vignette : projection, liste peinte par profondeur, banc commun. */
export function atelier(extremes, { azimuth = 40, pad = 18, largeur = LARGEUR, hauteur = HAUTEUR } = {}) {
  const P = k.fitProjection(extremes, largeur, hauteur, { pad, azimuth });
  const V = G.viewOf(P);
  const items = [];
  const at = (p) => k.iso(p, P);
  const put = (centre, svg, bias = 0) => items.push({ key: G.dot3(centre, V) + bias, svg });
  const S = (paths, style = {}) => k.solidSvg(paths, style);
  const L = (d, style = {}) => k.lineSvg(d, style);
  const D = (pts, style = {}) => k.dotsSvg(pts, style);
  /** Tube cintré (rayon r) le long de points 3D, peint morceau par morceau. */
  const tube = (points, r, { rayon = 5, tone = "hi", bias = 0, rings, maxLength = 40 } = {}) => {
    const pts = rayon ? G.fillet(points, rayon, 7, { P, tube: r }) : points;
    for (const piece of tubePieces(pts, r, P, { maxLength, rings })) put(piece.mid, tubeSvg(piece, { tone }), bias);
    return pts;
  };
  /** Banc : socle sur quatre pieds, rainure, vis d'angle, réglette graduée et plaque gravée. */
  const banc = (plan, gravure) => {
    const H = 7, PIED = 4;
    const out = [`<path class="iso-halo" d="${k.haloOf(plan, -H - PIED, H, P)}"/>`];
    for (const [x, y] of k.corners(plan, 16)) {
      out.push(S(k.cylinder(x, y, 6, -H - PIED, 1.6, P, 24), { tone: "lo" }));
      out.push(S(k.cylinder(x, y, 4.4, -H - PIED + 1.6, PIED - 1.6, P, 24), { tone: "mid" }));
    }
    out.push(S(k.slabOf(plan, -H, H, P, 8, 1.2), { tone: "mid" }));
    out.push(L(k.planOutline(k.insetPlan(plan, 4), 0, P), { tone: "lo" }));
    const vis = k.corners(plan, 8.5);
    out.push(L(vis.map(([x, y]) => k.ring(x, y, 1.9, 0, P, 16)).join(""), { tone: "lo" }));
    out.push(D(vis.map(([x, y]) => at([x, y, 0])), { size: 0.45 }));
    const regle = { x: plan.x + 14, y: plan.y + plan.d - 11, w: plan.w * 0.42, d: 5, r: 0.8 };
    out.push(S(k.slabOf(regle, 0, 0.5, P, 3), { tone: "lo", crease: "none" }));
    const t = k.topTicks(regle.x + 3, regle.x + regle.w - 3, 4, 5, regle.y + 0.5, 0.5, [1.4, 2.8], P);
    out.push(L(t.minor, { tone: "lo" }), L(t.major, { tone: "mid" }));
    const plaque = { x: plan.x + plan.w - 50, y: plan.y + plan.d - 13, w: 36, d: 8, r: 1 };
    out.push(S(k.slabOf(plaque, 0, 0.7, P, 3, 0.3), { tone: "lo" }));
    out.push(k.faceTextSvg(k.topMatrix([plaque.x + plaque.w / 2, plaque.y + 5.2], 0.7, P, "x"), gravure, { size: 2.6, tone: "mid", anchor: "middle" }));
    out.push(D([at([plaque.x + 2, plaque.y + 4, 0.7]), at([plaque.x + plaque.w - 2, plaque.y + 4, 0.7])], { size: 0.4 }));
    return out.join("");
  };
  /** Tube fin (capillaire, égalisation) : un seul trait le long des points, assez pour 1 à 2 mm à cette échelle. */
  const fil = (points, centre, { tone = "hi", bias = 0, largeur = 1.4 } = {}) =>
    put(centre, `<path class="iso-line" data-tone="${tone}" style="stroke-width:${largeur}" d="${k.pathOf(points.map(at))}"/>`, bias);
  const rendre = (fond, label) => {
    items.sort((a, b) => a.key - b.key);
    const body = [fond, items.map((i) => i.svg).join("")];
    return Object.fromEntries([["clair", "light"], ["sombre", "dark"]].map(([nom, standalone]) =>
      [nom, k.figureSvg({ width: largeur, height: hauteur, label, body, standalone }) + "\n"]));
  };
  return { P, at, put, S, L, D, tube, fil, banc, rendre, items };
}

// ------------------------------------------------------------------ 1. Enquêtes au capillaire
function vignetteCapillaire() {
  const BANC = { x: -112, y: -54, w: 220, d: 96, r: 8 };
  const EVA = { x: 8, y: -44, w: 84, d: 20, r: 1.4 }, EVA_Z = [26, 70];
  const extremes = [...k.boxCorners(BANC, -11, 0), [EVA.x, EVA.y, EVA_Z[1] + 6], [EVA.x + EVA.w + 16, EVA.y, EVA_Z[1] + 4]];
  const A = atelier(extremes);
  const { at, put, S, L, D, tube, fil } = A;
  // évaporateur à ailettes sur deux équerres
  for (const x of [EVA.x + 8, EVA.x + EVA.w - 12]) {
    put([x + 2, EVA.y + 10, 12], S(k.slabOf({ x, y: EVA.y + 4, w: 4, d: 12, r: 0.8 }, 0, EVA_Z[0], P(A), 3, 0.3), { tone: "mid" })
      + D([at([x + 2, EVA.y + 16, 6])], { size: 0.4 }), -4);
  }
  const face = EVA.y + EVA.d;
  const bloc = k.slabOf(EVA, EVA_Z[0], EVA_Z[1] - EVA_Z[0], P(A), 3, 0.6);
  const ailettes = [];
  for (let x = EVA.x + 2.4; x <= EVA.x + EVA.w - 2.4; x += 2.4) ailettes.push(k.segment([x, face, EVA_Z[0] + 1], [x, face, EVA_Z[1] - 1], P(A)));
  const givre = [];
  // givre au début du serpentin seulement : petits cristaux sur les deux premières passes
  for (let i = 0; i < 40; i++) givre.push(at([EVA.x + 3 + ((i * 7.3) % 38), face + 0.3, EVA_Z[0] + 2 + ((i * 4.1) % 20)]));
  put([EVA.x + EVA.w / 2, EVA.y + EVA.d / 2, 48], S(bloc, { tone: "mid" }) + L(ailettes.join(""), { tone: "faint" }) + D(givre, { size: 0.8, tone: "lo" }));
  // serpentin sur la face avant : quatre passes
  const yS = face + 2.2, passes = [32, 43, 54, 65];
  const serp = [];
  passes.forEach((z, i) => { const [a, b] = i % 2 ? [EVA.x + EVA.w - 3, EVA.x + 3] : [EVA.x + 3, EVA.x + EVA.w - 3]; serp.push([a, yS, z], [b, yS, z]); });
  tube(serp, 1.3, { rayon: 3.4, tone: "hi", bias: 1, maxLength: 12 });
  // ventilateur sur le flanc droit (axe x)
  const F = G.frameOf([EVA.x + EVA.w + 1, EVA.y + EVA.d / 2, 48], [1, 0, 0], [0, 1, 0], [0, 0, 1]);
  put([EVA.x + EVA.w + 3, EVA.y + EVA.d / 2, 48], S(G.ringBand(0, 4, 13, 15.4, F, P(A), { steps: 36 }), { tone: "mid" })
    + L(G.spokesOf(F, 2.4, 2.4, 12.4, 4, P(A), { sweep: 0.5 }), { tone: "hi" }) + S(G.disc(1.4, 3.6, 2.6, F, P(A), { steps: 36 }), { tone: "hi" }), 2);
  // filtre déshydrateur sur deux colliers
  const FDS = { y: 18, z: 16, x0: -96, x1: -68, r: 4 };
  const Ff = G.frameAlong([FDS.x0, FDS.y, FDS.z], [1, 0, 0]);
  const Lf = FDS.x1 - FDS.x0;
  for (const x of [FDS.x0 + 6, FDS.x1 - 8]) put([x + 1, FDS.y, 6], S(k.slabOf({ x, y: FDS.y - 2, w: 3, d: 4, r: 0.6 }, 0, FDS.z - FDS.r, P(A), 2), { tone: "lo" }), -1);
  put([FDS.x0 + Lf / 2, FDS.y, FDS.z], S(G.solidOf([[0, 1.3], [1.2, 1.3], [3, FDS.r, 1], [Lf - 3, FDS.r, 1], [Lf - 1.2, 1.3], [Lf, 1.3]], Ff, P(A), LEGER),
    { tone: "hi", inner: L(G.arcOf(Ff, 6, FDS.r, P(A)) + G.arcOf(Ff, Lf - 6, FDS.r, P(A)), { tone: "faint" }) }));
  tube([[-114, FDS.y, FDS.z], [FDS.x0, FDS.y, FDS.z]], 1.5, { rayon: 0 });
  // capillaire : spirale serrée puis montée vers l'entrée du serpentin (le sujet, en ton « lit »)
  const cap = [[FDS.x1, FDS.y, FDS.z]];
  const N = 6 * 14;
  for (let i = 0; i <= N; i++) {
    const a = (i / 14) * Math.PI * 2;
    cap.push([-62 + i * (44 / N), FDS.y + Math.sin(a) * 7, FDS.z + 8 - Math.cos(a) * 7 - 1]);
  }
  cap.push([-10, FDS.y, FDS.z], [-2, FDS.y, FDS.z], [EVA.x - 4, yS, passes[0]], serp[0]);
  const capPts = [...cap.slice(0, -3), ...G.fillet(cap.slice(-4), 4, 7)];
  // la spirale passe devant et derrière son axe : moitié arrière puis moitié avant, chacune à sa profondeur
  fil(capPts.slice(0, N + 2), [-40, FDS.y - 7, FDS.z + 8], { tone: "lit", bias: -0.5 });
  fil(capPts.slice(N + 1), [-6, FDS.y, FDS.z + 20], { tone: "lit", bias: 2 });
  // aspiration isolée vers la droite
  const sortie = serp[serp.length - 1];
  // aspiration : descend le long de l'évaporateur puis part vers le compresseur, au ras du banc
  tube([sortie, [EVA.x - 7, yS, sortie[2]], [EVA.x - 7, yS, 8], [EVA.x - 7, 28, 8], [104, 28, 8]], 2.4,
    { rayon: 6, tone: "mid", maxLength: 30 });
  return A.rendre(A.banc(BANC, "R404A  -18 °C"),
    "Filtre déshydrateur, tube capillaire enroulé en spirale et évaporateur à ailettes givré avec son ventilateur, posés sur un banc.");
}

// ------------------------------------------------------------------ 2. Quiz du technicien
function vignetteQuiz() {
  const BANC = { x: -120, y: -56, w: 240, d: 112, r: 8 };
  const MAN = { x: -62, y: -12, w: 92, d: 14, r: 2 }, MAN_Z = [58, 70];
  const extremes = [...k.boxCorners(BANC, -11, 0), [MAN.x, MAN.y, MAN_Z[1] + 30], [MAN.x + MAN.w, MAN.y, MAN_Z[1] + 30]];
  const A = atelier(extremes);
  const { at, put, S, L, D, tube } = A;
  // potence : pied et bras qui portent le manifold
  put([-16, -40, 30], S(k.slabOf({ x: -30, y: -48, w: 28, d: 16, r: 2 }, 0, 3, P(A), 3, 0.4), { tone: "lo" })
    + S(k.cylinder(-16, -40, 3, 3, MAN_Z[0] - 3, P(A), 24), { tone: "mid" }), -6);
  put([-16, -26, MAN_Z[0] + 2], S(k.slabOf({ x: -19, y: -40, w: 6, d: 30, r: 1 }, MAN_Z[0] - 1, 4, P(A), 2, 0.3), { tone: "mid" }), -5);
  // corps du manifold, vannes à volant moleté de chaque côté
  put([MAN.x + MAN.w / 2, MAN.y + MAN.d / 2, 64], S(k.slabOf(MAN, MAN_Z[0], MAN_Z[1] - MAN_Z[0], P(A), 3, 0.8), { tone: "hi" })
    + D([at([MAN.x + 6, MAN.y + MAN.d, 64]), at([MAN.x + MAN.w - 6, MAN.y + MAN.d, 64])], { size: 0.45 }));
  for (const [x, sens] of [[MAN.x, -1], [MAN.x + MAN.w, 1]]) {
    const Fv = G.frameAlong([x, MAN.y + MAN.d / 2, 64], [sens, 0, 0]);
    put([x + sens * 6, MAN.y + MAN.d / 2, 64], S(G.disc(0, 3, 2.2, Fv, P(A), { steps: 36 }), { tone: "mid" })
      + S(G.disc(3, 9, 6.5, Fv, P(A), { steps: 36 }), { tone: "mid", inner: L(G.ribsOf(Fv, 3.4, 8.6, 6.5, 22, P(A), { seams: true }), { tone: "lo" }) }), sens);
  }
  // deux manomètres : BP et HP, cadrans gradués, aiguilles
  for (const [x, code, angle] of [[MAN.x + 24, "BP", 0.9], [MAN.x + 68, "HP", -0.4]]) {
    const y = MAN.y + MAN.d / 2, z = MAN_Z[1] + 17;
    put([x, y, MAN_Z[1] + 4], S(k.cylinder(x, y, 2.2, MAN_Z[1], 5, P(A), 16), { tone: "mid" }), 1);
    const Fm = G.frameOf([x, y - 3, z], [0, 1, 0], [1, 0, 0], [0, 0, 1]);
    const ticks = G.spokesOf(Fm, 4.05, 9.6, 11, 25, P(A), { from: Math.PI / 2 - 2.3, to: Math.PI / 2 + 2.3 });
    const pointe = [x + Math.sin(angle) * 9, y + 1.1, z + Math.cos(angle) * 9];
    put([x, y, z], S(G.disc(0, 4, 12.6, Fm, P(A), { steps: 36 }), { tone: "hi" }) + L(G.circleOf(Fm, 4.05, 11.4, P(A)), { tone: "lo" }) + L(ticks, { tone: "mid" })
      + L(k.segment([x, y + 1.1, z], pointe, P(A)), { tone: "hi", free: "end" }) + D([at([x, y + 1.15, z])], { size: 0.7, tone: "hi" })
      + k.faceTextSvg(k.sideMatrix([x - 2.4, y + 1.05, z - 5], z - 5, P(A), "left"), code, { size: 2.6, tone: "lo" }), 2);
  }
  // trois flexibles qui descendent au banc et finissent sur leur raccord
  [[MAN.x + 22, -50], [MAN.x + 46, -26], [MAN.x + 70, -4]].forEach(([x, xb], i) => {
    const y = MAN.y + MAN.d / 2;
    put([x, y, MAN_Z[0] - 2], S(k.cylinder(x, y, 2, MAN_Z[0] - 4, 4, P(A), 16), { tone: "mid" }), 1);
    const fin = [xb, 34 + i * 4, 3];
    tube([[x, y, MAN_Z[0] - 4], [x, y, 30], [x, 26 + i * 4, 14], [xb, 34 + i * 4, 14], fin], 1.7, { rayon: 8, tone: i === 1 ? "mid" : "hi", bias: 0.5 });
    put(fin, S(k.cylinder(fin[0], fin[1], 2.6, 0, 3, P(A), 16), { tone: "mid" }), 1);
  });
  // multimètre posé à plat : afficheur et commutateur rotatif
  const MUL = { x: 52, y: -30, w: 40, d: 62, r: 4 };
  put([MUL.x + MUL.w / 2, MUL.y + MUL.d / 2, 4], S(k.slabOf(MUL, 0, 7, P(A), 4, 1), { tone: "mid" })
    + S(k.slabOf({ x: MUL.x + 6, y: MUL.y + 6, w: MUL.w - 12, d: 18, r: 1.4 }, 7, 0.6, P(A), 3, 0.2), { tone: "lo", flat: true })
    + k.faceTextSvg(k.topMatrix([MUL.x + MUL.w / 2, MUL.y + 17], 7.6, P(A), "x"), "230.4", { size: 7, tone: "hi", anchor: "middle" })
    + S(k.cylinder(MUL.x + MUL.w / 2, MUL.y + 42, 9, 7, 3, P(A), 40, 0.5), { tone: "hi", inner: L(k.knurl(MUL.x + MUL.w / 2, MUL.y + 42, 9, 7.4, 9.6, 40, P(A)), { tone: "lo" }) })
    + L(k.segment([MUL.x + MUL.w / 2, MUL.y + 42, 10.1], [MUL.x + MUL.w / 2 + 6, MUL.y + 38, 10.1], P(A)), { tone: "mid", free: "end" })
    + D(k.corners({ x: MUL.x, y: MUL.y + 30, w: MUL.w, d: 28 }, 4).map(([x, y]) => at([x, y, 7])), { size: 0.7, tone: "mid" }), 2);
  return A.rendre(A.banc(BANC, "TROUSSE"),
    "Trousse du technicien sur un banc : manifold à deux manomètres BP et HP avec ses trois flexibles, et multimètre posé à plat.");
}

// ------------------------------------------------------------------ 3. Fluides, huiles et moteurs
function vignetteFluides() {
  const BANC = { x: -106, y: -50, w: 212, d: 100, r: 8 };
  const B = { c: [-56, -6], r: 22 };
  const extremes = [...k.boxCorners(BANC, -11, 0), [B.c[0], B.c[1], 96]];
  const A = atelier(extremes);
  const { at, put, S, L, D } = A;
  // bouteille de fluide : fût à deux viroles, épaulement, collerette ajourée, robinet à volant
  const Fb = G.frameAlong([B.c[0], B.c[1], 0], [0, 0, 1]);
  put([B.c[0], B.c[1], 34], S(G.solidOf([[0, B.r - 3], [2, B.r, 1], [58, B.r, 1], [66, B.r - 5, 1], [72, 7, 1], [74, 7]], Fb, P(A), LEGER),
    { tone: "hi", inner: L(G.arcOf(Fb, 6, B.r, P(A)) + G.arcOf(Fb, 52, B.r, P(A)), { tone: "lo" }) }));
  put([B.c[0], B.c[1], 30], k.faceTextSvg(k.sideMatrix([B.c[0] - 4, B.c[1] + B.r * 0.8, 30], 30, P(A), "left"), "R404A", { size: 5, tone: "mid" }), 2);
  put([B.c[0], B.c[1], 80], S(G.ringBand(70, 88, 12, 14.5, Fb, P(A), { steps: 36 }), { tone: "mid" }), 1);
  put([B.c[0], B.c[1], 78], S(G.disc(74, 79, 3.2, Fb, P(A), { steps: 24 }), { tone: "mid" }), 0.5);
  put([B.c[0], B.c[1], 82], S(G.disc(79, 82, 7, Fb, P(A), { steps: 36 }), { tone: "lit", inner: L(G.ribsOf(Fb, 79.3, 81.7, 7, 18, P(A), { seams: true }), { tone: "lo" }) }), 1.5);
  // compresseur hermétique sur sa platine à quatre silentblocs, boîte à bornes C R S
  const C = { c: [30, -12], r: 19 };
  const pl = { x: C.c[0] - 26, y: C.c[1] - 26, w: 52, d: 52, r: 3 };
  put([C.c[0], C.c[1], 1], S(k.slabOf(pl, 0, 3, P(A), 3, 0.5), { tone: "mid" }), -30);
  for (const [x, y] of k.corners(pl, 6)) put([x, y, 4], S(k.cylinder(x, y, 3.2, 3, 2.4, P(A), 16), { tone: "lo" }) + D([at([x, y, 5.4])], { size: 0.45 }), -20);
  const Fc = G.frameAlong([C.c[0], C.c[1], 5], [0, 0, 1]);
  put([C.c[0], C.c[1], 22], S(G.solidOf([[0, C.r], [26, C.r, 1], [30, C.r - 2, 1], [35, C.r - 7, 1], [38, C.r - 13, 1], [39.4, 0, 1]], Fc, P(A), LEGER),
    { tone: "hi", inner: L(G.arcOf(Fc, 7, C.r, P(A)), { tone: "lo" }) }));
  const bornes = { x: C.c[0] + C.r - 4, y: C.c[1] - 8, w: 9, d: 16, r: 1.4 };
  put([bornes.x + 9, C.c[1], 20], S(k.slabOf(bornes, 13, 13, P(A), 3, 0.4), { tone: "mid" })
    + D([0, 1, 2].map((i) => at([bornes.x + 9, C.c[1] - 5 + i * 5, 22])), { size: 0.7, tone: "hi" })
    + [["C", 0], ["R", 1], ["S", 2]].map(([t, i]) => k.faceTextSvg(k.sideMatrix([bornes.x + 9, C.c[1] - 6 + i * 5, 17], 17, P(A), "right"), t, { size: 2.4, tone: "lo" })).join(""), 1);
  // tubes d'aspiration et de refoulement qui sortent du dôme
  const Fa = G.frameAlong([C.c[0] - 6, C.c[1] + C.r - 1, 30], [0, 1, 0]);
  put([C.c[0] - 6, C.c[1] + C.r + 3, 30], S(G.disc(0, 7, 2.4, Fa, P(A), { steps: 20 }), { tone: "mid" }), 1);
  // bidon d'huile POE à bec verseur, à droite sur le banc
  const H = { c: [-12, 30], r: 9 };
  const Fh = G.frameAlong([H.c[0], H.c[1], 0], [0, 0, 1]);
  put([H.c[0], H.c[1], 12], S(G.solidOf([[0, H.r], [20, H.r, 1], [23, H.r - 3, 1], [24, 2.6], [29, 2]], Fh, P(A), LEGER), { tone: "mid" }));
  put([H.c[0], H.c[1], 12], k.faceTextSvg(k.sideMatrix([H.c[0] - 3, H.c[1] + H.r * 0.8, 12], 12, P(A), "left"), "POE", { size: 3, tone: "lo" }), 2);
  put([H.c[0], H.c[1], 30], S(G.disc(29, 31, 2.6, Fh, P(A), { steps: 20 }), { tone: "lo" }), 0.5);
  return A.rendre(A.banc(BANC, "1 CV = 736 W"),
    "Bouteille de fluide R404A à robinet, compresseur hermétique avec ses bornes C, R et S, et bidon d'huile POE, posés sur un banc.");
}

// ------------------------------------------------------------------ 4. Détendeur thermostatique à égalisation externe
function vignetteDetendeur() {
  const BANC = { x: -106, y: -50, w: 212, d: 100, r: 8 };
  const EVA = { x: -10, y: -40, w: 70, d: 18, r: 1.2 }, EVA_Z = [10, 56];
  const extremes = [...k.boxCorners(BANC, -11, 0), [EVA.x, EVA.y, EVA_Z[1] + 4], [-70, 0, 70]];
  const A = atelier(extremes);
  const { at, put, S, L, D, tube, fil } = A;
  // évaporateur à ailettes au fond du banc
  const face = EVA.y + EVA.d;
  const ailettes = [];
  for (let x = EVA.x + 2.4; x <= EVA.x + EVA.w - 2.4; x += 2.4) ailettes.push(k.segment([x, face, EVA_Z[0] + 1], [x, face, EVA_Z[1] - 1], P(A)));
  for (const x of [EVA.x + 6, EVA.x + EVA.w - 10]) put([x + 2, EVA.y + 9, 5], S(k.slabOf({ x, y: EVA.y + 3, w: 4, d: 12, r: 0.6 }, 0, EVA_Z[0], P(A), 2), { tone: "lo" }), -3);
  put([EVA.x + EVA.w / 2, EVA.y + EVA.d / 2, 33], S(k.slabOf(EVA, EVA_Z[0], EVA_Z[1] - EVA_Z[0], P(A), 3, 0.6), { tone: "mid" }) + L(ailettes.join(""), { tone: "faint" }), -2);
  // détendeur devant l'évaporateur, à gauche : corps, tête thermostatique, vis de réglage sous capuchon
  const DT = { c: [-62, 4], z: 34 };
  const [dx, dy] = DT.c;
  put([dx, dy, DT.z], S(k.slabOf({ x: dx - 8, y: dy - 8, w: 16, d: 16, r: 2 }, DT.z - 9, 18, P(A), 3, 0.6), { tone: "hi" })
    + D([at([dx + 8, dy - 5, DT.z + 6]), at([dx + 8, dy + 5, DT.z + 6])], { size: 0.45 }));
  const Ft = G.frameAlong([dx, dy, DT.z + 9], [0, 0, 1]);
  put([dx, dy, DT.z + 14], S(G.solidOf([[0, 4], [2, 4], [3, 14, 1], [6, 14, 1], [8, 12, 1], [10, 0, 1]], Ft, P(A), LEGER),
    { tone: "hi", inner: L(G.arcOf(Ft, 4.5, 14, P(A)), { tone: "lo" }) }), 1);
  const Fv = G.frameAlong([dx, dy, DT.z - 9], [0, 0, -1]);
  put([dx, dy, DT.z - 14], S(G.disc(0, 8, 5, Fv, P(A), { steps: 24 }), { tone: "mid", inner: L(G.ribsOf(Fv, 0.6, 7.4, 5, 16, P(A), { seams: true }), { tone: "lo" }) }), -1);
  put([dx, dy, 8], S(k.slabOf({ x: dx - 3, y: dy - 3, w: 6, d: 6, r: 1 }, 0, DT.z - 30, P(A), 2), { tone: "lo" }), -2);
  // liquide : arrive de la gauche ; sortie : monte vers l'entrée de l'évaporateur
  tube([[-104, dy, DT.z], [dx - 8, dy, DT.z]], 1.6, { rayon: 0, maxLength: 40 });
  tube([[dx + 8, dy, DT.z], [EVA.x - 6, dy, DT.z], [EVA.x - 6, face + 2, DT.z], [EVA.x + 2, face + 2, DT.z]], 1.6, { rayon: 5, maxLength: 20 });
  // aspiration : sort à droite de l'évaporateur et vient vers l'avant, au ras du banc
  const yA = 26, zA = 10;
  tube([[EVA.x + EVA.w - 2, face + 2, 46], [EVA.x + EVA.w + 8, face + 2, 46], [EVA.x + EVA.w + 8, face + 2, zA], [EVA.x + EVA.w + 8, yA, zA], [-30, yA, zA]], 3, { rayon: 7, tone: "mid", maxLength: 24 });
  // bulbe couché sur l'aspiration, tenu par deux colliers (le sujet, en ton « lit »)
  const XB = 50, XE = 14;
  const Fbu = G.frameAlong([XB + 10, yA, zA + 5.6], [-1, 0, 0]);
  put([XB, yA, zA + 6], S(G.solidOf([[0, 0.8], [1, 2.6, 1], [19, 2.6, 1], [20, 0.8]], Fbu, P(A), LEGER), { tone: "lit" }), 2);
  for (const x of [XB + 6, XB - 6]) {
    const Fcol = G.frameAlong([x + 1, yA, zA], [-1, 0, 0]);
    put([x, yA, zA + 4], S(G.ringBand(0, 2, 3, 3.8, Fcol, P(A), { steps: 24 }), { tone: "hi" }) + D([at([x, yA + 3.8, zA + 3])], { size: 0.45 }), 2.5);
  }
  // tube capillaire du bulbe à la tête, en boucle au-dessus de l'aspiration
  fil(G.fillet([[XB - 10, yA, zA + 5.6], [XB - 16, yA, zA + 14], [XB - 16, yA, 56], [dx, yA, 56], [dx, dy, 56], [dx, dy, DT.z + 18]], 6, 7), [dx + 20, yA, 50], { tone: "hi", bias: 6 });
  // égalisation externe : piquage sur l'aspiration en aval du bulbe, retour au corps du détendeur
  put([XE, yA, zA + 3.4], S(k.cylinder(XE, yA, 1.6, zA + 2.6, 2.6, P(A), 16), { tone: "mid" }), 3);
  fil(G.fillet([[XE, yA, zA + 5], [XE, yA, 24], [dx + 14, yA, 24], [dx + 14, dy, 24], [dx + 14, dy, DT.z - 4], [dx + 8, dy, DT.z - 4]], 5, 7), [dx + 20, yA, 24], { tone: "mid", largeur: 1.8, bias: 5 });
  return A.rendre(A.banc(BANC, "TX  ÉGAL. EXT."),
    "Détendeur thermostatique à égalisation externe : tête et vis de réglage, bulbe fixé par deux colliers sur la ligne d'aspiration, tube capillaire du bulbe, et ligne d'égalisation piquée après le bulbe.");
}

function P(A) { return A.P; }

export const VIGNETTES = { capillaire: vignetteCapillaire, quiz: vignetteQuiz, fluides: vignetteFluides, detendeur: vignetteDetendeur };

const ici = dirname(fileURLToPath(import.meta.url));
const dossier = join(ici, "../enquetes/static/enquetes/vignettes");
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const verifier = process.argv.includes("--verifier");
  let perimes = 0;
  if (!verifier) mkdirSync(dossier, { recursive: true });
  for (const [nom, f] of Object.entries(VIGNETTES)) for (const [theme, contenu] of Object.entries(f())) {
    const chemin = join(dossier, `${nom}-${theme}.svg`);
    if (verifier) {
      const lf = (t) => t.replace(/\r\n/g, "\n").trimEnd();
      if (!existsSync(chemin) || lf(readFileSync(chemin, "utf8")) !== lf(contenu)) { console.error(`périmé : ${chemin}`); perimes++; }
    } else writeFileSync(chemin, contenu);
  }
  if (perimes) process.exit(1);
  console.log(verifier ? "vignettes à jour" : "vignettes exportées");
}
