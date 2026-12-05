"""Services du jeu : joueur courant (compte connecté), progression en base SQLite, reconstitution d'une enquête.

G19 : jouer exige un compte ; manches, examens et étoiles sont rattachés à l'utilisateur en base,
rien n'est gardé dans la session ni dans le navigateur.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass, replace

from django.utils import timezone

from . import donnees
from .logique.atelier import (QUESTIONS, Correction, CorrectionTerrain, corriger, corriger_terrain,
                              etoiles_atelier, releve_attendu, tsat_appli)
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
    """N0 hors examen (G22, G23) : tournée du technicien, gestes gratuits, note sur les compétences."""
    return manche.examen_id is None and niveau_de(manche).type == "bases"


FLUIDE_INSTALLATION = "R404A"  # fluide de l'armoire (Installation, PRD-4) ; extraire_catalogue.FLUIDE_JEU


def _calculs(m: Manche) -> dict:
    return {"consultations": [], "saisies": {}, **(m.calculs or {})}


def champs_tournee() -> list[str]:
    a = donnees.regles()["atelier"]
    return [f"toucher_{o}" for o in a["tournee_toucher"]] + [f"regarder_{o}" for o in a["tournee_regarder"]]


def saisies_atelier(post) -> dict:
    return {k: (post.get(k) or "").strip()[:20] for k in (*QUESTIONS, *champs_tournee())}


def consulter_appli(m: Manche, fluide: str, cote: str, p_rel: float) -> float | None:
    """Une consultation de l'appli P/T : calculée sur la table du firmware et gardée pour la notation (G23)."""
    tsat = tsat_appli(donnees.catalogue()["fluides_pt"][fluide], cote, p_rel)
    c = _calculs(m)
    c["consultations"] = [*c["consultations"], {"fluide": fluide, "cote": cote, "p_rel": round(p_rel, 2)}][-40:]
    m.calculs = c
    m.save(update_fields=["calculs"])
    return tsat


def _gestes(e: Enquete, famille: str) -> set[str]:
    return {i.cible for i in e.etat.indices if i.famille == famille}


def corriger_atelier(e: Enquete) -> dict[str, Correction]:
    c = _calculs(e.manche)
    return corriger(c["saisies"], e.tiree.voies, e.tiree.grandeurs, donnees.regles()["atelier"], c["consultations"],
                    FLUIDE_INSTALLATION, _gestes(e, "mesure"))


def corriger_tournee(e: Enquete) -> dict[str, CorrectionTerrain]:
    attendu = releve_attendu(e.figure, donnees.regles()["atelier"])
    return corriger_terrain(_calculs(e.manche)["saisies"], _gestes(e, "toucher"), _gestes(e, "visuel"), attendu)


def etoiles_de_l_atelier(e: Enquete, defaut_ok: bool, action_ok: bool) -> int:
    n = sum(c.juste for c in corriger_atelier(e).values()) + sum(c.juste for c in corriger_tournee(e).values())
    return etoiles_atelier(n, defaut_ok and action_ok)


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
