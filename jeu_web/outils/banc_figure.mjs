// Figure du banc de sélection du compresseur (US-H5.9, G41), dessinée avec le kit anatomy (vendor/anatomy, MIT).
// Partie statique : un SVG autonome par thème (enquetes/static/enquetes/banc/banc-<theme>.svg), chargé une fois et
// mis en cache. Parties vivantes : le serveur les place sur un calque léger à partir des ancrages exportés ici
// (donnees/banc_figure.json) : aiguilles BP et HP, afficheurs (plaque, pince, écran du boîtier), niveau d'huile du
// voyant, huile piégée dans le bac de l'évaporateur, voyant de coupure. Aucun calcul thermodynamique dans la page.
// --verifier échoue si un fichier est périmé.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../vendor/anatomy/iso-kit.mjs";
import * as G from "../vendor/anatomy/lathe.mjs";
import { atelier } from "./vignettes.mjs";

const ici = dirname(fileURLToPath(import.meta.url));
const LARGEUR = 760, HAUTEUR = 470;
const LISSE = { steps: 40, smooth: { rows: 3, error: 0.9 } };
const catalogue = JSON.parse(readFileSync(join(ici, "../donnees/catalogue.json"), "utf8"));
const HP_MAX = catalogue.surete.hp_max_bar;
// échelles des manomètres (bar relatif) et course de l'aiguille (rad, 0 = midi)
const ECHELLES = { BP: { min: -1, max: 10, pas: 1 }, HP: { min: 0, max: 30, pas: 2 } };
const COURSE = 2.3;
const r2 = (v) => Math.round(v * 100) / 100;
const pt = (p) => p.map(r2);

