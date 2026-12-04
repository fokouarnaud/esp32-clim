// La page est entièrement traduisible : aucun texte visible ni attribut lu à l'écran
// (aria-label, title, description) sans clé de traduction, et toutes les clés existent.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { FR } from "../src/i18n/fr.ts";

const src = (f: string) => readFileSync(new URL(`../src/${f}`, import.meta.url), "utf8");
const html = src("index.html");
const VIDES = new Set(["meta", "link", "br", "img", "input", "hr", "source"]);
const IGNORES = new Set(["style", "script", "svg"]);

interface Noeud { tag: string; traduit: boolean; ignore: boolean }
function analyser(): { textes: string[]; attributs: string[]; cles: string[] } {
  const pile: Noeud[] = [];
  const textes: string[] = [], attributs: string[] = [], cles: string[] = [];
  const re = /<!--[\s\S]*?-->|<![^>]*>|<(\/?)([a-zA-Z][\w-]*)((?:[^>"']|"[^"]*"|'[^']*')*?)(\/?)>|([^<]+)/g;
  for (const m of html.matchAll(re)) {
    const [, ferme, tag, attrs = "", auto, texte] = m;
    const haut = pile[pile.length - 1];
    if (texte !== undefined) {
      if (texte.trim() && !(haut?.traduit || haut?.ignore)) textes.push(texte.trim());
      continue;
    }
    if (!tag) continue;
    if (ferme) { while (pile.length && pile.pop()!.tag !== tag.toLowerCase()); continue; }
    const a = (nom: string) => attrs.match(new RegExp(`\\s${nom}="([^"]*)"`))?.[1];
    for (const k of [a("data-i18n"), a("data-i18n-html")]) if (k) cles.push(k);
    const liste = (a("data-i18n-attr") ?? "").split(";").filter(Boolean).map((x) => x.split(":"));
    for (const [, k] of liste) cles.push(k);
    const traduits = new Set(liste.map(([n]) => n));
    for (const nom of ["aria-label", "title", "placeholder", "alt"]) if (a(nom) !== undefined && !traduits.has(nom)) attributs.push(`<${tag} ${nom}="${a(nom)}">`);
    if (tag === "meta" && a("name") === "description" && !traduits.has("content")) attributs.push("<meta name=description>");
    const n: Noeud = {
      tag: tag.toLowerCase(),
      traduit: Boolean(a("data-i18n") || a("data-i18n-html") || a("translate") === "no" || haut?.traduit),
      ignore: IGNORES.has(tag.toLowerCase()) || Boolean(haut?.ignore),
    };
    if (!auto && !VIDES.has(n.tag)) pile.push(n);
  }
  return { textes, attributs, cles };
}

test("aucun texte visible de la page sans clé data-i18n", () => {
  assert.deepEqual(analyser().textes, []);
});

test("aucun attribut lu à l'écran (aria-label, title, description) sans traduction", () => {
  assert.deepEqual(analyser().attributs, []);
});

test("toutes les clés utilisées par la page existent dans le dictionnaire", () => {
  assert.deepEqual(analyser().cles.filter((k) => !(k in FR)), []);
});

// ------------------------------------------------------------------ code de l'interface
const sansCommentaires = (s: string) => s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'\x60])\/\/.*$/gm, "$1");
const FICHIERS = ["app/main.ts", "app/textes.ts"];

test("le code de l'interface n'écrit aucune phrase en dur (tout passe par t())", () => {
  const fautifs: string[] = [];
  for (const f of FICHIERS) {
    const code = sansCommentaires(src(f));
    for (const m of code.matchAll(/(["'\x60])((?:\\.|(?!\1)[^\\])*?)\1/g)) {
      const avant = code.slice(Math.max(0, m.index! - 24), m.index!);
      if (/(class|setAttribute\("class",)\s*:?\s*$/.test(avant) || /import\s[^;]*from\s*$/.test(avant)) continue;
      const lit = m[2].replace(/\$\{[^}]*\}/g, " ");
      if (/[éèêàçùâîôûœ]/i.test(lit) || /\b[a-zA-Z]{3,}\s+[a-zA-Z]{2,}\b/.test(lit)) fautifs.push(`${f} : ${m[0]}`);
    }
  }
  assert.deepEqual(fautifs, []);
});

test("toutes les clés t(\"…\") écrites dans le code existent", () => {
  const cles = FICHIERS.flatMap((f) => [...src(f).matchAll(/\bt\(\s*"([^"]+)"/g)].map((m) => m[1]));
  assert.ok(cles.length > 30, "le code doit passer par t()");
  assert.deepEqual([...new Set(cles)].filter((k) => !(k in FR)), []);
});
