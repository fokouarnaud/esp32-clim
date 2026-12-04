// Modèle de données du jeu (PRD-8.4) : constantes figées et validation des fichiers JSON.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  CODES_CAS,
  GRANDEURS,
  ORGANES,
  NIVEAUX,
  validerReglesJeu,
  validerCatalogue,
  validerIndiceTerrain,
  type ReglesJeu,
  type Catalogue,
} from "../src/logique/modele.ts";

const reglesValides = (): ReglesJeu => ({
  budget_points: 100,
  cout_par_famille: { mesure: 5, toucher: 8, visuel: 8, courbe: 12 },
  bareme_etoiles: { seuil_2: 60, seuil_3: 85 },
  etoiles_deblocage: 2,
  nb_manches_examen: 11,
  temps_cible_s: 180,
});

const catalogueValide = (): Catalogue => ({
  version: 1,
  grandeurs: [...GRANDEURS],
  moteur: {
    k_sigma: 3,
    seuil_score: 0.85,
    courant_nominal_a: 3,
    planchers: Object.fromEntries(GRANDEURS.map((g) => [g, 1])) as Record<string, number>,
  },
  defauts: CODES_CAS.filter((c) => c !== "NORMAL").map((code) => ({
    code,
    libelle: `libellé ${code}`,
    gravite: "alerte",
    causes: "causes",
    consequences: "conséquences",
    actions_depannage: ["Action A", "Action B"],
    symptomes: Object.fromEntries(GRANDEURS.map((g) => [g, "X"])),
  })),
});

test("les grandeurs suivent l'ordre de la matrice firmware (reference.h)", () => {
  assert.deepEqual(GRANDEURS, ["BP", "HP", "SH", "SC", "APP_CD", "DT_REF", "I_CMP", "I_VEV", "T_AMB", "U_SEC"]);
});

