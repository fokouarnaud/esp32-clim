// Examen chronométré (US-H3.7) : ordre des cas, bilan (ResultatExamen, PRD-8.4) et export CSV.
import { creerAlea, entier } from "./alea.ts";
import { CODES_CAS, type CodeCas } from "./modele.ts";

export const EN_TETE_CSV = "date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s";

export interface ManchePassee {
  cas_reel: CodeCas;
  cas_choisi: CodeCas;
  action_ok: boolean;
  etoiles: 0 | 1 | 2 | 3;
  duree_s: number;
}

export interface BilanExamen {
  bonnes: number;
  total: number;
  score_pct: number;
  duree_s: number;
  /** confusion[cas_reel][cas_choisi] = nombre de manches. */
  confusion: Record<CodeCas, Record<CodeCas, number>>;
}

/** Tirage par paquets mélangés des 11 cas : chaque cas sort une fois par paquet. */
export function ordreExamen(graine: number, nbManches: number): CodeCas[] {
  const alea = creerAlea(graine);
  const ordre: CodeCas[] = [];
  while (ordre.length < nbManches) {
    const paquet = [...CODES_CAS];
    for (let i = paquet.length - 1; i > 0; i--) {
      const j = entier(alea, i + 1);
      [paquet[i], paquet[j]] = [paquet[j], paquet[i]];
    }
    ordre.push(...paquet);
  }
  return ordre.slice(0, nbManches);
}

export function bilanExamen(manches: readonly ManchePassee[]): BilanExamen {
  const confusion = Object.fromEntries(
    CODES_CAS.map((r) => [r, Object.fromEntries(CODES_CAS.map((c) => [c, 0]))]),
  ) as BilanExamen["confusion"];
  let bonnes = 0;
  let duree_s = 0;
  for (const m of manches) {
    confusion[m.cas_reel][m.cas_choisi] += 1;
    if (m.cas_reel === m.cas_choisi) bonnes += 1;
    duree_s += m.duree_s;
  }
  const total = manches.length;
  return { bonnes, total, score_pct: total === 0 ? 0 : Math.round((100 * bonnes) / total), duree_s, confusion };
}

/** Neutralise une cellule pour un tableur : retire le séparateur, échappe =, +, -, @ en tête. */
function cellule(texte: string): string {
  const t = texte.replace(/[;\r\n]/g, " ");
  return /^[=+\-@]/.test(t) ? `'${t}` : t;
}

export function exporterCsv(manches: readonly ManchePassee[], date: string, profil: string): string {
  const lignes = manches.map((m) =>
    [cellule(date), cellule(profil), m.cas_reel, m.cas_choisi, m.action_ok ? 1 : 0, m.etoiles, String(m.duree_s)].join(";"));
  return [EN_TETE_CSV, ...lignes].join("\n") + "\n";
}
