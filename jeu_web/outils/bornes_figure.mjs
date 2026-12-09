// Gros plan des bornes d'un compresseur hermétique (US-H5.6), dessiné avec le kit anatomy (vendor/anatomy, MIT) :
// virole du carter, socle de la boîte à bornes et ses vis, traversée étanche à trois broches en triangle. Statique, un SVG par thème (enquetes/static/enquetes/moteur/bornes-<theme>.svg) ;
// la position des broches à l'écran est exportée (donnees/bornes_figure.json) pour y poser les boutons de réponse.
// --verifier échoue si un fichier est périmé.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../vendor/anatomy/iso-kit.mjs";
import * as G from "../vendor/anatomy/lathe.mjs";
import { atelier } from "./vignettes.mjs";

const ici = dirname(fileURLToPath(import.meta.url));
const LARGEUR = 480, HAUTEUR = 300;
const LISSE = { steps: 40, smooth: { rows: 3, error: 0.9 } };

export function construire() {
  // gros plan : dessus du carter, broches dressées vers l'œil ; chaque broche reçoit une cible tactile de 44 px
  const R = 70;
  const extremes = [[-30, -30, -4], [30, 30, -4], [-30, 30, -4], [30, -30, -4], [0, 0, 24]];
  const A = atelier(extremes, { largeur: LARGEUR, hauteur: HAUTEUR, pad: 12 });
  const { P, at, put, S, L, D } = A;
  // virole du carter (axe x) dont le sommet est à z = 0
  const Fv = G.frameAlong([-60, 0, -R], [1, 0, 0]);
  put([0, 0, -R], S(G.solidOf([[0, R], [120, R, 1]], Fv, P, LISSE),
    { tone: "mid", inner: L(G.arcOf(Fv, 22, R, P) + G.arcOf(Fv, 98, R, P), { tone: "lo" }) }), -30);
  // socle de la boîte à bornes soudé au sommet, quatre vis
  const SOC = { x: -26, y: -24, w: 52, d: 48, r: 3 };
  put([0, 0, 1], S(k.slabOf(SOC, -2, 6, P, 3, 0.8), { tone: "mid" }), 2);
  const vis = [[-21, -19], [21, -19], [-21, 19], [21, 19]];
  put([0, 0, 4.2], D(vis.map(([x, y]) => at([x, y, 4])), { size: 0.55 }), 2.5);
  // traversée étanche emboutie
  const Ft = G.frameAlong([0, 0, 4], [0, 0, 1]);
  put([0, 0, 5], S(G.disc(0, 1.6, 17, Ft, P, { steps: 64 }), { tone: "hi", inner: L(G.circleOf(Ft, 1.6, 13.5, P), { tone: "lo" }) }), 3);
  // trois broches en triangle, chacune dans sa perle de verre, peintes de l'arrière vers l'avant
  const pins = { 1: [-10, 7], 2: [10, 7], 3: [0, -11] };
  const bout = {};
  for (const [n, [x, y]] of Object.entries(pins)) {
    const Fp = G.frameAlong([x, y, 5.6], [0, 0, 1]);
    put([x, y, 6], S(G.disc(0, 1.4, 3.6, Fp, P, { steps: 32 }), { tone: "lo" })
      + S(G.solidOf([[0, 1.4], [11, 1.4, 1], [12, 1.1], [13, 0.6]], Fp, P, { steps: 28 }), { tone: "lit" }), 40);
    bout[n] = at([x, y, 18.6]).map((v) => Math.round(v * 10) / 10);
  }
  const svg = A.rendre("",
    "Gros plan des bornes d'un compresseur hermétique : trois broches en triangle dans leurs perles de verre, sur le socle de la boîte à bornes soudé au sommet du carter.");
  return { svg, vivant: { viewBox: [LARGEUR, HAUTEUR], broches: bout } };
}

const sorties = (r) => ({
  [join(ici, "../enquetes/static/enquetes/moteur/bornes-clair.svg")]: r.svg.clair,
  [join(ici, "../enquetes/static/enquetes/moteur/bornes-sombre.svg")]: r.svg.sombre,
  [join(ici, "../donnees/bornes_figure.json")]: JSON.stringify(r.vivant, null, 1) + "\n",
});
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const verifier = process.argv.includes("--verifier");
  const lf = (t) => t.replace(/\r\n/g, "\n").trimEnd();
  let perimes = 0;
  mkdirSync(join(ici, "../enquetes/static/enquetes/moteur"), { recursive: true });
  for (const [chemin, contenu] of Object.entries(sorties(construire()))) {
    if (verifier) { if (!existsSync(chemin) || lf(readFileSync(chemin, "utf8")) !== lf(contenu)) { console.error(`périmé : ${chemin}`); perimes++; } }
    else writeFileSync(chemin, contenu);
  }
  if (perimes) process.exit(1);
  console.log(verifier ? "bornes à jour" : "bornes exportées");
}
