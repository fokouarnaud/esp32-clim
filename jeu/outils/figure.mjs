// Figure isométrique de l'armoire négative à capillaire (US-H3.4), construite avec le kit anatomy
// (vendor/anatomy, licence MIT). Exécuté à la construction : renvoie le SVG statique et la
// géométrie dont la page a besoin pour animer (flux, front d'évaporation, ventilateurs).
// Chaque pièce appartient à un organe (data-organe = code PRD-8.4) ; les états (teinte, givre,
// huile, porte, sonde) sont appliqués par la page via des attributs, sans reconstruire le SVG.
import * as k from "../vendor/anatomy/iso-kit.mjs";
import * as G from "../vendor/anatomy/lathe.mjs";
import { tubePieces, tubeSvg } from "../vendor/anatomy/tube.mjs";

const LARGEUR = 760;
const HAUTEUR = 520;

// ---------------------------------------------------------------- monde (1 unité ≈ 1 px)
const SOCLE = { x: -160, y: -82, w: 320, d: 164, r: 10 };
const SOCLE_H = 10;
const PIED_H = 6;

const CMP = { c: [-98, 20], r: 21, z0: 9, h: 34 };          // compresseur hermétique
const PLATINE = { x: -128, y: -10, w: 60, d: 60, r: 4 };     // platine du compresseur
const CDS = { x: -142, y: -64, w: 92, d: 8, r: 1.5 };        // condenseur à fils
const CDS_Z = [10, 82];
const VCD = { c: [-96, -52, 46], r: 21 };                    // ventilateur condenseur (axe +y)
const FDS = { y: -44, z: 16, x0: -30, x1: -6, r: 3.6 };      // filtre déshydrateur (axe x)
const ENC = { x: 40, y: -70, w: 110, d: 140, r: 2 };         // enceinte (plancher)
const PAROI = { x: 40, y: -70, w: 110, d: 7, r: 1 };         // paroi du fond
const PAROI_H = 118;
const EVA = { x: 64, y: -60, w: 66, d: 20, r: 1.5 };         // évaporateur à ailettes
const EVA_Z = [64, 92];
const PASSES = [68, 75, 82, 89];                             // passes du serpentin (z)
const VEV = { c: [135, -50, 78], r: 10 };                    // ventilateur évaporateur (axe +x)
const PORTE = { x: 44, y: 62, w: 100, d: 6, r: 1.5 };        // porte de l'enceinte
const PORTE_H = 62;
const MANIF = { x: -66, y: 50, w: 58, d: 12, r: 2 };         // manifold sur pupitre
const GAUGES = [{ c: [-52, 62, 40], code: "HP" }, { c: [-22, 62, 40], code: "BP" }];

const extremes = [
  ...k.boxCorners(SOCLE, -SOCLE_H - PIED_H, 0),
  [PAROI.x, PAROI.y, PAROI_H + 8],
  [PAROI.x + PAROI.w, PAROI.y, PAROI_H + 8],
  [CDS.x, CDS.y, CDS_Z[1] + 16],
];
const P = k.fitProjection(extremes, LARGEUR, HAUTEUR, { pad: 26, azimuth: 40 });
const V = G.viewOf(P);
const at = (p) => k.iso(p, P);
const prof = (p) => G.dot3(p, V);

// ---------------------------------------------------------------- liste peinte par profondeur
const items = [];
/** Ajoute un élément à peindre. `organe` : code PRD-8.4 ; `centre` : point 3D qui fixe l'ordre. */
const put = (organe, centre, svg, bias = 0) => items.push({ organe, key: prof(centre) + bias, svg });
const S = (paths, style = {}) => k.solidSvg(paths, style);
const L = (d, style = {}) => k.lineSvg(d, style);
const D = (pts, style = {}) => k.dotsSvg(pts, style);
/** Calque de teinte thermique posé sur la silhouette d'une pièce (couleur réglée par la page). */
const teinte = (paths) => `<path class="jeu-teinte" d="${paths.fill}"/>`;