export function construire() {
  const BANC = { x: -176, y: -74, w: 352, d: 178, r: 10 };
  const ARM = { x: 30, y: -66, w: 136, d: 92 }, ARM_H = 124;
  const extremes = [...k.boxCorners(BANC, -11, 0), [ARM.x, ARM.y, ARM_H + 6], [-150, -60, 96], [-70, 60, 104]];
  const A = atelier(extremes, { largeur: LARGEUR, hauteur: HAUTEUR, pad: 14 });
  const { P, at, put, S, L, D, tube, fil } = A;
  const vivant = { viewBox: [LARGEUR, HAUTEUR], jauges: {}, textes: {} };
  const plus = (a, b) => a.map((v, i) => v + b[i]), moins = (a, b) => a.map((v, i) => v - b[i]);
  const axes = (c, ex, ez) => { const o = at(c); return { c: pt(o), ux: pt(moins(at(plus(c, ex)), o)), uz: pt(moins(at(plus(c, ez)), o)) }; };
  const matrice = (svg) => /transform="([^"]+)"/.exec(svg)[1];

  // ---------------------------------------------------------------- condenseur à ailettes et son ventilateur
  const CDS = { x: -160, y: -60, w: 74, d: 16, r: 1.4 }, CDS_Z = [16, 78];
  for (const x of [CDS.x + 6, CDS.x + CDS.w - 10]) put([x + 2, CDS.y + 8, 8], S(k.slabOf({ x, y: CDS.y - 2, w: 4, d: 20, r: 0.8 }, 0, CDS_Z[0], P, 3, 0.3), { tone: "lo" })
    + D([at([x + 2, CDS.y + 15, 4])], { size: 0.4 }), -6);
  const fCds = CDS.y + CDS.d;
  const ailCds = [];
  for (let x = CDS.x + 2.2; x <= CDS.x + CDS.w - 2.2; x += 2.2) ailCds.push(k.segment([x, fCds, CDS_Z[0] + 1], [x, fCds, CDS_Z[1] - 1], P));
  put([CDS.x + CDS.w / 2, CDS.y + CDS.d / 2, 47], S(k.slabOf(CDS, CDS_Z[0], CDS_Z[1] - CDS_Z[0], P, 3, 0.6), { tone: "mid" }) + L(ailCds.join(""), { tone: "faint" }), -4);
  // passes du condenseur sur la joue droite
  const joue = CDS.x + CDS.w;
  for (const z of [24, 36, 48, 60, 72]) put([joue, CDS.y + 8, z], S(G.disc(0, 1.6, 1.8, G.frameAlong([joue, CDS.y + 4, z], [1, 0, 0]), P, { steps: 16 }), { tone: "mid" })
    + S(G.disc(0, 1.6, 1.8, G.frameAlong([joue, CDS.y + 12, z], [1, 0, 0]), P, { steps: 16 }), { tone: "mid" }), 1);
  const Fv = G.frameOf([CDS.x + CDS.w / 2, fCds + 6, 47], [1, 0, 0], [0, 0, 1], [0, 1, 0]);
  const Fv2 = G.frameAlong([CDS.x + CDS.w / 2, fCds, 47], [0, 1, 0]);
  put([CDS.x + CDS.w / 2, fCds + 4, 47], S(G.ringBand(0, 6, 24, 27, Fv2, P, { steps: 48 }), { tone: "mid" })
    + L(G.spokesOf(Fv2, 5, 3, 23, 5, P, { sweep: 0.55 }), { tone: "hi" }) + S(G.disc(4, 8, 4, Fv2, P, { steps: 32 }), { tone: "hi" })
    + L([0, 1, 2, 3].map((i) => { const a = i * Math.PI / 2 + Math.PI / 4; return k.segment([CDS.x + CDS.w / 2 + Math.cos(a) * 27, fCds + 6, 47 + Math.sin(a) * 27], [CDS.x + CDS.w / 2 + Math.cos(a) * 34, fCds, 47 + Math.sin(a) * 34], P); }).join(""), { tone: "lo" }), 3);
  void Fv;

  // ---------------------------------------------------------------- compresseur hermétique sur platine
  const C = { c: [-44, 14], r: 21 };
  const pl = { x: C.c[0] - 30, y: C.c[1] - 28, w: 60, d: 56, r: 3 };
  put([C.c[0], C.c[1], 1], S(k.slabOf(pl, 0, 3, P, 3, 0.5), { tone: "mid" }) + D(k.corners(pl, 4).map(([x, y]) => at([x, y, 3])), { size: 0.45 }), -40);
  for (const [x, y] of k.corners(pl, 8)) put([x, y, 4], S(k.cylinder(x, y, 3.4, 3, 2.6, P, 16), { tone: "lo" }) + D([at([x, y, 5.6])], { size: 0.45 }), -30);
  const Fc = G.frameAlong([C.c[0], C.c[1], 5.6], [0, 0, 1]);
  put([C.c[0], C.c[1], 24], S(G.solidOf([[0, C.r - 1], [1.4, C.r, 1], [28, C.r, 1], [32, C.r - 2, 1], [38, C.r - 8, 1], [41, C.r - 15, 1], [42.4, 0, 1]], Fc, P, LISSE),
    { tone: "hi", inner: L(G.arcOf(Fc, 9, C.r, P), { tone: "lo" }) }));
  const avant = C.c[1] + C.r;
  // plaque signalétique collée sur le dôme
  const PLQ = { x: C.c[0] - 1, y: avant - 1.2, w: 22, d: 1.4, r: 0.3 };
  put([PLQ.x + 11, avant, 31], S(k.slabOf(PLQ, 26, 10, P, 2, 0.2), { tone: "lo" }) + D([at([PLQ.x + 1.2, avant + 0.25, 34.8]), at([PLQ.x + 20.8, avant + 0.25, 34.8])], { size: 0.3 }), 4);
  vivant.textes.plaque = { transform: matrice(k.faceTextSvg(k.sideMatrix([PLQ.x + 11, avant + 0.3, 32.4], 32.4, P, "left"), "x", {})), size: 3.4, anchor: "middle" };
  // voyant d'huile sur le carter : bague et verre ; le niveau est vivant
  const VO = [C.c[0] - 9, avant + 0.2, 13];
  const Fvo = G.frameAlong(VO, [0, 1, 0]);
  put([VO[0], VO[1] + 1, VO[2]], S(G.ringBand(0, 1.8, 3.6, 5.2, Fvo, P, { steps: 32 }), { tone: "mid" }) + S(G.disc(0, 1.2, 3.6, Fvo, P, { steps: 32 }), { tone: "hi" }), 5);
  vivant.voyant = { ...axes([VO[0], VO[1] + 1.3, VO[2]], [1, 0, 0], [0, 0, 1]), r: 3.4 };
  // boîte à bornes et câble d'alimentation
  const BB = { x: C.c[0] + 9, y: avant - 4, w: 12, d: 8, r: 1.2 };
  put([BB.x + 6, avant + 2, 18], S(k.slabOf(BB, 12, 12, P, 3, 0.4), { tone: "mid" }) + D([at([BB.x + 3, avant + 4, 22]), at([BB.x + 9, avant + 4, 22])], { size: 0.45 }), 6);
  // aspiration et refoulement : piquages sur le dôme
  const ASP = [C.c[0] + C.r, C.c[1] - 6, 20], REF = [C.c[0] - 6, C.c[1] - 8, 44];
  put(ASP, S(G.disc(0, 5, 2.9, G.frameAlong([ASP[0] - 1, ASP[1], ASP[2]], [1, 0, 0]), P, { steps: 20 }), { tone: "mid" }), 2);

  // ---------------------------------------------------------------- armoire en coupe : sol, fond, joue gauche
  const EP = 9;
  const paroi = (plan, z0, h, ton = "mid") => S(k.slabOf(plan, z0, h, P, 3, 0.8), { tone: ton });
  put([ARM.x + ARM.w / 2, ARM.y + ARM.d / 2, 0], paroi({ x: ARM.x, y: ARM.y, w: ARM.w, d: ARM.d, r: 2 }, 0, EP), -60);
  put([ARM.x + ARM.w / 2, ARM.y + EP / 2, ARM_H / 2], paroi({ x: ARM.x, y: ARM.y, w: ARM.w, d: EP, r: 2 }, EP, ARM_H - EP)
    + L(k.segment([ARM.x + EP + 2, ARM.y + EP, ARM_H - 3], [ARM.x + ARM.w - 3, ARM.y + EP, ARM_H - 3], P), { tone: "faint" }), -50);
  put([ARM.x + EP / 2, ARM.y + ARM.d / 2, ARM_H / 2], paroi({ x: ARM.x, y: ARM.y, w: EP, d: ARM.d, r: 2 }, EP, ARM_H - EP)
    + L(k.segment([ARM.x + EP, ARM.y + EP + 2, ARM_H - 3], [ARM.x + EP, ARM.y + ARM.d - 3, ARM_H - 3], P), { tone: "faint" }), -45);
  // isolant dans la tranche des parois (mousse : trait médian)
  put([ARM.x + ARM.w, ARM.y + EP / 2, ARM_H], L(k.segment([ARM.x + EP + 1, ARM.y + EP / 2, ARM_H], [ARM.x + ARM.w - 2, ARM.y + EP / 2, ARM_H], P), { tone: "lo" })
    + L(k.segment([ARM.x + EP / 2, ARM.y + EP + 1, ARM_H], [ARM.x + EP / 2, ARM.y + ARM.d - 2, ARM_H], P), { tone: "lo" }), 30);
  // caisses de marchandise sur le sol
  for (const [x, y, w, d, h] of [[ARM.x + 22, ARM.y + 30, 36, 30, 22], [ARM.x + 64, ARM.y + 40, 34, 28, 16], [ARM.x + 26, ARM.y + 30, 30, 26, 0]]) {
    if (!h) continue;
    put([x + w / 2, y + d / 2, EP + h / 2], S(k.slabOf({ x, y, w, d, r: 1.2 }, EP, h, P, 3, 0.5), { tone: "lo" })
      + L(k.segment([x + 2, y + d, EP + h * 0.5], [x + w - 2, y + d, EP + h * 0.5], P), { tone: "faint" }), -10);
  }
  // évaporateur sur le fond, ventilateur et bac de dégivrage
  const EVA = { x: ARM.x + 28, y: ARM.y + EP + 2, w: 84, d: 18, r: 1.4 }, EVA_Z = [82, 112];
  const fEva = EVA.y + EVA.d;
  for (const x of [EVA.x + 6, EVA.x + EVA.w - 10]) put([x + 2, EVA.y + 2, 116], S(k.slabOf({ x, y: ARM.y + EP, w: 4, d: 6, r: 0.6 }, EVA_Z[1], 6, P, 2), { tone: "lo" }), -20);
  const ailEva = [];
  for (let x = EVA.x + 2.4; x <= EVA.x + EVA.w - 2.4; x += 2.4) ailEva.push(k.segment([x, fEva, EVA_Z[0] + 1], [x, fEva, EVA_Z[1] - 1], P));
  const givre = [];
  for (let i = 0; i < 44; i++) givre.push(at([EVA.x + 3 + ((i * 7.3) % (EVA.w - 6)), fEva + 0.3, EVA_Z[0] + 2 + ((i * 4.1) % 26)]));
  put([EVA.x + EVA.w / 2, EVA.y + EVA.d / 2, 97], S(k.slabOf(EVA, EVA_Z[0], EVA_Z[1] - EVA_Z[0], P, 3, 0.6), { tone: "mid" })
    + L(ailEva.join(""), { tone: "faint" }) + D(givre, { size: 0.75, tone: "lo" }), -15);
  const yS = fEva + 2.2, passes = [86, 94, 102, 109];
  const serp = [];
  passes.forEach((z, i) => { const [a, b] = i % 2 ? [EVA.x + EVA.w - 3, EVA.x + 3] : [EVA.x + 3, EVA.x + EVA.w - 3]; serp.push([a, yS, z], [b, yS, z]); });
  tube(serp, 1.2, { rayon: 2.6, tone: "hi", bias: -12, maxLength: 12 });
  const Fe = G.frameOf([EVA.x + EVA.w + 1, EVA.y + EVA.d / 2, 97], [1, 0, 0], [0, 1, 0], [0, 0, 1]);
  put([EVA.x + EVA.w + 3, EVA.y + EVA.d / 2, 97], S(G.ringBand(0, 4, 12, 14.2, Fe, P, { steps: 40 }), { tone: "mid" })
    + L(G.spokesOf(Fe, 2.4, 2.4, 11.4, 4, P, { sweep: 0.5 }), { tone: "hi" }) + S(G.disc(1.4, 3.6, 2.6, Fe, P, { steps: 32 }), { tone: "hi" }), -12);
  const BAC = { x: EVA.x - 2, y: ARM.y + EP, w: EVA.w + 4, d: 26, r: 1.4 }, BAC_Z = 72;
  put([BAC.x + BAC.w / 2, BAC.y + BAC.d / 2, BAC_Z], S(k.slabOf(BAC, BAC_Z, 3, P, 3, 0.3), { tone: "mid" })
    + S(k.slabOf(k.insetPlan(BAC, 2), BAC_Z + 2.6, 0.5, P, 2), { tone: "lo", flat: true }), -14);
  vivant.bac = { ...axes([BAC.x + BAC.w / 2, EVA.y + EVA.d + 4, BAC_Z + 3.2], [1, 0, 0], [0, 1, 0]), rx: BAC.w / 2 - 8, ry: 2.6 };

  // ---------------------------------------------------------------- circuit
  // refoulement : monte du dôme, file au-dessus, entre par le haut du condenseur
  tube([REF, [REF[0], REF[1], 92], [CDS.x + CDS.w - 10, REF[1], 92], [CDS.x + CDS.w - 10, CDS.y + 8, 92], [CDS.x + CDS.w - 10, CDS.y + 8, CDS_Z[1] + 2]], 2.2,
    { rayon: 7, tone: "hi", bias: 2, maxLength: 24 });
  put([REF[0], REF[1], 43], S(G.disc(0, 3, 3.2, G.frameAlong([REF[0], REF[1], 41.6], [0, 0, 1]), P, { steps: 20 }), { tone: "mid" }), 3);
  // vanne Schrader HP sur le refoulement
  const SHP = [REF[0] + 2.2, REF[1], 70];
  put(SHP, S(G.disc(0, 7, 1.7, G.frameAlong(SHP, [1, 0, 0]), P, { steps: 16 }), { tone: "mid" }) + S(G.disc(7, 10, 2.4, G.frameAlong(SHP, [1, 0, 0]), P, { steps: 16 }), { tone: "hi" }), 4);
  // ligne liquide : sortie basse du condenseur, filtre déshydrateur, capillaire en spirale (le sujet)
  const LIQ_Y = -36, LIQ_Z = 104;
  tube([[joue - 2, CDS.y + 8, 20], [joue + 6, CDS.y + 8, 20], [joue + 6, LIQ_Y, 20], [joue + 6, LIQ_Y, LIQ_Z], [joue + 12, LIQ_Y, LIQ_Z]], 1.4, { rayon: 5, maxLength: 30, bias: -3 });
  const FDS = { x0: joue + 12, x1: joue + 40, r: 4.2 };
  const Ff = G.frameAlong([FDS.x0, LIQ_Y, LIQ_Z], [1, 0, 0]);
  const Lf = FDS.x1 - FDS.x0;
  put([FDS.x0 + Lf / 2, LIQ_Y, LIQ_Z], S(G.solidOf([[0, 1.3], [1.2, 1.3], [3, FDS.r, 1], [Lf - 3, FDS.r, 1], [Lf - 1.2, 1.3], [Lf, 1.3]], Ff, P, LISSE),
    { tone: "hi", inner: L(G.arcOf(Ff, 6, FDS.r, P) + G.arcOf(Ff, Lf - 6, FDS.r, P), { tone: "faint" }) }));
  put([FDS.x0 + Lf / 2, LIQ_Y, LIQ_Z - 6], S(k.slabOf({ x: joue, y: LIQ_Y - 3, w: Lf + 12, d: 6, r: 0.8 }, LIQ_Z - 8, 2, P, 2, 0.3), { tone: "lo" })
    + D([at([joue + 3, LIQ_Y, LIQ_Z - 6]), at([joue + Lf + 9, LIQ_Y, LIQ_Z - 6])], { size: 0.4 }), -6);
  for (const x of [FDS.x0 + 5, FDS.x1 - 8]) put([x + 1, LIQ_Y, LIQ_Z - 5], S(k.slabOf({ x, y: LIQ_Y - 2, w: 3, d: 4, r: 0.6 }, LIQ_Z - 6, 2, P, 2), { tone: "mid" }), -5);
  const cap = [[FDS.x1, LIQ_Y, LIQ_Z]];
  const N = 5 * 14, X0 = FDS.x1 + 6, LONG = 34;
  for (let i = 0; i <= N; i++) {
    const a = (i / 14) * Math.PI * 2;
    cap.push([X0 + i * (LONG / N), LIQ_Y + Math.sin(a) * 6, LIQ_Z + 6 - Math.cos(a) * 6]);
  }
  const trou = [ARM.x - 2, EVA.y + 12, passes[0]];
  const suite = G.fillet([[X0 + LONG + 4, LIQ_Y, LIQ_Z], [ARM.x - 8, LIQ_Y, LIQ_Z], [ARM.x - 8, EVA.y + 12, LIQ_Z], [ARM.x - 8, EVA.y + 12, passes[0]], [EVA.x - 6, EVA.y + 12, passes[0]], [EVA.x - 6, yS, passes[0]], serp[0]], 5, 7);
  fil(cap, [X0 + LONG / 2, LIQ_Y - 6, LIQ_Z + 6], { tone: "lit", bias: -1 });
  fil([cap[cap.length - 1], ...suite], [ARM.x - 8, LIQ_Y, 60], { tone: "lit", bias: -8, largeur: 1.4 });
  void trou;
  // passe-paroi de la joue gauche (bague)
  put([ARM.x, EVA.y + 12, passes[0]], S(G.ringBand(-1, EP + 1, 2, 3.4, G.frameAlong([ARM.x - 1, EVA.y + 12, passes[0]], [1, 0, 0]), P, { steps: 20 }), { tone: "lo" }), -44);
  // aspiration isolée : sort de l'évaporateur, traverse la joue, descend et rejoint le compresseur
  const sortie = serp[serp.length - 1];
  const yA = ARM.y + 40, zA = 20;
  const pa = [sortie, [EVA.x - 10, yS, sortie[2]], [EVA.x - 10, yA, sortie[2]], [ARM.x - 14, yA, sortie[2]], [ARM.x - 14, yA, zA], [ARM.x - 14, ASP[1], zA], [ASP[0] + 5, ASP[1], zA]];
  tube(pa, 3, { rayon: 7, tone: "mid", bias: 1, maxLength: 22 });
  put([ARM.x, yA, sortie[2]], S(G.ringBand(-1, EP + 1, 3.2, 4.8, G.frameAlong([ARM.x - 1, yA, sortie[2]], [1, 0, 0]), P, { steps: 24 }), { tone: "lo" }), -43);
  // vanne Schrader BP sur l'aspiration
  const SBP = [ARM.x - 14, yA + 12, zA + 3];
  put(SBP, S(G.disc(0, 6, 1.7, G.frameAlong(SBP, [0, 0, 1]), P, { steps: 16 }), { tone: "mid" }) + S(G.disc(6, 9, 2.4, G.frameAlong(SBP, [0, 0, 1]), P, { steps: 16 }), { tone: "hi" }), 4);

  // ---------------------------------------------------------------- manifold BP / HP sur sa potence
  const MAN = { x: -150, y: 40, w: 84, d: 13, r: 2 }, MAN_Z = [66, 77];
  put([-108, 70, 2], S(k.slabOf({ x: -122, y: 62, w: 28, d: 18, r: 2 }, 0, 3, P, 3, 0.4), { tone: "lo" })
    + S(k.cylinder(-108, 71, 3, 3, MAN_Z[0] - 3, P, 24), { tone: "mid" }), -8);
  put([-108, 60, MAN_Z[0] - 1], S(k.slabOf({ x: -111, y: MAN.y + 4, w: 6, d: 71 - MAN.y - 2, r: 1 }, MAN_Z[0] - 3, 3, P, 2, 0.3), { tone: "mid" }), -7);
  put([MAN.x + MAN.w / 2, MAN.y + MAN.d / 2, 72], S(k.slabOf(MAN, MAN_Z[0], MAN_Z[1] - MAN_Z[0], P, 3, 0.8), { tone: "hi" })
    + D([at([MAN.x + 6, MAN.y + MAN.d, 72]), at([MAN.x + MAN.w - 6, MAN.y + MAN.d, 72])], { size: 0.45 }), 6);
  for (const [x, sens] of [[MAN.x, -1], [MAN.x + MAN.w, 1]]) {
    const Fk = G.frameAlong([x, MAN.y + MAN.d / 2, 71.5], [sens, 0, 0]);
    put([x + sens * 6, MAN.y + MAN.d / 2, 71.5], S(G.disc(0, 3, 2.2, Fk, P, { steps: 32 }), { tone: "mid" })
      + S(G.disc(3, 9, 6.5, Fk, P, { steps: 36 }), { tone: "mid", inner: L(G.ribsOf(Fk, 3.4, 8.6, 6.5, 22, P, { seams: true }), { tone: "lo" }) }), 6 + sens);
  }
  for (const [code, x] of [["BP", MAN.x + 22], ["HP", MAN.x + 62]]) {
    const y = MAN.y + MAN.d / 2, z = MAN_Z[1] + 18, R = 13;
    put([x, y, MAN_Z[1] + 4], S(k.cylinder(x, y, 2.2, MAN_Z[1], 5.4, P, 16), { tone: "mid" }), 7);
    const Fm = G.frameAlong([x, y - 3, z], [0, 1, 0]);
    const e = ECHELLES[code];
    const ang = (v) => -COURSE + (2 * COURSE * (v - e.min)) / (e.max - e.min);
    const pp = (a, rr) => [x + Math.sin(a) * rr, y + 1.1, z + Math.cos(a) * rr];
    const mineurs = [], majeurs = [];
    for (let v = e.min; v <= e.max + 1e-9; v += e.pas / 2) {
      const maj = Math.abs(((v - e.min) / e.pas) % 1) < 1e-9;
      (maj ? majeurs : mineurs).push(k.segment(pp(ang(v), R - (maj ? 3 : 1.8)), pp(ang(v), R - 0.6), P));
    }
    let rouge = "";
    if (code === "HP") rouge = L(k.segment(pp(ang(HP_MAX), R - 4.2), pp(ang(HP_MAX), R - 0.4), P), { tone: "lit" });
    const zero = code === "BP" ? L(k.segment(pp(ang(0), R - 4), pp(ang(0), R - 0.6), P), { tone: "hi" }) : "";
    put([x, y, z], S(G.disc(0, 4, R + 1.6, Fm, P, { steps: 48 }), { tone: "hi" }) + L(G.circleOf(Fm, 4.05, R + 0.4, P), { tone: "lo" })
      + L(mineurs.join(""), { tone: "lo" }) + L(majeurs.join(""), { tone: "mid" }) + rouge + zero
      + k.faceTextSvg(k.sideMatrix([x, y + 1.05, z - 6], z - 6, P, "left"), code, { size: 2.8, tone: "lo", anchor: "middle" })
      + k.faceTextSvg(k.sideMatrix([x, y + 1.05, z - 9.6], z - 9.6, P, "left"), "bar", { size: 1.9, tone: "lo", anchor: "middle" }), 8);
    vivant.jauges[code] = { ...axes([x, y + 1.2, z], [1, 0, 0], [0, 0, 1]), r: R - 1.5, min: e.min, max: e.max, course: COURSE };
  }
  // flexibles : BP (bleu dans la réalité, ici ton moyen) vers l'aspiration, HP vers le refoulement
  const sous = (x) => [x, MAN.y + MAN.d / 2, MAN_Z[0] - 4];
  for (const x of [MAN.x + 22, MAN.x + 62]) put(sous(x), S(k.cylinder(x, MAN.y + MAN.d / 2, 2, MAN_Z[0] - 4, 4, P, 16), { tone: "mid" }), 6);
  tube([sous(MAN.x + 22), [MAN.x + 22, MAN.y + 6, 30], [MAN.x + 22, 88, 12], [SBP[0], 88, 12], [SBP[0], SBP[1], 12], [SBP[0], SBP[1], SBP[2] + 9]], 1.6, { rayon: 8, tone: "mid", bias: 5 });
  tube([sous(MAN.x + 62), [MAN.x + 62, MAN.y + 6, 50], [MAN.x + 62, REF[1], 60], [SHP[0] + 10, REF[1], 70]], 1.6, { rayon: 8, tone: "hi", bias: 5 });

  // ---------------------------------------------------------------- câble, pince ampèremétrique, boîtier de surveillance
  const CAB_Y = 70, JZ = 40, PX = 6;
  // le câble descend de la boîte à bornes, monte dans la mâchoire de la pince, redescend et file au boîtier
  tube([[BB.x + 6, avant + 4, 13], [BB.x + 6, avant + 10, 13], [BB.x + 6, CAB_Y, 4], [PX - 14, CAB_Y, 4], [PX - 6, CAB_Y, JZ], [PX + 6, CAB_Y, JZ],
    [PX + 14, CAB_Y, 4], [112, CAB_Y, 4]], 1.3, { rayon: 6, tone: "lo", bias: 3, maxLength: 30 });
  const PI = { x: PX - 9, y: CAB_Y + 6, w: 18, d: 7, r: 2 }, PI_H = 30;
  const fPi = PI.y + PI.d;
  put([PX, PI.y + PI.d / 2, PI_H / 2], S(k.slabOf(PI, 0, PI_H, P, 3, 1), { tone: "mid" })
    + S(k.slabOf({ x: PI.x + 2.5, y: fPi, w: PI.w - 5, d: 0.5, r: 0.6 }, 17, 9, P, 2), { tone: "lo", flat: true })
    + S(G.disc(0, 0.8, 3.2, G.frameAlong([PX, fPi, 9], [0, 1, 0]), P, { steps: 24 }), { tone: "hi", inner: L(G.ribsOf(G.frameAlong([PX, fPi, 9], [0, 1, 0]), 0.1, 0.7, 3.2, 14, P, { seams: true }), { tone: "lo" }) }), 9);
  vivant.textes.pince = { transform: matrice(k.faceTextSvg(k.sideMatrix([PX, fPi + 0.6, 23.4], 23.4, P, "left"), "x", {})), size: 4.6, anchor: "middle" };
  // mâchoire : deux demi-anneaux sur le haut de la pince, autour du câble
  const Fj = G.frameAlong([PX - 3, CAB_Y, JZ], [1, 0, 0]);
  put([PX, CAB_Y, JZ], S(G.ringBand(0, 6, 4, 6.6, Fj, P, { steps: 32 }), { tone: "hi" }), 10);
  put([PX, PI.y + 1, PI_H + 2], S(k.slabOf({ x: PX - 3, y: CAB_Y + 2, w: 6, d: PI.d + 2, r: 0.8 }, PI_H, JZ - PI_H - 5, P, 2), { tone: "mid" }), 8);
  // boîtier de surveillance : écran en façade, voyant, presse-étoupe
  const BX = { x: 70, y: 46, w: 52, d: 30, r: 3 }, BX_H = 26;
  const fBx = BX.y + BX.d;
  put([BX.x + BX.w / 2, BX.y + BX.d / 2, BX_H / 2], S(k.slabOf(BX, 0, BX_H, P, 4, 1), { tone: "mid" })
    + L(k.planOutline(k.insetPlan(BX, 1.6), BX_H, P), { tone: "faint" })
    + D(k.corners(BX, 3).map(([x, y]) => at([x, y, BX_H])), { size: 0.45 })
    + S(k.slabOf({ x: BX.x + 5, y: fBx, w: BX.w - 18, d: 0.5, r: 0.8 }, 6, 16, P, 2), { tone: "lo", flat: true })
    + L(k.ring(BX.x + BX.w - 7, fBx, 0.1, 0, P, 4), { tone: "faint" }), 10);
  vivant.textes.ecran1 = { transform: matrice(k.faceTextSvg(k.sideMatrix([BX.x + 7, fBx + 0.6, 17], 17, P, "left"), "x", {})), size: 3.4, anchor: "start" };
  vivant.textes.ecran2 = { transform: matrice(k.faceTextSvg(k.sideMatrix([BX.x + 7, fBx + 0.6, 10.6], 10.6, P, "left"), "x", {})), size: 3.4, anchor: "start" };
  const LED = [BX.x + BX.w - 7, fBx + 0.4, 15];
  put(LED, S(G.ringBand(0, 0.8, 2, 3, G.frameAlong([LED[0], fBx, LED[2]], [0, 1, 0]), P, { steps: 24 }), { tone: "lo" }), 11);
  vivant.led = { c: pt(at([LED[0], fBx + 0.9, LED[2]])), r: 1.8 };

  const svg = A.rendre(A.banc(BANC, "BANC DE SÉLECTION"),
    "Banc de sélection : condenseur et ventilateur, compresseur hermétique avec plaque et voyant d'huile, filtre déshydrateur, capillaire en spirale, armoire en coupe avec son évaporateur givré et son bac, manifold BP et HP raccordé aux vannes Schrader, pince ampèremétrique sur le câble et boîtier de surveillance.");
  return { svg, vivant };
}

const sorties = (r) => ({
  [join(ici, "../enquetes/static/enquetes/banc/banc-clair.svg")]: r.svg.clair,
  [join(ici, "../enquetes/static/enquetes/banc/banc-sombre.svg")]: r.svg.sombre,
  [join(ici, "../donnees/banc_figure.json")]: JSON.stringify(r.vivant, null, 1) + "\n",
});
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const verifier = process.argv.includes("--verifier");
  const lf = (t) => t.replace(/\r\n/g, "\n").trimEnd();
  let perimes = 0;
  mkdirSync(join(ici, "../enquetes/static/enquetes/banc"), { recursive: true });
  for (const [chemin, contenu] of Object.entries(sorties(construire()))) {
    if (verifier) { if (!existsSync(chemin) || lf(readFileSync(chemin, "utf8")) !== lf(contenu)) { console.error(`périmé : ${chemin}`); perimes++; } }
    else writeFileSync(chemin, contenu);
  }
  if (perimes) process.exit(1);
  console.log(verifier ? "banc à jour" : "banc exporté");
}
