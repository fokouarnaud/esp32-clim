"""Questions éclair (US-H3.19, P-02) : générées depuis la graine, jamais écrites à la main (NJ13).

Chaque type tire ses données d'une source du firmware ou de la simulation :
- « tsat » : un nœud de la table P/T d'un fluide (tables_fluides.h), en pression relative comme au manifold ;
- « impossible » : la matrice symptômes → défauts (matrice.cpp) ;
- « organe » : l'organe qui porte une voie PRD-4 (ORGANES, voies mesurées) ;
- « air » : le signe de l'écart air / saturation dans la référence saine des séries.
Même graine = même question (NJ4) : rien n'est stocké, la vue la recalcule pour corriger la réponse.
"""
from __future__ import annotations

from dataclasses import dataclass

from .alea import Alea, creer_alea, entier
from .modele import ORGANES, ORGANES_TERRAIN

TYPES = ("tsat", "impossible", "organe", "air", "vraifaux")
COLONNES = {"rosee": "rosee_abs_bar", "bulle": "bulle_abs_bar"}
CHOIX_AIR = ("chaud", "froid", "egal")
# voies dont l'énoncé peut nommer la grandeur sans dévoiler l'organe (T_ACO, PORTE, DEGIV, T_AMB exclues)
VOIES_ORGANE = ("T_REF", "I_CMP", "U_SEC", "T_LIQ", "T_EVI", "I_VEV", "T_ASP")


@dataclass(frozen=True)
class QuestionEclair:
    graine: int
    type: str
    cible: dict
    choix: tuple
    reponse: str
    source: str


def _melanger(alea: Alea, valeurs: list) -> list:
    v = list(valeurs)
    for i in range(len(v) - 1, 0, -1):  # Fisher-Yates
        j = entier(alea, i + 1)
        v[i], v[j] = v[j], v[i]
    return v


def _tirer(alea: Alea, valeurs: list, n: int) -> list:
    return _melanger(alea, valeurs)[:n]


def _tsat(alea: Alea, catalogue: dict, regles: dict) -> tuple[dict, list, str, str]:
    fluides = sorted(catalogue["fluides_pt"])
    fluide = fluides[entier(alea, len(fluides))]
    table = catalogue["fluides_pt"][fluide]
    cote = ("rosee", "bulle")[entier(alea, 2)]
    pressions = table[COLONNES[cote]]
    ecart = regles["ecart_tsat_noeuds"]  # distracteurs à ± ecart nœuds (pas de 5 °C) : lisibles en 20 s
    # nœuds au-dessus de la pression atmosphérique (manomètre en bar relatif) avec des voisins des deux côtés
    noeuds = [i for i in range(ecart, len(pressions) - ecart) if pressions[i] - table["p_atm_bar"] > 0.05]
    i = noeuds[entier(alea, len(noeuds))]
    temperature = lambda k: round(table["t_min_c"] + table["pas_c"] * k)  # noqa: E731
    autres = [temperature(k) for k in (i - 2 * ecart, i - ecart, i + ecart, i + 2 * ecart) if 0 <= k < len(pressions)]
    choix = [str(temperature(i))] + [str(t) for t in _tirer(alea, autres, regles["nb_choix"] - 1)]
    cible = {"fluide": fluide, "cote": cote, "p_rel": round(pressions[i] - table["p_atm_bar"], 2)}
    return cible, choix, str(temperature(i)), f"tables_fluides.h ({fluide}, {cote})"


def _impossible(alea: Alea, catalogue: dict, regles: dict) -> tuple[dict, list, str, str]:
    defauts = [d for d in catalogue["defauts"] if any(t in "HB" for t in d["symptomes"].values())]
    candidats = []
    for g in catalogue["grandeurs"]:
        for t, oppose in (("H", "B"), ("B", "H")):
            meme = [d["code"] for d in defauts if d["symptomes"][g] == t]
            contraire = [d["code"] for d in defauts if d["symptomes"][g] == oppose]
            if meme and contraire:
                candidats.append((g, t, meme, contraire))
    g, t, meme, contraire = candidats[entier(alea, len(candidats))]
    reponse = contraire[entier(alea, len(contraire))]
    choix = [reponse] + _tirer(alea, meme, regles["nb_choix"] - 1)
    return {"grandeur": g, "tendance": t}, choix, reponse, f"matrice.cpp ({g} {t})"