/** Hélice en NB_VUES vues décalées d'une fraction de pale : la page fait défiler les vues. */
const NB_VUES = 6;
function helice(code, pales, nbPales) {
  const vues = [];
  for (let i = 0; i < NB_VUES; i++) {
    const d = pales((i / NB_VUES) * ((2 * Math.PI) / nbPales));
    vues.push(`<g data-vue="${i}"${i ? " hidden" : ""}>${L(d, { tone: "hi" })}</g>`);
  }
  return `<g data-ventilateur="${code}">${vues.join("")}</g>`;
}

// ------------------------------------------------------------------------------ socle
function socle() {
  const out = [`<path class="iso-halo" d="${k.haloOf(SOCLE, -SOCLE_H - PIED_H, SOCLE_H, P)}"/>`];
  for (const [x, y] of k.corners(SOCLE, 22).sort((a, b) => prof([...a, 0]) - prof([...b, 0]))) {
    out.push(S(k.cylinder(x, y, 8, -SOCLE_H - PIED_H, 2, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 6, -SOCLE_H - PIED_H + 2, PIED_H - 2, P, 28), { tone: "mid" }));
  }
  out.push(S(k.slabOf(SOCLE, -SOCLE_H, SOCLE_H, P, 8, 1.4), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(SOCLE, 5), 0, P), { tone: "lo" }));
  const vis = k.corners(SOCLE, 11);
  out.push(L(vis.map(([x, y]) => k.ring(x, y, 2.4, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(vis.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  // réglette graduée le long du bord avant
  const regle = { x: -150, y: SOCLE.y + SOCLE.d - 13, w: 150, d: 6, r: 1 };
  out.push(S(k.slabOf(regle, 0, 0.6, P, 3), { tone: "lo", crease: "none" }));
  const t = k.topTicks(regle.x + 4, regle.x + regle.w - 4, 5, 5, regle.y + 0.6, 0.6, [1.8, 3.4], P);
  out.push(L(t.minor, { tone: "lo" }), L(t.major, { tone: "mid" }));
  // plaque signalétique gravée
  const plaque = { x: 100, y: SOCLE.y + SOCLE.d - 16, w: 46, d: 10, r: 1.2 };
  out.push(S(k.slabOf(plaque, 0, 0.8, P, 3, 0.3), { tone: "lo" }));
  out.push(k.faceTextSvg(k.topMatrix([plaque.x + plaque.w / 2, plaque.y + 6.4], 0.8, P, "x"), "R404A  MR22T", { size: 3, tone: "mid", anchor: "middle" }));
  out.push(D([at([plaque.x + 2.4, plaque.y + 5, 0.8]), at([plaque.x + plaque.w - 2.4, plaque.y + 5, 0.8])], { size: 0.45 }));
  return out.join("");
}

// ------------------------------------------------------------------------------ compresseur
function compresseur() {
  const [cx, cy] = CMP.c;
  put("CMP", [cx, cy, 2], S(k.slabOf(PLATINE, 0, 4, P, 4, 0.6), { tone: "mid" }), -2);
  for (const [x, y] of k.corners(PLATINE, 8)) {
    put("CMP", [x, y, 5], S(k.cylinder(x, y, 4.2, 4, 3, P, 20), { tone: "lo" }) + D([at([x, y, 7])], { size: 0.5 }), -1);
  }
  const corps = k.cylinder(cx, cy, CMP.r, CMP.z0, CMP.h, P, 72, 0.8);
  const F = G.frameAlong([cx, cy, CMP.z0 + CMP.h], [0, 0, 1]);
  const dome = G.solidOf([[0, CMP.r], [4, CMP.r - 1.2, 1], [8, CMP.r - 4.5, 1], [11, CMP.r - 10, 1], [12.6, 0, 1]], F, P);
  const svg = S(corps, { tone: "hi" }) + teinte(corps)
    + L(k.sideArc(cx, cy, CMP.r, CMP.z0 + 8, P, 48), { tone: "faint" })
    + S(dome, { tone: "hi" }) + teinte(dome);
  put("CMP", [cx, cy, CMP.z0 + 20], svg);
  // boîte à bornes sur la face avant (+x)
  const bornes = { x: cx + CMP.r - 3, y: cy - 7, w: 9, d: 14, r: 1.5 };
  put("CMP", [bornes.x + 9, cy, 26], S(k.slabOf(bornes, 18, 15, P, 3, 0.4), { tone: "mid" })
    + D([at([bornes.x + 9, cy - 4, 30]), at([bornes.x + 9, cy + 4, 30])], { size: 0.45 }), 0.5);
  // étiquette du compresseur
  put("CMP", [cx, cy + CMP.r, 30], k.faceTextSvg(k.sideMatrix([cx - 6, cy + CMP.r * 0.72, 30], 30, P, "left"), "MR22T", { size: 3, tone: "lo" }), 0.6);
}

// ------------------------------------------------------------------------------ condenseur + ventilateur
function condenseur() {
  // pieds supports
  for (const x of [CDS.x + 6, CDS.x + CDS.w - 10]) {
    put("CDS", [x + 2, CDS.y + 4, 4], S(k.slabOf({ x, y: CDS.y - 2, w: 4, d: 12, r: 1 }, 0, CDS_Z[0], P, 3, 0.4), { tone: "mid" }));
  }
  const panneau = k.slabOf(CDS, CDS_Z[0], CDS_Z[1] - CDS_Z[0], P, 3, 0.6);
  const face = CDS.y + CDS.d;
  // fils du condenseur (verticaux) et passes du serpentin (horizontales) sur la face visible
  const fils = [];
  for (let x = CDS.x + 4; x <= CDS.x + CDS.w - 4; x += 3) fils.push(k.segment([x, face, CDS_Z[0] + 2], [x, face, CDS_Z[1] - 2], P));
  const passes = [];
  for (let z = CDS_Z[0] + 6; z <= CDS_Z[1] - 4; z += 8) passes.push(k.segment([CDS.x + 2, face, z], [CDS.x + CDS.w - 2, face, z], P));
  const encrasse = [];
  for (let i = 0; i < 26; i++) {
    const x = CDS.x + 6 + ((i * 37) % (CDS.w - 12));
    const z = CDS_Z[0] + 6 + ((i * 23) % (CDS_Z[1] - CDS_Z[0] - 12));
    encrasse.push(k.segment([x, face + 0.2, z], [x + 5, face + 0.2, z + 3], P));
  }
  put("CDS", [CDS.x + CDS.w / 2, CDS.y, 46], S(panneau, { tone: "mid", inner: L(passes.join(""), { tone: "lo" }) })
    + L(fils.join(""), { tone: "faint" }) + teinte(panneau)
    + `<g class="jeu-encrasse">${L(encrasse.join(""), { tone: "mid" })}</g>`);
  // carénage et hélice du ventilateur condenseur (axe +y)
  const [vx, vy, vz] = VCD.c;
  const F = G.frameOf([vx, vy, vz], [0, 1, 0], [1, 0, 0], [0, 0, 1]);
  const anneau = G.ringBand(0, 3, VCD.r - 2.4, VCD.r + 1.6, F, P);
  const moyeu = G.disc(-1, 4.4, 4, F, P);
  put("VCD", [vx, vy + 2, vz], S(anneau, { tone: "mid" }) + teinte(anneau)
    + helice("VCD", (phase) => G.spokesOf(F, 1.4, 4.6, VCD.r - 3, 5, P, { sweep: 0.5, phase }), 5)
    + S(moyeu, { tone: "hi" }) + D([at([vx, vy + 4.4, vz])], { size: 0.6 }), 1);
  // pattes du carénage
  for (const z of [vz - VCD.r - 0.5, vz + VCD.r + 0.5]) {
    put("VCD", [vx, vy - 2, z], S(k.slabOf({ x: vx - 2, y: CDS.y + CDS.d, w: 4, d: 6, r: 0.8 }, z - 1, 2, P, 2), { tone: "mid" }), 0.5);
  }
}

// ------------------------------------------------------------------------------ filtre déshydrateur
function filtre() {
  const F = G.frameAlong([FDS.x0, FDS.y, FDS.z], [1, 0, 0]);
  const L1 = FDS.x1 - FDS.x0;
  const corps = G.solidOf([[0, 1.4], [1.2, 1.4], [3, FDS.r, 1], [L1 - 3, FDS.r, 1], [L1 - 1.2, 1.4], [L1, 1.4]], F, P);
  put("FDS", [(FDS.x0 + FDS.x1) / 2, FDS.y, FDS.z], S(corps, { tone: "hi", inner: L(G.arcOf(F, 6, FDS.r, P) + G.arcOf(F, L1 - 6, FDS.r, P), { tone: "faint" }) })
    + teinte(corps)
    + `<g class="jeu-givre" data-organe-givre="FDS">${D(G.dotsOf(F, L1 / 2, FDS.r + 0.6, 22, P, { fade: [0.04, 0.42] }), { size: 0.7, tone: "hi" })}${L(G.ribsOf(F, 4, L1 - 4, FDS.r + 0.4, 9, P), { tone: "hi" })}</g>`);
  // collier support
  put("FDS", [FDS.x0 + 12, FDS.y, FDS.z - 6], S(k.slabOf({ x: FDS.x0 + 10, y: FDS.y - 2, w: 4, d: 4, r: 0.8 }, 0, FDS.z - FDS.r, P, 2), { tone: "lo" }), -0.5);
}

// ------------------------------------------------------------------------------ enceinte, évaporateur, résistance, porte
const SERPENTIN = (() => {
  // passes du serpentin devant les ailettes, de l'entrée (passe basse, côté gauche) à la sortie
  const y = EVA.y + EVA.d + 2.4;
  const pts = [];
  PASSES.forEach((z, i) => {
    const gauche = EVA.x + 3, droite = EVA.x + EVA.w - 3;
    const [a, b] = i % 2 === 0 ? [gauche, droite] : [droite, gauche];
    pts.push([a, y, z], [b, y, z]);
  });
  return G.fillet(pts, 3.2, 7);
})();

function enceinte() {
  put("PORTE", [ENC.x + ENC.w / 2, 0, -20], S(k.slabOf(ENC, 0, 6, P, 3, 0.6), { tone: "lo" })
    + L(k.planOutline(k.insetPlan(ENC, 6), 6, P), { tone: "faint" }), -40);
  const paroi = k.slabOf(PAROI, 6, PAROI_H - 6, P, 3, 0.8);
  put("PORTE", [ENC.x + ENC.w / 2, PAROI.y, 60], S(paroi, { tone: "lo" })
    + L(k.sideSeam(PAROI, 40, P, 3), { tone: "faint" }), -30);
  // supports de l'évaporateur fixés à la paroi
  for (const x of [EVA.x + 6, EVA.x + EVA.w - 10]) {
    put("EVA", [x, EVA.y - 2, EVA_Z[1] + 2], S(k.slabOf({ x, y: PAROI.y + PAROI.d, w: 4, d: EVA.y - PAROI.y - PAROI.d + 4, r: 0.6 }, EVA_Z[1], 3, P, 2), { tone: "mid" })
      + D([at([x + 2, PAROI.y + PAROI.d + 1.5, EVA_Z[1] + 3])], { size: 0.45 }), -2);
  }
  const bloc = k.slabOf(EVA, EVA_Z[0], EVA_Z[1] - EVA_Z[0], P, 3, 0.6);
  const face = EVA.y + EVA.d;
  const ailettes = [];
  for (let x = EVA.x + 2.5; x <= EVA.x + EVA.w - 2.5; x += 2.2) ailettes.push(k.segment([x, face, EVA_Z[0] + 1], [x, face, EVA_Z[1] - 1], P));
  const givreBloc = [];
  for (let i = 0; i < 70; i++) {
    const x = EVA.x + 2 + ((i * 29) % (EVA.w - 4)), z = EVA_Z[0] + 1.5 + ((i * 13) % (EVA_Z[1] - EVA_Z[0] - 3));
    givreBloc.push(at([x, face + 0.3, z]));
  }
  // givre de la première passe seulement (entrée du capillaire, en bas à gauche) : F1, F6
  const givreDebut = [];
  for (let i = 0; i < 26; i++) {
    givreDebut.push(at([EVA.x + 2 + ((i * 11) % 24), face + 0.3, EVA_Z[0] + 1.2 + ((i * 7) % 6)]));
  }
  put("EVA", [EVA.x + EVA.w / 2, EVA.y + EVA.d / 2, 78], S(bloc, { tone: "mid" }) + L(ailettes.join(""), { tone: "faint" }) + teinte(bloc)
    + `<g class="jeu-givre" data-organe-givre="EVA"><g class="jeu-givre-debut">${D(givreDebut, { size: 1.1, tone: "hi" })}</g><g class="jeu-givre-reste">${D(givreBloc, { size: 1.1, tone: "hi" })}</g></g>`);
  // serpentin : tube + calques animés (liquide qui bout, puis vapeur sèche) le long de la même ligne
  const centre = SERPENTIN.map((p) => at(p));
  const dCentre = "M" + centre.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L");
  for (const piece of tubePieces(SERPENTIN, 1.3, P, { maxLength: 400 })) {
    put("EVA", [EVA.x + EVA.w / 2, face + 3, 78], tubeSvg(piece, { tone: "hi" }) + flux(piece, "evaporation").replace('class="jeu-flux"', 'class="jeu-flux jeu-flux-serpentin"') + '<path class="jeu-flux jeu-flux-surchauffe" data-phase="vapeur-froide" d=""/>', 1);
  }
  put("EVA", [EVA.x + EVA.w / 2, face + 4, 78],
    `<path class="jeu-serpentin-givre" pathLength="1" d="${dCentre}"/><path class="jeu-front" pathLength="1" d="${dCentre}"/>`, 1.2);
  // ventilateur évaporateur (axe +x) sur son carénage
  const [vx, vy, vz] = VEV.c;
  const F = G.frameOf([vx - 5, vy, vz], [1, 0, 0], [0, 1, 0], [0, 0, 1]);
  const car = G.ringBand(0, 4, VEV.r - 1.6, VEV.r + 1.4, F, P);
  put("VEV", [vx, vy, vz], S(car, { tone: "mid" }) + teinte(car)
    + helice("VEV", (phase) => G.spokesOf(F, 2.5, 2.6, VEV.r - 2, 4, P, { sweep: 0.5, phase }), 4)
    + S(G.disc(1.5, 3.4, 2.4, F, P), { tone: "hi" }), 2);
  // résistance de dégivrage sous l'évaporateur
  const rd = [[EVA.x + 2, EVA.y + EVA.d / 2, EVA_Z[0] - 3], [EVA.x + EVA.w - 2, EVA.y + EVA.d / 2, EVA_Z[0] - 3]];
  for (const piece of tubePieces(rd, 1.1, P, { maxLength: 400 })) put("RES_DEG", [EVA.x + EVA.w / 2, EVA.y + EVA.d / 2, EVA_Z[0] - 3], tubeSvg(piece, { tone: "mid" }), -1);
  const boitier = { x: EVA.x + EVA.w - 1, y: EVA.y + EVA.d / 2 - 3, w: 6, d: 6, r: 1 };
  put("RES_DEG", [boitier.x + 3, boitier.y + 3, EVA_Z[0] - 5], S(k.slabOf(boitier, EVA_Z[0] - 8, 7, P, 2, 0.3), { tone: "mid" }), -0.5);
  // porte (avant de l'enceinte) avec joint et poignée ; décalée vers l'avant quand elle est ouverte
  const porte = k.slabOf(PORTE, 6, PORTE_H, P, 3, 0.8);
  const poignee = { x: PORTE.x + PORTE.w - 14, y: PORTE.y + PORTE.d, w: 8, d: 2.4, r: 1 };
  put("PORTE", [PORTE.x + PORTE.w / 2, PORTE.y + 3, 30], `<g data-porte>${S(porte, { tone: "mid", inner: L(k.sideSeam(k.insetPlan(PORTE, -0.01), 12, P, 3), { tone: "faint" }) })}`
    + teinte(porte)
    + L(k.planOutline(k.insetPlan(PORTE, 2), 6 + PORTE_H, P, 3), { tone: "lo" })
    + S(k.slabOf(poignee, 34, 3, P, 2, 0.3), { tone: "hi" })
    + k.faceTextSvg(k.sideMatrix([PORTE.x + 14, PORTE.y + PORTE.d, 54], 54, P, "left"), "-18 °C", { size: 3.4, tone: "lo" })
    + `</g>`, 6);
}

// ------------------------------------------------------------------------------ tuyauteries
/** Pointillés de circulation le long de l'axe d'un morceau de tube (animés par la feuille de style). */
// phase : vapeur-chaude (refoulement), liquide (condenseur → filtre), detente (capillaire),
// evaporation (serpentin), vapeur-froide (aspiration). Le tracé suit le sens de circulation.
const flux = (piece, phase) => `<path class="jeu-flux" data-phase="${phase}" d="M${piece.points.map((p) => at(p).map((v) => v.toFixed(1)).join(" ")).join("L")}"/>`;
function route(organe, points, r, opts = {}) {
  const pts = G.fillet(points, opts.rayon ?? 7, 7, { P, tube: r });
  for (const piece of tubePieces(pts, r, P, { maxLength: opts.maxLength ?? 16, rings: opts.rings })) {
    put(organe, piece.mid, tubeSvg(piece, { tone: opts.tone ?? "hi" }) + (opts.teinte ? `<path class="jeu-teinte jeu-teinte-tube" d="${piece.body}"/>` : "") + flux(piece, opts.phase), opts.bias ?? 0);
  }
  return pts;
}

const [cx, cy] = CMP.c;
const TOP_CMP = CMP.z0 + CMP.h + 12;
const REFOUL = [[cx, cy, TOP_CMP - 1], [cx, cy, 96], [CDS.x + 10, cy, 96], [CDS.x + 10, CDS.y + CDS.d / 2, 96], [CDS.x + 10, CDS.y + CDS.d / 2, CDS_Z[1]]];
const LIQUIDE = [[CDS.x + CDS.w - 2, CDS.y + CDS.d / 2, CDS_Z[0] + 4], [CDS.x + CDS.w + 6, CDS.y + CDS.d / 2, CDS_Z[0] + 4], [CDS.x + CDS.w + 6, FDS.y, FDS.z], [FDS.x0, FDS.y, FDS.z]];
const CAPILLAIRE = (() => {
  const pts = [[FDS.x1, FDS.y, FDS.z]];
  for (let i = 0; i <= 64; i++) {
    const a = (i / 16) * Math.PI * 2;
    pts.push([2 + i * 0.42, FDS.y + Math.sin(a) * 6, FDS.z + 8 + Math.cos(a) * 6 - 6 * (i === 0 ? 1 : 1)]);
  }
  pts.push([34, FDS.y, FDS.z + 2], [52, FDS.y, FDS.z + 2], [EVA.x - 6, EVA.y + EVA.d + 2.4, PASSES[0]], [EVA.x + 3, EVA.y + EVA.d + 2.4, PASSES[0]]);
  return pts;
})();
const SORTIE = SERPENTIN[SERPENTIN.length - 1];
const ASPIRATION = [[SORTIE[0], SORTIE[1], SORTIE[2]], [EVA.x - 8, SORTIE[1], SORTIE[2]], [EVA.x - 8, cy, SORTIE[2]], [cx + 30, cy, SORTIE[2]], [cx + 30, cy, 30], [cx + CMP.r, cy, 30]];

function tuyauteries() {
  route("CMP", REFOUL, 1.8, { rayon: 8, teinte: true, phase: "vapeur-chaude" });
  route("CDS", LIQUIDE, 1.5, { rayon: 5, teinte: true, phase: "liquide" });
  const cap = G.fillet(CAPILLAIRE.slice(-4), 4, 7);
  const capTout = [...CAPILLAIRE.slice(0, -4), ...cap];
  for (const piece of tubePieces(capTout, 0.6, P, { maxLength: 10 })) put("CAP", piece.mid, tubeSvg(piece, { tone: "hi" }) + `<path class="jeu-teinte jeu-teinte-tube" d="${piece.body}"/>` + flux(piece, "detente"));
  // ligne d'aspiration isolée (Armaflex) : texture annelée continue
  route("ASP", ASPIRATION, 3, { rayon: 9, teinte: true, tone: "mid", rings: { pitch: 2.6, fade: [0.1, 0.55], tone: "lo" }, phase: "vapeur-froide" });
  const givreAsp = G.fillet(ASPIRATION, 9, 7).map((p) => at(p));
  put("ASP", [cx + 30, cy, 60], `<path class="jeu-givre jeu-givre-tube" data-organe-givre="ASP" d="M${givreAsp.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L")}"/>`, 0.4);
  return { capTout };
}

// ------------------------------------------------------------------------------ manifold, sonde BP, huile
function manifold() {
  const pupitre = { x: MANIF.x - 4, y: MANIF.y - 2, w: MANIF.w + 8, d: 8, r: 1.5 };
  put("MANIFOLD", [MANIF.x + 30, MANIF.y, 14], S(k.slabOf(pupitre, 0, 30, P, 3, 0.6), { tone: "lo" }), -2);
  put("MANIFOLD", [MANIF.x + 30, MANIF.y + 6, 30], S(k.slabOf(MANIF, 30, 8, P, 3, 0.6), { tone: "mid" })
    + D([at([MANIF.x + 4, MANIF.y + MANIF.d, 34]), at([MANIF.x + MANIF.w - 4, MANIF.y + MANIF.d, 34])], { size: 0.45 }));
  for (const g of GAUGES) {
    const [x, y, z] = g.c;
    const F = G.frameOf([x, y - 4, z + 8], [0, 1, 0], [1, 0, 0], [0, 0, 1]);
    const boitier = G.disc(0, 4, 11, F, P);
    // cadran de 264° ouvert vers le bas : l'angle 0 vise +x, π/2 vise le haut (+z)
    const ticks = G.spokesOf(F, 4.05, 8.4, 9.6, 21, P, { from: Math.PI / 2 - 2.3, to: Math.PI / 2 + 2.3 });
    put("MANIFOLD", [x, y, z + 8], S(boitier, { tone: "hi" }) + L(G.circleOf(F, 4.05, 9.8, P), { tone: "lo" }) + L(ticks, { tone: "mid" })
      + `<path class="iso-line" data-tone="lit" data-aiguille="${g.code}" data-free="start" d="" style="stroke-width:1.1"/>`
      + D([at([x, y + 0.1, z + 8])], { size: 0.7, tone: "hi" })
      + k.faceTextSvg(k.sideMatrix([x - 2, y, z + 2.5], z + 2.5, P, "left"), g.code, { size: 2.6, tone: "lo" }), 2);
  }
}

function sondes() {
  // transmetteur de pression BP sur la ligne d'aspiration, câble vers le coffret
  const [x, y, z] = [cx + 30, cy, 50];
  const F = G.frameAlong([x, y + 3, z], [0, 1, 0]);
  const corps = G.disc(0, 9, 2.6, F, P);
  put("ASP", [x, y + 8, z], S(corps, { tone: "hi", lit: true }) + S(G.disc(9, 11, 2, F, P), { tone: "mid" }), 3);
  const branche = `<g data-sonde="P_BP" data-etat="branchee">${k.wireSvg(at([x, y + 14, z]), at([x + 6, y + 40, 0]), { via: [at([x, y + 22, z - 4])], tone: "mid" })}</g>`;
  const debranche = `<g data-sonde="P_BP" data-etat="debranchee">${k.wireSvg(at([x + 2, y + 18, z - 18]), at([x + 6, y + 40, 0]), { via: [at([x + 4, y + 26, z - 26])], tone: "mid" })}</g>`;
  put("ASP", [x, y + 20, z - 10], branche + debranche, 3.2);
  // traces d'huile aux brasures (visibles en cas de fuite)
  const brasures = [[CDS.x + CDS.w + 6, CDS.y + CDS.d / 2, CDS_Z[0] + 4], [FDS.x0, FDS.y, FDS.z]];
  put("CDS", brasures[0], `<g class="jeu-huile" data-organe-huile="CDS">${D([at(brasures[0]), at([brasures[0][0], brasures[0][1], brasures[0][2] - 2.5])], { size: 2.2, tone: "lo" })}</g>`, 4);
  put("FDS", brasures[1], `<g class="jeu-huile" data-organe-huile="FDS">${D([at(brasures[1]), at([brasures[1][0] + 1, brasures[1][1], brasures[1][2] - 2.5])], { size: 2.2, tone: "lo" })}</g>`, 4);
}

// ------------------------------------------------------------------------------ assemblage
export function construireFigure() {
  items.length = 0;
  compresseur();
  condenseur();
  filtre();
  enceinte();
  const { capTout } = tuyauteries();
  manifold();
  sondes();
  items.sort((a, b) => a.key - b.key);
  const corps = items.map((it) => `<g data-organe="${it.organe}">${it.svg}</g>`).join("");
  const svg = k.figureSvg({
    width: LARGEUR,
    height: HAUTEUR,
    label: "Armoire frigorifique négative à tube capillaire posée sur un socle : compresseur hermétique, condenseur ventilé, filtre déshydrateur, capillaire en spirale, évaporateur à ailettes avec son ventilateur et sa résistance de dégivrage, ligne d'aspiration isolée, porte de l'enceinte et manifold HP/BP.",
    body: [socle(), corps],
  });
  const ecran = (pts) => pts.map((p) => at(p));
  return {
    svg,
    P,
    // géométrie utile à l'animation (coordonnées écran du viewBox)
    serpentin: ecran(SERPENTIN),
    flux: [REFOUL, LIQUIDE, capTout, SERPENTIN, ASPIRATION].map((r) => ecran(G.fillet(r, 4, 7))),
    ventilateurs: {
      VCD: { centre: VCD.c, axe: [0, 1, 0], u: [1, 0, 0], v: [0, 0, 1], r: VCD.r - 3, s: 1.4 },
      VEV: { centre: [VEV.c[0] - 5, VEV.c[1], VEV.c[2]], axe: [1, 0, 0], u: [0, 1, 0], v: [0, 0, 1], r: VEV.r - 2, s: 2.5 },
    },
    manometres: GAUGES.map((g) => ({ code: g.code, centre: [g.c[0], g.c[1] - 4 + 4.06, g.c[2] + 8], r: 8 })),
  };
}
