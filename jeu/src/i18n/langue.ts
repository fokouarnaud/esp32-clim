// Langue du jeu (FR/EN) : logique pure, sans DOM, testée avec node --test.
export const LANGUES = ["fr", "en"] as const;
export type Langue = (typeof LANGUES)[number];
export type Dictionnaire = Record<string, string>;
export type Traduire = (cle: string, params?: Record<string, string | number>) => string;

/** Clé localStorage de la langue choisie au sélecteur. */
export const CLE_LANGUE = "cf-ddf-jeu/langue";

const estLangue = (x: string | null | undefined): x is Langue => (LANGUES as readonly string[]).includes(x ?? "");

/** Ordre de décision : ?lang= de l'adresse, choix mémorisé, langue du navigateur, sinon français. */
export function choisirLangue(e: { url: string; stockee: string | null; navigateur: readonly string[] }): Langue {
  const parametre = new URLSearchParams(e.url).get("lang");
  if (estLangue(parametre)) return parametre;
  if (estLangue(e.stockee)) return e.stockee;
  for (const n of e.navigateur) {
    const base = n.toLowerCase().split("-")[0];
    if (estLangue(base)) return base;
  }
  return "fr";
}

/** Traducteur : clé absente → texte de repli (français) → clé entre crochets, visible en test. */
export function creerTraducteur(dico: Dictionnaire, repli: Dictionnaire): Traduire {
  return (cle, params = {}) => {
    const modele = dico[cle] ?? repli[cle];
    if (modele === undefined) return `⟦${cle}⟧`;
    return modele.replace(/\{(\w+)\}/g, (tout, nom: string) => (nom in params ? String(params[nom]) : tout));
  };
}

/** Marque du pluriel : le français l'ajoute au-delà de 1, l'anglais partout sauf 1. */
export const pluriel = (n: number, langue: Langue): string => (langue === "fr" ? (n > 1 ? "s" : "") : n === 1 ? "" : "s");

const LOCALES: Record<Langue, string> = { fr: "fr-FR", en: "en-US" };
export const formaterNombre = (x: number, decimales: number, langue: Langue): string =>
  x.toLocaleString(LOCALES[langue], { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
