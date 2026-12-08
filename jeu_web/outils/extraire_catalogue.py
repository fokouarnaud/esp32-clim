"""Génère les données du jeu de dépannage depuis le firmware et la simulation (US-H3.1, PRD-8).

Source unique (CLAUDE.md) : la matrice et le catalogue restent dans le C++ du firmware ; ce script
les recopie en JSON pour le jeu et ne doit jamais être contourné par une copie manuelle.

    python jeu_web/outils/extraire_catalogue.py            # régénère jeu_web/donnees/*.json
    python jeu_web/outils/extraire_catalogue.py --verifier # échoue si les JSON sont périmés
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

CHEMIN_MATRICE = "firmware/lib/ddf_core/src/ddf/diagnostic/matrice.cpp"
CHEMIN_CATALOGUE = "firmware/lib/ddf_core/src/ddf/modele/modele.cpp"
CHEMIN_DIAGNOSTIC = "firmware/lib/ddf_core/src/ddf/diagnostic/diagnostic.h"
CHEMIN_SCENARIO = "firmware/lib/ddf_core/src/ddf/acquisition/scenario.h"
CHEMIN_SURETE = "firmware/lib/ddf_core/src/ddf/surete/surete.h"
CHEMIN_TABLES = "firmware/lib/ddf_core/src/ddf/modele/tables_fluides.h"
CHEMIN_THERMO = "firmware/lib/ddf_core/src/ddf/modele/thermo.cpp"
FLUIDE_JEU = "R404A"  # fluide de l'armoire du jeu (MR22T)
CHEMIN_SERIES = "simulation/resultats/series"
CHEMIN_RESULTATS = "simulation/resultats/resultats.csv"
DOSSIER_DONNEES = "jeu_web/donnees"
VERSION_FORMAT = 1

# Ordre de l'enum Grandeur (diagnostic/reference.h) et colonnes CSV (PRD-4) correspondantes.
GRANDEURS = ("BP", "HP", "SH", "SC", "APP_CD", "DT_REF", "I_CMP", "I_VEV", "T_AMB", "U_SEC")
COLONNE_GRANDEUR = {"BP": "TSAT_EV", "HP": "TSAT_CD", "SH": "SH", "SC": "SC", "APP_CD": "APP_CD",
                    "DT_REF": "DT_REF", "I_CMP": "I_CMP", "I_VEV": "I_VEV", "T_AMB": "T_AMB",
                    "U_SEC": "U_SEC"}
VOIES = ("T_REF", "T_LIQ", "T_EVI", "T_ASP", "T_AMB", "T_ACO", "HR_LOC", "P_HP", "P_BP", "I_CMP",
         "I_VEV", "U_SEC", "PORTE", "DEGIV")
SCENARIOS = ("NORMAL",) + tuple(f"F{k}" for k in range(1, 11))

_RE_LIGNE_MATRICE = re.compile(r"/\*\s*(F\d+)[^*]*\*/\s*\{([^}]*)\}")
_RE_DEFAUT = re.compile(
    r'\{CodeDefaut::(F\d+),\s*"F\d+",\s*"((?:[^"\\]|\\.)*)",\s*Gravite::(\w+),\s*\w+,\s*'
    r'"((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"\}')


def extraire_matrice(texte: str) -> dict[str, dict[str, str]]:
    """Lit kMatrice (matrice.cpp) : {"F1": {"BP": "B", ...}, ...}."""
    bloc = texte[texte.index("kMatrice"):]
    bloc = bloc[: bloc.index("};")]
    matrice = {}
    for code, valeurs in _RE_LIGNE_MATRICE.findall(bloc):
        tendances = [v.strip() for v in valeurs.split(",") if v.strip()]
        if len(tendances) != len(GRANDEURS):
            raise ValueError(f"{code} : {len(tendances)} tendances au lieu de {len(GRANDEURS)}")
        matrice[code] = dict(zip(GRANDEURS, tendances))
    return matrice


def extraire_planchers(texte: str) -> dict[str, float]:
    """Lit kPlanchers (matrice.cpp) : écart minimal pour coder ↑/↓, par grandeur."""
    bloc = texte[texte.index("kPlanchers"):]
    bloc = bloc[bloc.index("{") + 1: bloc.index("};")]
    valeurs = [float(v) for v in re.findall(r"(-?\d+(?:\.\d+)?)f", bloc)]
    if len(valeurs) != len(GRANDEURS):
        raise ValueError(f"kPlanchers : {len(valeurs)} valeurs au lieu de {len(GRANDEURS)}")
    return dict(zip(GRANDEURS, valeurs))


def extraire_float(texte: str, nom: str) -> float:
    """Lit « float nom = 3.0f; » dans un en-tête C++."""
    m = re.search(rf"\bfloat\s+{nom}\s*=\s*(-?\d+(?:\.\d+)?)f?\s*;", texte)
    if m is None:
        raise ValueError(f"constante {nom} introuvable")
    return float(m.group(1))


def extraire_entier(texte: str, nom: str) -> int:
    """Lit « long nom = 300; » ou « int nom = 3; » dans un en-tête C++."""
    m = re.search(rf"\b(?:long|int)\s+{nom}\s*=\s*(-?\d+)\s*;", texte)
    if m is None:
        raise ValueError(f"constante {nom} introuvable")
    return int(m.group(1))


def extraire_surete(texte: str) -> dict:
    """Seuils de ParametresSurete (US-C1) : le jeu Électricité du groupe (US-H4.5, G36) les lit, jamais recopiés."""
    return {"hp_max_bar": extraire_float(texte, "hpMaxBar"), "i_max_a": extraire_float(texte, "iMaxA"),
            "u_min_v": extraire_float(texte, "uMinV"), "anti_court_cycle_s": extraire_entier(texte, "antiCourtCycleS"),
            "max_coupures_par_heure": extraire_entier(texte, "maxCoupuresParHeure")}


def _tableau_float(texte: str, nom: str) -> list[float]:
    bloc = texte[texte.index(f"{nom}[")::]
    bloc = bloc[bloc.index("{") + 1: bloc.index("};")]
    return [float(v) for v in re.findall(r"(-?\d+(?:\.\d+)?)f", bloc)]


def extraire_table_saturation(texte_tables: str, fluide: str, texte_thermo: str) -> dict:
    """Lit la table de saturation d'un fluide (tables_fluides.h, pression absolue) pour l'atelier N0 (G22)."""
    m = re.search(rf'\{{"{re.escape(fluide)}",\s*(-?\d+(?:\.\d+)?)f,\s*(\d+(?:\.\d+)?)f,', texte_tables)
    if m is None:
        raise ValueError(f"fluide {fluide} absent de TABLES")
    rosee, bulle = _tableau_float(texte_tables, f"{fluide}_ROSEE"), _tableau_float(texte_tables, f"{fluide}_BULLE")
    if len(rosee) != len(bulle):
        raise ValueError(f"{fluide} : tables rosée et bulle de tailles différentes")
    return {"fluide": fluide, "t_min_c": float(m.group(1)), "pas_c": float(m.group(2)),
            "p_atm_bar": extraire_float(texte_thermo, "P_ATM_BAR"),
            "rosee_abs_bar": rosee, "bulle_abs_bar": bulle}


def extraire_catalogue_cpp(texte: str) -> list[dict]:
    """Lit kCatalogue (modele.cpp) : code, libellé, gravité, causes, conséquences, action."""
    return [{"code": code, "libelle": libelle, "gravite": gravite.lower(), "causes": causes,
             "consequences": consequences, "action": action}
            for code, libelle, gravite, causes, consequences, action in _RE_DEFAUT.findall(texte)]


def _nettoyer(s: str) -> str:
    s = s.lstrip(" ").rstrip(" .")
    return s[:1].upper() + s[1:]


def decouper_actions(action: str) -> list[str]:
    """Découpe l'action en étapes sur « , » et « . », sauf entre parenthèses (US-H3.11 CA2).

    Diffère volontairement d'etapes() de diagnostic/depannage.cpp, qui coupe aussi entre parenthèses
    (« Rechercher la fuite (detecteur » / « Eau savonneuse) ») ; le firmware n'est pas modifié pour le jeu.
    """
    morceaux, courant, profondeur = [], "", 0
    for c in action:
        profondeur += (c == "(") - (c == ")")
        if c in ",." and profondeur <= 0:
            morceaux.append(courant)
            courant = ""
        else:
            courant += c
    morceaux.append(courant)
    return [e for e in (_nettoyer(m) for m in morceaux) if len(e) > 3]


def _nombre(texte: str) -> float | None:
    return None if texte.strip() == "" else float(texte)


def lire_serie(chemin: Path, scenario: str, courant_nominal: float | None = None) -> dict:
    """Lit une série simulée et garde la fenêtre utile : régime normal établi pour NORMAL,
    défaut confirmé pour Fx (le démarrage et les phases inhibées sont écartés).
    La grandeur I_CMP est normalisée par le courant nominal, comme iCmpNorm (thermo.cpp)."""
    lignes = [l for l in chemin.read_text(encoding="utf-8").splitlines()
              if l.strip() and not l.startswith("#")]
    noms = lignes[0].split(";")
    echantillons = []
    for l in lignes[1:]:
        r = dict(zip(noms, l.split(";")))
        if r["mode"] != "normal":
            continue
        if r["defaut_actif"] != ("" if scenario == "NORMAL" else scenario):
            continue
        flags = r["qualite_flags"]
        g = {g: _nombre(r[COLONNE_GRANDEUR[g]]) for g in GRANDEURS}
        if courant_nominal and g["I_CMP"] is not None:
            g["I_CMP"] = round(g["I_CMP"] / courant_nominal, 4)
        echantillons.append({
            "t": int(r["t_s"]),
            "v": {v: _nombre(r[v]) for v in VOIES},
            "g": g,
            "invalides": [v for v, f in zip(VOIES, flags) if f != "O"],
        })
    return {"scenario_code": scenario, "echantillons": echantillons}


def reference_saine(serie: dict) -> dict[str, dict]:
    """Moyenne et écart-type (population) par grandeur sur une série saine (US-B1 CA1)."""
    ref = {}
    for g in GRANDEURS:
        x = [e["g"][g] for e in serie["echantillons"] if e["g"][g] is not None]
        moyenne = sum(x) / len(x)
        ecart = math.sqrt(sum((v - moyenne) ** 2 for v in x) / len(x))
        ref[g] = {"moyenne": round(moyenne, 4), "ecart_type": round(ecart, 4), "n": len(x)}
    return ref


def diagnostic_attendu(texte_resultats: str) -> dict[str, str]:
    """Classe confirmée majoritaire par scénario dans la campagne de simulation (AUCUN → NORMAL)."""
    lignes = [l.split(";") for l in texte_resultats.splitlines() if l.strip()]
    i_sc, i_cl = lignes[0].index("scenario"), lignes[0].index("classe_confirmee")
    votes: dict[str, Counter] = {}
    for l in lignes[1:]:
        votes.setdefault(l[i_sc], Counter())[l[i_cl]] += 1
    return {sc: ("NORMAL" if c.most_common(1)[0][0] == "AUCUN" else c.most_common(1)[0][0])
            for sc, c in votes.items()}


# Format tabulaire de series.json : noms de colonnes partagés, une ligne par échantillon (NJ1).
COLONNES_SERIE = ("t", *VOIES, *(f"g.{g}" for g in GRANDEURS), "invalides")


def _en_ligne(e: dict) -> list:
    return [e["t"], *(e["v"][v] for v in VOIES), *(e["g"][g] for g in GRANDEURS), e["invalides"]]


def construire(depot: Path) -> dict:
    """Construit catalogue.json et series.json à partir du dépôt."""
    texte_matrice = (depot / CHEMIN_MATRICE).read_text(encoding="utf-8")
    matrice = extraire_matrice(texte_matrice)
    texte_diag = (depot / CHEMIN_DIAGNOSTIC).read_text(encoding="utf-8")
    i_nominal = extraire_float((depot / CHEMIN_SCENARIO).read_text(encoding="utf-8"), "courantNominalA")
    moteur = {"k_sigma": extraire_float(texte_diag, "kSigma"),
              "seuil_score": extraire_float(texte_diag, "seuilScore"),
              "courant_nominal_a": i_nominal, "planchers": extraire_planchers(texte_matrice)}
    defauts = []
    for d in extraire_catalogue_cpp((depot / CHEMIN_CATALOGUE).read_text(encoding="utf-8")):
        defauts.append({"code": d["code"], "libelle": d["libelle"], "gravite": d["gravite"],
                        "causes": d["causes"], "consequences": d["consequences"],
                        "actions_depannage": decouper_actions(d["action"]),
                        "symptomes": matrice[d["code"]]})
    texte_tables, texte_thermo = ((depot / c).read_text(encoding="utf-8") for c in (CHEMIN_TABLES, CHEMIN_THERMO))
    # appli P/T du N0 (G23) : tous les fluides de TABLES, dans l'ordre du firmware
    noms = re.findall(r'\{"([^"]+)",\s*-?\d+(?:\.\d+)?f,', texte_tables.split("TABLES[", 1)[1])
    fluides_pt = {nom: extraire_table_saturation(texte_tables, nom, texte_thermo) for nom in noms}
    table = fluides_pt[FLUIDE_JEU]
    attendu = diagnostic_attendu((depot / CHEMIN_RESULTATS).read_text(encoding="utf-8"))
    series = []
    for n, sc in enumerate(SCENARIOS):
        s = lire_serie(depot / CHEMIN_SERIES / f"scenario_{n}.csv", sc, i_nominal)
        series.append({"id": f"{sc}-campagne", "scenario_code": sc, "pas_s": 10,
                       "diagnostic_attendu": attendu[sc],
                       "lignes": [_en_ligne(e) for e in s["echantillons"]]})
    return {
        "catalogue": {"version": VERSION_FORMAT,
                      "source": [CHEMIN_MATRICE, CHEMIN_CATALOGUE, CHEMIN_DIAGNOSTIC, CHEMIN_SCENARIO,
                                 CHEMIN_TABLES, CHEMIN_THERMO, CHEMIN_SURETE],
                      "grandeurs": list(GRANDEURS), "moteur": moteur, "defauts": defauts,
                      "surete": extraire_surete((depot / CHEMIN_SURETE).read_text(encoding="utf-8")),
                      "table_saturation": table, "fluides_pt": fluides_pt},
        "series": {"version": VERSION_FORMAT, "source": [CHEMIN_SERIES, CHEMIN_RESULTATS],
                   "colonnes": list(COLONNES_SERIE),
                   "reference_saine": reference_saine(lire_serie(
                       depot / CHEMIN_SERIES / "scenario_0.csv", "NORMAL", i_nominal)),
                   "series": series},
    }


def _texte(nom: str, objet: dict) -> str:
    # Catalogue lisible (relu par l'encadreur) ; séries compactes (budget NJ1 du fichier unique).
    if nom == "catalogue":
        return json.dumps(objet, ensure_ascii=False, indent=1) + "\n"
    return json.dumps(objet, ensure_ascii=False, separators=(",", ":")) + "\n"


def ecrire(donnees: dict, dossier: Path) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, objet in donnees.items():
        (dossier / f"{nom}.json").write_text(_texte(nom, objet), encoding="utf-8", newline="\n")


def verifier(donnees: dict, dossier: Path) -> bool:
    """Vrai si chaque JSON du dossier est identique à ce que produirait la génération."""
    for nom, objet in donnees.items():
        f = dossier / f"{nom}.json"
        if not f.exists() or f.read_text(encoding="utf-8") != _texte(nom, objet):
            return False
    return True


def main(argv: list[str]) -> int:
    depot = Path(__file__).resolve().parents[2]
    donnees = construire(depot)
    dossier = depot / DOSSIER_DONNEES
    if "--verifier" in argv:
        if verifier(donnees, dossier):
            print("OK : jeu_web/donnees à jour avec le firmware et la simulation.")
            return 0
        print("ÉCHEC : jeu_web/donnees périmé, relancer extraire_catalogue.py.", file=sys.stderr)
        return 1
    ecrire(donnees, dossier)
    print(f"Écrit : {', '.join(f'{n}.json' for n in donnees)} dans {DOSSIER_DONNEES}/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
