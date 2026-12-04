// Progression, déblocage et persistance locale (US-H3.2, PRD-8.4 Profil / ResultatNiveau).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  progressionVide,
  enregistrerResultat,
  niveauDebloque,
  sauvegarder,
  charger,
  CLE_STOCKAGE,
  type Stockage,
} from "../src/logique/progression.ts";

const DEBLOCAGE = 2;
const stockageMemoire = (): Stockage & { donnees: Map<string, string> } => {
  const donnees = new Map<string, string>();
  return { donnees, getItem: (k) => donnees.get(k) ?? null, setItem: (k, v) => void donnees.set(k, v) };
};

test("une progression neuve n'ouvre que N0", () => {
  const p = progressionVide("2026-12-04");
  assert.equal(niveauDebloque(p, "N0", DEBLOCAGE), true);
  assert.equal(niveauDebloque(p, "N1", DEBLOCAGE), false);
  assert.equal(niveauDebloque(p, "EX", DEBLOCAGE), false);
});

test("le profil local n'exige aucune donnée personnelle", () => {
  const p = progressionVide("2026-12-04");
  assert.equal(p.profil.pseudo, "");
  assert.equal(p.profil.cree_le, "2026-12-04");
});

test("2 étoiles sur N0 débloquent N1, 1 étoile non", () => {
  const p1 = enregistrerResultat(progressionVide("d"), "N0", 1, "d");
  assert.equal(niveauDebloque(p1, "N1", DEBLOCAGE), false);
  const p2 = enregistrerResultat(p1, "N0", 2, "d");
  assert.equal(niveauDebloque(p2, "N1", DEBLOCAGE), true);
  assert.equal(niveauDebloque(p2, "N2", DEBLOCAGE), false);
});

test("le meilleur score est conservé et les tentatives comptées", () => {
  let p = progressionVide("d");
  p = enregistrerResultat(p, "N0", 3, "2026-12-01");
  p = enregistrerResultat(p, "N0", 1, "2026-12-02");
  assert.deepEqual(p.resultats.N0, { meilleures_etoiles: 3, tentatives: 2, derniere_date: "2026-12-02" });
});

test("enregistrer ne modifie pas la progression d'origine", () => {
  const p = progressionVide("d");
  enregistrerResultat(p, "N0", 3, "d");
  assert.deepEqual(p.resultats, {});
});

test("un code de niveau inconnu n'est jamais débloqué ni enregistré", () => {
  const p = progressionVide("d");
  assert.equal(niveauDebloque(p, "N99", DEBLOCAGE), false);
  assert.throws(() => enregistrerResultat(p, "N99", 3, "d"), /niveau inconnu/);
});

test("des étoiles hors 0..3 sont refusées", () => {
  assert.throws(() => enregistrerResultat(progressionVide("d"), "N0", 4 as 3, "d"), /étoiles/);
});

test("sauvegarder puis charger restitue la progression", () => {
  const s = stockageMemoire();
  const p = enregistrerResultat(progressionVide("d"), "N0", 2, "d");
  sauvegarder(s, p);
  assert.ok(s.donnees.has(CLE_STOCKAGE));
  assert.deepEqual(charger(s, "x"), p);
});

test("sans sauvegarde, charger renvoie une progression neuve", () => {
  assert.deepEqual(charger(stockageMemoire(), "2026-12-04"), progressionVide("2026-12-04"));
});

test("une sauvegarde corrompue ou d'une autre version n'empêche pas de jouer", () => {
  const s = stockageMemoire();
  s.setItem(CLE_STOCKAGE, "{pas du json");
  assert.deepEqual(charger(s, "d"), progressionVide("d"));
  s.setItem(CLE_STOCKAGE, JSON.stringify({ version: 999, profil: {}, resultats: {} }));
  assert.deepEqual(charger(s, "d"), progressionVide("d"));
});
