// Contenu anglais des données : catalogue du firmware et fiches d'explication.
// Le catalogue français est généré depuis le C++ (source unique) : la traduction n'en recopie pas
// le texte, elle garde une empreinte du français traduit. Si le firmware change, ce test échoue
// et affiche le nouveau texte à traduire.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { empreinteDefaut } from "../src/i18n/contenu.ts";
import { CODES_CAS } from "../src/logique/modele.ts";

const lire = (f: string) => JSON.parse(readFileSync(new URL(`../donnees/${f}`, import.meta.url), "utf8"));
const catalogue = lire("catalogue.json");
const catalogueEn = lire("catalogue_en.json");
const fiches = lire("fiches.json").fiches;
const fichesEn = lire("fiches_en.json");
const accents = /[éèêàçùâîôûœ]/i;

test("chaque défaut du catalogue firmware a sa traduction anglaise", () => {
  assert.deepEqual(Object.keys(catalogueEn.defauts).sort(), catalogue.defauts.map((d: { code: string }) => d.code).sort());
});

test("la traduction anglaise est à jour avec le texte français du firmware (empreinte)", () => {
  for (const d of catalogue.defauts) {
    const en = catalogueEn.defauts[d.code];
    assert.equal(en.empreinte, empreinteDefaut(d),
      `${d.code} a changé dans le firmware, retraduire : ${JSON.stringify({ libelle: d.libelle, causes: d.causes, consequences: d.consequences, actions_depannage: d.actions_depannage })}`);
  }
});

test("libellé, causes, conséquences et chaque action sont traduits, sans texte français resté", () => {
  for (const d of catalogue.defauts) {
    const en = catalogueEn.defauts[d.code];
    for (const champ of ["libelle", "causes", "consequences"]) {
      assert.ok(en[champ]?.trim(), `${d.code}.${champ} vide`);
      assert.doesNotMatch(en[champ], accents, `${d.code}.${champ}`);
    }
    assert.equal(en.actions_depannage.length, d.actions_depannage.length, `${d.code} : une traduction par action`);
    for (const a of en.actions_depannage) assert.ok(a.trim() && !accents.test(a), `${d.code} action « ${a} »`);
  }
});

test("les 11 fiches (NORMAL, F1-F10) existent en anglais avec la même structure", () => {
  assert.deepEqual(Object.keys(fichesEn.fiches).sort(), [...CODES_CAS].sort());
  for (const c of CODES_CAS) {
    const fr = fiches[c], en = fichesEn.fiches[c];
    assert.equal(en.trancher.confusable, fr.trancher.confusable, `${c} : même défaut confusable`);
    for (const texte of [en.physique, en.trancher.critere, en.idee_recue.affirmation, en.idee_recue.correction]) {
      assert.ok(texte?.trim(), `${c} : texte vide`);
      assert.doesNotMatch(texte, accents, `${c} : texte français resté`);
    }
  }
});

test("les fiches anglaises restent marquées à valider par l'encadreur", () => {
  assert.equal(fichesEn.valide_encadreur, false);
});