def _organe(alea: Alea, catalogue: dict, regles: dict) -> tuple[dict, list, str, str]:
    porteurs: dict[str, list[str]] = {}
    for o in ORGANES:
        for v in o["voies"]:
            porteurs.setdefault(v, []).append(o["code"])
    # voies portées par un seul organe du terrain : une seule bonne réponse
    voies = [v for v in VOIES_ORGANE if len(porteurs.get(v, [])) == 1 and porteurs[v][0] in ORGANES_TERRAIN]
    voie = voies[entier(alea, len(voies))]
    reponse = porteurs[voie][0]
    autres = [o for o in ORGANES_TERRAIN if o != reponse]
    choix = [reponse] + _tirer(alea, autres, regles["nb_choix"] - 1)
    return {"voie": voie}, choix, reponse, "modele.py ORGANES (voies PRD-4)"


def _air(alea: Alea, reference: dict) -> tuple[dict, list, str, str]:
    organe = ("CDS", "EVA")[entier(alea, 2)]
    if organe == "CDS":  # l'air d'entrée est plus froid que la condensation (approche > 0) : il se réchauffe
        ecart = reference["APP_CD"]["moyenne"]
        source = "series.json reference_saine APP_CD"
    else:  # l'enceinte est plus chaude que l'évaporation : l'air soufflé se refroidit
        ecart = reference["T_AMB"]["moyenne"] - reference["BP"]["moyenne"]
        source = "series.json reference_saine T_AMB - BP"
    reponse = "egal" if abs(ecart) < 0.5 else ("chaud" if organe == "CDS" else "froid")
    return {"organe": organe}, list(CHOIX_AIR), reponse, source


def idees_recues() -> tuple:
    """Cas dont la fiche porte une idée reçue (fiches.json, français = référence)."""
    from .. import donnees
    return tuple(c for c, f in donnees.fiches("fr").items() if f.get("idee_recue", {}).get("affirmation"))


def _vraifaux(alea: Alea, catalogue: dict, idees: tuple) -> tuple[dict, list, str, str]:
    """US-H3.27 : une idée reçue d'une fiche (toujours fausse) ou une affirmation de la matrice (vraie ou fausse)."""
    if idees and entier(alea, 3) == 0:
        cas = idees[entier(alea, len(idees))]
        return {"source": "idee", "cas": cas}, ["vrai", "faux"], "faux", f"fiches.json ({cas}, idee_recue)"
    paires = [(d["code"], g) for d in catalogue["defauts"] for g in catalogue["grandeurs"] if d["symptomes"][g] in "HB"]
    cas, g = paires[entier(alea, len(paires))]
    vraie = next(d for d in catalogue["defauts"] if d["code"] == cas)["symptomes"][g]
    tendance = vraie if entier(alea, 2) == 0 else {"H": "B", "B": "H"}[vraie]
    reponse = "vrai" if tendance == vraie else "faux"
    return {"source": "matrice", "cas": cas, "grandeur": g, "tendance": tendance}, ["vrai", "faux"], reponse,         f"matrice.cpp ({cas} {g} {vraie})"


def generer_question(graine: int, catalogue: dict, reference: dict, regles: dict, idees: tuple = ()) -> QuestionEclair:
    alea = creer_alea(graine)
    t = TYPES[entier(alea, len(TYPES))]
    if t == "tsat":
        cible, choix, reponse, source = _tsat(alea, catalogue, regles)
    elif t == "impossible":
        cible, choix, reponse, source = _impossible(alea, catalogue, regles)
    elif t == "organe":
        cible, choix, reponse, source = _organe(alea, catalogue, regles)
    elif t == "vraifaux":
        cible, choix, reponse, source = _vraifaux(alea, catalogue, idees)
    else:
        cible, choix, reponse, source = _air(alea, reference)
    if t not in ("air", "vraifaux"):
        choix = _melanger(alea, choix)
    return QuestionEclair(graine, t, cible, tuple(choix), reponse, source)
