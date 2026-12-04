// Codage des symptômes ↑/=/↓, portage de coderSymptome (firmware diagnostic/matrice.cpp).
import { GRANDEURS, type ConstantesMoteur, type Grandeur, type Tendance } from "./modele.ts";

export interface StatGrandeur {
  moyenne: number;
  ecart_type: number;
  n: number;
}

/** Hausse/baisse si l'écart à la moyenne dépasse strictement max(k·σ, plancher) ; X si invalide. */
export function coderSymptome(x: number | null, ref: StatGrandeur, kSigma: number, plancher: number): Tendance {
  if (x === null || !Number.isFinite(x)) return "X";
  const seuil = Math.max(kSigma * ref.ecart_type, plancher);
  const ecart = x - ref.moyenne;
  if (ecart > seuil) return "H";
  if (ecart < -seuil) return "B";
  return "N";
}

export function coderSymptomes(
  valeurs: Record<string, number | null>,
  reference: Record<string, StatGrandeur>,
  moteur: ConstantesMoteur,
): Record<Grandeur, Tendance> {
  const s = {} as Record<Grandeur, Tendance>;
  for (const g of GRANDEURS) s[g] = coderSymptome(valeurs[g] ?? null, reference[g], moteur.k_sigma, moteur.planchers[g]);
  return s;
}
