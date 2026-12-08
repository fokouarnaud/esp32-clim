"""Budget d'indices et notation d'une manche (US-H3.3, US-H3.6). Fonctions pures, état immuable."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .modele import VOIES_DE_GRANDEUR
from .temps_virtuel import actif, budget, cout_indice

# Action attendue quand le cycle est sain ; c'est aussi la valeur envoyée par le formulaire.
ACTION_AUCUNE = "Aucune intervention : fonctionnement normal"


@dataclass(frozen=True)
class Indice:
    famille: str  # visuel, toucher, mesure
    cible: str  # grandeur ou voie (mesure), code d'organe (toucher, visuel)


@dataclass(frozen=True)
class EtatEnquete:
    diagnostic_attendu: str
    invalides: tuple
    indices: tuple
    points: int


@dataclass(frozen=True)
class Note:
    defaut_ok: bool
    action_ok: bool
    voie_invalide_vue: bool
    points: int
    pourcentage: int
    etoiles: int
    minutes: int | None = None  # US-H3.24 : temps virtuel passé sur le terrain (None : notation en points)


def ouvrir_indice(etat: EtatEnquete, indice: Indice, regles: dict) -> tuple[bool, EtatEnquete]:
    if indice in etat.indices:
        return True, etat
    cout = cout_indice(etat.indices, indice, regles)
    if cout > etat.points:
        return False, etat
    return True, replace(etat, points=etat.points - cout, indices=(*etat.indices, indice))


def actions_correctes(cas: str, catalogue: dict) -> list[str]:
    if cas == "NORMAL":
        return [ACTION_AUCUNE]
    return next((list(d["actions_depannage"]) for d in catalogue["defauts"] if d["code"] == cas), [])


def _voie_invalide_vue(etat: EtatEnquete) -> bool:
    """Vrai si une mesure ouverte porte sur une voie invalide (directement ou via sa grandeur)."""
    if not etat.invalides:
        return True
    for i in etat.indices:
        if i.famille == "mesure":
            if any(v in etat.invalides for v in VOIES_DE_GRANDEUR.get(i.cible, (i.cible,))):
                return True
    return False


def _arrondi(x: float) -> int:
    """Arrondi au plus proche, demi vers le haut (comme Math.round)."""
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)


def noter_manche(etat: EtatEnquete, defaut: str, action: str, duree_s: float, regles: dict, catalogue: dict) -> Note:
    defaut_ok = defaut == etat.diagnostic_attendu
    action_ok = defaut_ok and action in actions_correctes(etat.diagnostic_attendu, catalogue)
    vue = _voie_invalide_vue(etat)
    pourcentage = _arrondi(100 * etat.points / budget(regles))
    minutes = budget(regles) - etat.points if actif(regles) else None
    if actif(regles):  # US-H3.24 : moins de temps sur le terrain = meilleure note
        tv = regles["temps_virtuel"]
        ok2, ok3 = minutes <= tv["seuil_2_min"], minutes <= tv["seuil_3_min"]
    else:
        b = regles["bareme_etoiles"]
        ok2, ok3 = pourcentage >= b["seuil_2"], pourcentage >= b["seuil_3"]
    etoiles = 0
    if defaut_ok:
        etoiles = 1
        if action_ok and vue and ok2:
            etoiles = 2
            if ok3 and duree_s <= regles["temps_cible_s"]:
                etoiles = 3
    return Note(defaut_ok, action_ok, vue, etat.points, pourcentage, etoiles, minutes)
