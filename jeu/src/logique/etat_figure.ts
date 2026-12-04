// État de la figure isométrique par cas (EtatFigure, PRD-8.4) : ce que la figure anatomy anime.
// Physique : brief F1/F6 (validation par l'encadreur à faire, US-H3.9) et catalogue du firmware.
import type { CodeCas } from "./modele.ts";

export type Teinte = "chaud" | "tiede" | "froid" | "glace";
export type NiveauGivre = "aucun" | "leger" | "entree" | "total";

export interface EtatFigure {
  /** Part de la longueur de l'évaporateur où il reste du liquide qui bout (0 à 1). */
  front_evaporation: number;
  givre: Record<string, NiveauGivre>;
  teintes: Record<string, Teinte>;
  huile: string[];
  ventilateurs: { VCD: "marche" | "arret"; VEV: "marche" | "arret" };
  encrasse: string | null;
  porte_ouverte: boolean;
  alimentation: "normale" | "sous_tension";
  sondes_debranchees: string[];
}

const TEINTES_SAINES: Record<string, Teinte> = {
  CMP: "chaud", CDS: "chaud", VCD: "tiede", FDS: "tiede", CAP: "tiede", EVA: "glace",
  VEV: "froid", ASP: "froid", PORTE: "froid", RES_DEG: "froid", MANIFOLD: "tiede",
};

function etatSain(): EtatFigure {
  return {
    front_evaporation: 0.95,
    givre: { EVA: "leger", FDS: "aucun", ASP: "aucun" },
    teintes: { ...TEINTES_SAINES },
    huile: [],
    ventilateurs: { VCD: "marche", VEV: "marche" },
    encrasse: null,
    porte_ouverte: false,
    alimentation: "normale",
    sondes_debranchees: [],
  };
}

type Ecart = (e: EtatFigure) => void;

const ECARTS: Record<CodeCas, Ecart> = {
  NORMAL: () => {},
  // Fuite : peu de fluide, évaporé en quelques cm ; condenseur et filtre tièdes ; huile aux brasures.
  F1: (e) => {
    e.front_evaporation = 0.15;
    e.givre.EVA = "entree";
    Object.assign(e.teintes, { CMP: "tiede", CDS: "tiede", FDS: "tiede", CAP: "tiede", ASP: "tiede" });
    e.huile = ["CDS", "FDS"];
  },
  // Surcharge : évaporateur noyé, retour de liquide, aspiration givrée.
  F2: (e) => {
    e.front_evaporation = 1;
    e.givre.ASP = "total";
    e.teintes.ASP = "glace";
  },
  // Mauvaise condensation : condenseur encrassé, refoulement très chaud.
  F3: (e) => {
    e.encrasse = "CDS";
    e.front_evaporation = 0.8;
  },
  // Évaporateur pris en glace : échange réduit, aspiration froide.
  F4: (e) => {
    e.givre.EVA = "total";
    e.front_evaporation = 1;
  },
  // Ventilateur évaporateur HS : plus de brassage, évaporateur qui prend en glace.
  F5: (e) => {
    e.ventilateurs.VEV = "arret";
    e.givre.EVA = "total";
    e.teintes.VEV = "glace";
  },
  // Bouchon filtre/capillaire : détente prématurée au filtre (givré), liquide accumulé au condenseur.
  F6: (e) => {
    e.front_evaporation = 0.15;
    e.givre.FDS = "total";
    e.givre.EVA = "entree";
    Object.assign(e.teintes, { CDS: "chaud", FDS: "glace", CAP: "glace", ASP: "tiede" });
  },
  // Compresseur inefficace : peu de débit, BP haute et HP basse.
  F7: (e) => {
    e.front_evaporation = 0.6;
    Object.assign(e.teintes, { CDS: "tiede", EVA: "froid" });
  },
  // Porte / joint : entrée d'air chaud et humide, givrage rapide.
  F8: (e) => {
    e.porte_ouverte = true;
    e.teintes.PORTE = "tiede";
    e.givre.EVA = "total";
  },
  // Sous-tension : moteur qui force (surintensité), échauffement du compresseur.
  F9: (e) => {
    e.alimentation = "sous_tension";
    e.front_evaporation = 0.8;
  },
  // Défaut capteur : la machine est saine, c'est la mesure P_BP qui manque.
  F10: (e) => {
    e.sondes_debranchees = ["P_BP"];
  },
};

export function etatFigure(cas: CodeCas): EtatFigure {
  const e = etatSain();
  ECARTS[cas](e);
  return e;
}
