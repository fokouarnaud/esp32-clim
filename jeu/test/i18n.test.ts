// Bilinguisme FR/EN du jeu : choix de la langue, traduction, nombres, dictionnaires complets.
import { test } from "node:test";
import assert from "node:assert/strict";
import { LANGUES, choisirLangue, creerTraducteur, formaterNombre, pluriel } from "../src/i18n/langue.ts";
import { FR } from "../src/i18n/fr.ts";
import { EN } from "../src/i18n/en.ts";
import { CODES_CAS, FAMILLES_INDICE, GRANDEURS, ORGANES } from "../src/logique/modele.ts";

const placeholders = (s: string): string[] => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

test("les deux langues proposées sont le français puis l'anglais", () => {
  assert.deepEqual(LANGUES, ["fr", "en"]);
});

test("la langue de l'adresse (?lang=en) passe avant tout le reste", () => {
  assert.equal(choisirLangue({ url: "?lang=en", stockee: "fr", navigateur: ["fr-FR"] }), "en");
  assert.equal(choisirLangue({ url: "?x=1&lang=fr", stockee: "en", navigateur: ["en-US"] }), "fr");
});

test("sans paramètre d'adresse, la langue choisie et mémorisée l'emporte", () => {
  assert.equal(choisirLangue({ url: "", stockee: "en", navigateur: ["fr-FR"] }), "en");
});

test("sinon le navigateur décide, et le français reste la langue par défaut", () => {
  assert.equal(choisirLangue({ url: "", stockee: null, navigateur: ["en-GB", "fr"] }), "en");
  assert.equal(choisirLangue({ url: "", stockee: null, navigateur: ["de-DE"] }), "fr");
  assert.equal(choisirLangue({ url: "", stockee: null, navigateur: [] }), "fr");
});

test("une langue inconnue, dans l'adresse ou mémorisée, est ignorée", () => {
  assert.equal(choisirLangue({ url: "?lang=de", stockee: "es", navigateur: ["en"] }), "en");
});

test("le traducteur remplace les paramètres {nom}", () => {
  const t = creerTraducteur({ a: "Bonjour {qui}, {n} points" }, {});
  assert.equal(t("a", { qui: "Arnaud", n: 12 }), "Bonjour Arnaud, 12 points");
});

test("une clé absente de la langue retombe sur le français, puis s'affiche entre crochets", () => {
  const t = creerTraducteur({}, { b: "repli" });
  assert.equal(t("b"), "repli");
  assert.equal(t("inconnue"), "⟦inconnue⟧");
});

test("pluriel : le français met un s au-delà de 1, l'anglais partout sauf 1", () => {
  assert.equal(pluriel(0, "fr"), ""); assert.equal(pluriel(2, "fr"), "s");
  assert.equal(pluriel(0, "en"), "s"); assert.equal(pluriel(1, "en"), "");
});

test("les nombres suivent la langue : virgule en français, point en anglais", () => {
  assert.equal(formaterNombre(2.5, 1, "fr"), "2,5");
  assert.equal(formaterNombre(2.5, 1, "en"), "2.5");
  assert.equal(formaterNombre(230, 0, "en"), "230");
});

test("le dictionnaire anglais a exactement les clés du français", () => {
  assert.deepEqual(Object.keys(EN).sort(), Object.keys(FR).sort());
});

test("aucune traduction vide, et les mêmes paramètres {nom} dans les deux langues", () => {
  for (const [cle, fr] of Object.entries(FR)) {
    assert.ok(fr.trim(), `FR vide : ${cle}`);
    assert.ok(EN[cle]?.trim(), `EN vide : ${cle}`);
    assert.deepEqual(placeholders(EN[cle]), placeholders(fr), `paramètres différents : ${cle}`);
  }
});

test("l'anglais ne contient pas de texte français resté tel quel (lettres accentuées)", () => {
  const restes = Object.entries(EN).filter(([, v]) => /[éèêàçùâîôûœ]/i.test(v)).map(([k]) => k);
  assert.deepEqual(restes, []);
});

test("chaque cas, organe, grandeur, famille d'indice, teinte et phase du flux a son libellé", () => {
  const attendues = [
    ...CODES_CAS.filter((c) => c === "NORMAL").map((c) => `cas.${c}`),
    ...ORGANES.map((o) => `organe.${o.code}`),
    ...GRANDEURS.map((g) => `grandeur.${g}`),
    ...FAMILLES_INDICE.map((f) => `famille.${f}`),
    ...["chaud", "tiede", "froid", "glace"].flatMap((t) => [`teinte.${t}`, `teinte_court.${t}`]),
    ...["H", "B", "N", "X"].flatMap((t) => [`tendance.${t}`, `tendance_court.${t}`, `symbole.${t}`]),
    ...["vapeur-chaude", "liquide", "detente", "evaporation", "vapeur-froide"].map((p) => `phase.${p}`),
    "niveau.N0", "niveau.EX", "niveau.paire",
  ];
  assert.deepEqual(attendues.filter((k) => !(k in FR)), []);
});
