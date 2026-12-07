"""Contextes des gabarits : transforme l'état d'une partie en données prêtes à afficher (aucun calcul de jeu ici)."""
from __future__ import annotations

import hashlib

from functools import cache
from pathlib import Path

from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext

from . import dessin_instruments, donnees, service_intervention, services, textes
from .logique.alea import creer_alea, entier
from .logique.intervention import ARMOIRE, etat_figure_intervention, gestes_par_organe
from .logique.atelier import QUESTIONS, SENSATIONS, TENDANCES_SAISIES, organes_tournee
from .logique.examen import bilan_examen
from .logique.modele import CODES_CAS, FAMILLES_INDICE, GRANDEURS, NIVEAUX, ORGANES_TERRAIN
from .logique.notation import ACTION_AUCUNE
from .logique.progression import niveau_debloque
from .logique.etat_figure import etat_figure, profil_titre

GROUPES = (("bases", "bases"), ("defaut", "defaut"), ("paire", "paire"), ("examen", "examen"))


@cache
def figure_svg() -> str:
    """Figure anatomy du circuit, exportée par outils/exporter_figure.mjs (lue une fois par processus)."""
    return (Path(__file__).parent / "templates" / "enquetes" / "_figure.svg").read_text(encoding="utf-8")


@cache
def figure_empreinte() -> str:
    """Empreinte du SVG de la figure : son adresse change quand la figure change (cache d'un an côté navigateur)."""
    return hashlib.sha256(figure_svg().encode("utf-8")).hexdigest()[:12]


@cache
def figure_proportion() -> str:
    """Largeur / hauteur du cadrage réel du SVG (viewBox) : la place de la figure est réservée avant son arrivée."""
    import re
    _x, _y, l, h = re.search(r'viewBox="([^"]+)"', figure_svg()).group(1).split()
    return f"{l} / {h}"


def _figure(etat: dict, revele: dict | None = None, interactif: bool = False, tout_visible: bool = False) -> dict:
    """tout_visible : figure entière d'emblée (N0, cycle sain) ; sinon, en manche, un organe se voit une fois regardé.

    US-H3.32 : la page ne porte que l'adresse de la figure (téléchargée une fois puis gardée en cache) et son état."""
    return {"empreinte": figure_empreinte(), "proportion": figure_proportion(),
            "donnees": {"etat": etat, "titre": profil_titre(etat), "revele": revele,
                        "interactif": interactif, "tout_visible": tout_visible}}


def figure_reference() -> dict:
    """Armoire saine, figure non interactive (carte des niveaux, pages de compte)."""
    return _figure(etat_figure("NORMAL"))


def etoiles(n: int) -> dict:
    return {"pleines": "★" * n, "vides": "☆" * (3 - n),
            "aria": ngettext("%(n)s étoile sur 3", "%(n)s étoiles sur 3", n) % {"n": n}}


def progres(request) -> dict | None:
    """Étoiles de l'en-tête : seulement pour un compte connecté (elles vivent en base, G19)."""
    if not request.user.is_authenticated:
        return None
    p = services.progression(request)
    return {"gagnees": sum(r["meilleures_etoiles"] for r in p.values()), "total": len(NIVEAUX) * 3}


# ------------------------------------------------------------------ accueil et catalogue
def catalogue_jeux() -> list[dict]:
    """Jeux proposés à l'accueil. Un seul aujourd'hui ; chaque jeu a sa propre carte de niveaux."""
    regles = donnees.regles()
    return [{
        "cle": "capillaire", "url": reverse("carte"),
        # aperçu = capture réelle de la carte des niveaux (thèmes clair et sombre), servie en local
        "apercu_clair": "enquetes/apercus/capillaire-clair.jpg", "apercu_sombre": "enquetes/apercus/capillaire-sombre.jpg",
        "apercu_alt": _("Aperçu de la carte des niveaux : les bases, puis dix pannes à ouvrir une à une."),
        "titre": _("Enquêtes au capillaire"),
        "resume": _("Armoire frigorifique négative à tube capillaire, en R404A : reconnaître le fonctionnement "
                    "normal et les défauts F1 à F10, puis choisir l'action de dépannage."),
        "faits": [ngettext("%(n)s niveau", "%(n)s niveaux", len(NIVEAUX)) % {"n": len(NIVEAUX)},
                  _("11 cas : NORMAL et F1 à F10"),
                  _("Examen de %(n)s manches") % {"n": regles["nb_manches_examen"]}],
    }]


def accueil(request) -> dict:
    return {"jeux": catalogue_jeux(), "figure": figure_reference()}


# ------------------------------------------------------------------ carte
def niveau_suivant(code: str):
    """Niveau qui suit `code` sur la carte (None après l'examen)."""
    codes = [n.code for n in NIVEAUX]
    i = codes.index(code) + 1 if code in codes else len(codes)
    return NIVEAUX[i] if i < len(codes) else None


def _titre_tuile(n, resultat: dict | None) -> str:
    """G26 : une panne N1–N10 ne se nomme sur la carte qu'une fois le niveau étoilé ; avant, « Panne n° k »."""
    if n.type == "defaut" and not (resultat and resultat.get("meilleures_etoiles", 0) >= 1):
        return _("Panne n° %(k)s") % {"k": n.code[1:]}
    return textes.titre_niveau(n)


