// Libellés affichés et textes des indices terrain (toucher, visuel), dérivés de EtatFigure.
// Tant que jeu/donnees/indices_terrain.json n'est pas rédigé et validé (US-H3.9), le texte vient
// de l'état de la figure : ce qui est montré et ce qui est dit restent identiques.
import type { Grandeur } from "../logique/modele.ts";
import type { EtatFigure, Teinte } from "../logique/etat_figure.ts";

export interface InfoGrandeur {
  libelle: string;
  unite: string;
  /** Voie brute affichée à côté (pression du manifold), si utile. */
  voie?: { code: string; libelle: string; unite: string };
  decimales: number;
}

export const INFO_GRANDEUR: Record<Grandeur, InfoGrandeur> = {
  BP: { libelle: "Tsat évaporation", unite: "°C", decimales: 1, voie: { code: "P_BP", libelle: "BP", unite: "bar" } },
  HP: { libelle: "Tsat condensation", unite: "°C", decimales: 1, voie: { code: "P_HP", libelle: "HP", unite: "bar" } },
  SH: { libelle: "Surchauffe", unite: "°C", decimales: 1 },
  SC: { libelle: "Sous-refroidissement", unite: "°C", decimales: 1 },
  APP_CD: { libelle: "Approche condenseur", unite: "°C", decimales: 1 },
  DT_REF: { libelle: "Écart refoulement", unite: "°C", decimales: 1 },
  I_CMP: { libelle: "Courant compresseur", unite: "A", decimales: 2, voie: { code: "I_CMP", libelle: "I", unite: "A" } },
  I_VEV: { libelle: "Courant ventilateur évap.", unite: "A", decimales: 2 },
  T_AMB: { libelle: "Température enceinte", unite: "°C", decimales: 1 },
  U_SEC: { libelle: "Tension secteur", unite: "V", decimales: 0 },
};

export const LIBELLE_TENDANCE: Record<string, string> = {
  H: "↑ au-dessus de la normale",
  B: "↓ en dessous de la normale",
  N: "= normal",
  X: "invalide",
};
export const FLECHE: Record<string, string> = { H: "↑", B: "↓", N: "=", X: "?" };

export const LIBELLE_TEINTE: Record<Teinte, string> = {
  chaud: "Chaud : on ne garde pas la main dessus.",
  tiede: "Tiède, à peu près à la température du local.",
  froid: "Froid au toucher.",
  glace: "Très froid, collant, couvert de givre.",
};

/** Ce que l'on voit en regardant un organe, d'après l'état de la figure. */
export function observation(code: string, e: EtatFigure): string {
  const constats: string[] = [];
  const givre = e.givre[code];
  if (code === "EVA") {
    if (givre === "entree") constats.push("Givre sur les premières passes seulement, le reste du serpentin est sec.");
    else if (givre === "total") constats.push("Ailettes prises en glace sur toute la hauteur.");
    else constats.push("Voile de givre léger et régulier sur les ailettes.");
  } else if (givre === "total") {
    constats.push(code === "FDS" ? "Le filtre est couvert de givre." : "Givre épais sur toute la ligne.");
  }
  if (e.huile.includes(code)) constats.push("Traces d'huile grasses aux brasures.");
  if (code === "VEV" || code === "VCD") constats.push(e.ventilateurs[code] === "arret" ? "L'hélice est immobile." : "L'hélice tourne normalement.");
  if (e.encrasse === code) constats.push("Ailettes bouchées par la poussière et les peluches.");
  if (code === "PORTE") constats.push(e.porte_ouverte ? "La porte n'est pas plaquée : le joint laisse passer l'air." : "Porte fermée, joint plaqué.");
  if (code === "CMP" && e.alimentation === "sous_tension") constats.push("Le compresseur grogne et peine à démarrer, l'éclairage du local baisse.");
  if (code === "ASP" && e.sondes_debranchees.includes("P_BP")) constats.push("Le connecteur du transmetteur BP pend, débranché.");
  return constats.length ? constats.join(" ") : "Rien d'anormal à l'œil.";
}

export const NOMS_CAS: Record<string, string> = { NORMAL: "Fonctionnement normal" };

export const formater = (x: number | null, decimales: number): string =>
  x === null ? "invalide" : x.toLocaleString("fr-FR", { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
