// Progression locale (US-H3.2) : Profil + ResultatNiveau (PRD-8.4), persistés via un stockage injecté
// (localStorage dans le navigateur, mémoire dans les tests). Aucune donnée personnelle exigée (NJ7).
import { NIVEAUX } from "./modele.ts";

export const CLE_STOCKAGE = "cf-ddf-jeu/progression";
const VERSION = 1;

export interface Stockage {
  getItem(cle: string): string | null;
  setItem(cle: string, valeur: string): void;
}

export interface ResultatNiveau {
  meilleures_etoiles: number;
  tentatives: number;
  derniere_date: string;
}

export interface Progression {
  version: number;
  profil: { pseudo: string; cree_le: string };
  resultats: Record<string, ResultatNiveau>;
}

export function progressionVide(date: string): Progression {
  return { version: VERSION, profil: { pseudo: "", cree_le: date }, resultats: {} };
}

const niveau = (code: string) => NIVEAUX.find((n) => n.code === code);

export function enregistrerResultat(p: Progression, code: string, etoiles: 0 | 1 | 2 | 3, date: string): Progression {
  if (!niveau(code)) throw new Error(`niveau inconnu : ${code}`);
  if (!Number.isInteger(etoiles) || etoiles < 0 || etoiles > 3) throw new Error(`étoiles hors 0..3 : ${etoiles}`);
  const avant = p.resultats[code];
  const r: ResultatNiveau = {
    meilleures_etoiles: Math.max(avant?.meilleures_etoiles ?? 0, etoiles),
    tentatives: (avant?.tentatives ?? 0) + 1,
    derniere_date: date,
  };
  return { ...p, resultats: { ...p.resultats, [code]: r } };
}

export function niveauDebloque(p: Progression, code: string, etoilesDeblocage: number): boolean {
  const n = niveau(code);
  if (!n) return false;
  if (n.prerequis === null) return true;
  return (p.resultats[n.prerequis]?.meilleures_etoiles ?? 0) >= etoilesDeblocage;
}

export function sauvegarder(s: Stockage, p: Progression): void {
  s.setItem(CLE_STOCKAGE, JSON.stringify(p));
}

export function charger(s: Stockage, date: string): Progression {
  const texte = s.getItem(CLE_STOCKAGE);
  if (texte === null) return progressionVide(date);
  try {
    const p = JSON.parse(texte) as Progression;
    if (p?.version !== VERSION || typeof p.resultats !== "object") return progressionVide(date);
    return p;
  } catch {
    // Sauvegarde illisible : on repart de zéro plutôt que de bloquer l'élève.
    return progressionVide(date);
  }
}
