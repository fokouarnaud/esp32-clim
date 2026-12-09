// Compresseur hermétique à piston en coupe (US-H5.6, US-H5.3, G42), dessiné avec le kit anatomy (vendor/anatomy, MIT).
// Calotte déposée, carter inférieur ouvert par une fenêtre face à l'œil : huile au fond du carter, ressorts de
// suspension, stator feuilleté et ses deux têtes de bobinage, palier, vilebrequin et excentrique, cylindre et culasse,
// silencieux et tube de refoulement ; dehors : piquages d'aspiration, de refoulement et de service, boîte à bornes ouverte
// (trois broches, relais, protecteur thermique), condensateur, câble, plaque signalétique, platine sur silentblocs.
// Statique, un SVG par thème (enquetes/static/enquetes/compresseur/coupe-<theme>.svg) ; le serveur pose par-dessus un calque
// vivant (texte de la plaque, repère de l'organe interrogé) dont les ancrages sont exportés dans donnees/compresseur_figure.json.
// --verifier échoue si un fichier est périmé.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../vendor/anatomy/iso-kit.mjs";
import * as G from "../vendor/anatomy/lathe.mjs";
import { atelier } from "./vignettes.mjs";

const ici = dirname(fileURLToPath(import.meta.url));
const LARGEUR = 480, HAUTEUR = 360;
const LISSE = { steps: 56, smooth: { rows: 3, error: 0.9 } };
const DEG = Math.PI / 180;
const r1 = (v) => Math.round(v * 10) / 10;

