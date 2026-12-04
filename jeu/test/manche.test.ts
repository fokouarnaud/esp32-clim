// Séries, tirage déterministe et construction d'une manche (US-H3.3 CA4, NJ4).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { creerAlea } from "../src/logique/alea.ts";
import { decoderSeries } from "../src/logique/series.ts";
import { tirerManche } from "../src/logique/manche.ts";
import { NIVEAUX, type ReglesJeu } from "../src/logique/modele.ts";
import { coderSymptomes } from "../src/logique/symptomes.ts";

const lire = (nom: string) => JSON.parse(readFileSync(new URL(`../donnees/${nom}`, import.meta.url), "utf-8"));
const { series, reference_saine } = decoderSeries(lire("series.json"));
const regles: ReglesJeu = lire("regles_jeu.json");
const niveau = (code: string) => NIVEAUX.find((n) => n.code === code)!;

test("même graine, même suite de nombres ; graines différentes, suites différentes", () => {
  const a = creerAlea(42), b = creerAlea(42), c = creerAlea(43);
  const sa = [a(), a(), a()], sb = [b(), b(), b()], sc = [c(), c(), c()];
  assert.deepEqual(sa, sb);
  assert.notDeepEqual(sa, sc);
  for (const x of sa) assert.ok(x >= 0 && x < 1);
});

test("les séries décodées exposent t, voies, grandeurs et voies invalides", () => {
  assert.equal(series.length, 11);
  const f10 = series.find((s) => s.scenario_code === "F10")!;
  const e = f10.echantillons[0];
  assert.equal(typeof e.t, "number");
  assert.equal(e.v.P_BP, null);
  assert.equal(e.g.BP, null);
  assert.deepEqual(e.invalides, ["P_BP"]);
  assert.ok(reference_saine.SH.ecart_type > 0);
});

test("une manche est entièrement déterminée par sa graine", () => {
  assert.deepEqual(tirerManche(niveau("P1"), series, regles, 7), tirerManche(niveau("P1"), series, regles, 7));
});

test("le cas tiré appartient aux cas possibles du niveau", () => {
  for (let graine = 1; graine <= 40; graine++) {
    const m = tirerManche(niveau("P1"), series, regles, graine);
    assert.ok(["F1", "F6"].includes(m.scenario_code), m.scenario_code);
    assert.equal(m.niveau_code, "P1");
    assert.equal(m.graine, graine);
  }
});

test("sur une paire, les deux cas sortent selon la graine", () => {
  const cas = new Set(Array.from({ length: 40 }, (_, g) => tirerManche(niveau("P1"), series, regles, g + 1).scenario_code));
  assert.deepEqual([...cas].sort(), ["F1", "F6"]);
});

test("l'instant tiré est un échantillon réel de la série du cas", () => {
  const m = tirerManche(niveau("N6"), series, regles, 3);
  const s = series.find((x) => x.id === m.serie_id)!;
  assert.equal(s.scenario_code, "F6");
  assert.ok(s.echantillons.some((e) => e.t === m.instant_t));
});

test("les valeurs sont celles de l'échantillon simulé, sans bruit ajouté (voies et grandeurs cohérentes)", () => {
  for (let graine = 1; graine <= 20; graine++) {
    const m = tirerManche(niveau("N1"), series, regles, graine);
    const origine = series.find((x) => x.id === m.serie_id)!.echantillons.find((e) => e.t === m.instant_t)!;
    assert.deepEqual(m.grandeurs, origine.g);
    assert.deepEqual(m.voies, origine.v);
  }
});

test("deux graines différentes donnent en général des instants différents", () => {
  const instants = new Set(Array.from({ length: 30 }, (_, g) => tirerManche(niveau("N1"), series, regles, g + 1).instant_t));
  assert.ok(instants.size >= 20, `${instants.size} instants distincts`);
});

test("une voie invalide reste null, jamais 0", () => {
  const m = tirerManche(niveau("N10"), series, regles, 5);
  assert.equal(m.voies.P_BP, null);
  assert.equal(m.grandeurs.BP, null);
  assert.deepEqual(m.invalides, ["P_BP"]);
});

test("le bruit ne crée jamais de faux symptôme sur NORMAL (200 graines)", () => {
  const moteur = lire("catalogue.json").moteur;
  for (let graine = 1; graine <= 200; graine++) {
    const m = tirerManche(niveau("N0"), series, regles, graine);
    const s = coderSymptomes(m.grandeurs, reference_saine, moteur);
    const anomalies = Object.entries(s).filter(([, t]) => t === "H" || t === "B");
    assert.deepEqual(anomalies, [], `graine ${graine}`);
  }
});

test("la réponse attendue est le diagnostic du moteur DDF pour la série", () => {
  const m = tirerManche(niveau("N3"), series, regles, 11);
  assert.equal(m.diagnostic_attendu, "F3");
  assert.equal(tirerManche(niveau("N0"), series, regles, 11).diagnostic_attendu, "NORMAL");
});

test("un niveau dont le cas n'a aucune série lève une erreur explicite", () => {
  const sansF6 = series.filter((s) => s.scenario_code !== "F6");
  assert.throws(() => tirerManche(niveau("N6"), sansF6, regles, 1), /aucune série pour le cas F6/);
});
