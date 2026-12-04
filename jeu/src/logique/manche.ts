// Tirage d'une manche (PRD-8.4 « Manche ») : cas, instant et bruit déterminés par la graine.
import { creerAlea, entier } from "./alea.ts";
import type { CodeCas, Grandeur, Niveau, ReglesJeu } from "./modele.ts";
import type { SerieJeu } from "./series.ts";

export interface MancheTiree {
  graine: number;
  niveau_code: string;
  serie_id: string;
  scenario_code: CodeCas;
  diagnostic_attendu: CodeCas;
  instant_t: number;
  voies: Record<string, number | null>;
  grandeurs: Record<Grandeur, number | null>;
  invalides: string[];
}

// Pas de bruit ajouté : un bruit proportionnel créait de faux symptômes (U_SEC ±4,4 V sur NORMAL)
// et rendait voies et grandeurs incohérentes. La variété vient de l'instant tiré, dont les
// valeurs portent déjà le bruit du simulateur.
export function tirerManche(niveau: Niveau, series: readonly SerieJeu[], _regles: ReglesJeu, graine: number): MancheTiree {
  const alea = creerAlea(graine);
  const cas = niveau.cas_possibles[entier(alea, niveau.cas_possibles.length)];
  const candidates = series.filter((s) => s.scenario_code === cas);
  if (candidates.length === 0) throw new Error(`aucune série pour le cas ${cas}`);
  const serie = candidates[entier(alea, candidates.length)];
  const e = serie.echantillons[entier(alea, serie.echantillons.length)];
  return {
    graine,
    niveau_code: niveau.code,
    serie_id: serie.id,
    scenario_code: serie.scenario_code,
    diagnostic_attendu: serie.diagnostic_attendu,
    instant_t: e.t,
    voies: { ...e.v },
    grandeurs: { ...e.g },
    invalides: [...e.invalides],
  };
}
