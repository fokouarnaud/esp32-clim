"""Intervention après le diagnostic (US-H3.11, PRD-8.8). Fonctions pures, aucun accès Django ni base.

La procédure d'un défaut est lue dans `actions_depannage` du catalogue généré (libellés et ordre) ; seuls les
gestes intermédiaires absents du catalogue viennent de donnees/interventions.json.
"""
from __future__ import annotations

from dataclasses import dataclass

from .etat_figure import etat_figure
from .modele import CODES_ORGANES
from .symptomes import coder_symptome

GESTE_INCONNU = "Ce geste ne fait pas partie de la procédure."
GESTE_DEJA_FAIT = "Ce geste est déjà fait."
ARMOIRE = "ARMOIRE"  # gestes sans organe de la figure : tableau électrique, écran du CF-DDF, armoire entière


@dataclass(frozen=True)
class Geste:
    code: str
    libelle: str
    organe: str | None
    explication_erreur: str
    source: str
    valide_encadreur: bool
    du_catalogue: bool


def procedure(code: str, catalogue: dict, interventions: dict) -> tuple[Geste, ...]:
    """Gestes ordonnés du défaut ; () si aucune procédure n'est rédigée.

    Lève ValueError si un rang sort de actions_depannage ou si le catalogue n'est pas repris en entier, dans l'ordre.
    """
    redige = interventions["procedures"].get(code)
    if not redige:
        return ()
    actions = next((d["actions_depannage"] for d in catalogue["defauts"] if d["code"] == code), [])
    rangs = [g["catalogue"] for g in redige if "catalogue" in g]
    if rangs != list(range(len(actions))):
        raise ValueError(f"{code} : les actions du catalogue doivent toutes être reprises, dans l'ordre")
    valide = bool(interventions.get("valide_encadreur", False))
    return tuple(
        Geste(
            code=f"CATALOGUE_{g['catalogue']}" if "catalogue" in g else g["code"],
            libelle=actions[g["catalogue"]] if "catalogue" in g else g["libelle"],
            organe=g.get("organe"),
            explication_erreur=g["explication_erreur"],
            source=g["source"],
            valide_encadreur=valide,
            du_catalogue="catalogue" in g,
        )
        for g in redige
    )


def jouer_geste(proc: tuple[Geste, ...], faits: tuple[str, ...], code: str) -> tuple[bool, str]:
    """(accepté, explication) : seul le prochain geste de la procédure est accepté (ordre strict)."""
    if code in faits:
        return False, GESTE_DEJA_FAIT
    geste = next((g for g in proc if g.code == code), None)
    if geste is None:
        return False, GESTE_INCONNU
    if len(faits) < len(proc) and proc[len(faits)].code == code:
        return True, ""
    return False, geste.explication_erreur


def intervention_terminee(proc: tuple[Geste, ...], faits: tuple[str, ...]) -> bool:
    return bool(proc) and tuple(faits) == tuple(g.code for g in proc)


def noter_intervention(nb_erreurs: int, regles: dict, difficulte: str = "autonome") -> int:
    """Étoiles de l'intervention, notées à part du diagnostic : chaque erreur coûte `cout_erreur` étoile(s),
    dans la limite du plafond de la difficulté (US-H3.12 : seule l'autonomie donne 3 étoiles)."""
    r = regles["intervention"]
    plafond = regles["difficultes"][difficulte]["plafond_etoiles"]
    return max(0, min(plafond, r["etoiles_max"] - nb_erreurs * r["cout_erreur"]))


def aide(difficulte: str, proc: tuple[Geste, ...], faits: tuple[str, ...], erreurs_consecutives: int,
         regles: dict) -> str | None:
    """Libellé du prochain geste à montrer à l'élève, ou None (US-H3.12 CA1).

    guidée : toujours ; aidée : seulement après `rappel_apres_erreurs` erreurs d'affilée ; autonome : jamais.
    """
    if len(faits) >= len(proc):
        return None
    d = regles["difficultes"][difficulte]
    if d["aide"] == "consigne" or (d["aide"] == "rappel" and erreurs_consecutives >= d["rappel_apres_erreurs"]):
        return proc[len(faits)].libelle
    return None


def remise_en_service_ok(valeurs: dict, reference: dict, moteur: dict, grandeurs) -> bool:
    """Tournée de contrôle : chaque grandeur revient dans max(k·σ, plancher) de la référence saine (codage « = »)."""
    return all(t == "N" for t in attendus_controle(valeurs, reference, moteur, grandeurs).values())


# ------------------------------------------------------------------ point 2 : figure et tournée de contrôle
def etat_figure_intervention(code: str, proc: tuple[Geste, ...], faits: tuple[str, ...]) -> dict:
    """La figure montre la panne jusqu'au dernier geste, puis l'armoire saine (aucun nouveau modèle physique)."""
    return etat_figure("NORMAL" if intervention_terminee(proc, faits) else code)


def gestes_par_organe(proc: tuple[Geste, ...]) -> list[tuple[str, list[Geste]]]:
    """Gestes rangés par organe, dans l'ordre des organes de la figure ; ARMOIRE en dernier (l'ordre des gestes
    dans un groupe reste celui de la procédure : c'est l'affichage qui le mélange)."""
    rang = {o: i for i, o in enumerate(CODES_ORGANES + (ARMOIRE,))}
    groupes: dict[str, list[Geste]] = {}
    for g in proc:
        groupes.setdefault(g.organe or ARMOIRE, []).append(g)
    return sorted(groupes.items(), key=lambda kv: rang[kv[0]])


@dataclass(frozen=True)
class CorrectionControle:
    juste: bool
    manquantes: tuple
    fausses: tuple


def attendus_controle(valeurs: dict, reference: dict, moteur: dict, grandeurs) -> dict[str, str]:
    """Tendance attendue de chaque grandeur contrôlée (codage du moteur, ↑ H, = N, ↓ B)."""
    return {g: coder_symptome(valeurs.get(g), reference[g], moteur["k_sigma"], moteur["planchers"][g]) for g in grandeurs}


def corriger_controle(mesurees: set, jugements: dict, attendus: dict) -> CorrectionControle:
    """Juste si chaque grandeur a été mesurée et jugée comme le moteur ; un jugement absent compte comme faux."""
    manquantes = tuple(g for g in attendus if g not in mesurees)
    fausses = tuple(g for g in attendus if g in mesurees and jugements.get(g) != attendus[g])
    return CorrectionControle(not manquantes and not fausses, manquantes, fausses)