def carte(request) -> dict:
    p = services.progression(request)
    regles = donnees.regles()
    seuil = regles["etoiles_deblocage"]
    suivant = next((n for n in NIVEAUX if niveau_debloque(p, n.code, seuil)
                    and p.get(n.code, {}).get("meilleures_etoiles", 0) < seuil), NIVEAUX[-1])
    titres = {
        "bases": (_("Les bases"), _("Un cycle sain : lire Tsat, la surchauffe et le sous-refroidissement.")),
        "defaut": (_("Un défaut par niveau"), _("Dix pannes, une à la fois. Gagnez 2 étoiles pour ouvrir la suivante.")),
        "paire": (_("Les paires qui se ressemblent"), _("Deux pannes aux symptômes voisins : trouvez l'indice qui tranche.")),
        "examen": (_("L'examen"), _("%(n)s manches tirées au hasard, NORMAL compris. Chronométré.") % {"n": regles["nb_manches_examen"]}),
    }
    groupes = []
    for cle, type_ in GROUPES:
        tuiles = []
        for n in (x for x in NIVEAUX if x.type == type_):
            ouvert = niveau_debloque(p, n.code, seuil)
            r = p.get(n.code)
            tuiles.append({
                "code": n.code, "titre": _titre_tuile(n, r), "ouvert": ouvert, "suivant": n.code == suivant.code,
                "etoiles": etoiles(r["meilleures_etoiles"]) if r else None,
                "reussi": bool(r) and r["meilleures_etoiles"] >= seuil,
                "verrou": _("Verrouillé, %(n)s ★ en %(niveau)s") % {"n": seuil, "niveau": n.prerequis or ""},
            })
        groupes.append({"titre": titres[cle][0], "aide": titres[cle][1], "tuiles": tuiles})
    return {"groupes": groupes, "suivant": suivant.code, "deja_commence": "N0" in p,
            "figure": figure_reference()}


# ------------------------------------------------------------------ enquête
def _resume(e: services.Enquete, famille: str, cible: str) -> str:
    if famille == "mesure" and services.est_atelier(e.manche):
        return _("%(libelle)s : %(valeur)s") % {"libelle": _releves_atelier()[cible][0], "valeur": _valeur_releve(e, cible)}
    if famille == "mesure":
        v, info = e.tiree.grandeurs[cible], textes.INFO_GRANDEUR[cible]
        return _("%(libelle)s : %(valeur)s %(unite)s (%(tendance)s)") % {
            "libelle": textes.GRANDEURS[cible], "valeur": textes.formater(v, info.decimales),
            "unite": "" if v is None else info.unite, "tendance": textes.TENDANCE[e.tendances[cible]]}
    nom = str(textes.ORGANES[cible])
    organe = nom[:1].lower() + nom[1:]  # « Toucher évaporateur : … »
    if famille == "toucher":
        return _("Toucher %(organe)s : %(teinte)s") % {"organe": organe, "teinte": textes.sensation(cible, e.figure["teintes"][cible])}
    return _("Regarder %(organe)s : %(obs)s") % {"organe": organe, "obs": textes.observation(cible, e.figure)}


def annonce(contexte: dict, indice, ok: bool, deja: bool) -> str:
    e = contexte["enquete"]
    if not ok:
        return _("Plus assez de points pour cet indice.")
    if deja:
        return _("Déjà relevé. %(resume)s") % {"resume": _resume(e, indice.famille, indice.cible)}
    if contexte.get("atelier"):
        return _resume(e, indice.famille, indice.cible)
    return _("−%(cout)s pts. %(resume)s") % {"cout": donnees.regles()["cout_par_famille"][indice.famille],
                                            "resume": _resume(e, indice.famille, indice.cible)}


def _journal(e: services.Enquete) -> list[dict]:
    lignes = []
    for i in e.etat.indices:
        if i.famille == "mesure" and services.est_atelier(e.manche):  # atelier : relevé brut, sans tendance (rien n'est encore jugé)
            quoi, valeur = _releves_atelier()[i.cible][0], _valeur_releve(e, i.cible)
            lignes.append({"famille": "releve", "quoi": quoi, "code": i.cible, "valeur": valeur,
                           "instrument": _instrument_releve(e, i.cible, quoi, valeur)})
        elif i.famille == "mesure":
            g, info, t = i.cible, textes.INFO_GRANDEUR[i.cible], e.tendances[i.cible]
            brut = e.tiree.grandeurs[g]
            valeur = None if brut is None else (e.tiree.voies.get("I_CMP") if g == "I_CMP" else brut)
            ligne = {"famille": "mesure", "quoi": textes.GRANDEURS[g], "tendance": t, "fleche": textes.FLECHE[t],
                     "tendance_court": textes.TENDANCE_COURT[t], "tendance_long": textes.TENDANCE[t],
                     "valeur": f"{textes.formater(valeur, info.decimales)} {'' if brut is None else info.unite}".strip()}
            if info.voie:
                v = e.tiree.voies.get(info.voie)
                ligne["note"] = _("%(voie)s au manifold : %(valeur)s%(unite)s (%(code)s)") % {
                    "voie": textes.VOIES_MANIFOLD[info.voie], "valeur": textes.formater(v, 2),
                    "unite": "" if v is None else " " + info.unite_voie, "code": info.voie}
            lignes.append(ligne)
        elif i.famille == "toucher":
            teinte = e.figure["teintes"][i.cible]
            lignes.append({"famille": "toucher", "quoi": _("Toucher : %(organe)s") % {"organe": textes.ORGANES[i.cible]},
                           "teinte": teinte, "note": textes.sensation(i.cible, teinte)})
        elif i.famille == "visuel":  # une famille retirée (courbes, G30) n'est plus affichée
            lignes.append({"famille": "visuel", "quoi": _("Regarder : %(organe)s") % {"organe": textes.ORGANES[i.cible]},
                           "note": textes.observation(i.cible, e.figure)})
    lignes.reverse()  # le plus récent en haut
    return lignes


