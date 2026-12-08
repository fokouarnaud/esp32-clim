"""Services du jeu : joueur courant (compte connecté), progression en base SQLite, reconstitution d'une enquête.

G19 : jouer exige un compte ; manches, examens et étoiles sont rattachés à l'utilisateur en base,
rien n'est gardé dans la session ni dans le navigateur.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass, replace

from django.utils import timezone

from . import donnees
from .logique.atelier import (QUESTIONS, RELEVES, RELEVES_PANNE, Correction, CorrectionTerrain, corriger,
                              corriger_comparaison, corriger_terrain, etoiles_atelier, organes_tournee,
                              releve_attendu, tsat_appli)
from .logique.examen import ManchePassee
from .logique.manche import MancheTiree, circuit, tirer_manche
from .logique.temps_virtuel import budget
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
    request.user.reponses_eclair.all().delete()  # US-H3.20 : la série repart de zéro aussi
    request.user.revisions.all().delete()  # US-H3.21 : la file « À revoir » aussi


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
    regles_a = donnees.regles()["adaptatif"]
    tiree = tirer_manche(n, series, manche.graine, manche.lisibilite, reference, donnees.catalogue()["moteur"],
                         regles_a["part"])
    if est_atelier(manche):  # tournée : les instruments du technicien mesurent le circuit (G26)
        tiree = circuit(tiree, series)
    indices = tuple(Indice(i.famille, i.cible) for i in manche.indices.all())
    depense = sum(i.cout for i in manche.indices.all())
    etat = EtatEnquete(tiree.diagnostic_attendu, tuple(tiree.invalides), indices,
                       budget(donnees.regles()) - depense)
    return Enquete(manche, n, tiree, coder_symptomes(tiree.grandeurs, reference, donnees.catalogue()["moteur"]),
                   etat_figure(tiree.scenario_code), etat)


def est_atelier(manche: Manche) -> bool:
    """Tournée du technicien hors examen (N0 G22/G23, N1 G24) : gestes gratuits, note sur les compétences."""
    return manche.examen_id is None and manche.niveau_code in donnees.regles()["atelier"]["niveaux_tournee"]


def compare_au_sain(manche: Manche) -> bool:
    """Tournée sur panne (G24) : en plus de N0, la pince ampèremétrique et la comparaison à la mise en service."""
    return est_atelier(manche) and niveau_de(manche).type != "bases"


def releves(manche: Manche) -> tuple[str, ...]:
    return RELEVES_PANNE if compare_au_sain(manche) else RELEVES


def champs_comparer(manche: Manche) -> list[str]:
    return [f"comparer_{g}" for g in grandeurs_a_comparer(manche)]


def grandeurs_a_comparer(manche: Manche) -> list[str]:
    """Gestes propres au niveau (G25) : grandeurs à comparer à la mise en service, lues dans regles_jeu.json."""
    return donnees.regles()["atelier"]["comparer"].get(manche.niveau_code, []) if compare_au_sain(manche) else []


FLUIDE_INSTALLATION = "R404A"  # fluide de l'armoire (Installation, PRD-4) ; extraire_catalogue.FLUIDE_JEU


def _calculs(m: Manche) -> dict:
    return {"consultations": [], "saisies": {}, **(m.calculs or {})}


def champs_tournee(manche: Manche) -> list[str]:
    o = organes_tournee(donnees.regles()["atelier"], manche.niveau_code)
    return [f"toucher_{x}" for x in o["toucher"]] + [f"regarder_{x}" for x in o["regarder"]]


def saisies_atelier(post, manche: Manche) -> dict:
    """Saisies de la tournée : celles du formulaire envoyé, sinon celles déjà validées étape par étape (US-H3.15)."""
    deja = _calculs(manche)["saisies"]
    return {k: ((post.get(k) if k in post else deja.get(k)) or "").strip()[:20]
            for k in (*QUESTIONS, *champs_tournee(manche), *champs_comparer(manche))}


# ---------------------------------------------------------------- tournée en étapes (US-H3.15)
ETAPES = ("regarder", "toucher", "mesurer", "calculer", "comparer", "conclure")
# relevés sans lesquels les calculs ne peuvent pas être justes (Tsat : pressions ; SH : T_ASP ; SC : T_LIQ)
RELEVES_CALCULS = ("P_BP", "P_HP", "T_ASP", "T_LIQ")


def etapes_tournee(niveau_code: str) -> list[str]:
    """Ordre du terrain (G30). « comparer » n'existe qu'en tournée sur panne (N1–N10, G24)."""
    sur_panne = niveau_code in donnees.regles()["atelier"].get("comparer", {})
    return [e for e in ETAPES if e != "comparer" or sur_panne]


def etapes_validees(manche: Manche) -> dict:
    return _calculs(manche).get("etapes", {})


def etape_courante(manche: Manche) -> str:
    faites = etapes_validees(manche)
    return next(e for e in etapes_tournee(manche.niveau_code) if e not in faites or e == "conclure")


def champs_etape(manche: Manche, etape: str) -> list[str]:
    if etape in ("regarder", "toucher"):
        return [c for c in champs_tournee(manche) if c.startswith(f"{etape}_")]
    return {"calculer": list(QUESTIONS), "comparer": champs_comparer(manche)}.get(etape, [])


def valider_etape(manche: Manche, etape: str, post) -> bool:
    """Enregistre les réponses de l'étape courante seulement, la verrouille et fige son verdict (points codés :
    le texte est produit à l'affichage, dans la langue de l'élève). Faux si l'étape n'est pas l'étape courante."""
    if manche.fin is not None or etape == "conclure" or etape != etape_courante(manche):
        return False
    c = _calculs(manche)
    c["saisies"] = {**c["saisies"], **{k: (post.get(k) or "").strip()[:20] for k in champs_etape(manche, etape)}}
    manche.calculs = c
    e = enquete(manche)
    c["etapes"] = {**c.get("etapes", {}), etape: _verdict(e, etape)}
    manche.calculs = c
    manche.save(update_fields=["calculs"])
    return True


