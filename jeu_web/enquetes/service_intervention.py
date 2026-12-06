"""Intervention après le diagnostic (US-H3.11) et ses difficultés (US-H3.12) : logique pure ↔ tables SQLite.

Rien n'est recalculé ailleurs : la procédure vient du catalogue généré et de donnees/interventions.json, les étoiles
de logique/intervention.py, la remise en service de la série NORMAL (aucun nouveau modèle physique, CA4).
"""
from __future__ import annotations

from dataclasses import dataclass

from django.utils import timezone

from . import donnees
from .logique.intervention import CorrectionControle, aide, attendus_controle, corriger_controle, \
    intervention_terminee, jouer_geste, noter_intervention, procedure
from .models import Intervention
from .services import enquete


CODE_CONTROLE = "CONTROLE"  # conclusion fausse de la tournée de contrôle, enregistrée comme une erreur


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


def echantillon_controle(manche):
    """Ce que mesure la tournée de contrôle : la série NORMAL au même instant que la manche (circuit réparé)."""
    series, _ = donnees.series()
    normal = next(s for s in series if s.scenario_code == "NORMAL")
    t = enquete(manche).tiree.instant_t
    return next((x for x in normal.echantillons if x.t == t), normal.echantillons[0])


def grandeurs_controle() -> list[str]:
    return list(donnees.regles()["intervention"]["controle"])


def _faits(intervention: Intervention) -> tuple:
    return tuple(g.geste_code for g in intervention.gestes.all() if g.accepte and g.geste_code != CODE_CONTROLE)


def phase(intervention: Intervention) -> str:
    """gestes → controle (procédure finie, tournée à faire) → terminee."""
    if intervention.fin is not None:
        return "terminee"
    return "controle" if intervention_terminee(procedure_de(intervention.manche), _faits(intervention)) else "gestes"


def mesurer_controle(intervention: Intervention, grandeur: str) -> None:
    if phase(intervention) != "controle":
        raise ValueError("la tournée de contrôle suit la fin de la procédure")
    if grandeur not in grandeurs_controle():
        raise ValueError(f"grandeur hors de la tournée : {grandeur}")
    if grandeur not in intervention.mesures_controle:
        intervention.mesures_controle = [*intervention.mesures_controle, grandeur]
        intervention.save(update_fields=["mesures_controle"])


def conclure_controle(intervention: Intervention, jugements: dict) -> CorrectionControle:
    """Juge la remise en service ; juste : l'intervention se clôt, faux : une erreur de plus (une étoile)."""
    if phase(intervention) != "controle":
        raise ValueError("pas de tournée de contrôle à conclure")
    _, reference = donnees.series()
    attendus = attendus_controle(echantillon_controle(intervention.manche).g, reference,
                                 donnees.catalogue()["moteur"], grandeurs_controle())
    c = corriger_controle(set(intervention.mesures_controle), jugements, attendus)
    if not c.juste:
        intervention.gestes.create(rang=intervention.gestes.count() + 1, geste_code=CODE_CONTROLE, accepte=False)
        return c
    erreurs = intervention.gestes.filter(accepte=False).count()
    intervention.fin = timezone.now()
    intervention.etoiles = noter_intervention(erreurs, donnees.regles(), intervention.difficulte)
    intervention.remise_en_service_ok = True
    intervention.save(update_fields=["fin", "etoiles", "remise_en_service_ok"])
    return c


def jouer(intervention: Intervention, code: str) -> ResultatGeste:
    """Joue un geste, l'enregistre (accepté ou non) et clôt l'intervention quand la procédure est complète."""
    if phase(intervention) != "gestes":
        raise ValueError("procédure déjà terminée")
    regles = donnees.regles()
    proc = procedure_de(intervention.manche)
    joues = list(intervention.gestes.all())
    faits = tuple(g.geste_code for g in joues if g.accepte)
    accepte, explication = jouer_geste(proc, faits, code)
    intervention.gestes.create(rang=len(joues) + 1, geste_code=code, accepte=accepte)
    joues = list(intervention.gestes.all())
    faits += (code,) if accepte else ()
    consecutives = _erreurs_consecutives(joues)
    # procédure finie : place à la tournée de contrôle, qui seule clôt l'intervention (CA4)
    return ResultatGeste(accepte, explication, aide(intervention.difficulte, proc, faits, consecutives, regles),
                         False, intervention.etoiles)