# ------------------------------------------------------------------ atelier N0 (G22, G23)
def _releves_atelier() -> dict:
    """Ce que donne l'onglet Mesures en atelier : manomètres du manifold et pinces thermométriques."""
    return {"P_BP": (_("BP au manifold"), _("bar relatif"), 2),
            "P_HP": (_("HP au manifold"), _("bar relatif"), 2),
            "T_ASP": (_("Pince en sortie d'évaporateur (aspiration)"), "°C", 1),
            "T_LIQ": (_("Pince sur la ligne liquide (sortie du filtre)"), "°C", 1),
            "T_REF": (_("Pince sur le refoulement (sortie du compresseur)"), "°C", 1),
            "T_ACO": (_("Thermomètre à l'entrée d'air du condenseur"), "°C", 1),
            "T_AMB": (_("Thermomètre dans l'enceinte"), "°C", 1),
            "I_CMP": (_("Pince ampèremétrique sur le compresseur"), "A", 2),
            "I_VEV": (_("Pince ampèremétrique sur le ventilateur évaporateur"), "A", 2),
            "U_SEC": (_("Multimètre sur l'alimentation (tension secteur)"), "V", 0),
            "CFDDF": (_("Écran du CF-DDF (voies de surveillance)"), "", 0)}


def _questions_atelier() -> dict:
    return {"tsat_evap": _("Tsat évaporation"), "tsat_cond": _("Tsat condensation"),
            "sh": _("Surchauffe SH"), "sc": _("Sous-refroidissement SC")}


def _cotes() -> dict:
    return {"rosee": _("Point de rosée"), "bulle": _("Point de bulle")}


def _choix_regarder(organe: str) -> dict:
    if organe == "EVA":
        return {"aucun": _("Pas de givre"), "leger": _("Voile de givre léger et régulier"),
                "entree": _("Givre au début du serpentin seulement"), "total": _("Pris en glace")}
    if organe == "CDS":
        return {"propre": _("Ailettes propres"), "encrasse": _("Ailettes encrassées (poussière, peluches)")}
    if organe == "PORTE":
        return {"plaquee": _("Porte fermée, joint plaqué"), "ouverte": _("Porte mal fermée, le joint laisse passer l'air")}
    return {"marche": _("L'hélice tourne"), "arret": _("L'hélice est arrêtée")}


def _instrument_releve(e: services.Enquete, code: str, quoi, valeur: str) -> dict | None:
    """US-H3.13 : l'instrument dessiné montre le même relevé que le texte (même arrondi, même unité, CA2)."""
    if code == "CFDDF":
        return None
    _lib, unite, dec = _releves_atelier()[code]
    return dessin_instruments.instrument(code, str(quoi), valeur, e.tiree.voies.get(code), dec, str(unite))


def _valeur_releve(e: services.Enquete, code: str) -> str:
    if code == "CFDDF":  # G26 : le CF-DDF dit quelles voies sont muettes ; le circuit, lui, se mesure aux instruments
        noms = {"P_BP": "BP", "P_HP": "HP"}
        muettes = [_("Transmetteur %(nom)s (%(code)s) : invalide") % {"nom": noms.get(v, v), "code": v}
                   for v in e.tiree.invalides]
        return " ; ".join(muettes) if muettes else _("Toutes les voies répondent")
    lib, unite, dec = _releves_atelier()[code]
    v = e.tiree.voies.get(code)
    return f"{textes.formater(v, dec)} {'' if v is None else unite}".strip()


def appli(m, derniere: dict | None = None) -> dict:
    """Appli P/T : fluide, pression relative, rosée / bulle ; la dernière lecture est rappelée."""
    lecture = None
    if derniere:
        lecture = {"fluide": derniere["fluide"], "cote": str(_cotes()[derniere["cote"]]).lower(),
                   "impossible": derniere.get("impossible", False),
                   "pression": textes.formater(derniere["p_rel"], 2),
                   "tsat": None if derniere["tsat"] is None else textes.formater(derniere["tsat"], 1)}
    return {"manche": m, "fluides": list(donnees.catalogue()["fluides_pt"]), "cotes": list(_cotes().items()),
            "lecture": lecture}


def atelier(e: services.Enquete) -> dict:
    """La tournée du technicien. Pas de formule : la compétence est évaluée, la démarche vient à la correction."""
    a = donnees.regles()["atelier"]
    sensations = [(k, textes.TEINTE_COURT[k]) for k in SENSATIONS]
    organes = organes_tournee(a, e.manche.niveau_code)  # tournée commune + gestes propres au niveau (G25)
    tournee = ([{"nom": f"toucher_{o}", "libelle": textes.ORGANES[o], "choix": sensations} for o in organes["toucher"]],
               [{"nom": f"regarder_{o}", "libelle": textes.ORGANES[o], "choix": list(_choix_regarder(o).items())}
                for o in organes["regarder"]])
    return {**appli(e.manche), "toucher": tournee[0], "regarder": tournee[1],
            "questions": [{"nom": q, "libelle": lib} for q, lib in _questions_atelier().items()],
            **(_comparer(e) if services.compare_au_sain(e.manche) else {})}


def _libelles_etapes() -> dict:
    return {"regarder": _("Regarder"), "toucher": _("Toucher"), "mesurer": _("Mesurer"), "calculer": _("Calculer"),
            "comparer": _("Comparer"), "conclure": _("Conclure")}