def _verdict(e: Enquete, etape: str) -> dict:
    if etape in ("regarder", "toucher"):
        ct = corriger_tournee(e)[etape]
        points = [[p.organe, "juste" if p.juste else "pas_fait" if not p.fait else "faux"] for p in ct.points]
        return {"juste": ct.juste, "points": points}
    if etape == "mesurer":
        faites = _gestes(e, "mesure")
        points = [[v, "juste" if v in faites else "pas_fait"] for v in RELEVES_CALCULS]
        return {"juste": all(p[1] == "juste" for p in points), "points": points}
    if etape == "calculer":
        cs = corriger_atelier(e)
        points = [[q, "juste" if cs[q].juste else "non_mesure" if not cs[q].mesure
                   else "appli" if cs[q].consultation is False else "faux"] for q in QUESTIONS]
        return {"juste": all(cs[q].juste for q in QUESTIONS), "points": points}
    cc = corriger_comparer(e)
    points = [[p.organe, "juste" if p.juste else "pas_fait" if not p.fait else "faux"] for p in cc.points] if cc else []
    return {"juste": bool(cc and cc.juste), "points": points}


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
    attendu = releve_attendu(e.figure, donnees.regles()["atelier"], e.manche.niveau_code)
    return corriger_terrain(_calculs(e.manche)["saisies"], _gestes(e, "toucher"), _gestes(e, "visuel"), attendu)


def corriger_comparer(e: Enquete) -> CorrectionTerrain | None:
    """Comparer au sain (G24) : tendances attendues = codage du moteur (coderSymptome) sur la série tirée."""
    if not compare_au_sain(e.manche):
        return None
    attendu = {g: e.tendances[g] for g in grandeurs_a_comparer(e.manche)}
    return corriger_comparaison(_calculs(e.manche)["saisies"], attendu, _gestes(e, "mesure"))


def mise_en_service(manche: Manche) -> dict:
    """Fiche de mise en service de l'armoire : valeurs saines (référence des séries) et écart toléré du moteur."""
    _, reference = donnees.series()
    moteur = donnees.catalogue()["moteur"]
    fiche = {}
    for g in grandeurs_a_comparer(manche):
        ref = reference[g]
        ecart = max(moteur["k_sigma"] * ref["ecart_type"], moteur["planchers"][g])
        echelle = moteur["courant_nominal_a"] if g == "I_CMP" else 1.0  # I_CMP du moteur = courant / nominal
        fiche[g] = {"moyenne": ref["moyenne"] * echelle, "ecart": ecart * echelle}
    return fiche


def competences(e: Enquete) -> tuple[int, int]:
    """(compétences justes, total) : 4 calculs, toucher, regarder (+ comparer en tournée sur panne)."""
    parts = [c.juste for c in corriger_atelier(e).values()] + [c.juste for c in corriger_tournee(e).values()]
    comparer = corriger_comparer(e)
    if comparer is not None:
        parts.append(comparer.juste)
    return sum(parts), len(parts)


def etoiles_de_l_atelier(e: Enquete, defaut_ok: bool, action_ok: bool) -> int:
    if e.tiree.invalides and "CFDDF" not in _gestes(e, "mesure"):  # US-H3.6 CA2 : l'écran du CF-DDF d'abord (G26)
        return 0
    n, total = competences(e)
    return etoiles_atelier(n, defaut_ok and action_ok, total)


