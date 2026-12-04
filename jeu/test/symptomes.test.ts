// Codage des symptômes ↑/=/↓ : portage fidèle de coderSymptome (firmware diagnostic/matrice.cpp).
import { test } from "node:test";
import assert from "node:assert/strict";
import { coderSymptome, coderSymptomes } from "../src/logique/symptomes.ts";
import { GRANDEURS, type ConstantesMoteur } from "../src/logique/modele.ts";

const ref = { moyenne: 10, ecart_type: 0.5, n: 100 };

test("une mesure invalide (null) est codée X, jamais comme une baisse", () => {
  assert.equal(coderSymptome(null, ref, 3, 1), "X");
});

test("au-delà de k·σ au-dessus de la référence : hausse", () => {
  assert.equal(coderSymptome(11.6, ref, 3, 1), "H");
});

test("au-delà de k·σ au-dessous de la référence : baisse", () => {
  assert.equal(coderSymptome(8.4, ref, 3, 1), "B");
});

test("dans la bande ±k·σ : normal", () => {
  assert.equal(coderSymptome(11.4, ref, 3, 1), "N");
  assert.equal(coderSymptome(8.6, ref, 3, 1), "N");
});

test("le plancher l'emporte quand k·σ est plus petit", () => {
  const serree = { moyenne: 10, ecart_type: 0.01, n: 100 };
  assert.equal(coderSymptome(10.9, serree, 3, 1), "N");
  assert.equal(coderSymptome(11.1, serree, 3, 1), "H");
});

test("l'écart égal au seuil reste normal (inégalité stricte du firmware)", () => {
  assert.equal(coderSymptome(11.5, ref, 3, 1), "N");
});

test("coderSymptomes code les 10 grandeurs avec le plancher de chacune", () => {
  const moteur: ConstantesMoteur = {
    k_sigma: 3, seuil_score: 0.85, courant_nominal_a: 3,
    planchers: Object.fromEntries(GRANDEURS.map((g) => [g, g === "U_SEC" ? 5 : 1])),
  };
  const reference = Object.fromEntries(GRANDEURS.map((g) => [g, { moyenne: 0, ecart_type: 0, n: 1 }]));
  const valeurs = Object.fromEntries(GRANDEURS.map((g) => [g, 2])) as Record<string, number | null>;
  valeurs.SH = null;
  const s = coderSymptomes(valeurs, reference, moteur);
  assert.equal(s.BP, "H");
  assert.equal(s.U_SEC, "N");
  assert.equal(s.SH, "X");
  assert.deepEqual(Object.keys(s), [...GRANDEURS]);
});