def _consignes_etapes() -> dict:
    return {
        "regarder": _("Regardez l'armoire : onglet Regarder ou touchez un organe sur la figure, puis reportez ce que vous voyez."),
        "toucher": _("Touchez les tubes et les organes (onglet Toucher), puis reportez ce que sent la main."),
        "mesurer": _("Raccordez le manifold et posez les pinces (onglet Mesures). Relevez ce qu'il faut pour vos calculs."),
        "calculer": _("Lisez les températures de saturation dans l'appli P/T, puis calculez."),
        "comparer": _("Comparez vos valeurs à la fiche de mise en service de l'armoire."),
        "conclure": _("Concluez : le défaut et la première chose à faire sur place."),
    }


def _conseils_etapes() -> dict:
    """La méthode, jamais la valeur attendue (elle soufflerait les étapes suivantes et le diagnostic)."""
    return {
        "regarder": _("Un relevé ne compte que si l'organe a été regardé : ouvrez-le dans l'onglet Regarder ou sur la figure."),
        "toucher": _("Un relevé ne compte que si l'organe a été touché : ouvrez-le dans l'onglet Toucher ou sur la figure."),
        "mesurer": _("Les calculs demandent les deux pressions au manifold (P_BP, P_HP), T_ASP et T_LIQ."),
        "calculer": _("Tsat : appli P/T à la pression mesurée (rosée côté BP, bulle côté HP). SH = T_ASP − Tsat évaporation ; SC = Tsat condensation − T_LIQ."),
        "comparer": _("Une grandeur ne monte (↑) ou ne baisse (↓) que si elle sort de l'écart toléré de la fiche."),
    }


def _message_point(etape: str, etat: str) -> str:
    if etat == "juste":
        return _("Juste")
    if etat == "pas_fait":
        return {"regarder": _("À revoir : organe pas regardé"), "toucher": _("À revoir : organe pas touché"),
                "mesurer": _("Pas encore mesuré"), "comparer": _("À revoir : grandeur pas mesurée")}.get(etape, _("À revoir"))
    if etat == "non_mesure":
        return _("À revoir : mesure manquante")
    if etat == "appli":
        return _("À revoir : appli P/T, mauvais point")
    return _("À revoir")


def _libelle_point(etape: str, code: str) -> str:
    if etape in ("regarder", "toucher"):
        return str(textes.ORGANES[code])
    if etape == "mesurer":
        return f"{_releves_atelier()[code][0]} ({code})"
    if etape == "calculer":
        return str(_questions_atelier()[code])
    return _libelle_comparer(code)


def tournee_etapes(e: services.Enquete) -> dict:
    """US-H3.15 : une étape à la fois, barre d'avancement et retour de la dernière étape validée."""
    m = e.manche
    liste, faites, courante = services.etapes_tournee(m.niveau_code), services.etapes_validees(m), services.etape_courante(m)
    libelles = _libelles_etapes()
    etapes = [{"nom": n, "libelle": libelles[n],
               "etat": "courante" if n == courante else ("juste" if faites[n]["juste"] else "a_revoir") if n in faites
               else "a_venir"} for n in liste]
    retour = None
    validees = [n for n in liste if n in faites]
    if validees:
        n = validees[-1]
        v = faites[n]
        retour = {"nom": n, "titre": libelles[n], "juste": v["juste"],
                  "verdict": _("Étape réussie") if v["juste"] else _("Étape à revoir"),
                  "points": [{"libelle": _libelle_point(n, code), "juste": etat == "juste",
                              "message": _message_point(n, etat)} for code, etat in v["points"]],
                  "conseil": "" if v["juste"] else _conseils_etapes()[n]}
    return {"etapes": etapes, "courante": courante, "rang": liste.index(courante) + 1, "total": len(liste),
            "retour": retour, "consigne": _consignes_etapes()[courante]}


def _libelle_comparer(g: str) -> str:
    return str(_questions_atelier().get({"BP": "tsat_evap", "HP": "tsat_cond", "SH": "sh", "SC": "sc"}.get(g, ""),
                                         textes.GRANDEURS[g]))


def _unite_comparer(g: str) -> tuple[str, int]:
    return {"I_CMP": ("A", 2), "I_VEV": ("A", 2), "U_SEC": ("V", 0)}.get(g, ("°C", 1))


def _tendances_saisies() -> dict:
    return {"H": _("↑ haut"), "N": _("= normal"), "B": _("↓ bas")}


def _comparer(e: services.Enquete) -> dict:
    """Tournée sur panne (G24) : fiche de mise en service (valeurs saines, écart toléré) et choix ↑ / = / ↓.
    Aucune tendance de la manche n'est donnée : c'est à l'élève de comparer."""
    f = textes.formater
    fiche, sains = [], {}
    for g, v in services.mise_en_service(e.manche).items():
        unite, dec = _unite_comparer(g)
        sains[g] = (f"{f(v['moyenne'], dec)} {unite}", f"± {f(v['ecart'], dec)} {unite}")
        fiche.append({"libelle": _libelle_comparer(g), "valeur": sains[g][0], "ecart": sains[g][1]})
    choix = list(_tendances_saisies().items())
    return {"mise_en_service": fiche,  # US-H3.15 : chaque question porte sa valeur saine et son écart toléré
            "comparer": [{"nom": f"comparer_{g}", "libelle": _libelle_comparer(g), "choix": choix,
                          "sain": sains[g][0], "ecart": sains[g][1]}
                         for g in services.grandeurs_a_comparer(e.manche)]}