def nouvelle_manche(request, code: str) -> Manche:
    """US-H3.23 : la lisibilité dépend des dernières manches de l'élève à ce niveau (hors examen et tests)."""
    from .logique.adaptatif import choisir_lisibilite
    regles = donnees.regles()["adaptatif"]
    recentes = list(Manche.objects.filter(utilisateur=request.user, niveau_code=code, examen__isnull=True,
                                          fin__isnull=False).order_by("-fin").values_list("etoiles", flat=True)[:regles["fenetre"]])
    lisibilite = choisir_lisibilite([e or 0 for e in reversed(recentes)], regles)
    return Manche.objects.create(niveau_code=code, graine=nouvelle_graine(), lisibilite=lisibilite, **proprietaire(request))


def manches_passees(examen: Examen) -> list[ManchePassee]:
    passees = []
    for m in examen.manches.filter(fin__isnull=False).order_by("rang"):
        passees.append(ManchePassee(cas_reel=examen.ordre[m.rang], cas_choisi=m.defaut_choisi,
                                    action_ok=bool(m.action_ok), etoiles=m.etoiles or 0, duree_s=m.duree_s or 0))
    return passees


def lignes_tests(user) -> list[dict]:
    """US-H3.22 : tests terminés de l'élève (plus ancien d'abord), score et durée tirés du bilan d'examen."""
    from .logique.examen import bilan_examen
    lignes = []
    for ex in Examen.objects.filter(utilisateur=user, test__in=("pre", "post"), fin__isnull=False).order_by("debut"):
        b = bilan_examen(manches_passees(ex))
        lignes.append({"examen": ex, "date": ex.debut.date().isoformat(), "type": ex.test, "score_pct": b["score_pct"],
                       "bonnes": b["bonnes"], "total": b["total"], "duree_s": b["duree_s"]})
    return lignes


def tests_apprentissage(user) -> dict:
    """Dernier pré-test et dernier post-test terminés (ou None), et le gain en points."""
    from .logique.apprentissage import gain
    faits = {"pre": None, "post": None}
    for l in lignes_tests(user):
        faits[l["type"]] = l
    faits["gain"] = gain(faits["pre"] and faits["pre"]["score_pct"], faits["post"] and faits["post"]["score_pct"])
    return faits


def etoiles_examen(bilan: dict) -> int:
    b = donnees.regles()["bareme_etoiles"]
    if bilan["score_pct"] >= b["seuil_3"]:
        return 3
    if bilan["score_pct"] >= b["seuil_2"]:
        return 2
    return 1 if bilan["bonnes"] else 0


# ------------------------------------------------------------------ questions éclair (US-H3.19, US-H3.20)
def enregistrer_reponse_eclair(user, q, juste: bool, tardif: bool) -> bool:
    """Garde la première réponse de l'élève à cette question (même graine) ; vrai si elle vient d'être comptée."""
    from .models import ReponseEclair
    _, cree = ReponseEclair.objects.get_or_create(utilisateur=user, graine=q.graine,
                                                  defaults={"type": q.type, "juste": juste, "tardif": tardif})
    return cree


def bilan_eclair(user):
    """Série et efficacité de l'élève, calculées sur ses seules réponses (aucun classement, §3)."""
    from .logique.serie import bilan_serie
    from .models import ReponseEclair
    reussites = [r.juste and not r.tardif for r in ReponseEclair.objects.filter(utilisateur=user).order_by("ts", "id")]
    return bilan_serie(reussites, donnees.regles()["eclair"])


# ------------------------------------------------------------------ révision espacée (US-H3.21)
def mettre_a_jour_revision(user, cas: str, juste: bool) -> None:
    from django.utils import timezone

    from .logique.revision import EtatRevision, apres_reponse
    from .models import Revision
    r = Revision.objects.filter(utilisateur=user, cas_code=cas).first()
    avant = EtatRevision(r.rang, r.prochaine_date, r.ratees) if r else None
    apres = apres_reponse(avant, juste, timezone.localdate(), donnees.regles()["revision"]["intervalles_j"])
    if apres is None:
        if r:
            r.delete()
    elif apres != avant:
        Revision.objects.update_or_create(utilisateur=user, cas_code=cas, defaults={
            "rang": apres.rang, "prochaine_date": apres.prochaine, "ratees": apres.ratees})


def a_revoir_aujourdhui(user) -> list[str]:
    from django.utils import timezone

    from .logique.revision import EtatRevision, a_revoir
    from .models import Revision
    etats = {r.cas_code: EtatRevision(r.rang, r.prochaine_date, r.ratees) for r in Revision.objects.filter(utilisateur=user)}
    return a_revoir(etats, timezone.localdate())
