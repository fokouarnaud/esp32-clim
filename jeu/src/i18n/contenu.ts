// Contenu des données dans la langue choisie. Le catalogue français vient du firmware (généré) ;
// catalogue_en.json n'en recopie pas le texte : chaque traduction porte l'empreinte du français
// traduit, comparée par test/contenu_en.test.ts au catalogue généré.
import type { Langue } from "./langue.ts";

export interface TexteDefaut { libelle: string; causes: string; consequences: string; actions_depannage: string[] }
export interface TraductionDefaut extends TexteDefaut { empreinte: string }
export interface Fiche { physique: string; trancher: { confusable: string; critere: string }; idee_recue: { affirmation: string; correction: string } }

/** Empreinte FNV-1a 32 bits (hexadécimal) des textes français d'un défaut. */
export function empreinteDefaut(d: TexteDefaut): string {
  const s = JSON.stringify([d.libelle, d.causes, d.consequences, d.actions_depannage]);
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(16).padStart(8, "0");
}

/** Textes d'un défaut dans la langue ; repli sur le français du firmware si la traduction manque. */
export function texteDefaut(fr: TexteDefaut, en: TraductionDefaut | undefined, langue: Langue): TexteDefaut {
  return langue === "en" && en ? en : fr;
}