def _demarche_tsat(q: str, c, e: services.Enquete) -> str:
    voie = "P_BP" if q == "tsat_evap" else "P_HP"
    cote = "rosee" if q == "tsat_evap" else "bulle"
    nom = _questions_atelier()[q]
    texte = _("Mesure %(voie)s au manifold : %(valeur)s. Appli P/T : %(fluide)s, %(cote)s, pression relative → %(nom)s = %(tsat)s °C.") % {
        "voie": voie, "valeur": _valeur_releve(e, voie), "fluide": services.FLUIDE_INSTALLATION,
        "cote": str(_cotes()[cote]).lower(), "nom": nom, "tsat": textes.formater(c.attendu, 1)}
    manques = []
    if not c.mesure:
        manques.append(_("Vous n'avez pas relevé %(voie)s.") % {"voie": voie})
    if c.consultation is False:
        manques.append(_("L'appli n'a pas été consultée en %(fluide)s au %(cote)s à cette pression.") % {
            "fluide": services.FLUIDE_INSTALLATION, "cote": str(_cotes()[cote]).lower()})
    return " ".join([texte, *manques])


def cycle_atelier(e: services.Enquete) -> list[dict]:
    """Le cycle de la manche, du point de rosée au point de bulle, avec les valeurs de la série (après la réponse)."""
    v, g, f = e.tiree.voies, e.tiree.grandeurs, textes.formater
    return [
        {"organe": _("Évaporateur, BP %(p)s bar") % {"p": f(v.get("P_BP"), 2)},
         "point": _("Point de rosée : la dernière goutte vient de s'évaporer, 100 %% vapeur à Tsat évaporation = %(t)s °C.") % {"t": f(g["BP"], 1)},
         "suite": _("Ensuite la vapeur se réchauffe : surchauffe SH = %(sh)s °C à l'aspiration.") % {"sh": f(g["SH"], 1)}},
        {"organe": _("Condenseur, HP %(p)s bar") % {"p": f(v.get("P_HP"), 2)},
         "point": _("Point de bulle : la dernière bulle vient de disparaître, 100 %% liquide à Tsat condensation = %(t)s °C.") % {"t": f(g["HP"], 1)},
         "suite": _("Ensuite le liquide se refroidit : sous-refroidissement SC = %(sc)s °C sur la ligne liquide.") % {"sc": f(g["SC"], 1)}},
    ]


def correction_atelier(e: services.Enquete) -> dict:
    c = services.corriger_atelier(e)
    v, g, f = e.tiree.voies, e.tiree.grandeurs, textes.formater
    demarches = {
        "tsat_evap": _demarche_tsat("tsat_evap", c["tsat_evap"], e),
        "tsat_cond": _demarche_tsat("tsat_cond", c["tsat_cond"], e),
        "sh": " ".join([_("SH = T_ASP − Tsat évaporation = %(a)s − (%(b)s) = %(r)s °C.") % {
            "a": f(v.get("T_ASP"), 1), "b": f(g["BP"], 1), "r": f(g["SH"], 1)}, _sens("SH", e.tendances["SH"])]).strip(),
        "sc": " ".join([_("SC = Tsat condensation − T_LIQ = %(a)s − %(b)s = %(r)s °C.") % {
            "a": f(g["HP"], 1), "b": f(v.get("T_LIQ"), 1), "r": f(g["SC"], 1)}, _sens("SC", e.tendances["SC"])]).strip(),
    }
    for q, voie in (("sh", "T_ASP"), ("sc", "T_LIQ")):
        if not c[q].mesure:
            demarches[q] += " " + _("Vous n'avez pas relevé %(voie)s.") % {"voie": voie}
    brutes = services._calculs(e.manche)["saisies"]

    def saisie(q):
        if c[q].saisie is not None:
            return f"{f(c[q].saisie, 1)} °C"
        return brutes.get(q) or _("non renseigné")

    libelles = _questions_atelier()
    lignes = [{"nom": q, "libelle": libelles[q], "juste": c[q].juste,
               "verdict": _("Juste") if c[q].juste else _("Faux"),
               "valeurs": _("Votre réponse : %(saisie)s · attendu : %(attendu)s") % {
                   "saisie": saisie(q),
                   "attendu": f"{f(c[q].attendu, 1)} °C"},
               "demarche": demarches[q]} for q in QUESTIONS]
    tournee = services.corriger_tournee(e)
    titres = {"toucher": _("Toucher : la tournée des mains"), "regarder": _("Regarder : givre et ventilateurs")}
    for famille, ct in tournee.items():
        points = []
        for p in ct.points:
            nommer = (lambda k: textes.TEINTE_COURT[k]) if famille == "toucher" else (lambda k, o=p.organe: _choix_regarder(o)[k])
            etat = (_("pas fait") if not p.fait else _("juste") if p.juste else _("faux"))
            points.append(_("%(organe)s : %(attendu)s (vous : %(saisie)s, %(etat)s)") % {
                "organe": textes.ORGANES[p.organe], "attendu": nommer(p.attendu),
                "saisie": _("non renseigné") if p.saisie is None else nommer(p.saisie) if p.saisie in (
                    SENSATIONS if famille == "toucher" else _choix_regarder(p.organe)) else p.saisie, "etat": etat})
        lignes.append({"nom": famille, "libelle": titres[famille], "juste": ct.juste,
                       "verdict": _("Juste") if ct.juste else _("Faux"), "points": points,
                       "demarche": _("Un relevé ne compte que si l'organe a été touché ou regardé sur la figure.")})
    comparer = services.corriger_comparer(e)
    if comparer is not None:
        lignes.append(_ligne_comparer(e, comparer))
    n, total = services.competences(e)
    return {"lignes": lignes, "cycle": cycle_atelier(e),
            "bilan": ngettext("%(n)s compétence sur %(total)s.", "%(n)s compétences sur %(total)s.", n) % {"n": n, "total": total}}


