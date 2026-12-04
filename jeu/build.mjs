// Construction du jeu (US-H3.8) : un seul fichier hors-ligne jeu/dist/index.html.
// esbuild regroupe le TypeScript et les JSON ; la figure anatomy est calculée ici, en SVG statique.
import { build } from "esbuild";
import { mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { ISO_CSS } from "./vendor/anatomy/iso-kit.mjs";
import { construireFigure } from "./outils/figure.mjs";

const ici = dirname(fileURLToPath(import.meta.url));
const BUDGET_OCTETS = 2 * 1024 * 1024;

const js = await build({
  entryPoints: [join(ici, "src/app/main.ts")],
  bundle: true, minify: true, format: "esm", target: "es2020", write: false, logLevel: "warning",
  legalComments: "none",
});
if (js.warnings.length) throw new Error("avertissements esbuild : construction refusée");
const code = js.outputFiles[0].text.replace(/<\/(script)/gi, "<\/$1");
const css = (await build({ stdin: { contents: ISO_CSS + readFileSync(join(ici, "src/styles.css"), "utf8"), loader: "css" }, minify: true, write: false })).outputFiles[0].text;
const figure = construireFigure();

const page = readFileSync(join(ici, "src/index.html"), "utf8")
  .replace("/*CSS*/", () => css)
  .replace("<!--FIGURE-->", () => figure.svg)
  .replace("/*FIGURE_META*/", () => JSON.stringify({ manometres: figure.manometres }))
  .replace("/*JS*/", () => code);
if (/\b(src|href)=["']https?:/i.test(page)) throw new Error("ressource externe détectée : le jeu doit rester hors-ligne");

const sortie = join(ici, "dist/index.html");
mkdirSync(dirname(sortie), { recursive: true });
writeFileSync(sortie, page);
const taille = statSync(sortie).size;
console.log(`dist/index.html : ${(taille / 1024).toFixed(0)} Kio (budget ${BUDGET_OCTETS / 1024} Kio)`);
if (taille > BUDGET_OCTETS) { console.error("budget de 2 Mo dépassé"); process.exit(1); }
