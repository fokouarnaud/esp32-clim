"""Intervention après le diagnostic (US-H3.11) et ses difficultés (US-H3.12) : logique pure ↔ tables SQLite.

Rien n'est recalculé ailleurs : la procédure vient du catalogue généré et de donnees/interventions.json, les étoiles
de logique/intervention.py, la remise en service de la série NORMAL (aucun nouveau modèle physique, CA4).
"""
from __future__ import annotations

from dataclasses import dataclass

from django.utils import timezone

from . import donnees
from .logique.intervention import aide, intervention_terminee, jouer_geste, noter_intervention, procedure, \
    remise_en_service_ok
from .models import Intervention
from .services import enquete


@dataclass(frozen=True)
class ResultatGeste:
    accepte: bool
    explication: str
    aide: str | None
    terminee: bool
    etoiles: int | None


def defaut_de(manche) -> str:
    return enquete(manche).tiree.diagnostic_attendu


def procedure_de(manche) -> tuple:
    return procedure(defaut_de(manche), donnees.catalogue(), donnees.interventions())


def _erreurs_consecutives(joues) -> int:
    n = 0
    for g in reversed(joues):
        if g.accepte:
            break
        n += 1
    return n


def aide_courante(intervention: Intervention):
    """Prochain geste à montrer selon la difficulté (US-H3.12), ou None."""
    proc = procedure_de(intervention.manche)
    joues = list(intervention.gestes.all())
    faits = tuple(g.geste_code for g in joues if g.accepte)
    if intervention.fin is not None or aide(intervention.difficulte, proc, faits, _erreurs_consecutives(joues),
                                            donnees.regles()) is None:
        return None
    return proc[len(faits)]


def demarrer_intervention(manche, difficulte: str = "autonome") -> Intervention:
    """Ouvre (ou rend) l'intervention d'une manche terminée et bien diagnostiquée ; ValueError sinon."""
    if difficulte not in donnees.regles()["difficultes"]:
        raise ValueError(f"difficulté inconnue : {difficulte}")
    if manche.fin is None:
        raise ValueError("la manche n'est pas terminée")
    if manche.defaut_choisi != enquete(manche).tiree.diagnostic_attendu:
        raise ValueError("pas d'intervention sans le bon diagnostic")
    if not procedure_de(manche):
        raise ValueError("aucune procédure rédigée pour ce défaut")
    intervention, _ = Intervention.objects.get_or_create(manche=manche, defaults={"difficulte": difficulte})
    return intervention


def _remise_en_service(manche) -> bool:
    """Tournée de contrôle sur la série NORMAL, au même instant que la manche."""
    series, reference = donnees.series()
    normal = next(s for s in series if s.scenario_code == "NORMAL")
    t = enquete(manche).tiree.instant_t
    e = next((x for x in normal.echantillons if x.t == t), normal.echantillons[0])
    regles = donnees.regles()
    return remise_en_service_ok(e.g, reference, donnees.catalogue()["moteur"], regles["intervention"]["controle"])


def jouer(intervention: Intervention, code: str) -> ResultatGeste:
    """Joue un geste, l'enregistre (accepté ou non) et clôt l'intervention quand la procédure est complète."""
    if intervention.fin is not None:
        raise ValueError("intervention terminée")
    regles = donnees.regles()
    proc = procedure_de(intervention.manche)
    joues = list(intervention.gestes.all())
    faits = tuple(g.geste_code for g in joues if g.accepte)
    accepte, explication = jouer_geste(proc, faits, code)
    intervention.gestes.create(rang=len(joues) + 1, geste_code=code, accepte=accepte)
    joues = list(intervention.gestes.all())
    faits += (code,) if accepte else ()
    consecutives = _erreurs_consecutives(joues)
    terminee = intervention_terminee(proc, faits)
    if terminee:
        intervention.fin = timezone.now()
        intervention.etoiles = noter_intervention(sum(not g.accepte for g in joues), regles, intervention.difficulte)
        intervention.remise_en_service_ok = _remise_en_service(intervention.manche)
        intervention.save(update_fields=["fin", "etoiles", "remise_en_service_ok"])
    return ResultatGeste(accepte, explication, aide(intervention.difficulte, proc, faits, consecutives, regles),
                         terminee, intervention.etoiles)
