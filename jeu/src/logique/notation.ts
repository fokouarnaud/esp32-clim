// Budget d'indices et notation d'une manche (US-H3.3, US-H3.6). Fonctions pures, état immuable.
import { VOIES_DE_GRANDEUR, type Catalogue, type CodeCas, type FamilleIndice, type Grandeur, type ReglesJeu } from "./modele.ts";

/** Action attendue quand le cycle est sain (NORMAL). */
export const ACTION_AUCUNE = "Aucune intervention : fonctionnement normal";

export interface Indice {
  famille: FamilleIndice;
  /** Grandeur ou voie (mesure, courbe), code d'organe (toucher, visuel). */
  cible: string;
}

export interface EtatEnquete {
  diagnostic_attendu: CodeCas;
  invalides: readonly string[];
  indices: readonly Indice[];
  points: number;
}

export interface Reponse {
  defaut: CodeCas;
  action: string;
  duree_s: number;
}

export interface Note {
  defaut_ok: boolean;
  action_ok: boolean;
  voie_invalide_vue: boolean;
  points: number;
  pourcentage: number;
  etoiles: 0 | 1 | 2 | 3;
}

export function ouvrirIndice(etat: EtatEnquete, indice: Indice, regles: ReglesJeu): { ok: boolean; etat: EtatEnquete } {
  const deja = etat.indices.some((i) => i.famille === indice.famille && i.cible === indice.cible);
  if (deja) return { ok: true, etat };
  const cout = regles.cout_par_famille[indice.famille];
  if (cout > etat.points) return { ok: false, etat };
  return { ok: true, etat: { ...etat, points: etat.points - cout, indices: [...etat.indices, indice] } };
}

export function actionsCorrectes(cas: CodeCas, catalogue: Catalogue): string[] {
  if (cas === "NORMAL") return [ACTION_AUCUNE];
  return catalogue.defauts.find((d) => d.code === cas)?.actions_depannage ?? [];
}

/** Vrai si une mesure ou une courbe ouverte porte sur une voie invalide (directement ou via sa grandeur). */
function voieInvalideVue(etat: EtatEnquete): boolean {
  if (etat.invalides.length === 0) return true;
  return etat.indices.some((i) => {
    if (i.famille !== "mesure" && i.famille !== "courbe") return false;
    const voies = VOIES_DE_GRANDEUR[i.cible as Grandeur] ?? [i.cible];
    return voies.some((v) => etat.invalides.includes(v));
  });
}

export function noterManche(etat: EtatEnquete, reponse: Reponse, regles: ReglesJeu, catalogue: Catalogue): Note {
  const defaut_ok = reponse.defaut === etat.diagnostic_attendu;
  const action_ok = defaut_ok && actionsCorrectes(etat.diagnostic_attendu, catalogue).includes(reponse.action);
  const voie_invalide_vue = voieInvalideVue(etat);
  const pourcentage = Math.round((100 * etat.points) / regles.budget_points);
  const { seuil_2, seuil_3 } = regles.bareme_etoiles;
  let etoiles: Note["etoiles"] = 0;
  if (defaut_ok) {
    etoiles = 1;
    if (action_ok && voie_invalide_vue && pourcentage >= seuil_2) {
      etoiles = 2;
      if (pourcentage >= seuil_3 && reponse.duree_s <= regles.temps_cible_s) etoiles = 3;
    }
  }
  return { defaut_ok, action_ok, voie_invalide_vue, points: etat.points, pourcentage, etoiles };
}
