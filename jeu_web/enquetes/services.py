"""Services du jeu : joueur courant (compte ou visiteur), progression, reconstitution d'une enquête.

Un visiteur joue sans compte : sa progression vit dans sa session (cookie signé). À l'inscription ou à
la connexion, elle est fusionnée dans son compte (meilleur score par niveau) et ses manches lui sont
rattachées : rien n'est perdu.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass, replace

from django.db import transaction
from django.utils import timezone

from . import donnees
from .logique.examen import ManchePassee
from .logique.manche import MancheTiree, tirer_manche
from .logique.modele import Niveau, niveau
from .logique.notation import EtatEnquete, Indice
from .logique.progression import enregistrer, fusionner
from .logique.symptomes import coder_symptomes
from .logique.etat_figure import etat_figure
from .models import Examen, Manche, ResultatNiveau

CLE_PROGRESSION = "progression"
CLE_VISITEUR = "visiteur"


def nouvelle_graine() -> int:
    return secrets.randbits(32)


def aujourdhui() -> str:
    return timezone.localdate().isoformat()


# ------------------------------------------------------------------ joueur
def proprietaire(request) -> dict:
    """Filtre des objets du joueur courant : son compte, ou l'identifiant aléatoire de sa session."""
    if request.user.is_authenticated:
        return {"utilisateur": request.user}
    v = request.session.get(CLE_VISITEUR)
    if not v:
        v = request.session[CLE_VISITEUR] = secrets.token_hex(16)
    return {"visiteur": v}


# ------------------------------------------------------------------ progression
def progression(request) -> dict:
    if request.user.is_authenticated:
        return {r.niveau_code: {"meilleures_etoiles": r.meilleures_etoiles, "tentatives": r.tentatives,
                                "derniere_date": r.derniere_date.isoformat()}
                for r in ResultatNiveau.objects.filter(utilisateur=request.user)}
    return dict(request.session.get(CLE_PROGRESSION, {}))


def _ecrire_en_base(utilisateur, resultats: dict) -> None:
    for code, r in resultats.items():
        ResultatNiveau.objects.update_or_create(utilisateur=utilisateur, niveau_code=code, defaults=r)


def enregistrer_resultat(request, code: str, etoiles: int) -> None:
    resultats = enregistrer(progression(request), code, etoiles, aujourdhui())
    if request.user.is_authenticated:
        _ecrire_en_base(request.user, {code: resultats[code]})
    else:
        request.session[CLE_PROGRESSION] = resultats


def effacer_progression(request) -> None:
    if request.user.is_authenticated:
        ResultatNiveau.objects.filter(utilisateur=request.user).delete()
    request.session.pop(CLE_PROGRESSION, None)


@transaction.atomic
def rattacher_au_compte(request, utilisateur) -> None:
    """Après connexion ou inscription : fusionne la progression du visiteur et lui rend ses manches."""
    visiteur = request.session.pop(CLE_VISITEUR, None)
    session = request.session.pop(CLE_PROGRESSION, None)
    if session:
        actuels = {r.niveau_code: {"meilleures_etoiles": r.meilleures_etoiles, "tentatives": r.tentatives,
                                   "derniere_date": r.derniere_date.isoformat()}
                   for r in ResultatNiveau.objects.filter(utilisateur=utilisateur)}
        _ecrire_en_base(utilisateur, fusionner(actuels, session))
    if visiteur:
        Manche.objects.filter(visiteur=visiteur).update(utilisateur=utilisateur, visiteur="")
        Examen.objects.filter(visiteur=visiteur).update(utilisateur=utilisateur, visiteur="")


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
