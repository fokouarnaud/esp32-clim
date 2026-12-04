// Textes des indices terrain dans les deux langues (observation dérivée de EtatFigure).
import { test } from "node:test";
import assert from "node:assert/strict";
import { creerTraducteur } from "../src/i18n/langue.ts";
import { FR } from "../src/i18n/fr.ts";
import { EN } from "../src/i18n/en.ts";
import { etatFigure } from "../src/logique/etat_figure.ts";
import { observation, formater } from "../src/app/textes.ts";

const tFr = creerTraducteur(FR, FR);
const tEn = creerTraducteur(EN, FR);

test("en F1, regarder l'évaporateur montre le givre d'entrée, dans la langue choisie", () => {
  assert.equal(observation("EVA", etatFigure("F1"), tFr), "Givre sur les premières passes seulement, le reste du serpentin est sec.");
  assert.equal(observation("EVA", etatFigure("F1"), tEn), "Frost on the first passes only, the rest of the coil is dry.");
});

test("en F5, l'hélice du ventilateur évaporateur est décrite immobile en anglais", () => {
  assert.match(observation("VEV", etatFigure("F5"), tEn), /fan blade is not turning/i);
});

test("un organe sans constat donne la phrase neutre de la langue", () => {
  assert.equal(observation("CAP", etatFigure("NORMAL"), tEn), "Nothing abnormal to the eye.");
});

test("une valeur invalide s'écrit dans la langue, un nombre avec son séparateur", () => {
  assert.equal(formater(null, 1, tEn, "en"), "invalid");
  assert.equal(formater(-31.25, 1, tFr, "fr"), formaterAttendu());
});
function formaterAttendu(): string { return (-31.25).toLocaleString("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }); }
