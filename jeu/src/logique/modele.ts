// Modèle de données du jeu de dépannage (PRD-8.4).
// Defaut, Symptome, Scenario et codes de voies : vocabulaire du PRD-4, non redéfini ici.

export const CODES_CAS = ["NORMAL", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10"] as const;
export type CodeCas = (typeof CODES_CAS)[number];
export type CodeDefaut = Exclude<CodeCas, "NORMAL">;

// Même ordre que l'enum Grandeur de firmware/.../diagnostic/reference.h.
export const GRANDEURS = ["BP", "HP", "SH", "SC", "APP_CD", "DT_REF", "I_CMP", "I_VEV", "T_AMB", "U_SEC"] as const;
export type Grandeur = (typeof GRANDEURS)[number];

/** Voies PRD-4 dont dépend chaque grandeur (thermo.cpp) : une voie invalide rend la grandeur invalide. */
export const VOIES_DE_GRANDEUR: Readonly<Record<Grandeur, readonly string[]>> = {
  BP: ["P_BP"],
  HP: ["P_HP"],
  SH: ["T_ASP", "P_BP"],
  SC: ["P_HP", "T_LIQ"],
  APP_CD: ["P_HP", "T_ACO"],
  DT_REF: ["T_REF", "P_HP"],
  I_CMP: ["I_CMP"],
  I_VEV: ["I_VEV"],
  T_AMB: ["T_AMB"],
  U_SEC: ["U_SEC"],
};

/** Tendance de la matrice : B baisse, N normal, H hausse, X indifférent. */
export const TENDANCES = ["B", "N", "H", "X"] as const;
export type Tendance = (typeof TENDANCES)[number];

export const FAMILLES_INDICE = ["mesure", "toucher", "visuel", "courbe"] as const;
export type FamilleIndice = (typeof FAMILLES_INDICE)[number];
export const FAMILLES_TERRAIN = ["toucher", "visuel"] as const;

export interface Organe {
  code: string;
  libelle: string;
  /** Codes de voies PRD-4 mesurés sur cet organe. */
  voies: readonly string[];
}

export const ORGANES: readonly Organe[] = [
  { code: "CMP", libelle: "Compresseur", voies: ["T_REF", "I_CMP", "U_SEC"] },
  { code: "CDS", libelle: "Condenseur", voies: ["P_HP"] },
  { code: "VCD", libelle: "Ventilateur condenseur", voies: ["T_ACO"] },
  { code: "FDS", libelle: "Filtre déshydrateur", voies: ["T_LIQ"] },
  { code: "CAP", libelle: "Tube capillaire", voies: [] },
  { code: "EVA", libelle: "Évaporateur", voies: ["T_EVI"] },
  { code: "VEV", libelle: "Ventilateur évaporateur", voies: ["I_VEV"] },
  { code: "ASP", libelle: "Ligne d'aspiration", voies: ["T_ASP", "P_BP"] },
  { code: "PORTE", libelle: "Porte et joint", voies: ["PORTE", "T_AMB"] },
  { code: "RES_DEG", libelle: "Résistance de dégivrage", voies: ["DEGIV"] },
  { code: "MANIFOLD", libelle: "Manifold HP/BP", voies: ["P_HP", "P_BP"] },
];

export type TypeNiveau = "bases" | "defaut" | "paire" | "examen";

export interface Niveau {
  code: string;
  titre: string;
  type: TypeNiveau;
  cas_possibles: readonly CodeCas[];
  prerequis: string | null;
}

const PAIRES: readonly (readonly [CodeDefaut, CodeDefaut])[] = [
  ["F1", "F6"], ["F4", "F5"], ["F2", "F3"], ["F7", "F1"], ["F8", "F4"],
];

function construireNiveaux(): Niveau[] {
  const brut: Omit<Niveau, "prerequis">[] = [
    { code: "N0", titre: "Le cycle sain : Tsat, SH, SC", type: "bases", cas_possibles: ["NORMAL"] },
  ];
  for (let k = 1; k <= 10; k++)
    brut.push({ code: `N${k}`, titre: `Défaut F${k}`, type: "defaut", cas_possibles: [`F${k}` as CodeDefaut] });
  PAIRES.forEach(([a, b], i) =>
    brut.push({ code: `P${i + 1}`, titre: `${a} ou ${b} ?`, type: "paire", cas_possibles: [a, b] }));
  brut.push({ code: "EX", titre: "Examen", type: "examen", cas_possibles: [...CODES_CAS] });
  return brut.map((n, i) => ({ ...n, prerequis: i === 0 ? null : brut[i - 1].code }));
}

export const NIVEAUX: readonly Niveau[] = construireNiveaux();

export interface ReglesJeu {
  budget_points: number;
  cout_par_famille: Record<FamilleIndice, number>;
  bareme_etoiles: { seuil_2: number; seuil_3: number };
  etoiles_deblocage: number;
  nb_manches_examen: number;
  temps_cible_s: number;
}

export interface DefautCatalogue {
  code: CodeDefaut;
  libelle: string;
  gravite: string;
  causes: string;
  consequences: string;
  actions_depannage: string[];
  symptomes: Record<string, string>;
}

/** Constantes du moteur DDF, extraites du firmware (diagnostic.h, matrice.cpp, scenario.h). */
export interface ConstantesMoteur {
  k_sigma: number;
  seuil_score: number;
  courant_nominal_a: number;
  planchers: Record<string, number>;
}

export interface Catalogue {
  version: number;
  grandeurs: string[];
  moteur: ConstantesMoteur;
  defauts: DefautCatalogue[];
}

export interface IndiceTerrain {
  defaut_code: string;
  organe_code: string;
  famille: string;
  observation: string;
  explication: string;
  source: string;
  valide_encadreur: boolean;
}

const estPositif = (x: unknown): boolean => typeof x === "number" && Number.isFinite(x) && x >= 0;
const texteRempli = (x: unknown): boolean => typeof x === "string" && x.trim().length > 0;

export function validerReglesJeu(r: ReglesJeu): string[] {
  const e: string[] = [];
  for (const f of FAMILLES_INDICE)
    if (!estPositif(r.cout_par_famille?.[f])) e.push(`cout_par_famille.${f} doit être un nombre ≥ 0`);
  if (!(r.budget_points > 0)) e.push("budget_points doit être > 0");
  const { seuil_2, seuil_3 } = r.bareme_etoiles ?? {};
  if (!(estPositif(seuil_2) && seuil_2 <= seuil_3 && seuil_3 <= 100))
    e.push("bareme_etoiles : 0 ≤ seuil_2 ≤ seuil_3 ≤ 100");
  if (!Number.isInteger(r.etoiles_deblocage) || r.etoiles_deblocage < 1 || r.etoiles_deblocage > 3)
    e.push("etoiles_deblocage doit être un entier de 1 à 3");
  if ("k_sigma" in r) e.push("k_sigma interdit ici : il vient de catalogue.moteur (firmware)");
  if (!(Number.isInteger(r.nb_manches_examen) && r.nb_manches_examen >= 1))
    e.push("nb_manches_examen doit être un entier ≥ 1");
  if (!(r.temps_cible_s > 0)) e.push("temps_cible_s doit être > 0");
  return e;
}

export function validerCatalogue(c: Catalogue): string[] {
  const e: string[] = [];
  const m = c.moteur;
  if (!(m?.k_sigma > 0)) e.push("moteur.k_sigma doit être > 0");
  if (!(m?.seuil_score > 0 && m.seuil_score <= 1)) e.push("moteur.seuil_score doit être dans ]0 ; 1]");
  if (!(m?.courant_nominal_a > 0)) e.push("moteur.courant_nominal_a doit être > 0");
  for (const g of GRANDEURS)
    if (!(m?.planchers?.[g] > 0)) e.push(`moteur : plancher ${g} manquant ou non positif`);
  for (const code of CODES_CAS) {
    if (code === "NORMAL") continue;
    const d = c.defauts.find((x) => x.code === code);
    if (!d) {
      e.push(`défaut ${code} absent du catalogue`);
      continue;
    }
    for (const g of GRANDEURS) {
      const t = d.symptomes[g];
      if (t === undefined) e.push(`${code} : symptôme ${g} manquant`);
      else if (!(TENDANCES as readonly string[]).includes(t)) e.push(`${code} : tendance ${g} invalide (${t})`);
    }
    if (d.actions_depannage.length === 0) e.push(`${code} : aucune action de dépannage`);
  }
  return e;
}

export function validerIndiceTerrain(i: IndiceTerrain): string[] {
  const e: string[] = [];
  if (!(CODES_CAS as readonly string[]).includes(i.defaut_code)) e.push(`defaut_code inconnu (${i.defaut_code})`);
  if (!ORGANES.some((o) => o.code === i.organe_code)) e.push(`organe inconnu (${i.organe_code})`);
  if (!(FAMILLES_TERRAIN as readonly string[]).includes(i.famille)) e.push(`famille inconnue (${i.famille})`);
  if (!texteRempli(i.observation)) e.push("observation vide");
  if (!texteRempli(i.explication)) e.push("explication vide");
  if (!texteRempli(i.source)) e.push("source obligatoire");
  if (typeof i.valide_encadreur !== "boolean") e.push("valide_encadreur doit être booléen");
  return e;
}