export function construire() {
  const R = 34, EP = 1.6;                 // carter : rayon extérieur, épaisseur de tôle
  const Z_FOND = 5, Z_BORD = 40;          // carter inférieur (cuvette)
  const FEN = [8, 62];                    // fenêtre de coupe (degrés, face à l'œil : la vue est à 40°)
  const BASE = { x: -46, y: -46, w: 92, d: 92, r: 4 };
    const extremes = [...k.boxCorners(BASE, -4, 0), [0, 0, 72], [-30, 30, 64], [30, -30, 64]];
  const A = atelier(extremes, { largeur: LARGEUR, hauteur: HAUTEUR, pad: 14 });
  const { P, at, put, S, L, D, tube, fil } = A;
  const V = G.viewOf(P);
  const vivant = { viewBox: [LARGEUR, HAUTEUR], textes: {}, reperes: {} };
  const pt = (p) => at(p).map(r1);
  const dir = (deg) => [Math.cos(deg * DEG), Math.sin(deg * DEG), 0];
  const plus = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
  const fois = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
  const devant = (deg) => Math.cos((deg - 40) * DEG) > 0;          // côté visible du carter
  const Z = [0, 0, 1];
  // secteur annulaire extrudé selon z (tôle du carter, coupée par la fenêtre)
  const secteur = (a0, a1, rIn, rOut, z0, z1) => {
    const F = G.frameAlong([0, 0, z0], Z), n = 4, poly = [];
    const uv = (deg, r) => { const p = fois(dir(deg), r); return [G.dot3(p, F.u), G.dot3(p, F.v)]; };
    for (let i = 0; i <= n; i++) poly.push(uv(a0 + ((a1 - a0) * i) / n, rOut));
    for (let i = n; i >= 0; i--) poly.push(uv(a0 + ((a1 - a0) * i) / n, rIn));
    return G.prismOf(F, poly, 0, z1 - z0, P);
  };
  // pièce plate posée sur le carter, dans le plan tangent à l'angle deg (largeur le long du carter, hauteur selon z)
  const tangente = (deg, z, w, h, s0, s1, r = R) => {
    const n = dir(deg), t = dir(deg + 90);
    const F = G.frameOf(plus(fois(n, r), [0, 0, z]), n, t, Z);
    return G.prismOf(F, [[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]], s0, s1, P);
  };
  const surCarter = (deg, a, z, s = 0) => plus(plus(fois(dir(deg), R + s), fois(dir(deg + 90), a)), [0, 0, z]);
  const matriceTangente = (p, deg) => {
    const o = at(p), x = at(plus(p, dir(deg - 90))), d = at(plus(p, [0, 0, -1]));
    const m = (v) => Math.round(v * 1000) / 1000;
    return `matrix(${m(x[0] - o[0])} ${m(x[1] - o[1])} ${m(d[0] - o[0])} ${m(d[1] - o[1])} ${m(o[0])} ${m(o[1])})`;
  };

  // ---------------------------------------------------------------- platine sur quatre silentblocs
  const fond = `<path class="iso-halo" d="${k.haloOf(BASE, -4, 4, P)}"/>`;
  put([0, 0, -2], S(k.slabOf(BASE, -3, 3, P, 4, 0.6), { tone: "mid" }) + L(k.planOutline(k.insetPlan(BASE, 3.5), 0, P), { tone: "faint" }), -300);
  const coins = k.corners(BASE, 7);
  for (const [x, y] of coins) {
    const ang = Math.atan2(y, x) / DEG;
    const cote = devant(ang) ? 40 : -200;
    // patte soudée au carter, silentbloc caoutchouc, rondelle et écrou
    const pied = { x: Math.min(x, x * 0.62) - 2, y: Math.min(y, y * 0.62) - 2, w: Math.abs(x * 0.38) + 4, d: Math.abs(y * 0.38) + 4, r: 1 };
    put([x * 0.8, y * 0.8, 8], S(k.slabOf(pied, Z_FOND + 2, 1.6, P, 2, 0.3), { tone: "mid" }), cote - 2);
    put([x, y, 3], S(k.cylinder(x, y, 4.2, 0, Z_FOND + 2, P, 24, 0.6), { tone: "lo" }) + L(k.ring(x, y, 4.2, 3.4, P, 24), { tone: "faint" }), cote - 3);
    put([x, y, 9], S(k.cylinder(x, y, 2.6, Z_FOND + 3.6, 1, P, 20, 0.2), { tone: "hi" }) + S(k.cylinder(x, y, 1.5, Z_FOND + 4.6, 1.6, P, 6), { tone: "mid" }), cote - 1);
  }

  // ---------------------------------------------------------------- carter inférieur : fond embouti puis tôle en segments de 10°
  const Ff = G.frameAlong([0, 0, Z_FOND - 2], Z);
  put([0, 0, Z_FOND - 1], S(G.solidOf([[0, R - 6], [1, R - 2, 1], [2, R, 1], [3, R, 1]], Ff, P, LISSE), { tone: "mid" }), -250);
  // moitié arrière : on en voit la face intérieure à travers l'ouverture (peinte avant tout l'intérieur)
  const arriere = (() => {
    const F = G.frameAlong([0, 0, Z_FOND], Z), n = 36, poly = [];
    const uv = (deg, r) => { const p = fois(dir(deg), r); return [G.dot3(p, F.u), G.dot3(p, F.v)]; };
    for (let i = 0; i <= n; i++) poly.push(uv(130 + (180 * i) / n, R));
    for (let i = n; i >= 0; i--) poly.push(uv(130 + (180 * i) / n, R - EP));
    return G.prismOf(F, poly, 0, Z_BORD - Z_FOND, P);
  })();
  put([-R, -R, 20], S(arriere, { tone: "lo" }), -150);
  // tôle avant d'un seul tenant (ombrage lisse), masquée sur l'ouverture du haut et sur la fenêtre de coupe
  const Fo = G.frameAlong([0, 0, Z_FOND], Z), H = Z_BORD - Z_FOND;
  const arc = (z, r, a0, a1, n = 24) => Array.from({ length: n + 1 }, (_, i) => at(plus(fois(dir(a0 + ((a1 - a0) * i) / n), r), [0, 0, z])));
  const ouverture = arc(Z_BORD, R - EP, 0, 360, 96);
  const fenetre = [...arc(Z_FOND - 0.4, R + 0.6, FEN[0], FEN[1]), ...arc(Z_BORD, R - EP, FEN[1], FEN[0])];
  const masque = `M-10 -10H${LARGEUR + 10}V${HAUTEUR + 10}H-10Z` + k.pathOf(ouverture, true) + k.pathOf(fenetre, true);
  const defs = `<clipPath id="cpr-fenetre" clipPathUnits="userSpaceOnUse"><path clip-rule="evenodd" d="${masque}"/></clipPath>`;
  const bord = L(G.arcOf(Fo, H - 3, R + 0.05, P), { tone: "faint" }) + L(G.arcOf(Fo, H, R - EP / 2, P), { tone: "lo" });
  put([0, 0, 22], `<g clip-path="url(#cpr-fenetre)">${S(G.ringBand(0, H, R - EP, R, Fo, P, { steps: 96 }), { tone: "mid" })}${bord}</g>`, 120);
  // tranches de la tôle coupée, de part et d'autre de la fenêtre
  for (const a of FEN) {
    const n = dir(a), t = dir(a + 90);
    const F = G.frameOf(plus(fois(n, R - EP / 2), [0, 0, Z_FOND]), t, n, Z);
    put(plus(fois(n, R), [0, 0, 22]), S(G.prismOf(F, [[-EP / 2, 0], [EP / 2, 0], [EP / 2, H], [-EP / 2, H]], -0.3, 0.3, P), { tone: "hi" }), 121);
  }
  // ---------------------------------------------------------------- huile du carter
  const Fh = G.frameAlong([0, 0, Z_FOND], Z), HUILE = 9;
  put([0, 0, Z_FOND + 2], S(G.disc(0, HUILE, R - EP - 0.2, Fh, P, { steps: 72 }), { tone: "lo", inner: L(G.circleOf(Fh, HUILE, R - EP - 4, P), { tone: "faint" }) }), -60);
  vivant.reperes.huile = pt([R * 0.62 * Math.cos(32 * DEG), R * 0.62 * Math.sin(32 * DEG), Z_FOND + HUILE]);
  // tube de pompage d'huile sous l'arbre
  const Ft = G.frameAlong([0, 0, Z_FOND + 2], Z);
  put([0, 0, Z_FOND + 8], S(G.solidOf([[0, 1.6], [1, 2.2, 1], [12, 2.2, 1]], Ft, P, { steps: 24 }), { tone: "hi" }), -40);

  // ---------------------------------------------------------------- ressorts de suspension et leurs coupelles
  const ressorts = [40, 160, 280].map((a) => [26 * Math.cos(a * DEG), 26 * Math.sin(a * DEG)]);
  for (const [x, y] of ressorts) {
    const cote = devant(Math.atan2(y, x) / DEG) ? 4 : -30;
    const hel = [];
    for (let i = 0; i <= 6 * 24; i++) { const t = (i / 24) * 2 * Math.PI; hel.push(at([x + 2.4 * Math.cos(t), y + 2.4 * Math.sin(t), Z_FOND + 3 + (i / (6 * 24)) * 13])); }
    put([x, y, Z_FOND + 2], S(k.cylinder(x, y, 3.6, Z_FOND + 1.5, 1.4, P, 24, 0.3), { tone: "mid" }), cote - 1);
    put([x, y, Z_FOND + 10], `<path class="iso-line" data-tone="mid" style="stroke-width:0.9" d="${k.pathOf(hel)}"/>`, cote);
    put([x, y, Z_FOND + 17], S(k.cylinder(x, y, 3.4, Z_FOND + 16, 1.6, P, 24, 0.3), { tone: "mid" }), cote + 1);
  }

  // ---------------------------------------------------------------- moteur : stator feuilleté et têtes de bobinage
  const ZS = [22, 42], RS = 25;
  const Fs = G.frameAlong([0, 0, ZS[0] - 4], Z);
  // tête de bobinage inférieure (cuivre)
  put([0, 0, ZS[0] - 2], S(G.ringBand(0, 4, 12, 21, Fs, P, { steps: 64 }), { tone: "hi", inner: L(G.arcOf(Fs, 2, 21, P), { tone: "faint" }) }), -5);
  // pattes du stator posées sur les ressorts
  for (const [x, y] of ressorts) put([x * 0.95, y * 0.95, ZS[0]], S(k.slabOf({ x: x * 0.9 - 3, y: y * 0.9 - 3, w: 6, d: 6, r: 1 }, ZS[0], 2, P, 2, 0.3), { tone: "mid" }), devant(Math.atan2(y, x) / DEG) ? 6 : -8);
  const tole = [];
  for (let s = 1.6; s < ZS[1] - ZS[0] - 0.8; s += 1.6) tole.push(G.arcOf(G.frameAlong([0, 0, ZS[0]], Z), s, RS, P));
  const Fst = G.frameAlong([0, 0, ZS[0]], Z);
  put([0, 0, (ZS[0] + ZS[1]) / 2], S(G.solidOf([[0, RS], [ZS[1] - ZS[0], RS, 1]], Fst, P, LISSE), { tone: "mid", inner: L(tole.join(""), { tone: "faint" }) })
    + L(G.ribsOf(Fst, 0.4, ZS[1] - ZS[0] - 0.4, RS + 0.05, 4, P, { phase: 0.2 }), { tone: "lo" }), 0);
  // tête de bobinage supérieure, liens de frettage
  const Fb = G.frameAlong([0, 0, ZS[1]], Z);
  put([0, 0, ZS[1] + 2.5], S(G.ringBand(0, 5, 12, 21.5, Fb, P, { steps: 64 }), { tone: "hi", inner: L(G.arcOf(Fb, 2.5, 21.5, P), { tone: "faint" }) })
    + L(G.ribsOf(Fb, 0.3, 4.7, 21.55, 64, P, { phase: 0.1 }), { tone: "faint" }) + L(G.ribsOf(Fb, 0.3, 4.7, 21.6, 6, P, { phase: 0.5 }), { tone: "lo" }), 8);
  vivant.reperes.bobinage = pt(G.pointOf(Fb, 2.5, 21.5, G.angleToward(Fb, V)));
  // fils de sortie du bobinage vers la traversée de bornes
  fil([G.pointOf(Fb, 5, 17, -40 * DEG), [14, -14, ZS[1] + 9], surCarter(-12, -2, 30, -EP - 2)], [14, -14, ZS[1] + 6], { tone: "lo", bias: 9, largeur: 0.9 });

  // ---------------------------------------------------------------- pompe : palier, bâti, vilebrequin, cylindre, culasse
  const ZB = ZS[1] + 6;
  const Fp = G.frameAlong([0, 0, ZS[1] + 2], Z);
  put([0, 0, ZB - 1], S(G.solidOf([[0, 6], [ZB - ZS[1] - 2, 7, 1]], Fp, P, { steps: 40 }), { tone: "mid" }), 10);
  const BATI = { x: -15, y: -13, w: 30, d: 26, r: 3 };
  put([0, 0, ZB + 3], S(k.slabOf(BATI, ZB, 6, P, 4, 0.6), { tone: "mid" }) + D(k.corners(BATI, 3).map(([x, y]) => at([x, y, ZB + 6])), { size: 0.5 }), 12);
  // arbre et excentrique, bielle vers le cylindre
  const Fa = G.frameAlong([0, 0, ZB + 6], Z);
  put([0, 0, ZB + 9], S(G.solidOf([[0, 3.2], [2, 3.2, 1], [2.4, 5.2], [5, 5.2, 1], [5.4, 3], [7, 3, 1]], Fa, P, { steps: 32 }), { tone: "hi" }), 16);
  const CYL = -50;                                    // axe du cylindre (vers la gauche de l'image)
  const Fc = G.frameAlong(plus(fois(dir(CYL), 8), [0, 0, ZB + 9]), dir(CYL));
  put(plus(fois(dir(CYL), 14), [0, 0, ZB + 9]), S(G.solidOf([[0, 6.4], [1, 7, 1], [12, 7, 1], [12.6, 8.4], [13.4, 8.4, 1]], Fc, P, { steps: 40 }), { tone: "mid" })
    + L(G.ribsOf(Fc, 2, 11, 7.05, 6, P, { phase: 0.3 }), { tone: "faint" }), 14);
  // plaque à clapets et culasse boulonnée
  put(plus(fois(dir(CYL), 23), [0, 0, ZB + 9]), S(G.disc(13.4, 14.2, 8.8, Fc, P, { steps: 40 }), { tone: "hi" })
    + S(G.solidOf([[14.2, 8.4], [18, 8.4, 1], [19, 6.4, 1], [19.6, 0, 1]], Fc, P, { steps: 40 }), { tone: "mid" })
    + D(G.dotsOf(Fc, 18.2, 6.2, 4, P, { phase: 0.4 }), { size: 0.5 }), 15);
  // silencieux de refoulement sur le bâti et tube de refoulement qui rejoint le piquage
  const SIL = [7, 10];
  const Fsi = G.frameAlong([SIL[0], SIL[1], ZB + 6], Z);
  put([SIL[0], SIL[1], ZB + 11], S(G.solidOf([[0, 4], [1, 5.6, 1], [8, 5.6, 1], [9.6, 3.6, 1], [10, 0, 1]], Fsi, P, LISSE), { tone: "mid" }), 18);
  tube([[SIL[0], SIL[1], ZB + 16], [SIL[0], SIL[1], ZB + 19], [-4, 18, ZB + 19], [-7, 28, ZB + 10], [-7, 28, 30], [-3, 29, 26], surCarter(95, 0, 26, -EP - 1)], 1.1, { rayon: 3, tone: "hi", bias: -20, maxLength: 10 });

  // ---------------------------------------------------------------- piquages : aspiration, refoulement, service
  const piquage = (deg, z, rT, long, ton, rebord = true) => {
    const p = surCarter(deg, 0, z, -0.3), F = G.frameAlong(p, dir(deg));
    const prof = rebord ? [[0, rT + 2.2], [1, rT + 2.2, 1], [1.6, rT + 0.4], [long, rT + 0.4, 1], [long + 0.6, rT]] : [[0, rT + 1.2], [1.2, rT + 1.2, 1], [1.8, rT], [long, rT, 1]];
    put(plus(p, fois(dir(deg), long / 2)), S(G.solidOf(prof, F, P, { steps: 28 }), { tone: ton }), 130);
  };
  piquage(95, 26, 2.2, 9, "hi");           // refoulement
  piquage(112, 30, 3.2, 11, "hi");         // aspiration
  piquage(128, 33, 2, 8, "hi", false);     // service, pincé
  // ---------------------------------------------------------------- plaque signalétique collée sur le carter
  const PL = 76;
  put(surCarter(PL, 0, 22, 0.4), S(tangente(PL, 22, 22, 13, 0, 0.5), { tone: "lo" })
    + D([-9.6, 9.6].map((a) => at(surCarter(PL, a, 27.4, 0.6))), { size: 0.3 }), 132);
  vivant.textes.plaque1 = { transform: matriceTangente(surCarter(PL, 0, 25.6, 0.7), PL), size: 3.2, anchor: "middle" };
  vivant.textes.plaque2 = { transform: matriceTangente(surCarter(PL, 0, 21, 0.7), PL), size: 3.2, anchor: "middle" };
  put(surCarter(PL, 0, 17, 0.8), k.faceTextSvg(matriceTangente(surCarter(PL, 0, 17.2, 0.7), PL), "220 V ~ 50 Hz", { size: 2.2, tone: "mid", anchor: "middle" }), 133);
  vivant.reperes.plaque = pt(surCarter(PL, 0, 22, 0.6));

  // ---------------------------------------------------------------- boîte à bornes ouverte : traversée, broches, relais, protecteur
  const BB = -12, ZBB = 26;
  put(surCarter(BB, 0, ZBB, 1), S(tangente(BB, ZBB, 20, 20, 0, 2), { tone: "mid" }) + D([-8, 8].flatMap((a) => [-8, 8].map((z) => at(surCarter(BB, a, ZBB + z, 2.1)))), { size: 0.45 }), 134);
  const Ftv = G.frameAlong(surCarter(BB, 0, ZBB, 2), dir(BB));
  put(surCarter(BB, 0, ZBB, 2.6), S(G.disc(0, 0.9, 6.6, Ftv, P, { steps: 40 }), { tone: "hi", inner: L(G.circleOf(Ftv, 0.9, 5.2, P), { tone: "lo" }) }), 135);
  for (const [a, z] of [[-2.6, 1.6], [2.6, 1.6], [0, -2.8]]) {
    const F = G.frameAlong(surCarter(BB, a, ZBB + z, 2.9), dir(BB));
    put(surCarter(BB, a, ZBB + z, 4), S(G.disc(0, 0.6, 1.3, F, P, { steps: 20 }), { tone: "lo" }) + S(G.solidOf([[0.6, 0.6], [4.4, 0.6, 1], [5, 0.3]], F, P, { steps: 16 }), { tone: "lit" }), 136);
  }
  vivant.reperes.bornes = pt(surCarter(BB, 0, ZBB, 6));
  // relais de démarrage déposé à côté, protecteur thermique sous la traversée
  put(surCarter(BB - 16, 0, ZBB - 4, 4), S(tangente(BB - 16, ZBB - 4, 9, 12, 2, 9), { tone: "mid" }) + D([at(surCarter(BB - 16, -2, ZBB - 1, 9.2)), at(surCarter(BB - 16, 2, ZBB - 1, 9.2))], { size: 0.5 }), 137);
  const Fpr = G.frameAlong(surCarter(BB + 1, 0, ZBB - 8, 2), dir(BB));
  put(surCarter(BB + 1, 0, ZBB - 8, 3), S(G.solidOf([[0, 4], [1.6, 4, 1], [2.4, 3.2, 1], [2.8, 0, 1]], Fpr, P, { steps: 32 }), { tone: "hi" }), 136.5);
  // condensateur de marche sur la platine, bride, câble d'alimentation
  const CP = [36, -36];
  put([CP[0], CP[1], 14], S(k.cylinder(CP[0], CP[1], 5, 0, 22, P, 32, 0.8), { tone: "mid" }) + L(k.ring(CP[0], CP[1], 5.05, 11, P, 32), { tone: "lo" })
    + D([at([CP[0] - 1.8, CP[1], 22]), at([CP[0] + 1.8, CP[1], 22])], { size: 0.55 }), 128);
  fil([[CP[0] + 1.8, CP[1], 22], [CP[0] + 6, CP[1] + 4, 30], surCarter(BB - 16, 2, ZBB - 1, 9.2)], [CP[0] + 5, CP[1] + 5, 28], { tone: "lo", bias: 139, largeur: 0.9 });
  tube([surCarter(BB - 16, 0, ZBB - 10, 6), [12, -44, 12], [26, -46, 2], [40, -46, 2]], 1.3, { rayon: 4, tone: "lo", bias: 129, maxLength: 12 });

  const svg = A.rendre(`<defs>${defs}</defs>` + fond,
    "Compresseur hermétique en coupe, calotte déposée : carter ouvert sur l'huile, les ressorts, le stator et ses bobinages, l'arbre, le cylindre et la culasse ; boîte à bornes à trois broches, relais, protecteur, condensateur et plaque signalétique.");
  return { svg, vivant };
}

const sorties = (r) => ({
  [join(ici, "../enquetes/static/enquetes/compresseur/coupe-clair.svg")]: r.svg.clair,
  [join(ici, "../enquetes/static/enquetes/compresseur/coupe-sombre.svg")]: r.svg.sombre,
  [join(ici, "../donnees/compresseur_figure.json")]: JSON.stringify(r.vivant, null, 1) + "\n",
});
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const verifier = process.argv.includes("--verifier");
  const lf = (t) => t.replace(/\r\n/g, "\n").trimEnd();
  let perimes = 0;
  mkdirSync(join(ici, "../enquetes/static/enquetes/compresseur"), { recursive: true });
  for (const [chemin, contenu] of Object.entries(sorties(construire()))) {
    if (verifier) { if (!existsSync(chemin) || lf(readFileSync(chemin, "utf8")) !== lf(contenu)) { console.error(`périmé : ${chemin}`); perimes++; } }
    else writeFileSync(chemin, contenu);
  }
  if (perimes) process.exit(1);
  console.log(verifier ? "coupe à jour" : "coupe exportée");
}
