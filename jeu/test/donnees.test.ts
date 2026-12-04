// Les fichiers de jeu/donnees/ respectent le modèle (PRD-8.4) : générés ou rédigés, ils sont validés ici.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { validerCatalogue, validerReglesJeu, CODES_CAS, GRANDEURS } from "../src/logique/modele.ts";

const lire = (nom: string) => JSON.parse(readFileSync(new URL(`../donnees/${nom}`, import.meta.url), "utf-8"));

test("catalogue.json généré du firmware est conforme au modèle", () => {
  assert.deepEqual(validerCatalogue(lire("catalogue.json")), []);
});

test("regles_jeu.json est conforme et débloque à 2 étoiles avec 11 manches d'examen", () => {
  const r = lire("regles_jeu.json");
  assert.deepEqual(validerReglesJeu(r), []);
  assert.equal(r.etoiles_deblocage, 2);
  assert.equal(r.nb_manches_examen, 11);
});

test("series.json couvre les 11 cas avec une référence saine pour chaque grandeur", () => {
  const s = lire("series.json");
  assert.deepEqual(s.series.map((x: { scenario_code: string }) => x.scenario_code), [...CODES_CAS]);
  assert.deepEqual(Object.keys(s.reference_saine).sort(), [...GRANDEURS].sort());
});
