// Décodage de series.json (format tabulaire généré par extraire_catalogue.py) en SerieJeu (PRD-8.4).
import type { CodeCas, Grandeur } from "./modele.ts";
import type { StatGrandeur } from "./symptomes.ts";

export interface Echantillon {
  t: number;
  /** Voies PRD-4 (T_REF…DEGIV) ; null = invalide, jamais 0. */
  v: Record<string, number | null>;
  /** Grandeurs de la matrice (BP…U_SEC), I_CMP normalisé. */
  g: Record<Grandeur, number | null>;
  invalides: string[];
}

export interface SerieJeu {
  id: string;
  scenario_code: CodeCas;
  pas_s: number;
  diagnostic_attendu: CodeCas;
  echantillons: Echantillon[];
}

interface SeriesBrutes {
  colonnes: string[];
  reference_saine: Record<string, StatGrandeur>;
  series: { id: string; scenario_code: CodeCas; pas_s: number; diagnostic_attendu: CodeCas; lignes: unknown[][] }[];
}

export function decoderSeries(brut: SeriesBrutes): { series: SerieJeu[]; reference_saine: Record<string, StatGrandeur> } {
  const cols = brut.colonnes;
  const decoder = (ligne: unknown[]): Echantillon => {
    const e: Echantillon = { t: 0, v: {}, g: {} as Echantillon["g"], invalides: [] };
    cols.forEach((c, i) => {
      if (c === "t") e.t = ligne[i] as number;
      else if (c === "invalides") e.invalides = ligne[i] as string[];
      else if (c.startsWith("g.")) e.g[c.slice(2) as Grandeur] = ligne[i] as number | null;
      else e.v[c] = ligne[i] as number | null;
    });
    return e;
  };
  return {
    reference_saine: brut.reference_saine,
    series: brut.series.map(({ lignes, ...s }) => ({ ...s, echantillons: lignes.map(decoder) })),
  };
}
