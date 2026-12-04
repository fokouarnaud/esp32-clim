// État de la figure isométrique par cas (US-H3.4 CA2, entité EtatFigure du PRD-8.4).
import { test } from "node:test";
import assert from "node:assert/strict";
import { etatFigure } from "../src/logique/etat_figure.ts";
import { CODES_CAS, ORGANES } from "../src/logique/modele.ts";

test("les 11 états sont distincts deux à deux", () => {
  const vus = new Set(CODES_CAS.map((c) => JSON.stringify(etatFigure(c))));
  assert.equal(vus.size, 11);
});

test("chaque état donne une teinte à chaque organe de la figure", () => {
  for (const c of CODES_CAS)
    assert.deepEqual(Object.keys(etatFigure(c).teintes).sort(), ORGANES.map((o) => o.code).sort(), c);
});

test("NORMAL : évaporateur alimenté sur toute sa longueur, ventilateurs en marche", () => {
  const e = etatFigure("NORMAL");
  assert.ok(e.front_evaporation >= 0.9);
  assert.deepEqual(e.ventilateurs, { VCD: "marche", VEV: "marche" });
  assert.deepEqual(e.huile, []);
});

test("F1 fuite : tout le liquide s'évapore dans les premiers centimètres, givre seulement à l'entrée", () => {
  const e = etatFigure("F1");
  assert.ok(e.front_evaporation <= 0.25);
  assert.equal(e.givre.EVA, "entree");
});

test("F1 fuite : condenseur et filtre tièdes, traces d'huile", () => {
  const e = etatFigure("F1");
  assert.equal(e.teintes.CDS, "tiede");
  assert.equal(e.teintes.FDS, "tiede");
  assert.ok(e.huile.length > 0);
});

test("F6 bouchon : filtre très froid ou givré, condenseur chaud, évaporateur sous-alimenté", () => {
  const e = etatFigure("F6");
  assert.equal(e.teintes.FDS, "glace");
  assert.equal(e.givre.FDS, "total");
  assert.equal(e.teintes.CDS, "chaud");
  assert.ok(e.front_evaporation <= 0.25);
  assert.deepEqual(e.huile, []);
});

test("F5 : ventilateur évaporateur arrêté ; F3 : condenseur encrassé", () => {
  assert.equal(etatFigure("F5").ventilateurs.VEV, "arret");
  assert.equal(etatFigure("F3").encrasse, "CDS");
});

test("F4 : évaporateur pris en glace ; F8 : porte ouverte", () => {
  assert.equal(etatFigure("F4").givre.EVA, "total");
  assert.equal(etatFigure("F8").porte_ouverte, true);
});

test("F10 : une sonde débranchée signalée sur la ligne d'aspiration (P_BP)", () => {
  assert.deepEqual(etatFigure("F10").sondes_debranchees, ["P_BP"]);
});