def _sens(g: str, tendance: str) -> str:
    """Ce que dit la surchauffe ou le sous-refroidissement de la manche, selon sa tendance (G24)."""
    return {("SH", "N"): _("Quelques °C : tout le liquide a bouilli juste avant la sortie de l'évaporateur."),
            ("SH", "H"): _("SH élevé : le liquide a fini de bouillir tôt, le reste de l'évaporateur ne voit plus que de la vapeur qui se réchauffe."),
            ("SH", "B"): _("SH faible : du liquide bout jusqu'à la sortie de l'évaporateur, risque de retour de liquide au compresseur."),
            ("SC", "N"): _("Quelques °C : il reste une réserve de liquide au bas du condenseur."),
            ("SC", "B"): _("SC faible : plus de réserve de liquide au bas du condenseur, des bulles peuvent entrer dans le capillaire."),
            ("SC", "H"): _("SC élevé : le liquide s'accumule dans le condenseur.")}.get((g, tendance), "")


def _ligne_comparer(e: services.Enquete, c) -> dict:
    f, fiche = textes.formater, services.mise_en_service(e.manche)
    points = []
    for p in c.points:
        unite, dec = _unite_comparer(p.organe)
        valeur = e.tiree.voies.get("I_CMP") if p.organe == "I_CMP" else e.tiree.grandeurs[p.organe]  # I_CMP brut en A
        etat = _("pas mesuré") if not p.fait else _("juste") if p.juste else _("faux")
        points.append(_("%(grandeur)s : %(valeur)s contre %(sain)s → %(attendu)s (vous : %(saisie)s, %(etat)s)") % {
            "grandeur": _libelle_comparer(p.organe), "valeur": f"{f(valeur, dec)} {unite}",
            "sain": f"{f(fiche[p.organe]['moyenne'], dec)} {unite}", "attendu": _tendances_saisies()[p.attendu],
            "saisie": _tendances_saisies()[p.saisie] if p.saisie in TENDANCES_SAISIES else _("non renseigné"), "etat": etat})
    demarche = [_("Une grandeur monte (↑) ou baisse (↓) quand son écart à la fiche de mise en service dépasse l'écart toléré ; sinon elle est normale (=). On ne compare que ce qu'on a mesuré.")]
    if "APP_CD" in fiche:
        demarche.append(_("Approche condenseur = Tsat condensation − T_ACO (air qui entre dans le condenseur)."))
    if "DT_REF" in fiche:
        demarche.append(_("Écart refoulement = T_REF − Tsat condensation (surchauffe des gaz de refoulement)."))
    return {"nom": "comparer", "libelle": _("Comparer à la mise en service"), "juste": c.juste,
            "verdict": _("Juste") if c.juste else _("Faux"), "points": points,
            "demarche": " ".join(demarche)}


def enquete(request, e: services.Enquete, onglet: str) -> dict:
    regles = donnees.regles()
    en_atelier = services.est_atelier(e.manche)
    familles = FAMILLES_INDICE  # regarder, toucher, mesurer (G30)
    if onglet not in familles:  # en tournée, l'onglet ouvert suit l'étape (US-H3.15)
        etape = services.etape_courante(e.manche) if en_atelier else None
        onglet = {"regarder": "visuel", "toucher": "toucher"}.get(etape, "mesure") if en_atelier else familles[0]
    cibles = {"mesure": ([(c, _releves_atelier()[c][0]) for c in services.releves(e.manche)] if en_atelier
                         else [(g, textes.GRANDEURS[g]) for g in GRANDEURS]),
              "toucher": [(o, textes.ORGANES[o]) for o in ORGANES_TERRAIN],
              "visuel": [(o, textes.ORGANES[o]) for o in ORGANES_TERRAIN]}
    ouverts = {(i.famille, i.cible) for i in e.etat.indices}
    panneaux = []
    for f in familles:
        cout = 0 if en_atelier else regles["cout_par_famille"][f]  # atelier : gestes gratuits (G23)
        panneaux.append({"famille": f, "libelle": textes.FAMILLES[f], "cout": cout, "actif": f == onglet,
                         "choix": [{"cible": c, "libelle": lib, "deja": (f, c) in ouverts,
                                    "desactive": (f, c) not in ouverts and cout > e.etat.points} for c, lib in cibles[f]]})
    m = e.manche
    examen = m.examen if m.examen_id else None
    titre = (_("Examen : manche %(i)s sur %(n)s") % {"i": m.rang + 1, "n": len(examen.ordre)} if examen
             else f"{e.niveau.code} · {_('Panne à identifier')}" if services.compare_au_sain(m)  # G26 : rien ne trahit le défaut
             else f"{e.niveau.code} · {textes.titre_niveau(e.niveau)}")
    actions = [(ACTION_AUCUNE, _("Aucune intervention : fonctionnement normal"))]
    for d in donnees.catalogue()["defauts"]:
        actions.append((d["actions_depannage"][0], ", ".join(textes.actions_affichees(d["code"])[:3]) + "…"))
    revele = {"toucher": sorted(c for f, c in ouverts if f == "toucher"),
              "visuel": sorted(c for f, c in ouverts if f == "visuel")}
    return {
        "enquete": e, "manche": m, "titre": titre, "points": e.etat.points, "budget": regles["budget_points"],
        "remplie": f"{e.etat.points / regles['budget_points']:.3f}", "panneaux": panneaux, "onglet": onglet,
        "journal": _journal(e), "debut": int((examen.debut if examen else m.debut).timestamp() * 1000),
        "cas": [(c, textes.libelle_cas(c)) for c in CODES_CAS], "actions": actions,
        # paire « F1 ou F6 ? » : la réponse se prend entre les deux défauts annoncés, d'un appui
        "paire": ([(c, textes.libelle_cas(c)) for c in e.niveau.cas_possibles]
                  if e.niveau.type == "paire" and not examen else None),
        "figure": _figure(e.figure, revele, interactif=True),  # G23 : plus de figure révélée d'emblée en N0
        "atelier": atelier(e) if en_atelier else None,
        "tournee": tournee_etapes(e) if en_atelier else None,
    }


