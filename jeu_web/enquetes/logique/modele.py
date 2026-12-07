"""Modèle de données du jeu (PRD-8.4). Defaut, Symptome, Scenario et codes de voies : vocabulaire PRD-4."""
from __future__ import annotations

from dataclasses import dataclass

CODES_CAS = ("NORMAL", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10")
# Même ordre que l'enum Grandeur de firmware/.../diagnostic/reference.h.
GRANDEURS = ("BP", "HP", "SH", "SC", "APP_CD", "DT_REF", "I_CMP", "I_VEV", "T_AMB", "U_SEC")
# Voies PRD-4 dont dépend chaque grandeur (thermo.cpp) : une voie invalide rend la grandeur invalide.
VOIES_DE_GRANDEUR = {
    "BP": ("P_BP",), "HP": ("P_HP",), "SH": ("T_ASP", "P_BP"), "SC": ("P_HP", "T_LIQ"),
    "APP_CD": ("P_HP", "T_ACO"), "DT_REF": ("T_REF", "P_HP"), "I_CMP": ("I_CMP",), "I_VEV": ("I_VEV",),
    "T_AMB": ("T_AMB",), "U_SEC": ("U_SEC",),
}
TENDANCES = ("B", "N", "H", "X")
# Ordre du terrain (G30) : regarder, toucher, puis raccorder le manifold et mesurer.
FAMILLES_INDICE = ("visuel", "toucher", "mesure")
FAMILLES_TERRAIN = ("toucher", "visuel")
ORGANES = (
    {"code": "CMP", "voies": ("T_REF", "I_CMP", "U_SEC")},
    {"code": "CDS", "voies": ("P_HP",)},
    {"code": "VCD", "voies": ("T_ACO",)},
    {"code": "FDS", "voies": ("T_LIQ",)},
    {"code": "CAP", "voies": ()},
    {"code": "EVA", "voies": ("T_EVI",)},
    {"code": "VEV", "voies": ("I_VEV",)},
    {"code": "ASP", "voies": ("T_ASP", "P_BP")},
    {"code": "PORTE", "voies": ("PORTE", "T_AMB")},
    {"code": "RES_DEG", "voies": ("DEGIV",)},
    {"code": "MANIFOLD", "voies": ("P_HP", "P_BP")},
)
CODES_ORGANES = tuple(o["code"] for o in ORGANES)
# Organes inspectables au toucher et du regard (le manifold se lit par les mesures).
ORGANES_TERRAIN = tuple(c for c in CODES_ORGANES if c != "MANIFOLD")
PAIRES = (("F1", "F6"), ("F4", "F5"), ("F2", "F3"), ("F7", "F1"), ("F8", "F4"))


@dataclass(frozen=True)
class Niveau:
    code: str
    type: str  # bases, defaut, paire, examen
    cas_possibles: tuple[str, ...]
    prerequis: str | None


def _construire() -> tuple[Niveau, ...]:
    brut = [("N0", "bases", ("NORMAL",))]
    brut += [(f"N{k}", "defaut", (f"F{k}",)) for k in range(1, 11)]
    brut += [(f"P{i}", "paire", p) for i, p in enumerate(PAIRES, start=1)]
    brut.append(("EX", "examen", CODES_CAS))
    return tuple(Niveau(c, t, cas, None if i == 0 else brut[i - 1][0]) for i, (c, t, cas) in enumerate(brut))


NIVEAUX = _construire()
_PAR_CODE = {n.code: n for n in NIVEAUX}


def niveau(code: str) -> Niveau | None:
    return _PAR_CODE.get(code)


def _positif(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0


def valider_regles(r: dict, fluides=None) -> list[str]:
    e = [f"cout_par_famille.{f} doit être un nombre ≥ 0" for f in FAMILLES_INDICE if not _positif(r.get("cout_par_famille", {}).get(f))]
    if not r.get("budget_points", 0) > 0:
        e.append("budget_points doit être > 0")
    b = r.get("bareme_etoiles", {})
    s2, s3 = b.get("seuil_2"), b.get("seuil_3")
    if not (_positif(s2) and _positif(s3) and s2 <= s3 <= 100):
        e.append("bareme_etoiles : 0 ≤ seuil_2 ≤ seuil_3 ≤ 100")
    if r.get("etoiles_deblocage") not in (1, 2, 3):
        e.append("etoiles_deblocage doit être un entier de 1 à 3")
    if "k_sigma" in r:
        e.append("k_sigma interdit ici : il vient de catalogue.moteur (firmware)")
    if not (isinstance(r.get("nb_manches_examen"), int) and r["nb_manches_examen"] >= 1):
        e.append("nb_manches_examen doit être un entier ≥ 1")
    if not r.get("temps_cible_s", 0) > 0:
        e.append("temps_cible_s doit être > 0")
    a = r.get("atelier", {})
    if not all(_positif(a.get(k)) for k in ("tolerance_tsat_c", "tolerance_ecart_c", "tolerance_pression_bar")):
        e.append("atelier : tolérances positives exigées")
    for cle in ("tournee_toucher", "tournee_regarder"):
        t = a.get(cle)
        if not (isinstance(t, list) and t and set(t) <= set(ORGANES_TERRAIN)):
            e.append(f"atelier.{cle} : liste non vide d'organes de la figure exigée")
    n = a.get("niveaux_tournee")
    if not (isinstance(n, list) and n and set(n) <= set(_PAR_CODE)):
        e.append("atelier.niveaux_tournee : liste non vide de niveaux exigée")
    c = a.get("comparer")
    if not (isinstance(c, dict) and c and set(c) <= set(_PAR_CODE)
            and all(isinstance(g, list) and g and set(g) <= set(GRANDEURS) for g in c.values())):
        e.append("atelier.comparer : par niveau, une liste non vide de grandeurs exigée")
    gn = a.get("gestes_niveau", {})
    if not (isinstance(gn, dict) and set(gn) <= set(_PAR_CODE) and all(
            isinstance(g, dict) and set(g) <= {"toucher", "regarder"}
            and all(isinstance(o, list) and set(o) <= set(ORGANES_TERRAIN) for o in g.values()) for g in gn.values())):
        e.append("atelier.gestes_niveau : organes à toucher / regarder par niveau exigés")
    if "intervention" in r:  # US-H3.11
        i = r["intervention"]
        if not (isinstance(i.get("etoiles_max"), int) and i["etoiles_max"] in (1, 2, 3) and _positif(i.get("cout_erreur"))):
            e.append("intervention : etoiles_max de 1 à 3 et cout_erreur ≥ 0 exigés")
        c = i.get("controle")
        if not (isinstance(c, list) and c and set(c) <= set(GRANDEURS)):
            e.append("intervention.controle : liste non vide de grandeurs exigée")
    if "difficultes" in r:  # US-H3.12 : seule l'autonomie peut donner 3 étoiles
        d = r["difficultes"]
        plafonds = {k: d.get(k, {}).get("plafond_etoiles") for k in ("guidee", "aidee", "autonome")}
        if not (all(p in (1, 2, 3) for p in plafonds.values()) and plafonds["autonome"] == 3
                and plafonds["guidee"] <= 2 and plafonds["aidee"] <= 2):
            e.append("difficultes : plafonds de 1 à 3, 3 étoiles en autonome seulement")
        if [d.get(k, {}).get("aide") for k in ("guidee", "aidee", "autonome")] != ["consigne", "rappel", "aucune"] \
                or not (isinstance(d.get("aidee", {}).get("rappel_apres_erreurs"), int)
                        and d["aidee"]["rappel_apres_erreurs"] >= 1):
            e.append("difficultes : aides consigne / rappel (rappel_apres_erreurs ≥ 1) / aucune exigées")
    if "instruments" in r:  # US-H3.13
        e += _valider_instruments(r["instruments"], fluides)
    return e


def _valider_instruments(i: dict, fluides) -> list[str]:
    e = []
    if not (isinstance(i.get("balayage_deg"), (int, float)) and 90 <= i["balayage_deg"] <= 330):
        e.append("instruments.balayage_deg : de 90 à 330 degrés")
    if not (isinstance(i.get("pas_temperature_c"), (int, float)) and i["pas_temperature_c"] > 0):
        e.append("instruments.pas_temperature_c doit être > 0")
    if not isinstance(i.get("fluide_echelle"), str) or (fluides is not None and i["fluide_echelle"] not in fluides):
        e.append("instruments.fluide_echelle : fluide de tables_fluides.h exigé")
    for m in ("manometre_bp", "manometre_hp"):
        g = i.get(m, {})
        valeurs = [g.get(k) for k in ("min_bar", "max_bar", "pas_majeur_bar", "pas_mineur_bar")]
        if not (all(isinstance(v, (int, float)) for v in valeurs) and valeurs[0] < valeurs[1]
                and 0 < valeurs[3] <= valeurs[2] <= valeurs[1] - valeurs[0]):
            e.append(f"instruments.{m} : min_bar < max_bar et 0 < pas_mineur_bar ≤ pas_majeur_bar exigés")
    return e


def valider_catalogue(c: dict) -> list[str]:
    e: list[str] = []
    m = c.get("moteur", {})
    if not m.get("k_sigma", 0) > 0:
        e.append("moteur.k_sigma doit être > 0")
    if not 0 < m.get("seuil_score", 0) <= 1:
        e.append("moteur.seuil_score doit être dans ]0 ; 1]")
    if not m.get("courant_nominal_a", 0) > 0:
        e.append("moteur.courant_nominal_a doit être > 0")
    e += [f"moteur : plancher {g} manquant ou non positif" for g in GRANDEURS if not m.get("planchers", {}).get(g, 0) > 0]
    par_code = {d["code"]: d for d in c.get("defauts", [])}
    for code in CODES_CAS[1:]:
        d = par_code.get(code)
        if d is None:
            e.append(f"défaut {code} absent du catalogue")
            continue
        for g in GRANDEURS:
            t = d["symptomes"].get(g)
            if t is None:
                e.append(f"{code} : symptôme {g} manquant")
            elif t not in TENDANCES:
                e.append(f"{code} : tendance {g} invalide ({t})")
        if not d.get("actions_depannage"):
            e.append(f"{code} : aucune action de dépannage")
    return e
