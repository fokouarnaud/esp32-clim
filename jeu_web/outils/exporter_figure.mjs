// Exporte la figure anatomy du circuit (calculée par jeu/outils/figure.mjs) et la feuille de style du kit
// pour l'application Django : enquetes/templates/enquetes/_figure.svg et enquetes/static/enquetes/kit.css.
// Fichiers générés et versionnés (le serveur n'a pas besoin de Node). --verifier : échoue s'ils sont périmés.
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { ISO_CSS } from "../../jeu/vendor/anatomy/iso-kit.mjs";
import { construireFigure } from "../../jeu/outils/figure.mjs";

const ici = dirname(fileURLToPath(import.meta.url));
const sorties = {
  [join(ici, "../enquetes/templates/enquetes/_figure.svg")]: construireFigure().svg + "\n",
  [join(ici, "../enquetes/static/enquetes/kit.css")]: "/* Généré par outils/exporter_figure.mjs : ne pas modifier. */\n" + ISO_CSS + "\n",
};
const verifier = process.argv.includes("--verifier");
let perimes = 0;
for (const [chemin, contenu] of Object.entries(sorties)) {
  if (verifier) {
    const lf = (t) => t.replace(/\r\n/g, "\n").trimEnd(); // copie de travail en CRLF sous Windows
    if (!existsSync(chemin) || lf(readFileSync(chemin, "utf8")) !== lf(contenu)) { console.error(`périmé : ${chemin}`); perimes++; }
  } else writeFileSync(chemin, contenu);
}
if (perimes) process.exit(1);
console.log(verifier ? "figure et kit à jour" : "figure et kit exportés");
