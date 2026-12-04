// Examen chronométré : tirage des cas, matrice de confusion, export CSV (US-H3.7).
import { test } from "node:test";
import assert from "node:assert/strict";
import { ordreExamen, bilanExamen, exporterCsv, EN_TETE_CSV, type ManchePassee } from "../src/logique/examen.ts";
import { CODES_CAS } from "../src/logique/modele.ts";

const passee = (reel: string, choisi: string, etoiles: 0 | 1 | 2 | 3 = 3, duree_s = 30): ManchePassee =>
  ({ cas_reel: reel, cas_choisi: choisi, action_ok: etoiles >= 2, etoiles, duree_s } as ManchePassee);

test("11 manches : chaque cas une fois, dans un ordre tiré", () => {
  const o = ordreExamen(5, 11);
  assert.equal(o.length, 11);
  assert.deepEqual([...o].sort(), [...CODES_CAS].sort());
  assert.notDeepEqual(o, [...CODES_CAS]);
});

test("même graine, même ordre ; autre graine, autre ordre", () => {
  assert.deepEqual(ordreExamen(9, 11), ordreExamen(9, 11));
  assert.notDeepEqual(ordreExamen(9, 11), ordreExamen(10, 11));
});

test("plus de 11 manches : chaque cas revient avant qu'un autre sorte trois fois", () => {
  const o = ordreExamen(3, 22);
  for (const c of CODES_CAS) assert.equal(o.filter((x) => x === c).length, 2, c);
});

test("le bilan compte les bonnes réponses, la durée et la matrice de confusion", () => {
  const b = bilanExamen([passee("F1", "F1", 3, 40), passee("F6", "F1", 0, 50), passee("NORMAL", "NORMAL", 2, 10)]);
  assert.equal(b.bonnes, 2);
  assert.equal(b.total, 3);
  assert.equal(b.score_pct, 67);
  assert.equal(b.duree_s, 100);
  assert.equal(b.confusion.F6.F1, 1);
  assert.equal(b.confusion.F1.F1, 1);
  assert.equal(b.confusion.F1.F6, 0);
  assert.deepEqual(Object.keys(b.confusion), [...CODES_CAS]);
});

test("un examen vide donne un score nul, sans division par zéro", () => {
  assert.equal(bilanExamen([]).score_pct, 0);
});

test("l'export CSV suit le format PRD-8.4 : séparateur ;, décimale point, une ligne par manche", () => {
  const csv = exporterCsv([passee("F1", "F6", 0, 12.5)], "2026-12-04T10:00:00Z", "Aline");
  const lignes = csv.trimEnd().split("\n");
  assert.equal(lignes[0], EN_TETE_CSV);
  assert.equal(EN_TETE_CSV, "date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s");
  assert.equal(lignes[1], "2026-12-04T10:00:00Z;Aline;F1;F6;0;0;12.5");
});

test("un pseudo dangereux pour un tableur est neutralisé et le séparateur retiré", () => {
  const csv = exporterCsv([passee("F1", "F1")], "d", "=HYPERLINK(\"x\";1)");
  const profil = csv.split("\n")[1].split(";")[1];
  assert.ok(profil.startsWith("'="), profil);
  assert.equal(csv.split("\n")[1].split(";").length, 7);
});
