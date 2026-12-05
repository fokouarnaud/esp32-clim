"""Services du jeu : joueur courant (compte connecté), progression en base SQLite, reconstitution d'une enquête.

G19 : jouer exige un compte ; manches, examens et étoiles sont rattachés à l'utilisateur en base,
rien n'est gardé dans la session ni dans le navigateur.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass, replace

from django.utils import timezone

from . import donnees
from .logique.atelier import QUESTIONS, Correction, corriger, etoiles_atelier
from .logique.examen import ManchePassee
from .logique.manche import MancheTiree, tirer_manche
from .logique.modele import Niveau, niveau
from .logique.notation import EtatEnquete, Indice
from .logique.progression import enregistrer
from .logique.symptomes import coder_symptomes
from .logique.etat_figure import etat_figure
from .models import Examen, Manche, ResultatNiveau

def nouvelle_graine() -> int:
    return secrets.randbits(32)


def aujourdhui() -> str:
    return timezone.localdate().isoformat()


# ------------------------------------------------------------------ joueur
def proprietaire(request) -> dict:
    """Filtre des objets du joueur courant : son compte (les vues de jeu exigent d'être connecté)."""
    return {"utilisateur": request.user}


# ------------------------------------------------------------------ progression (table ResultatNiveau)
def progression(request) -> dict:
    if not request.user.is_authenticated:
        return {}
    return {r.niveau_code: {"meilleures_etoiles": r.meilleures_etoiles, "tentatives": r.tentatives,
                            "derniere_date": r.derniere_date.isoformat()}
            for r in ResultatNiveau.objects.filter(utilisateur=request.user)}


def enregistrer_resultat(request, code: str, etoiles: int) -> None:
    r = enregistrer(progression(request), code, etoiles, aujourdhui())[code]
    ResultatNiveau.objects.update_or_create(utilisateur=request.user, niveau_code=code, defaults=r)


def effacer_progression(request) -> None:
    ResultatNiveau.objects.filter(utilisateur=request.user).delete()


# ------------------------------------------------------------------ enquête
@dataclass(frozen=True)
class Enquete:
    """Tout ce qu'une manche affiche, recalculé depuis la graine et les indices ouverts (NJ4)."""
    manche: Manche
    niveau: Niveau
    tiree: MancheTiree
    tendances: dict
    figure: dict
    etat: EtatEnquete


def niveau_de(manche: Manche) -> Niveau:
    n = niveau(manche.niveau_code)
    if manche.examen_id is not None:  # en examen, le cas de chaque manche est fixé par l'ordre tiré
        n = replace(n, cas_possibles=(manche.examen.ordre[manche.rang],))
    return n


def enquete(manche: Manche) -> Enquete:
    series, reference = donnees.series()
    n = niveau_de(manche)
    tiree = tirer_manche(n, series, manche.graine)
    indices = tuple(Indice(i.famille, i.cible) for i in manche.indices.all())
    depense = sum(i.cout for i in manche.indices.all())
    etat = EtatEnquete(tiree.diagnostic_attendu, tuple(tiree.invalides), indices,
                       donnees.regles()["budget_points"] - depense)
    return Enquete(manche, n, tiree, coder_symptomes(tiree.grandeurs, reference, donnees.catalogue()["moteur"]),
                   etat_figure(tiree.scenario_code), etat)


def est_atelier(manche: Manche) -> bool:
    """N0 hors examen (G22) : l'élève calcule Tsat, SH et SC au lieu d'ouvrir des indices payants."""
    return manche.examen_id is None and niveau_de(manche).type == "bases"


def saisies_atelier(post) -> dict:
    return {q: (post.get(q) or "").strip()[:20] for q in QUESTIONS}


def corriger_atelier(e: Enquete, saisies: dict) -> dict[str, Correction]:
    return corriger(saisies, e.tiree.voies, e.tiree.grandeurs, donnees.regles()["atelier"])


def etoiles_de_l_atelier(corrections: dict, defaut_ok: bool, action_ok: bool) -> int:
    return etoiles_atelier(sum(c.juste for c in corrections.values()), defaut_ok and action_ok)


def nouvelle_manche(request, code: str) -> Manche:
    return Manche.objects.create(niveau_code=code, graine=nouvelle_graine(), **proprietaire(request))


def manches_passees(examen: Examen) -> list[ManchePassee]:
    passees = []
    for m in examen.manches.filter(fin__isnull=False).order_by("rang"):
        passees.append(ManchePassee(cas_reel=examen.ordre[m.rang], cas_choisi=m.defaut_choisi,
                                    action_ok=bool(m.action_ok), etoiles=m.etoiles or 0, duree_s=m.duree_s or 0))
    return passees


def etoiles_examen(bilan: dict) -> int:
    b = donnees.regles()["bareme_etoiles"]
    if bilan["score_pct"] >= b["seuil_3"]:
        return 3
    if bilan["score_pct"] >= b["seuil_2"]:
        return 2
    return 1 if bilan["bonnes"] else 0
