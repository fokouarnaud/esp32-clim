// Budget d'indices et notation d'une manche (US-H3.3 CA1/CA3, US-H3.6).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { ouvrirIndice, noterManche, actionsCorrectes, ACTION_AUCUNE, type EtatEnquete } from "../src/logique/notation.ts";
import { VOIES_DE_GRANDEUR, GRANDEURS, type ReglesJeu, type Catalogue } from "../src/logique/modele.ts";

const lire = (nom: string) => JSON.parse(readFileSync(new URL(`../donnees/${nom}`, import.meta.url), "utf-8"));
const catalogue: Catalogue = lire("catalogue.json");
// Barème fixé ici pour que les tests ne dépendent pas des réglages de regles_jeu.json.
const regles: ReglesJeu = {
  budget_points: 100,
  cout_par_famille: { mesure: 5, toucher: 8, visuel: 8, courbe: 12 },
  bareme_etoiles: { seuil_2: 60, seuil_3: 85 },
  etoiles_deblocage: 2,
  nb_manches_examen: 11,
  temps_cible_s: 180,
};
const enquete = (attendu: string, invalides: string[] = []): EtatEnquete =>
  ({ diagnostic_attendu: attendu as EtatEnquete["diagnostic_attendu"], invalides, indices: [], points: 100 });
const actionF1 = actionsCorrectes("F1", catalogue)[0];

test("chaque grandeur dépend de voies PRD-4 connues (SC = P_HP et T_LIQ)", () => {
  assert.deepEqual(Object.keys(VOIES_DE_GRANDEUR), [...GRANDEURS]);
  assert.deepEqual(VOIES_DE_GRANDEUR.SC, ["P_HP", "T_LIQ"]);
  assert.deepEqual(VOIES_DE_GRANDEUR.SH, ["T_ASP", "P_BP"]);
});

test("ouvrir un indice débite son coût", () => {
  const e = ouvrirIndice(enquete("F1"), { famille: "toucher", cible: "FDS" }, regles);
  assert.ok(e.ok);
  assert.equal(e.etat.points, 92);
  assert.equal(e.etat.indices.length, 1);
});

test("rouvrir le même indice ne coûte rien", () => {
  const a = ouvrirIndice(enquete("F1"), { famille: "mesure", cible: "SC" }, regles);
  assert.ok(a.ok);
  const b = ouvrirIndice(a.etat, { famille: "mesure", cible: "SC" }, regles);
  assert.ok(b.ok);
  assert.equal(b.etat.points, 95);
  assert.equal(b.etat.indices.length, 1);
});

test("un indice plus cher que les points restants est refusé sans débit", () => {
  const e = { ...enquete("F1"), points: 4 };
  const r = ouvrirIndice(e, { famille: "mesure", cible: "BP" }, regles);
  assert.equal(r.ok, false);
  assert.equal(r.etat.points, 4);
});

test("l'état d'enquête d'origine n'est jamais modifié (état immuable)", () => {
  const e = enquete("F1");
  ouvrirIndice(e, { famille: "mesure", cible: "BP" }, regles);
  assert.equal(e.points, 100);
  assert.equal(e.indices.length, 0);
});

test("mauvais défaut : 0 étoile, quelles que soient l'action et la rapidité", () => {
  const n = noterManche(enquete("F1"), { defaut: "F6", action: actionF1, duree_s: 10 }, regles, catalogue);
  assert.equal(n.etoiles, 0);
  assert.equal(n.defaut_ok, false);
});

test("bon défaut, mauvaise action : 1 étoile", () => {
  const n = noterManche(enquete("F1"), { defaut: "F1", action: actionsCorrectes("F3", catalogue)[0], duree_s: 10 }, regles, catalogue);
  assert.equal(n.etoiles, 1);
  assert.equal(n.action_ok, false);
});

test("bon défaut, bonne action, peu d'indices et rapide : 3 étoiles", () => {
  const n = noterManche({ ...enquete("F1"), points: 90 }, { defaut: "F1", action: actionF1, duree_s: 60 }, regles, catalogue);
  assert.equal(n.etoiles, 3);
});

test("bon défaut et bonne action mais trop lent : 2 étoiles", () => {
  const n = noterManche({ ...enquete("F1"), points: 90 }, { defaut: "F1", action: actionF1, duree_s: 400 }, regles, catalogue);
  assert.equal(n.etoiles, 2);
});

test("bonne réponse après trop d'indices (points sous le seuil 2) : 1 étoile", () => {
  const n = noterManche({ ...enquete("F1"), points: 50 }, { defaut: "F1", action: actionF1, duree_s: 60 }, regles, catalogue);
  assert.equal(n.etoiles, 1);
});

test("une action de dépannage est juste si elle figure dans les actions du défaut attendu", () => {
  assert.ok(actionsCorrectes("F6", catalogue).length > 0);
  assert.deepEqual(actionsCorrectes("NORMAL", catalogue), [ACTION_AUCUNE]);
});

test("NORMAL bien reconnu avec « aucune intervention » : action juste", () => {
  const n = noterManche({ ...enquete("NORMAL"), points: 95 }, { defaut: "NORMAL", action: ACTION_AUCUNE, duree_s: 30 }, regles, catalogue);
  assert.equal(n.action_ok, true);
  assert.equal(n.etoiles, 3);
});

test("F10 trouvé sans avoir consulté la voie invalide : deviné, 1 étoile au plus", () => {
  const n = noterManche({ ...enquete("F10", ["P_BP"]), points: 95 },
    { defaut: "F10", action: actionsCorrectes("F10", catalogue)[0], duree_s: 30 }, regles, catalogue);
  assert.equal(n.etoiles, 1);
  assert.equal(n.voie_invalide_vue, false);
});

test("F10 trouvé après avoir mesuré une grandeur issue de la voie invalide : étoiles normales", () => {
  const r = ouvrirIndice(enquete("F10", ["P_BP"]), { famille: "mesure", cible: "SH" }, regles);
  const n = noterManche(r.etat, { defaut: "F10", action: actionsCorrectes("F10", catalogue)[0], duree_s: 30 }, regles, catalogue);
  assert.equal(n.voie_invalide_vue, true);
  assert.equal(n.etoiles, 3);
});

test("la note renvoie points restants et pourcentage du budget", () => {
  const n = noterManche({ ...enquete("F1"), points: 70 }, { defaut: "F1", action: actionF1, duree_s: 60 }, regles, catalogue);
  assert.equal(n.points, 70);
  assert.equal(n.pourcentage, 70);
});

test("un cas absent du catalogue n'a aucune action juste", () => {
  assert.deepEqual(actionsCorrectes("F11" as "F1", catalogue), []);
});

test("mesurer directement la voie invalide (code de voie) compte comme l'avoir vue", () => {
  const r = ouvrirIndice(enquete("F10", ["P_BP"]), { famille: "mesure", cible: "P_BP" }, regles);
  const n = noterManche(r.etat, { defaut: "F10", action: actionsCorrectes("F10", catalogue)[0], duree_s: 30 }, regles, catalogue);
  assert.equal(n.voie_invalide_vue, true);
});

test("toucher l'organe d'une sonde morte ne révèle pas la panne de sonde", () => {
  const r = ouvrirIndice(enquete("F10", ["P_BP"]), { famille: "toucher", cible: "ASP" }, regles);
  const n = noterManche(r.etat, { defaut: "F10", action: actionsCorrectes("F10", catalogue)[0], duree_s: 30 }, regles, catalogue);
  assert.equal(n.voie_invalide_vue, false);
  assert.equal(n.etoiles, 1);
});
