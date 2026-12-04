// Unités des grandeurs et textes des indices terrain (toucher, visuel), dérivés de EtatFigure.
// Les mots viennent du dictionnaire de la langue (src/i18n) ; tant que jeu/donnees/indices_terrain.json
// n'est pas rédigé et validé (US-H3.9), le texte suit l'état de la figure : ce qui est montré et ce
// qui est dit restent identiques.
import type { Grandeur } from "../logique/modele.ts";
import type { EtatFigure } from "../logique/etat_figure.ts";
import { formaterNombre, type Langue, type Traduire } from "../i18n/langue.ts";

export interface InfoGrandeur {
  unite: string;
  /** Voie brute affichée à côté (pression du manifold), si utile ; libellé : t(`voie.${code}`). */
  voie?: { code: string; unite: string };
  decimales: number;
}

export const INFO_GRANDEUR: Record<Grandeur, InfoGrandeur> = {
  BP: { unite: "°C", decimales: 1, voie: { code: "P_BP", unite: "bar" } },
  HP: { unite: "°C", decimales: 1, voie: { code: "P_HP", unite: "bar" } },
  SH: { unite: "°C", decimales: 1 },
  SC: { unite: "°C", decimales: 1 },
  APP_CD: { unite: "°C", decimales: 1 },
  DT_REF: { unite: "°C", decimales: 1 },
  I_CMP: { unite: "A", decimales: 2, voie: { code: "I_CMP", unite: "A" } },
  I_VEV: { unite: "A", decimales: 2 },
  T_AMB: { unite: "°C", decimales: 1 },
  U_SEC: { unite: "V", decimales: 0 },
};

export const FLECHE: Record<string, string> = { H: "↑", B: "↓", N: "=", X: "?" };

/** Ce que l'on voit en regardant un organe, d'après l'état de la figure. */
export function observation(code: string, e: EtatFigure, t: Traduire): string {
  const constats: string[] = [];
  const givre = e.givre[code];
  if (code === "EVA") constats.push(t(givre === "entree" ? "obs.eva_entree" : givre === "total" ? "obs.eva_total" : "obs.eva_leger"));
  else if (givre === "total") constats.push(t(code === "FDS" ? "obs.fds_givre" : "obs.ligne_givre"));
  if (e.huile.includes(code)) constats.push(t("obs.huile"));
  if (code === "VEV" || code === "VCD") constats.push(t(e.ventilateurs[code] === "arret" ? "obs.helice_arret" : "obs.helice_marche"));
  if (e.encrasse === code) constats.push(t("obs.encrasse"));
  if (code === "PORTE") constats.push(t(e.porte_ouverte ? "obs.porte_ouverte" : "obs.porte_fermee"));
  if (code === "CMP" && e.alimentation === "sous_tension") constats.push(t("obs.cmp_sous_tension"));
  if (code === "ASP" && e.sondes_debranchees.includes("P_BP")) constats.push(t("obs.sonde_bp"));
  return constats.length ? constats.join(" ") : t("obs.rien");
}

export const formater = (x: number | null, decimales: number, t: Traduire, langue: Langue): string =>
  x === null ? t("mesure.invalide") : formaterNombre(x, decimales, langue);