test("les cas jouables sont NORMAL puis F1 à F10", () => {
  assert.deepEqual(CODES_CAS, ["NORMAL", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10"]);
});

test("les organes de la figure ont les codes figés du PRD-8.4", () => {
  assert.deepEqual(
    ORGANES.map((o) => o.code),
    ["CMP", "CDS", "VCD", "FDS", "CAP", "EVA", "VEV", "ASP", "PORTE", "RES_DEG", "MANIFOLD"],
  );
});

test("la carte compte 17 niveaux N0, N1-N10, P1-P5, EX dans l'ordre", () => {
  const codes = NIVEAUX.map((n) => n.code);
  assert.deepEqual(codes, [
    "N0", "N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N10",
    "P1", "P2", "P3", "P4", "P5", "EX",
  ]);
});

test("chaque niveau a pour prérequis le niveau précédent, N0 aucun", () => {
  assert.equal(NIVEAUX[0].prerequis, null);
  for (let i = 1; i < NIVEAUX.length; i++) assert.equal(NIVEAUX[i].prerequis, NIVEAUX[i - 1].code);
});

test("le niveau Nk porte sur le seul défaut Fk", () => {
  for (let k = 1; k <= 10; k++) {
    const n = NIVEAUX.find((x) => x.code === `N${k}`)!;
    assert.equal(n.type, "defaut");
    assert.deepEqual(n.cas_possibles, [`F${k}`]);
  }
});

test("les paires confusables sont F1/F6, F4/F5, F2/F3, F7/F1, F8/F4", () => {
  const paires = NIVEAUX.filter((n) => n.type === "paire").map((n) => n.cas_possibles);
  assert.deepEqual(paires, [["F1", "F6"], ["F4", "F5"], ["F2", "F3"], ["F7", "F1"], ["F8", "F4"]]);
});

test("N0 porte sur NORMAL et l'examen sur les 11 cas", () => {
  assert.deepEqual(NIVEAUX[0].cas_possibles, ["NORMAL"]);
  const ex = NIVEAUX.at(-1)!;
  assert.equal(ex.type, "examen");
  assert.deepEqual(ex.cas_possibles, [...CODES_CAS]);
});

test("des règles de jeu complètes sont acceptées", () => {
  assert.deepEqual(validerReglesJeu(reglesValides()), []);
});

test("un seuil de déblocage hors 1..3 est refusé", () => {
  const r = { ...reglesValides(), etoiles_deblocage: 4 };
  assert.match(validerReglesJeu(r).join("\n"), /etoiles_deblocage/);
});

test("un coût d'indice négatif est refusé", () => {
  const r = reglesValides();
  r.cout_par_famille.toucher = -1;
  assert.match(validerReglesJeu(r).join("\n"), /cout_par_famille\.toucher/);
});

test("un barème où le seuil 3 étoiles est sous le seuil 2 est refusé", () => {
  const r = { ...reglesValides(), bareme_etoiles: { seuil_2: 80, seuil_3: 50 } };
  assert.match(validerReglesJeu(r).join("\n"), /bareme_etoiles/);
});

test("k_sigma est refusé dans les règles : il vient du moteur firmware (source unique)", () => {
  const r = { ...reglesValides(), k_sigma: 2 } as ReglesJeu;
  assert.match(validerReglesJeu(r).join("\n"),/k_sigma/);
});

test("un catalogue sans plancher pour une grandeur est refusé", () => {
  const c = catalogueValide();
  delete c.moteur.planchers.DT_REF;
  assert.match(validerCatalogue(c).join("\n"),/plancher.*DT_REF/);
});

test("un catalogue avec k_sigma non positif est refusé", () => {
  const c = catalogueValide();
  c.moteur.k_sigma = 0;
  assert.match(validerCatalogue(c).join("\n"),/k_sigma/);
});

test("un catalogue complet est accepté", () => {
  assert.deepEqual(validerCatalogue(catalogueValide()), []);
});

test("un catalogue sans F6 est refusé", () => {
  const c = catalogueValide();
  c.defauts = c.defauts.filter((d) => d.code !== "F6");
  assert.match(validerCatalogue(c).join("\n"), /F6/);
});

test("une tendance hors B/N/H/X est refusée", () => {
  const c = catalogueValide();
  c.defauts[0].symptomes.SH = "HH";
  assert.match(validerCatalogue(c).join("\n"), /F1.*SH/);
});

test("une ligne de matrice incomplète est refusée", () => {
  const c = catalogueValide();
  delete c.defauts[2].symptomes.U_SEC;
  assert.match(validerCatalogue(c).join("\n"), /F3.*U_SEC/);
});

test("un défaut sans action de dépannage est refusé", () => {
  const c = catalogueValide();
  c.defauts[4].actions_depannage = [];
  assert.match(validerCatalogue(c).join("\n"), /F5.*action/);
});

test("un indice terrain sourcé sur un organe connu est accepté", () => {
  const i = { defaut_code: "F6", organe_code: "FDS", famille: "toucher", observation: "Très froid, givré",
    explication: "Détente prématurée dans le filtre", source: "livre.pdf p. 12", valide_encadreur: false };
  assert.deepEqual(validerIndiceTerrain(i), []);
});

test("un indice terrain sans source est refusé", () => {
  const i = { defaut_code: "F1", organe_code: "CDS", famille: "toucher", observation: "Tiède",
    explication: "Peu de chaleur à évacuer", source: " ", valide_encadreur: false };
  assert.match(validerIndiceTerrain(i).join("\n"), /source/);
});

test("un indice terrain sur un organe inconnu ou une famille inconnue est refusé", () => {
  const i = { defaut_code: "F1", organe_code: "VANNE", famille: "odeur", observation: "x",
    explication: "y", source: "z", valide_encadreur: true };
  const e = validerIndiceTerrain(i).join("\n");
  assert.match(e, /organe/);
  assert.match(e, /famille/);
});

// Couverture des branches de validation (DoD PRD-8.7 §2) : un cas fautif par règle.
const casReglesFautives: [string, Partial<ReglesJeu>, RegExp][] = [
  ["budget nul", { budget_points: 0 }, /budget_points/],
  ["seuil 3 au-delà de 100", { bareme_etoiles: { seuil_2: 60, seuil_3: 120 } }, /bareme_etoiles/],
  ["nombre de manches non entier", { nb_manches_examen: 2.5 }, /nb_manches_examen/],
  ["temps cible nul", { temps_cible_s: 0 }, /temps_cible_s/],
];
for (const [nom, ecart, motif] of casReglesFautives)
  test(`règles refusées : ${nom}`, () => assert.match(validerReglesJeu({ ...reglesValides(), ...ecart }).join("\n"), motif));

test("règles refusées : barème absent", () => {
  const r = reglesValides() as Partial<ReglesJeu>;
  delete r.bareme_etoiles;
  assert.match(validerReglesJeu(r as ReglesJeu).join("\n"), /bareme_etoiles/);
});

test("catalogue refusé : seuil_score hors ]0 ; 1] et courant nominal nul", () => {
  const c = catalogueValide();
  c.moteur.seuil_score = 1.5;
  c.moteur.courant_nominal_a = 0;
  const e = validerCatalogue(c).join("\n");
  assert.match(e, /seuil_score/);
  assert.match(e, /courant_nominal_a/);
});

test("catalogue refusé : bloc moteur absent", () => {
  const c = catalogueValide() as Partial<Catalogue>;
  delete c.moteur;
  assert.match(validerCatalogue(c as Catalogue).join("\n"), /k_sigma/);
});

test("indice terrain refusé : défaut inconnu, textes vides, validation non booléenne", () => {
  const e = validerIndiceTerrain({ defaut_code: "F11", organe_code: "CDS", famille: "visuel", observation: "",
    explication: "", source: "x", valide_encadreur: "oui" as unknown as boolean }).join("\n");
  for (const m of [/defaut_code/, /observation/, /explication/, /valide_encadreur/]) assert.match(e, m);
});