# ------------------------------------------------------------------ résultat et fiche
def fiche(code: str) -> dict:
    f = textes.fiche(code)
    confusable = f["trancher"]["confusable"]
    a, b = donnees.defaut(code), donnees.defaut(confusable)
    lignes = []
    for g in GRANDEURS:
        ta, tb = (a["symptomes"][g] if a else "N"), (b["symptomes"][g] if b else "N")
        lignes.append({"grandeur": textes.GRANDEURS[g], "a": textes.SYMBOLE[ta], "b": textes.SYMBOLE[tb], "accord": ta == tb})
    return {
        "titre": _("Fiche : %(cas)s") % {"cas": textes.libelle_cas(code)}, "code": code, "confusable": confusable,
        "physique": f["physique"],
        "trancher": _("Face à %(cas)s : %(critere)s") % {"cas": textes.libelle_cas(confusable), "critere": f["trancher"]["critere"]},
        "idee": _("« %(affirmation)s »") % {"affirmation": f["idee_recue"]["affirmation"]},
        "correction": f["idee_recue"]["correction"], "symptomes": lignes, "actions": textes.actions_affichees(code),
        "notions": f.get("notions", []),  # NORMAL : bulle / rosée, quel côté, SC (affichées après la réponse)
    }


def resultat(request, e: services.Enquete) -> dict:
    from .logique.notation import noter_manche
    m = e.manche
    note = noter_manche(e.etat, m.defaut_choisi, m.action_choisie, m.duree_s or 0, donnees.regles(), donnees.catalogue())
    cas = e.tiree.diagnostic_attendu
    correction = correction_atelier(e) if services.est_atelier(m) else None
    if note.defaut_ok:
        raisons = [_("Bonne action de dépannage.") if note.action_ok
                   else _("Le défaut est juste mais l'action ne règle pas la panne.")]
        if not note.voie_invalide_vue:
            raisons.append(_("Une voie était invalide et vous ne l'avez pas vérifiée : toujours repérer la sonde muette d'abord."))
        if correction is None:  # en atelier, la note vient des calculs, pas des points
            raisons.append(_("Il vous reste %(pct)s %% des points.") % {"pct": note.pourcentage})
            if note.etoiles == 2:  # dire ce qui manque pour la 3e étoile (donne envie de rejouer)
                r = donnees.regles()
                if note.pourcentage < r["bareme_etoiles"]["seuil_3"]:
                    raisons.append(_("Pour 3 étoiles, gardez au moins %(seuil)s %% des points : ouvrez d'abord l'indice qui tranche.")
                                   % {"seuil": r["bareme_etoiles"]["seuil_3"]})
                else:
                    raisons.append(_("Pour 3 étoiles, répondez en moins de %(min)s min.") % {"min": r["temps_cible_s"] // 60})
        titre = _("Bien vu : %(cas)s") % {"cas": textes.libelle_cas(cas)}
    else:
        raisons = [_("Vous avez répondu %(cas)s.") % {"cas": textes.libelle_cas(m.defaut_choisi)}]
        titre = _("C'était %(cas)s") % {"cas": textes.libelle_cas(cas)}
    if correction:
        raisons.insert(0, correction["bilan"])
    suivant, manque = None, ""
    if m.examen_id is None and (n := niveau_suivant(m.niveau_code)) is not None:
        p = services.progression(request)
        seuil = donnees.regles()["etoiles_deblocage"]
        reste = seuil - p.get(m.niveau_code, {}).get("meilleures_etoiles", 0)
        if reste <= 0:  # le suivant est ouvert : c'est l'action principale (donne envie de continuer)
            suivant = {"code": n.code, "titre": _titre_tuile(n, p.get(n.code))}
        else:
            manque = ngettext("Encore %(n)s étoile pour ouvrir %(code)s.", "Encore %(n)s étoiles pour ouvrir %(code)s.",
                              reste) % {"n": reste, "code": n.code}
    return {"manche": m, "etoiles": etoiles(m.etoiles or 0), "titre": titre, "detail": " ".join(raisons),
            "suivant": suivant, "manque": manque,
            "fiche": fiche(cas), "figure": _figure(e.figure), "correction": correction,
            "intervenir": m.examen_id is None and note.defaut_ok and bool(service_intervention.procedure_de(m)),
            "difficultes": DIFFICULTES}


# ------------------------------------------------------------------ intervention (US-H3.11, US-H3.12)
DIFFICULTES = (("guidee", gettext_lazy("Guidée : la consigne de chaque geste est donnée")),
               ("aidee", gettext_lazy("Aidée : un rappel si vous bloquez")),
               ("autonome", gettext_lazy("Autonome : aucune aide, seule à donner 3 étoiles")))


def contenu_a_valider() -> bool:
    """US-H3.9 : vrai tant que fiches, indices terrain, gestes rédigés ou leurs traductions n'ont pas été relus par l'encadreur."""
    fichiers = (donnees.interventions(), donnees.interventions_en(), donnees.fiches_meta("fr"), donnees.fiches_meta("en"))
    indices = [i for familles in donnees.indices_terrain()["indices"].values() for i in familles.values()]
    return not all(f.get("valide_encadreur") for f in (*fichiers, *indices))


def _melanger(lignes: list, graine: int) -> list:
    """Gestes proposés dans un ordre tiré de la graine de la manche : l'ordre de la procédure n'est pas révélé."""
    alea, reste, sortie = creer_alea(graine), list(lignes), []
    while reste:
        sortie.append(reste.pop(entier(alea, len(reste))))
    return sortie


def _libelle_groupe(organe: str) -> str:
    return _("Armoire et tableau électrique") if organe == ARMOIRE else str(textes.ORGANES[organe])


def _fiche_controle(i) -> list[dict]:
    """Tournée de contrôle : pour chaque grandeur, valeur relevée (si mesurée) et fiche de mise en service."""
    _, reference = donnees.series()
    moteur = donnees.catalogue()["moteur"]
    valeurs = service_intervention.echantillon_controle(i.manche).g
    lignes = []
    for g in service_intervention.grandeurs_controle():
        info, ref = textes.INFO_GRANDEUR[g], reference[g]
        echelle = moteur["courant_nominal_a"] if g == "I_CMP" else 1.0  # I_CMP du moteur = courant / nominal
        ecart = max(moteur["k_sigma"] * ref["ecart_type"], moteur["planchers"][g]) * echelle
        mesuree = g in i.mesures_controle
        x = valeurs.get(g)
        lignes.append({
            "code": g, "libelle": textes.GRANDEURS[g], "mesuree": mesuree,
            "valeur": f"{textes.formater(x * echelle if x is not None else None, info.decimales)} {info.unite}" if mesuree else "",
            "sain": f"{textes.formater(ref['moyenne'] * echelle, info.decimales)} ± {textes.formater(ecart, info.decimales)} {info.unite}",
        })
    return lignes


def refus_controle(c) -> str:
    morceaux = []
    if c.manquantes:
        morceaux.append(_("Mesurez d'abord : %(liste)s.") % {"liste": ", ".join(str(textes.GRANDEURS[g]) for g in c.manquantes)})
    if c.fausses:
        morceaux.append(_("Comparaison à revoir : %(liste)s.") % {"liste": ", ".join(str(textes.GRANDEURS[g]) for g in c.fausses)})
    return " ".join(morceaux)


def intervention(i) -> dict:
    m = i.manche
    proc = service_intervention.procedure_de(m)
    code = service_intervention.defaut_de(m)
    lignes = textes.procedure_affichee(code, proc)
    par_code = {l["code"]: l for l in lignes}
    joues = list(i.gestes.all())
    faits_codes = tuple(g.geste_code for g in joues if g.accepte)
    faits = [par_code[c]["libelle"] for c in faits_codes if c in par_code]
    dernier = joues[-1] if joues else None
    explication = ""
    if dernier and not dernier.accepte and dernier.geste_code in par_code:
        explication = par_code[dernier.geste_code]["explication"]
    elif dernier and not dernier.accepte and dernier.geste_code != service_intervention.CODE_CONTROLE:
        explication = _("Ce geste est déjà fait.")
    prochain = service_intervention.aide_courante(i)
    groupes = [{"organe": o, "libelle": _libelle_groupe(o),
                "gestes": _melanger([par_code[g.code] for g in gs], m.graine + k)}
               for k, (o, gs) in enumerate(gestes_par_organe(proc))]
    phase = service_intervention.phase(i)
    return {"intervention": i, "manche": m, "titre": _("Intervention : %(cas)s") % {"cas": textes.libelle_cas(code)},
            "groupes": groupes, "faits": faits, "explication": explication, "phase": phase,
            "prochain": par_code[prochain.code]["libelle"] if prochain else "",
            "etoiles": etoiles(i.etoiles or 0), "difficulte": dict(DIFFICULTES)[i.difficulte],
            "figure": _figure(etat_figure_intervention(code, proc, faits_codes), interactif=True, tout_visible=True),
            "controle": _fiche_controle(i) if phase != "gestes" else [], "tendances": _tendances_saisies()}


# ------------------------------------------------------------------ bilan d'examen
def bilan(request, ex) -> dict:
    b = bilan_examen(services.manches_passees(ex))
    lignes = []
    for r in CODES_CAS:
        cellules = [{"n": b["confusion"][r][c], "diag": r == c} for c in CODES_CAS]
        lignes.append({"code": r, "cellules": cellules})
    n = ex.etoiles or 0
    # rétention : chaque panne ratée renvoie à son niveau d'entraînement (NORMAL → N0, Fk → Nk)
    revoir = []
    for r in CODES_CAS:
        if b["confusion"][r][r] < sum(b["confusion"][r].values()):
            niv = next(x for x in NIVEAUX if x.type in ("bases", "defaut") and x.cas_possibles == (r,))
            choisi = next(c for c in CODES_CAS if c != r and b["confusion"][r][c])
            revoir.append({"code": r, "libelle": textes.libelle_cas(r), "niveau": niv.code,
                           "detail": _("Vous avez répondu %(cas)s.") % {"cas": choisi}})
    return {"examen": ex, "revoir": revoir, "bonnes": b["bonnes"], "total": b["total"], "score": b["score_pct"],
            "duree": _("%(min)s min %(s)s") % {"min": b["duree_s"] // 60, "s": f"{int(b['duree_s'] % 60):02d}"},
            "codes": CODES_CAS, "lignes": lignes,
            "note": ngettext("Examen noté %(n)s étoile sur 3 (%(etoiles)s)", "Examen noté %(n)s étoiles sur 3 (%(etoiles)s)", n)
            % {"n": n, "etoiles": "★" * n + "☆" * (3 - n)}}
