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
from .logique.notation import ACTION_AUCUNE, Indice
from .logique.temps_virtuel import budget, cout_indice
from .logique.progression import niveau_debloque
from .logique.etat_figure import etat_figure, profil_titre

# US-H3.16 : grille de symptômes du terrain (tableau HP / BP / SH / SC des fiches de dépannage, + courant compresseur)
GRILLE = ("BP", "HP", "SH", "SC", "I_CMP")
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
            "seuils": donnees.regles()["figure"],  # US-H3.33 : figure fixe par défaut sous ces seuils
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
def _vignette(cle: str) -> dict:
    """Vignette SVG anatomy du catalogue (G39) : un fichier par thème, généré par outils/vignettes.mjs."""
    return {"clair": f"enquetes/vignettes/{cle}-clair.svg", "sombre": f"enquetes/vignettes/{cle}-sombre.svg"}


def catalogue_jeux() -> list[dict]:
    """Les 4 entrées de l'accueil (G39) : le jeu d'enquête, les quiz regroupés, puis les deux jeux à venir."""
    regles = donnees.regles()
    return [{
        "cle": "capillaire", "url": reverse("carte"), "vignette": _vignette("capillaire"),
        "vignette_alt": _("Filtre déshydrateur, capillaire en spirale et évaporateur givré avec son ventilateur."),
        "titre": _("Enquêtes au capillaire"),
        "resume": _("Armoire frigorifique négative à tube capillaire, en R404A : reconnaître le fonctionnement "
                    "normal et les défauts F1 à F10, puis choisir l'action de dépannage."),
        "faits": [ngettext("%(n)s niveau", "%(n)s niveaux", len(NIVEAUX)) % {"n": len(NIVEAUX)},
                  _("11 cas : NORMAL et F1 à F10"),
                  _("Examen de %(n)s manches") % {"n": regles["nb_manches_examen"]}],
    }, {
        "cle": "quiz", "url": reverse("quiz"), "vignette": _vignette("quiz"),
        "vignette_alt": _("Manifold à deux manomètres avec ses flexibles, et multimètre posé à plat."),
        "titre": _("Quiz du technicien"),
        "resume": _("Des séries courtes pour réviser : table P/T, mise en service, écran de surveillance, "
                    "électricité du groupe, pose du boîtier."),
        "faits": [ngettext("%(n)s quiz", "%(n)s quiz", len(quiz_jeux())) % {"n": len(quiz_jeux())}],
    }, {
        "cle": "fluides", "url": reverse("fluides"), "vignette": _vignette("fluides"),  # US-H5, PRD-8.10
        "vignette_alt": _("Bouteille de fluide, compresseur hermétique avec ses bornes et bidon d'huile."),
        "titre": _("Fluides, huiles et moteurs"),
        "resume": _("Familles de fluides et glissement, huile selon le fluide, charge sur le terrain, "
                    "moteur du compresseur et cheval-vapeur."),
        "faits": [_("%(n)s questions") % {"n": donnees.regles()["fluides"]["nb_questions"]},
                  _("%(n)s fluides") % {"n": len(donnees.fluides_huiles()["fluides"])}],
    }, {
        "cle": "detendeur", "url": None, "vignette": _vignette("detendeur"),  # US-H6, PRD-8.11, après US-H5
        "vignette_alt": _("Détendeur thermostatique avec son bulbe sur l'aspiration et sa ligne d'égalisation."),
        "titre": _("Détendeur thermostatique à égalisation externe"),
        "resume": _("Bulbe, membrane et ressort : régler la surchauffe et reconnaître les pannes du détendeur."),
        "faits": [],
    }]


def quiz_jeux() -> list[dict]:
    """Quiz regroupés sous une seule entrée du catalogue (G39) ; chacun garde son adresse."""
    regles = donnees.regles()
    return [{
        "cle": "pt", "url": reverse("pt"),  # US-H4.2 : tables P/T
        "titre": _("P/T éclair"),
        "resume": _("Lire une Tsat sur la table pression / température, ou l'inverse : rosée côté BP, bulle côté HP."),
        "faits": [_("%(n)s questions") % {"n": regles["pt"]["nb_questions"]},
                  ngettext("%(n)s fluide", "%(n)s fluides", len(donnees.catalogue()["fluides_pt"]))
                  % {"n": len(donnees.catalogue()["fluides_pt"])}],
    }, {
        "cle": "mes", "url": reverse("mes"),  # US-H4.3 : manifold, vide, charge, contrôle
        "titre": _("Mise en service"),
        "resume": _("Remettre une armoire en froid dans le bon ordre : étanchéité, vide, charge à la masse, contrôle."),
        "faits": [_("%(n)s gestes") % {"n": len(donnees.mise_en_service()["gestes"])}, _("Ordre du terrain")],
    }, {
        "cle": "ecran", "url": reverse("ecran"),  # US-H4.4 (G34) : l'écran OLED du boîtier
        "titre": _("Écran de surveillance"),
        "resume": _("Lire l'écran de l'armoire : ce qu'il signale, la première action, la sonde muette."),
        "faits": [_("%(n)s questions") % {"n": regles["ecran"]["nb_questions"]}, _("11 cas : NORMAL et F1 à F10")],
    }, {
        "cle": "elec", "url": reverse("elec"),  # US-H4.5 (G36) : multimètre, pinces, coupure, protections
        "titre": _("Électricité du groupe"),
        "resume": _("Lire le multimètre et les pinces, savoir quand le compresseur est coupé, comprendre les protections."),
        "faits": [_("%(n)s questions") % {"n": regles["electricite"]["nb_questions"]}, _("Multimètre et pinces")],
    }, {
        "cle": "montage", "url": reverse("montage"),  # US-H4.6 (G37) : pose du boîtier de surveillance
        "titre": _("Pose du boîtier"),
        "resume": _("Poser le boîtier de surveillance sur une armoire en service, sans danger et dans l'ordre."),
        "faits": [_("%(n)s gestes") % {"n": len(donnees.montage()["gestes"])}, _("Ordre du terrain")],
    }]


def page_quiz(request) -> dict:
    return {"quiz": quiz_jeux(), "vignette": _vignette("quiz")}


def accueil(request) -> dict:
    from .verrous import ouverts
    o, codes = ouverts(request), donnees.regles()["catalogue"]
    prog, seuil = services.progression(request), donnees.regles()["etoiles_deblocage"]
    jeux = catalogue_jeux()
    for j in jeux:  # G44 : un jeu fermé garde sa fiche, sans lien, avec sa condition écrite
        if not o.get(j["cle"], True):
            etape = {"N10": _("la panne n° 10"), "EX": _("l'examen")}.get(codes[j["cle"]], codes[j["cle"]])
            j["url"], j["verrou_code"] = None, codes[j["cle"]]
            j["verrou"] = _("Se débloque en atteignant %(etape)s des Enquêtes au capillaire.") % {"etape": etape}
            avant = [n.code for n in NIVEAUX][:[n.code for n in NIVEAUX].index(codes[j["cle"]])]
            faits = sum(1 for c in avant if prog.get(c, {}).get("meilleures_etoiles", 0) >= seuil)
            j["verrou_avance"] = _("%(faits)s / %(total)s niveaux réussis") % {"faits": faits, "total": len(avant)}
    # US-H3.33 : aucune figure animée ; US-H3.34 : « Jouer » mène au niveau conseillé (N0 pour un compte neuf)
    conseille = niveau_conseille(prog, seuil).code if request.user.is_authenticated else None
    return {"jeux": jeux, "conseille": conseille}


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


def niveau_conseille(p: dict, seuil: int):
    """Premier niveau ouvert pas encore réussi (examen en dernier recours) : carte et bouton « Jouer » (US-H3.34)."""
    return next((n for n in NIVEAUX if niveau_debloque(p, n.code, seuil)
                 and p.get(n.code, {}).get("meilleures_etoiles", 0) < seuil), NIVEAUX[-1])


def carte(request) -> dict:
    p = services.progression(request)
    regles = donnees.regles()
    seuil = regles["etoiles_deblocage"]
    suivant = niveau_conseille(p, seuil)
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
                "verrou": _("Verrouillé"),
            })
        groupes.append({"titre": titres[cle][0], "aide": titres[cle][1], "tuiles": tuiles})
    return {"groupes": groupes, "suivant": suivant.code, "deja_commence": "N0" in p,
            "suivant_titre": _titre_tuile(suivant, p.get(suivant.code)),  # US-H3.35 : titre + code, pas un code seul
            "figure": figure_reference(),
            "bilan_eclair": services.bilan_eclair(request.user) if request.user.is_authenticated else None,
            "a_revoir": _a_revoir(request, p, seuil),
            "tests": _tests(request)}


def _tests(request) -> dict | None:
    """US-H3.22 : pré-test, post-test et gain de l'élève (lui seul)."""
    if not request.user.is_authenticated:
        return None
    t = services.tests_apprentissage(request.user)
    return {"pre": t["pre"] and t["pre"]["score_pct"], "post": t["post"] and t["post"]["score_pct"], "gain": t["gain"],
            "fait_pre": bool(t["pre"]), "fait_post": bool(t["post"]),
            "nb": donnees.regles()["apprentissage"]["nb_manches_test"]}


def _a_revoir(request, p: dict, seuil: int) -> list[dict]:
    """US-H3.21 : pannes ratées dues aujourd'hui, chacune avec le niveau qui la fait rejouer (s'il est ouvert)."""
    from .logique.revision import niveau_du_cas
    if not request.user.is_authenticated:
        return []
    file = []
    for cas in services.a_revoir_aujourdhui(request.user):
        code = niveau_du_cas(cas)
        if niveau_debloque(p, code, seuil):
            # la révision ne dévoile pas la panne : « Panne n° k » (N0 : son titre)
            libelle = _("Panne n° %(k)s") % {"k": code[1:]} if code != "N0" else textes.titre_niveau(next(n for n in NIVEAUX if n.code == code))
            file.append({"cas": cas, "niveau": code, "libelle": libelle})
    return file


def _cout_famille(f: str, regles: dict) -> str:
    tv = regles["temps_virtuel"]
    if f == "visuel":
        return _("%(n)s min") % {"n": tv["regarder_min"]}
    if f == "toucher":
        return _("%(n)s min") % {"n": tv["toucher_min"]}
    return _("%(a)s à %(b)s min") % {"a": tv["pression_min"], "b": tv["raccordement_min"] + tv["pince_min"]}


# ------------------------------------------------------------------ enquête
def _resume(e: services.Enquete, famille: str, cible: str) -> str:
    if famille == "mesure" and services.est_atelier(e.manche):
        return _("%(libelle)s : %(valeur)s") % {"libelle": _releves_atelier()[cible][0], "valeur": _valeur_releve(e, cible)}
    if famille == "mesure":
        v, info = e.tiree.grandeurs[cible], textes.INFO_GRANDEUR[cible]
        if cible == "I_CMP" and v is not None:  # I_CMP du moteur = courant / nominal ; la pince lit des ampères
            v *= donnees.catalogue()["moteur"]["courant_nominal_a"]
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
        return _("Plus assez de temps pour ce geste.")
    if deja:
        return _("Déjà relevé. %(resume)s") % {"resume": _resume(e, indice.famille, indice.cible)}
    if contexte.get("atelier"):
        return _resume(e, indice.famille, indice.cible)
    cout = next((i.cout for i in e.manche.indices.all() if (i.famille, i.cible) == (indice.famille, indice.cible)), 0)
    return _("+%(cout)s min. %(resume)s") % {"cout": cout, "resume": _resume(e, indice.famille, indice.cible)}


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
            "CFDDF": (_("Écran de surveillance de l'armoire (voies de mesure)"), "", 0)}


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
    tournee = ([{**_carte_organe(e, "toucher", o), "nom": f"toucher_{o}", "choix": sensations} for o in organes["toucher"]],
               [{**_carte_organe(e, "visuel", o), "nom": f"regarder_{o}", "choix": list(_choix_regarder(o).items())}
                for o in organes["regarder"]])
    return {**appli(e.manche), "toucher": tournee[0], "regarder": tournee[1],
            "mesurer": [_carte_releve(e, c) for c in services.releves(e.manche)],
            "questions": [{"nom": q, "libelle": lib} for q, lib in _questions_atelier().items()],
            **(_comparer(e) if services.compare_au_sain(e.manche) else {})}


def _carte_releve(e: services.Enquete, code: str) -> dict:
    """Étape Mesurer : une carte par instrument ; le relevé (valeur et instrument dessiné) s'affiche dans la carte."""
    quoi = _releves_atelier()[code][0]
    carte = {"code": code, "famille": "mesure", "libelle": quoi, "ouvert": Indice("mesure", code) in e.etat.indices}
    if carte["ouvert"]:
        valeur = _valeur_releve(e, code)
        carte.update(note=valeur, instrument=_instrument_releve(e, code, quoi, valeur))
    return carte


def _carte_organe(e: services.Enquete, famille: str, o: str) -> dict:
    """US-H3.36 : une carte par organe ; une fois touché ou regardé, l'observation s'affiche au-dessus du constat."""
    ouvert = Indice(famille, o) in e.etat.indices
    carte = {"code": o, "famille": famille, "libelle": textes.ORGANES[o], "ouvert": ouvert}
    if ouvert and famille == "toucher":
        teinte = e.figure["teintes"][o]
        carte.update(teinte=teinte, note=textes.sensation(o, teinte))
    elif ouvert:
        carte["note"] = textes.observation(o, e.figure)
    return carte


def _libelles_etapes() -> dict:
    return {"regarder": _("Regarder"), "toucher": _("Toucher"), "mesurer": _("Mesurer"), "calculer": _("Calculer"),
            "comparer": _("Comparer"), "conclure": _("Conclure")}


def _consignes_etapes() -> dict:
    return {
        "regarder": _("Pour chaque organe, appuyez sur « Regarder » (ou touchez-le sur la figure), puis choisissez ce que vous voyez."),
        "toucher": _("Pour chaque organe, appuyez sur « Toucher » (ou touchez-le sur la figure), puis choisissez ce que sent la main."),
        "mesurer": _("Pour chaque instrument, appuyez sur « Mesurer » : la valeur s'affiche dans sa carte. Relevez ce qu'il faut pour vos calculs."),
        "calculer": _("Lisez les températures de saturation dans l'appli P/T, puis calculez."),
        "comparer": _("Comparez vos valeurs à la fiche de mise en service de l'armoire."),
        "conclure": _("Concluez : le défaut et la première chose à faire sur place."),
    }


def _conseils_etapes() -> dict:
    """La méthode, jamais la valeur attendue (elle soufflerait les étapes suivantes et le diagnostic)."""
    return {
        "regarder": _("Un relevé ne compte que si l'organe a été regardé : appuyez d'abord sur « Regarder » dans sa carte."),
        "toucher": _("Un relevé ne compte que si l'organe a été touché : appuyez d'abord sur « Toucher » dans sa carte."),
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
            "libelle": libelles[courante],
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
    regle_dite = False
    for famille, ct in tournee.items():
        points = []
        for p in ct.points:
            nommer = (lambda k: textes.TEINTE_COURT[k]) if famille == "toucher" else (lambda k, o=p.organe: _choix_regarder(o)[k])
            etat = (_("pas fait") if not p.fait else _("juste") if p.juste else _("faux"))
            points.append(_("%(organe)s : %(attendu)s (vous : %(saisie)s, %(etat)s)") % {
                "organe": textes.ORGANES[p.organe], "attendu": nommer(p.attendu),
                "saisie": "—" if p.saisie is None else nommer(p.saisie) if p.saisie in (
                    SENSATIONS if famille == "toucher" else _choix_regarder(p.organe)) else p.saisie, "etat": etat})
        dire = not ct.juste and not regle_dite  # la règle n'est dite qu'une fois, là où elle sert
        regle_dite = regle_dite or dire
        lignes.append({"nom": famille, "libelle": titres[famille], "juste": ct.juste,
                       "verdict": _("Juste") if ct.juste else _("Faux"), "points": points,
                       "demarche": _("Un relevé ne compte que si l'organe a été touché ou regardé sur la figure.") if dire else ""})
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
            "saisie": _tendances_saisies()[p.saisie] if p.saisie in TENDANCES_SAISIES else "—", "etat": etat})
    demarche = [_("↑ ou ↓ si l'écart à la mise en service dépasse l'écart toléré, sinon =. Seul ce qui a été mesuré se compare.")]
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
        choix = []
        for c, lib in cibles[f]:
            # atelier : gestes gratuits (G23) ; ailleurs, temps virtuel du geste (US-H3.24)
            cout = 0 if en_atelier else cout_indice(e.etat.indices, Indice(f, c), regles)
            choix.append({"cible": c, "libelle": lib, "deja": (f, c) in ouverts,
                          "cout": _("%(n)s min") % {"n": cout} if cout else "",
                          "desactive": (f, c) not in ouverts and cout > e.etat.points})
        onglet_cout = "" if en_atelier else _cout_famille(f, regles)
        panneaux.append({"famille": f, "libelle": textes.FAMILLES[f], "cout": onglet_cout, "actif": f == onglet,
                         "choix": choix})
    m = e.manche
    examen = m.examen if m.examen_id else None
    gabarit = {"pre": _("Pré-test : manche %(i)s sur %(n)s"), "post": _("Post-test : manche %(i)s sur %(n)s")}.get(
        examen.test, _("Examen : manche %(i)s sur %(n)s")) if examen else ""
    titre = (gabarit % {"i": m.rang + 1, "n": len(examen.ordre)} if examen
             else f"{e.niveau.code} · {_('Panne à identifier')}" if services.compare_au_sain(m)  # G26 : rien ne trahit le défaut
             else f"{e.niveau.code} · {textes.titre_niveau(e.niveau)}")
    actions = [(ACTION_AUCUNE, _("Aucune intervention : fonctionnement normal"))]
    for d in donnees.catalogue()["defauts"]:
        actions.append((d["actions_depannage"][0], ", ".join(textes.actions_affichees(d["code"])[:3]) + "…"))
    revele = {"toucher": sorted(c for f, c in ouverts if f == "toucher"),
              "visuel": sorted(c for f, c in ouverts if f == "visuel")}
    return {
        "enquete": e, "manche": m, "titre": titre, "points": e.etat.points, "budget": budget(regles),
        "minutes": budget(regles) - e.etat.points,
        "remplie": f"{e.etat.points / budget(regles):.3f}", "panneaux": panneaux, "onglet": onglet,
        "journal": _journal(e), "debut": int((examen.debut if examen else m.debut).timestamp() * 1000),
        "cas": [(c, textes.libelle_cas(c)) for c in CODES_CAS], "actions": actions,
        # US-H3.16 : en paire, la grille de symptômes se remplit avant de conclure (un appui par grandeur)
        "grille": ([{"nom": f"grille_{g}", "libelle": textes.GRANDEURS[g],
                     "choix": [(t, f"{textes.FLECHE[t]} {textes.TENDANCE_COURT[t]}") for t in "HNB"]} for g in GRILLE]
                   if e.niveau.type == "paire" and not examen else None),
        # paire « F1 ou F6 ? » : la réponse se prend entre les deux défauts annoncés, d'un appui
        "paire": ([(c, textes.libelle_cas(c)) for c in e.niveau.cas_possibles]
                  if e.niveau.type == "paire" and not examen else None),
        "figure": _figure(e.figure, revele, interactif=True),  # G23 : plus de figure révélée d'emblée en N0
        "atelier": atelier(e) if en_atelier else None,
        "tournee": tournee_etapes(e) if en_atelier else None,
        # US-H3.36 : en tournée, regarder et toucher se font dans les cartes d'organe ; la liste d'indices se cache
        "panneau_masque": en_atelier and services.etape_courante(m) in ("regarder", "toucher", "mesurer"),
        "bandeau_debut": _bandeau_debut(request, m),
    }


def _bandeau_debut(request, m) -> bool:
    """US-H3.37 : en N0, tant qu'aucune manche N0 n'est terminée et que l'élève ne l'a pas fermé (session, G19)."""
    if m.niveau_code != "N0" or m.examen_id or request.session.get("bandeau_n0_vu"):
        return False
    return not type(m).objects.filter(utilisateur=m.utilisateur, niveau_code="N0", fin__isnull=False).exists()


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
        "titre": _("Fiche %(cas)s") % {"cas": textes.libelle_cas(code)}, "code": code, "confusable": confusable,
        "physique": f["physique"],
        "trancher": _("Face à %(cas)s : %(critere)s") % {"cas": textes.libelle_cas(confusable), "critere": f["trancher"]["critere"]},
        "idee": _("« %(affirmation)s »") % {"affirmation": f["idee_recue"]["affirmation"]},
        "correction": f["idee_recue"]["correction"], "symptomes": lignes, "actions": textes.actions_affichees(code),
        "notions": f.get("notions", []),  # NORMAL : bulle / rosée, quel côté, SC (affichées après la réponse)
    }


def _compatibles(grille: dict) -> list[str]:
    from .logique.recherche import compatibles
    return compatibles(grille, donnees.catalogue())


def grille_resultat(e: services.Enquete) -> dict | None:
    """US-H3.16 : grille de l'élève face au codage du moteur sur la série et aux lignes de la matrice du firmware.
    Paires : la grille saisie ; tournées N1–N10 : les réponses de l'étape « comparer ». Rien en N0 ni à l'examen."""
    m = e.manche
    if m.examen_id is not None:
        return None
    calculs = m.calculs or {}
    if e.niveau.type == "paire" and calculs.get("grille"):
        vous, grandeurs = calculs["grille"], list(GRILLE)
    elif services.compare_au_sain(m):
        grandeurs = services.grandeurs_a_comparer(m)
        vous = {g: (calculs.get("saisies", {}).get(f"comparer_{g}") or "") for g in grandeurs}
    else:
        return None
    cas, choisi = e.tiree.diagnostic_attendu, m.defaut_choisi or ""
    matrice = lambda code: (donnees.defaut(code)["symptomes"] if code not in ("", "NORMAL") else {})
    m_cas, m_choisi = matrice(cas), matrice(choisi)

    def mesure_txt(t):
        return f"{textes.FLECHE[t]} {textes.TENDANCE_COURT[t]}" if t in textes.FLECHE else _("non renseigné")

    lignes = []
    for g in grandeurs:
        v, mes = vous.get(g, ""), e.tendances.get(g, "N")
        a, b = m_cas.get(g, "N"), m_choisi.get(g, "N")
        lignes.append({"code": g, "libelle": textes.GRANDEURS[g], "juste": v == mes,
                       "vous": (v, mesure_txt(v) if v else _("— non renseigné")),
                       "mesure": (mes, mesure_txt(mes)),
                       "panne": (a, str(textes.SYMBOLE[a])), "choisie": (b, str(textes.SYMBOLE[b]))})
    return {"lignes": lignes, "cas": cas, "choisi": choisi or cas,
            "compatibles_vous": _compatibles({g: vous.get(g, "") for g in grandeurs}),
            "compatibles_mesure": _compatibles({g: e.tendances.get(g, "N") for g in grandeurs})}


def valeur_repere(r: dict, grandeurs: dict) -> float | None:
    """Valeur d'un repère de terrain (US-H3.17) : somme signée des grandeurs du moteur ; None si une voie est invalide."""
    valeurs = [grandeurs.get(g) for g in r["termes"]]
    if any(v is None for v in valeurs):
        return None
    return sum(c * v for c, v in zip(r["termes"].values(), valeurs))


def decimales_repere(r: dict) -> int:
    return 1 if r["unite"] == "°C" else 0  # au dixième de degré comme les pinces ; tension au volt


def reperes(e: services.Enquete) -> list[dict]:
    """Repères de terrain affichés dans la correction, avec la valeur relevée pendant la manche."""
    langue, f = textes.langue(), textes.formater
    lignes = []
    for r in donnees.reperes_terrain()["reperes"]:
        v = valeur_repere(r, e.tiree.grandeurs)
        decimales = decimales_repere(r)
        dedans = v is not None and r["ecart_min"] <= v <= r["ecart_max"]
        lignes.append({"code": r["code"], "libelle": r["libelle"][langue], "unite": r["unite"],
                       "plage": _("%(min)s à %(max)s %(unite)s") % {"min": f(r["ecart_min"], 0), "max": f(r["ecart_max"], 0),
                                                                   "unite": r["unite"]},
                       "valeur": f(v, decimales) if v is not None else _("invalide"), "dedans": dedans, "invalide": v is None,
                       "source": r["source"][langue]})
    return lignes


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
        if correction is None:  # en atelier, la note vient des calculs ; ailleurs, du temps virtuel (US-H3.24)
            raisons.append(_("%(n)s min sur le terrain.") % {"n": note.minutes})
            if note.etoiles == 2:  # dire ce qui manque pour la 3e étoile (donne envie de rejouer)
                r = donnees.regles()
                if note.minutes > r["temps_virtuel"]["seuil_3_min"]:
                    raisons.append(_("Pour 3 étoiles, %(seuil)s min au plus : faites d'abord le geste qui tranche.")
                                   % {"seuil": r["temps_virtuel"]["seuil_3_min"]})
                else:
                    raisons.append(_("Pour 3 étoiles, répondez en moins de %(min)s min.") % {"min": r["temps_cible_s"] // 60})
        titre = _("Bien vu ! %(cas)s") % {"cas": textes.libelle_cas(cas)}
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
    grille = grille_resultat(e)
    return {"manche": m, "grille": grille, "etoiles": etoiles(m.etoiles or 0), "titre": titre, "detail": " ".join(raisons),
            "suivant": suivant, "manque": manque,
            "fiche": fiche(cas), "figure": _figure(e.figure), "correction": correction, "reperes": reperes(e),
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
    reperes = donnees.reperes_terrain()["reperes"]
    temps = [donnees.regles()["temps_virtuel"], donnees.mise_en_service(), donnees.mise_en_service_en(),  # US-H3.24, H4.3
             donnees.electricite(), donnees.montage(), donnees.montage_en()]  # US-H4.5, H4.6
    return not all(f.get("valide_encadreur") for f in (*fichiers, *indices, *reperes, *temps))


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
    test = None
    if ex.test:  # US-H3.22 : titre du test et, au post-test, le gain sur le pré-test
        t = services.tests_apprentissage(request.user)
        test = {"titre": _("Pré-test") if ex.test == "pre" else _("Post-test"), "type": ex.test,
                "gain": t["gain"] if ex.test == "post" else None,
                "pre": t["pre"] and t["pre"]["score_pct"]}
    return {"examen": ex, "test": test, "revoir": revoir, "bonnes": b["bonnes"], "total": b["total"], "score": b["score_pct"],
            "duree": _("%(min)s min %(s)s") % {"min": b["duree_s"] // 60, "s": f"{int(b['duree_s'] % 60):02d}"},
            "codes": CODES_CAS, "lignes": lignes,
            "note": ngettext("Examen noté %(n)s étoile sur 3 (%(etoiles)s)", "Examen noté %(n)s étoiles sur 3 (%(etoiles)s)", n)
            % {"n": n, "etoiles": "★" * n + "☆" * (3 - n)}}


# ------------------------------------------------------------------ recherche par symptôme (US-H3.30)
def recherche(criteres: dict) -> dict:
    lignes = [{"code": g, "libelle": textes.GRANDEURS[g], "valeur": criteres.get(g, ""),
               "choix": [("", "—")] + [(t, f"{textes.FLECHE[t]} {textes.TENDANCE_COURT[t]}") for t in "HNB"]}
              for g in GRANDEURS]
    pannes = [{"code": c, "libelle": textes.libelle_cas(c)} for c in _compatibles(criteres)]
    nb = ngettext("%(n)s panne compatible", "%(n)s pannes compatibles", len(pannes)) % {"n": len(pannes)}
    return {"lignes": lignes, "pannes": pannes, "criteres": criteres, "nb_pannes": nb}


# ------------------------------------------------------------------ tableau des symptômes (US-H3.26)
def _fleche(t: str) -> str:
    return f"{textes.FLECHE[t]} {textes.TENDANCE_COURT[t]}"


def tableau(t, saisie=None, correction=None) -> dict:
    consigne = (_("Cochez la tendance de chaque grandeur.") if t.type == "completer"
                else _("Cochez les lignes fausses (de 0 à 3)."))
    lignes = []
    for l in t.lignes:
        g = l["grandeur"]
        ligne = {"grandeur": g, "libelle": textes.GRANDEURS[g], "attendu": _fleche(l["attendu"]),
                 "choix": [(x, _fleche(x)) for x in "HNB"]}
        if t.type == "erreurs":
            ligne["affiche"] = _fleche(l["affiche"])
        if correction:
            ligne["ok"] = correction.lignes[g]
            ligne["saisie"] = saisie.get(g) if t.type == "completer" else (g in saisie)
        lignes.append(ligne)
    return {"t": t, "panne": textes.libelle_cas(t.defaut), "consigne": consigne, "lignes": lignes, "correction": correction}


# ------------------------------------------------------------------ questions éclair (US-H3.19)
def _voies_eclair() -> dict:
    return {"T_REF": _("la température de refoulement (T_REF)"), "I_CMP": _("le courant du moteur de compression (I_CMP)"),
            "U_SEC": _("la tension d'alimentation du groupe (U_SEC)"), "T_LIQ": _("la température du liquide avant détente (T_LIQ)"),
            "T_EVI": _("la température du fluide juste après la détente (T_EVI)"),
            "I_VEV": _("le courant du ventilateur qui brasse l'air de l'enceinte (I_VEV)"),
            "T_ASP": _("la température de la vapeur qui retourne au compresseur (T_ASP)")}


def _choix_air() -> dict:
    return {"chaud": _("Plus chaud"), "froid": _("Plus froid"), "egal": _("À la même température")}


def _libelle_choix(q, c: str) -> str:
    if q.type == "tsat":
        return _("%(t)s °C") % {"t": textes.formater(int(c), 0)}
    if q.type == "impossible":
        return textes.libelle_cas(c)
    if q.type == "organe":
        return str(textes.ORGANES[c])
    if q.type == "vraifaux":
        return _("Vrai") if c == "vrai" else _("Faux")
    return _choix_air()[c]


def _enonce_eclair(q) -> str:
    c = q.cible
    if q.type == "tsat":
        cote = _("rosée, côté BP") if c["cote"] == "rosee" else _("bulle, côté HP")
        return _("Manifold en %(fluide)s : %(p)s bar relatif (%(cote)s). Quelle est la Tsat ?") % {
            "fluide": c["fluide"], "p": textes.formater(c["p_rel"], 2), "cote": cote}
    if q.type == "impossible":
        return _("Sur l'armoire, %(g)s est %(t)s. Quelle panne est impossible ?") % {
            "g": textes.GRANDEURS[c["grandeur"]], "t": textes.TENDANCE[c["tendance"]]}
    if q.type == "organe":
        return _("Vous devez relever %(voie)s. Sur quel organe ?") % {"voie": _voies_eclair()[c["voie"]]}
    if q.type == "vraifaux":
        if c["source"] == "idee":
            return _("Vrai ou faux ? « %(a)s »") % {"a": textes.fiche(c["cas"])["idee_recue"]["affirmation"]}
        return _("Vrai ou faux ? En %(cas)s : %(g)s %(t)s.") % {
            "cas": c["cas"], "g": textes.GRANDEURS[c["grandeur"]], "t": textes.TENDANCE[c["tendance"]]}
    organe = _("du condenseur") if c["organe"] == "CDS" else _("de l'évaporateur")
    return _("L'air qui traverse les ailettes %(organe)s en ressort…") % {"organe": organe}


def _explication_eclair(q) -> str:
    c = q.cible
    if q.type == "tsat":
        cote = _("rosée") if c["cote"] == "rosee" else _("bulle")
        return _("Table P/T du %(fluide)s, point de %(cote)s : %(p)s bar relatif → %(t)s °C.") % {
            "fluide": c["fluide"], "cote": cote, "p": textes.formater(c["p_rel"], 2), "t": textes.formater(int(q.reponse), 0)}
    if q.type == "impossible":
        oppose = {"H": "B", "B": "H"}[c["tendance"]]
        return _("%(cas)s donne %(g)s %(t)s : il ne peut pas expliquer la mesure.") % {
            "cas": q.reponse, "g": textes.GRANDEURS[c["grandeur"]], "t": textes.TENDANCE[oppose]}
    if q.type == "organe":
        return _("%(voie)s se relève sur l'organe « %(organe)s ».") % {"voie": c["voie"], "organe": textes.ORGANES[q.reponse]}
    if q.type == "vraifaux":
        if c["source"] == "idee":
            return _premiere_phrase(textes.fiche(c["cas"])["idee_recue"]["correction"])
        vraie = q.cible["tendance"] if q.reponse == "vrai" else {"H": "B", "B": "H"}[q.cible["tendance"]]
        return _("En %(cas)s : %(g)s %(t)s.") % {"cas": c["cas"], "g": textes.GRANDEURS[c["grandeur"]],
                                                    "t": textes.TENDANCE[vraie]}
    if c["organe"] == "CDS":
        return _("Le condenseur rejette la chaleur du fluide : l'air en sort plus chaud qu'il n'est entré.")
    return _("L'évaporateur prend la chaleur de l'air de l'enceinte : l'air soufflé en sort plus froid.")


def _premiere_phrase(texte: str) -> str:
    return texte.split(". ")[0].rstrip(".") + "."


def _pourquoi_eclair(q) -> str | None:
    """US-H3.27 (P-29) : second niveau, replié — suite de la correction et physique de la fiche."""
    if q.type != "vraifaux":
        return None
    f = textes.fiche(q.cible["cas"])
    if q.cible["source"] == "idee":
        suite = f["idee_recue"]["correction"].split(". ", 1)
        return (suite[1] if len(suite) > 1 else "") + (" " if len(suite) > 1 else "") + f["physique"]
    return f["physique"]


def question_eclair(q, duree_s: int) -> dict:
    return {"q": q, "enonce": _enonce_eclair(q), "duree_s": duree_s,
            "choix": [{"code": c, "libelle": _libelle_choix(q, c)} for c in q.choix]}


def retour_eclair(q, choisi: str, tardif: bool) -> dict:
    return {"q": q, "juste": choisi == q.reponse, "tardif": tardif, "choisi": _libelle_choix(q, choisi),
            "reponse": _libelle_choix(q, q.reponse), "explication": _explication_eclair(q),
            "pourquoi": _pourquoi_eclair(q)}


# ------------------------------------------------------------------ jeu P/T éclair (US-H4.2)
def _signe(texte: str) -> str:
    return texte.replace("-", "−")  # vrai signe moins (−15 °C), pas un trait d'union


def _valeur_pt(texte: str, sens: str) -> str:
    """Réponse affichée : une Tsat (°C) pour p_vers_t, une pression relative (bar) pour t_vers_p."""
    if sens == "p_vers_t":
        return _signe(f"{textes.formater(float(texte), 0)} °C")
    return _signe(f"{textes.formater(float(texte), 2)} bar")


def _cote_pt(cote: str) -> str:
    return _("Côté BP · rosée") if cote == "rosee" else _("Côté HP · bulle")


def _rappel_pt(q) -> str:
    """« R22 · 20 °C (rosée) = 8,09 bar » : la question et sa réponse, en une ligne."""
    t = q.reponse if q.sens == "p_vers_t" else str(q.donnee)
    p = q.reponse if q.sens == "t_vers_p" else f"{q.donnee:.2f}"
    point = _("rosée") if q.cote == "rosee" else _("bulle")
    return f"{q.fluide} · {_valeur_pt(t, 'p_vers_t')} ({point}) = {_valeur_pt(p, 't_vers_p')}"


def _question_pt(partie, k: int):
    from .logique.pt import serie_pt
    return serie_pt(partie.graine, donnees.catalogue(), donnees.regles()["pt"])[k]


def partie_pt(partie) -> dict:
    n = donnees.regles()["pt"]["nb_questions"]
    k = len(partie.reponses)
    etapes = [{"etat": "juste" if r["juste"] else "faux"} for r in partie.reponses]
    if partie.fin is None:
        etapes.append({"etat": "courant"})
    etapes += [{"etat": "a-venir"}] * (n - len(etapes))
    retour = None
    if k and partie.fin is None:
        dernier = partie.reponses[-1]
        retour = {"juste": dernier["juste"], "rappel": _rappel_pt(_question_pt(partie, k - 1))}
    contexte = {"partie": partie, "n": n, "retour": retour, "fini": partie.fin is not None, "etapes": etapes}
    if partie.fin is None:
        q = _question_pt(partie, k)
        choix = sorted(q.choix, key=float)  # on cherche un nombre sur une échelle : ordre croissant
        contexte.update(rang=k, numero=k + 1, q=q, cote=_cote_pt(q.cote),
                        choix=[(c, _valeur_pt(c, q.sens)) for c in choix])
        if q.sens == "p_vers_t":
            lu = _valeur_pt(f"{q.donnee:.2f}", "t_vers_p")
            contexte.update(consigne=_("Quelle Tsat ?"), lu=lu,
                            instrument=dessin_instruments.manometre_pt(q.cote, q.donnee, _("Manomètre : %(p)s") % {"p": lu}))
        else:
            contexte.update(consigne=_("Quelle pression au manomètre ?"), lu=_valeur_pt(str(q.donnee), "p_vers_t"))
    else:
        contexte["revoir"] = [{"rappel": _rappel_pt(q), "reponse": _valeur_pt(q.reponse, q.sens),
                               "choisi": _valeur_pt(r["choix"], q.sens) if _est_nombre(r["choix"]) else "?"}
                              for k2, r in enumerate(partie.reponses) if not r["juste"] for q in [_question_pt(partie, k2)]]
    return contexte


def _est_nombre(texte: str) -> bool:
    try:
        float(texte)
        return True
    except ValueError:
        return False


def apercu_pt() -> dict:
    """Visuel de la fiche du catalogue : un vrai manomètre BP, aiguille à 2,5 bar."""
    return dessin_instruments.manometre_pt("rosee", 2.5, _("Manomètre BP du manifold"))


def accueil_pt(request) -> dict:
    from .models import PartiePT
    r = donnees.regles()["pt"]
    meilleure = (PartiePT.objects.filter(utilisateur=request.user, fin__isnull=False)
                 .order_by("-bonnes", "-fin").first())
    return {"n": r["nb_questions"], "meilleure": meilleure, "instrument": apercu_pt(),
            "fluides": ", ".join(sorted(donnees.catalogue()["fluides_pt"]))}



# ------------------------------------------------------------------ jeu Mise en service (US-H4.3)
def empreinte_mes(d: dict) -> str:
    """FNV-1a du texte français des gestes rédigés : la traduction anglaise doit porter la même (test)."""
    import json
    return textes._fnv1a(json.dumps([[g.get("libelle", ""), g["explication_erreur"]] for g in d["gestes"]],
                                    ensure_ascii=False, separators=(",", ":")))


def sources_procedure(jeu: str):
    """Jeux joués avec le moteur d'intervention : Mise en service (US-H4.3) et Pose du boîtier (US-H4.6)."""
    return {"mes": (donnees.mise_en_service, donnees.mise_en_service_en), "montage": (donnees.montage, donnees.montage_en)}[jeu]


def _textes_procedure(jeu: str, n: int) -> dict:
    if jeu == "montage":
        return {"titre": _("Pose du boîtier"), "fini_titre": _("Boîtier posé et vérifié"),
                "intro": _("L'armoire tourne. Touchez les %(n)s gestes dans l'ordre pour poser le boîtier de surveillance "
                           "sans danger. Chaque geste dans le mauvais ordre coûte une étoile.") % {"n": n},
                "url_accueil": "montage", "url_demarrer": "montage_demarrer", "url_partie": "montage_partie"}
    return {"titre": _("Mise en service"), "fini_titre": _("Armoire remise en froid"),
            "intro": _("L'armoire est réparée, circuit vide. Touchez les %(n)s gestes dans l'ordre du terrain pour la "
                       "remettre en froid. Chaque geste dans le mauvais ordre coûte une étoile.") % {"n": n},
            "url_accueil": "mes", "url_demarrer": "mes_demarrer", "url_partie": "mes_partie"}


def _gestes_mes(jeu: str = "mes"):
    from django.utils.translation import get_language

    from .logique.mise_en_service import procedure_mes
    fr, en_ = sources_procedure(jeu)
    proc = procedure_mes(fr(), donnees.catalogue())
    en = en_()["gestes"] if (get_language() or "fr").startswith("en") else None
    libelles, explications = {}, {}
    for i, g in enumerate(proc):  # gestes du catalogue : libellé accentué de la langue active (US-H3.18)
        if g.du_catalogue:
            defaut, rang = g.code.split("_ACTION_")
            libelles[g.code] = textes.actions_affichees(defaut)[int(rang)]
        else:
            libelles[g.code] = en[i]["libelle"] if en else g.libelle
        explications[g.code] = en[i]["explication_erreur"] if en else g.explication_erreur
    return proc, libelles, explications


def partie_mes(partie) -> dict:
    from .logique.mise_en_service import gestes_melanges
    proc, libelles, explications = _gestes_mes(partie.jeu)
    faits = list(partie.faits)
    retour = None
    if partie.dernier:
        g = next((x for x in proc if x.code == partie.dernier["code"]), None)
        if g is not None:
            retour = {"juste": partie.dernier["juste"], "libelle": libelles[g.code],
                      "explication": "" if partie.dernier["juste"] else explications[g.code]}
    bilan = ngettext("%(e)s geste dans le mauvais ordre.", "%(e)s gestes dans le mauvais ordre.", partie.erreurs) % {
        "e": partie.erreurs}
    return {**_textes_procedure(partie.jeu, len(proc)),
            "partie": partie, "n": len(proc), "fini": partie.fin is not None, "retour": retour, "bilan": bilan,
            "faits": [libelles[c] for c in faits], "rang": len(faits),
            "choix": [(g.code, libelles[g.code]) for g in gestes_melanges(proc, partie.graine) if g.code not in faits]}


def accueil_mes(request, jeu: str = "mes") -> dict:
    from .models import PartieMES
    meilleure = (PartieMES.objects.filter(utilisateur=request.user, jeu=jeu, fin__isnull=False)
                 .order_by("-etoiles", "erreurs", "-fin").first())
    n = len(sources_procedure(jeu)[0]()["gestes"])
    return {**_textes_procedure(jeu, n), "n": n, "meilleure": meilleure}



# ------------------------------------------------------------------ jeu Écran de surveillance (US-H4.4, G34)
def _voies_muettes() -> dict:
    return {"P_BP": _("Transmetteur BP"), "P_HP": _("Transmetteur HP"), "T_AMB": _("Sonde de l'enceinte"),
            "T_ASP": _("Sonde d'aspiration"), "T_LIQ": _("Sonde de la ligne liquide"), "I_CMP": _("Pince du compresseur")}


def questions_ecran(partie) -> list:
    from .logique.ecran import serie_ecran
    series, _ref = donnees.series()
    return serie_ecran(partie.graine, series, donnees.catalogue(), donnees.regles()["ecran"])


def _ecran_affiche(q) -> dict:
    """Lignes de l'écran OLED, comme sur le boîtier : « ---- » pour une mesure muette, jamais 0."""
    def v(x, dec):
        return "----" if x is None else _signe(textes.formater(x, dec))
    return {"t_amb": v(q.ecran["T_AMB"], 1), "hp": v(q.ecran["P_HP"], 1), "bp": v(q.ecran["P_BP"], 1),
            "etat": _("NORMAL") if q.ecran["etat"] == "NORMAL" else _("ALARME %(c)s") % {"c": q.ecran["etat"]},
            "alarme": q.ecran["etat"] != "NORMAL"}


def _libelle_choix_ecran(q, code: str) -> str:
    if q.type == "voie":
        return _voies_muettes()[code]
    if q.type == "action":
        return textes.actions_affichees(code)[0]
    return textes.libelle_cas(code)


def partie_ecran(partie) -> dict:
    questions = questions_ecran(partie)
    n, k = len(questions), len(partie.reponses)
    etapes = [{"etat": "juste" if r["juste"] else "faux"} for r in partie.reponses]
    if partie.fin is None:
        etapes.append({"etat": "courant"})
    etapes += [{"etat": "a-venir"}] * (n - len(etapes))
    retour = None
    if k and partie.fin is None:
        prec = questions[k - 1]
        retour = {"juste": partie.reponses[-1]["juste"], "rappel": _libelle_choix_ecran(prec, prec.reponse)}
    contexte = {"partie": partie, "n": n, "etapes": etapes, "retour": retour, "fini": partie.fin is not None}
    if partie.fin is None:
        q = questions[k]
        consigne = {"sens": _("Que signale l'écran ?"), "action": _("Quelle est la première action à faire ?"),
                    "voie": _("Quelle mesure est muette ?")}[q.type]
        contexte.update(rang=k, numero=k + 1, oled=_ecran_affiche(q), consigne=consigne,
                        choix=[(c, _libelle_choix_ecran(q, c)) for c in q.choix])
    else:
        contexte["revoir"] = [{"rappel": f"{_ecran_affiche(q)['etat']} : {_libelle_choix_ecran(q, q.reponse)}",
                               "reponse": _libelle_choix_ecran(q, q.reponse),
                               "choisi": _libelle_choix_ecran(q, r["choix"]) if r["choix"] in q.choix else "?"}
                              for q, r in zip(questions, partie.reponses) if not r["juste"]]
    return contexte


def accueil_ecran(request) -> dict:
    from .models import PartieEcran
    meilleure = (PartieEcran.objects.filter(utilisateur=request.user, fin__isnull=False)
                 .order_by("-bonnes", "-fin").first())
    return {"n": donnees.regles()["ecran"]["nb_questions"], "meilleure": meilleure}



# ------------------------------------------------------------------ diagramme P-h (US-H3.29, G34)
def diagramme_ph(e: services.Enquete) -> dict:
    """Cycle de la manche (circuit mesuré, G26) et cycle sain (série NORMAL au même instant), en coordonnées SVG."""
    import math
    from types import SimpleNamespace

    from .logique.diagramme_ph import cycle, dome
    from .logique.manche import circuit
    series, _ref = donnees.series()
    table, p_atm = donnees.enthalpie(), donnees.catalogue()["fluides_pt"]["R404A"]["p_atm_bar"]
    t = circuit(e.tiree, series)
    panne = cycle(SimpleNamespace(g=t.grandeurs, v=t.voies), table, p_atm)
    normal = next(s for s in series if s.scenario_code == "NORMAL")
    ech = next((x for x in normal.echantillons if x.t == t.instant_t), normal.echantillons[0])
    sain = cycle(ech, table, p_atm)
    d = dome(table)
    tous = d["liquide"] + d["vapeur"] + panne["points"] + sain["points"]
    h_min, h_max = min(h for h, _p in tous) - 10, max(h for h, _p in tous) + 10
    lp_min, lp_max = math.log(min(p for _h, p in tous)) - 0.1, math.log(max(p for _h, p in tous)) + 0.1
    X0, X1, Y0, Y1 = 46.0, 312.0, 12.0, 196.0

    def xy(h, p):
        return (f"{X0 + (h - h_min) / (h_max - h_min) * (X1 - X0):.1f}",
                f"{Y1 - (math.log(p) - lp_min) / (lp_max - lp_min) * (Y1 - Y0):.1f}")

    def trace(points, ferme=False):
        pts = [xy(h, p) for h, p in points] + ([xy(*points[0])] if ferme else [])
        return " ".join(f"{x},{y}" for x, y in pts)

    graduations_p = [r + p_atm for r in (0, 1, 2, 5, 10, 20, 30) if lp_min <= math.log(r + p_atm) <= lp_max]  # bar relatif ronds
    graduations_h = [h for h in range(100, 501, 50) if h_min <= h <= h_max]
    est_panne = e.tiree.diagnostic_attendu != "NORMAL"
    return {
        "liquide": trace(d["liquide"]), "vapeur": trace(d["vapeur"]),  # courbes ouvertes : la table s'arrête avant le point critique
        "sain": trace(sain["points"], True), "panne": trace(panne["points"], True) if est_panne else "",
        "points_panne": [dict(zip(("x", "y"), xy(*pt)), n=i + 1) for i, pt in enumerate(panne["points"])] if est_panne else [],
        "axes_p": [{"y": xy(h_min, p)[1], "texte": textes.formater(p - p_atm, 0)} for p in graduations_p],
        "axes_h": [{"x": xy(h, math.exp(lp_min))[0], "texte": str(h)} for h in graduations_h],
        "x0": X0, "x1": X1, "y0": Y0, "y1": Y1,
        "aria": _("Diagramme enthalpique du R404A : cycle sain (évaporation %(es)s °C, condensation %(cs)s °C)%(suite)s.") % {
            "es": _signe(textes.formater(sain["t_ev"], 0)), "cs": _signe(textes.formater(sain["t_cd"], 0)),
            "suite": (_(" et cycle de cette manche (évaporation %(ep)s °C, condensation %(cp)s °C, SH %(sh)s °C, SC %(sc)s °C)") % {
                "ep": _signe(textes.formater(panne["t_ev"], 0)), "cp": _signe(textes.formater(panne["t_cd"], 0)),
                "sh": textes.formater(panne["sh"], 0), "sc": textes.formater(panne["sc"], 0)}) if est_panne else ""},
        "est_panne": est_panne,
    }



# ------------------------------------------------------------------ Électricité du groupe (US-H4.5, G36)
def questions_elec(partie) -> list:
    from .logique.electricite import serie_elec
    series, ref = donnees.series()
    return serie_elec(partie.graine, series, ref, donnees.catalogue(), donnees.electricite(), donnees.regles()["electricite"])


def _protection(code: str) -> tuple[dict, str]:
    from django.utils.translation import get_language
    langue = "en" if (get_language() or "fr").startswith("en") else "fr"
    return next(i for i in donnees.electricite()["protections"] if i["code"] == code), langue


def _avec_duree(texte: str) -> str:
    """Durée avant redémarrage = anti-court-cycle du firmware, jamais écrite dans le texte."""
    s = donnees.catalogue()["surete"]
    return texte % {"min": textes.formater(s["anti_court_cycle_s"] / 60, 0)} if "%(min)s" in texte else texte


def _libelle_choix_elec(q, c: str) -> str:
    if q.type == "protection":
        item, langue = _protection(q.protection)
        if c == "0":
            return _avec_duree(item["reponse"][langue])
        return item["distracteurs"][int(c) - 1][langue] if c.isdigit() and 0 < int(c) <= len(item["distracteurs"]) else "?"
    libelles = {
        "tension": {"normale": _("Normale"), "basse": _("Basse, sans coupure"), "haute": _("Haute"),
                    "coupe": _("Trop basse : le compresseur est coupé")},
        "courant": {"H": _("Plus élevé"), "N": _("Comme à la mise en service"), "B": _("Plus faible")},
        "ventilateur": {"marche": _("Le ventilateur tourne"), "arret": _("Le ventilateur est arrêté")},
        "coupure": {"non": _("Non : alerte seulement"), "u_min": _("Oui : tension trop basse"),
                    "hp_max": _("Oui : HP trop haute"), "i_max": _("Oui : courant trop fort")},
    }[q.type]
    return libelles.get(c, "?")


def _rappel_elec(q) -> str:
    if q.type == "protection":  # la bonne réponse, puis pourquoi
        item, langue = _protection(q.protection)
        return f"{_libelle_choix_elec(q, q.reponse)} {item['explication'][langue]}"
    rappel = _libelle_choix_elec(q, q.reponse)
    if q.type == "coupure":
        s = donnees.catalogue()["surete"]
        rappel += ". " + _("Coupure seulement si HP > %(hp)s bar, I > %(i)s A ou U < %(u)s V.") % {
            "hp": textes.formater(s["hp_max_bar"], 0), "i": textes.formater(s["i_max_a"], 0), "u": textes.formater(s["u_min_v"], 0)}
    return rappel


def _situation_elec(q) -> str:
    """Rappel de la question dans le bilan : la mesure lue, ou la question posée."""
    m = q.mesures

    def val(x, dec):
        return "----" if x is None else textes.formater(x, dec)
    if q.type == "protection":
        item, langue = _protection(q.protection)
        return item["question"][langue]
    return {"tension": lambda: _("Secteur %(v)s V") % {"v": val(m["U_SEC"], 0)},
            "courant": lambda: _("Compresseur %(v)s A") % {"v": val(m["I_CMP"], 1)},
            "ventilateur": lambda: _("Ventilateur %(v)s A") % {"v": val(m["I_VEV"], 2)},
            "coupure": lambda: " · ".join((_("HP %(v)s bar") % {"v": val(m["P_HP"], 1)}, _("%(v)s A") % {"v": val(m["I_CMP"], 1)},
                                           _("%(v)s V") % {"v": val(m["U_SEC"], 0)}))}[q.type]()


def _vue_question_elec(q) -> dict:
    from .dessin_instruments import instrument

    def val(x, dec):
        return "----" if x is None else textes.formater(x, dec)
    m = q.mesures
    if q.type == "protection":
        item, langue = _protection(q.protection)
        return {"consigne": item["question"][langue]}
    if q.type == "coupure":
        return {"consigne": _("Le compresseur est-il coupé ?"),
                "releves": [_("HP %(v)s bar") % {"v": val(m["P_HP"], 1)}, _("Compresseur %(v)s A") % {"v": val(m["I_CMP"], 1)},
                            _("Secteur %(v)s V") % {"v": val(m["U_SEC"], 0)}]}
    if q.type == "tension":
        t = _("%(v)s V") % {"v": val(m["U_SEC"], 0)}
        return {"consigne": _("Tension du secteur au multimètre :"),
                "instrument": instrument("U_SEC", _("Multimètre"), t, m["U_SEC"], 0, "V")}
    if q.type == "courant":
        t = _("%(v)s A") % {"v": val(m["I_CMP"], 1)}
        return {"consigne": _("Courant du compresseur (mise en service : %(n)s A) :") % {
                    "n": textes.formater(donnees.catalogue()["moteur"]["courant_nominal_a"], 1)},
                "instrument": instrument("I_CMP", _("Pince du compresseur"), t, m["I_CMP"], 1, "A")}
    t = _("%(v)s A") % {"v": val(m["I_VEV"], 2)}
    return {"consigne": _("Courant du ventilateur de l'évaporateur :"),
            "instrument": instrument("I_VEV", _("Pince du ventilateur"), t, m["I_VEV"], 2, "A")}


def partie_elec(partie) -> dict:
    questions = questions_elec(partie)
    n, k = len(questions), len(partie.reponses)
    etapes = [{"etat": "juste" if r["juste"] else "faux"} for r in partie.reponses]
    if partie.fin is None:
        etapes.append({"etat": "courant"})
    etapes += [{"etat": "a-venir"}] * (n - len(etapes))
    retour = None
    if k and partie.fin is None:
        retour = {"juste": partie.reponses[-1]["juste"], "rappel": _rappel_elec(questions[k - 1])}
    contexte = {"partie": partie, "n": n, "etapes": etapes, "retour": retour, "fini": partie.fin is not None}
    if partie.fin is None:
        q = questions[k]
        contexte.update(rang=k, numero=k + 1, choix=[(c, _libelle_choix_elec(q, c)) for c in q.choix], **_vue_question_elec(q))
    else:
        contexte["revoir"] = [{"situation": _situation_elec(q), "rappel": _rappel_elec(q), "choisi": _libelle_choix_elec(q, r["choix"])}
                              for q, r in zip(questions, partie.reponses) if not r["juste"]]
    return contexte


def accueil_elec(request) -> dict:
    from .models import PartieElec
    meilleure = (PartieElec.objects.filter(utilisateur=request.user, fin__isnull=False).order_by("-bonnes", "-fin").first())
    return {"n": donnees.regles()["electricite"]["nb_questions"], "meilleure": meilleure}


# ------------------------------------------------------------------ Fluides, huiles et moteurs (US-H5.2, US-H5.3)
def questions_fluides(partie) -> list:
    from .logique.fluides import serie_fluides
    return serie_fluides(partie.graine, donnees.fluides_huiles(), donnees.fluides_props(), donnees.regles()["fluides"])


def _langue() -> str:
    from django.utils.translation import get_language
    return "en" if (get_language() or "fr").startswith("en") else "fr"


def _libelle_choix_fluide(q, c: str) -> str:
    if q.type == "huile":
        h = donnees.fluides_huiles()["huiles"].get(c)
        return h["libelle"][_langue()] if h else "?"
    libelles = {
        "categorie": {"CFC": "CFC", "HCFC": "HCFC", "HFC": "HFC", "HFO": "HFO", "HC": _("HC (hydrocarbure)"),
                      "R744": _("CO₂ (fluide naturel)")},
        "type": {"pur": _("Un corps pur"), "azeotrope": _("Un mélange azéotrope"),
                 "quasi_azeotrope": _("Un mélange quasi azéotrope"), "zeotrope": _("Un mélange zéotrope")},
        "statut": {"interdit": _("Interdit"), "transition": _("En fin de vie"), "actuel": _("Utilisé aujourd'hui")},
        "securite": {"A1": _("A1 : ininflammable"), "A2L": _("A2L : légèrement inflammable"), "A3": _("A3 : très inflammable")},
        "glissement": {"constante": _("Reste la même tout du long"), "monte": _("Monte le long du tube")},
    }[q.type]
    return libelles.get(c, "?")


def _consigne_fluide(q) -> str:
    return {"categorie": _("À quelle famille appartient le %(f)s ?"),
            "type": _("Le %(f)s est :"),
            "statut": _("Où en est le %(f)s ?"),
            "securite": _("Groupe de sécurité du %(f)s :"),
            "huile": _("Quelle huile pour un compresseur au %(f)s ?"),
            "glissement": _("Évaporateur au %(f)s, pression constante : la température du fluide…")}[q.type] % {"f": q.fluide}


def _rappel_fluide(q) -> str:
    redige, langue = donnees.fluides_huiles(), _langue()
    f, props = redige["fluides"][q.fluide], donnees.fluides_props()["fluides"][q.fluide]
    rappel = _libelle_choix_fluide(q, q.reponse) + "."
    if q.type == "huile":
        return f"{rappel} {redige['regle_huile'][f['categorie']][langue]}"
    if q.type == "categorie":
        return f"{rappel} {redige['categories'][f['categorie']][langue]}"
    if q.type == "statut":
        return f"{rappel} {f['statut_texte'][langue]}"
    if q.type in ("type", "glissement"):
        compo = ", ".join(f"{c} {textes.formater(x, 0)} %" for c, x in f["composition"]) if len(f["composition"]) > 1 else ""
        gl = _("Glissement : %(g)s °C à la pression atmosphérique.") % {"g": textes.formater(props["glissement_c"], 1)}
        return " ".join(x for x in (rappel, compo + ("." if compo else ""), gl) if x)
    return f"{rappel} {f['application'][langue]}"


def partie_fluides(partie) -> dict:
    questions = questions_fluides(partie)
    n, k = len(questions), len(partie.reponses)
    etapes = [{"etat": "juste" if r["juste"] else "faux"} for r in partie.reponses]
    if partie.fin is None:
        etapes.append({"etat": "courant"})
    etapes += [{"etat": "a-venir"}] * (n - len(etapes))
    retour = None
    if k and partie.fin is None:
        retour = {"juste": partie.reponses[-1]["juste"], "rappel": _rappel_fluide(questions[k - 1])}
    contexte = {"partie": partie, "n": n, "etapes": etapes, "retour": retour, "fini": partie.fin is not None}
    if partie.fin is None:
        q = questions[k]
        contexte.update(rang=k, numero=k + 1, consigne=_consigne_fluide(q),
                        choix=[(c, _libelle_choix_fluide(q, c)) for c in q.choix])
        contexte["figure"] = figure_fluide(q)
    else:
        contexte["revoir"] = [{"situation": _consigne_fluide(q), "rappel": _rappel_fluide(q),
                               "choisi": _libelle_choix_fluide(q, r["choix"])}
                              for q, r in zip(questions, partie.reponses) if not r["juste"]]
    return contexte


def accueil_fluides(request) -> dict:
    from .models import PartieFluides
    meilleure = PartieFluides.objects.filter(utilisateur=request.user, fin__isnull=False).order_by("-bonnes", "-fin").first()
    return {"n": donnees.regles()["fluides"]["nb_questions"], "meilleure": meilleure}


# ------------------------------------------------------------------ Banc de sélection du compresseur (US-H5.9, G41)
def _angle_aiguille(jauge: dict, valeur: float) -> float:
    """Angle de l'aiguille (rad, 0 = midi) : linéaire sur l'échelle, en butée au-delà."""
    v = min(max(valeur, jauge["min"]), jauge["max"])
    return -jauge["course"] + 2 * jauge["course"] * (v - jauge["min"]) / (jauge["max"] - jauge["min"])


def _plan(a: dict, x: float, z: float) -> tuple[float, float]:
    """Point du plan d'un ancrage (c + x·ux + z·uz), en coordonnées de la figure."""
    return (a["c"][0] + x * a["ux"][0] + z * a["uz"][0], a["c"][1] + x * a["ux"][1] + z * a["uz"][1])


def _poly(points) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def _calque_banc(point: dict, choix, codes: list[str]) -> str:
    """Calque vivant posé sur la figure statique : valeurs lues dans le point de fonctionnement, rien n'est calculé."""
    import math

    from django.utils.html import escape
    f = donnees.banc_figure()
    out = [f'<svg class="banc-calque" viewBox="0 0 {f["viewBox"][0]} {f["viewBox"][1]}" aria-hidden="true">']
    for code, valeur in (("BP", point["bp_bar"]), ("HP", point["hp_bar"])):
        j, a = f["jauges"][code], _angle_aiguille(f["jauges"][code], valeur)
        bout, queue = _plan(j, math.sin(a) * j["r"], math.cos(a) * j["r"]), _plan(j, -math.sin(a) * 2.5, -math.cos(a) * 2.5)
        out.append(f'<line data-aiguille="{code}" class="banc-aiguille" x1="{queue[0]:.2f}" y1="{queue[1]:.2f}" '
                   f'x2="{bout[0]:.2f}" y2="{bout[1]:.2f}"/><circle class="banc-moyeu" cx="{j["c"][0]}" cy="{j["c"][1]}" r="1.3"/>')
    # huile au voyant : basse si elle reste dans le circuit (non miscible ou mauvais retour)
    v = f["voyant"]
    niveau = -0.65 if {"huile", "retour_huile"} & set(codes) else 0.1
    arc = [(math.cos(t), math.sin(t)) for t in (math.pi + i * math.pi / 24 for i in range(49))]
    bas = [(x * v["r"], z * v["r"]) for x, z in arc if z * v["r"] <= niveau * v["r"]]
    out.append(f'<polygon class="banc-huile" points="{_poly(_plan(v, x, z) for x, z in bas)}"/>')
    if "huile" in codes:  # huile piégée dans le bac de l'évaporateur
        b = f["bac"]
        out.append(f'<polygon class="banc-huile" data-huile-piegee points="'
                   f'{_poly(_plan(b, math.cos(t) * b["rx"], math.sin(t) * b["ry"]) for t in (i * math.pi / 18 for i in range(36)))}"/>')
    t = f["textes"]
    led = "coupure" if "hp_coupure" in codes else ("alerte" if codes else "ok")
    ecran2 = {"coupure": _("COUPURE HP"), "alerte": _("ALERTE"), "ok": _("OK")}[led]
    for cle, texte in (("plaque", f"{choix.cv} CV {choix.plage}"), ("pince", f"{textes.formater(point['courant_a'], 1)} A"),
                       ("ecran1", f"{textes.formater(point['t_armoire_c'], 1)} °C  {round(point['temps_marche'] * 100)} %"),
                       ("ecran2", ecran2)):
        out.append(f'<text class="banc-txt" data-texte="{cle}" transform="{t[cle]["transform"]}" font-size="{t[cle]["size"]}" '
                   f'text-anchor="{t[cle]["anchor"]}">{escape(texte)}</text>')
    out.append(f'<circle class="banc-led" data-led="{led}" cx="{f["led"]["c"][0]}" cy="{f["led"]["c"][1]}" r="{f["led"]["r"]}"/></svg>')
    return "".join(out)


def _texte_consequence(c, choix) -> str:
    v, fo = c.valeurs, donnees.banc_selection()["origine"]["fluide"]
    fmt = textes.formater
    if c.code == "huile":
        return donnees.fluides_huiles()["regle_huile"][v["categorie"]][_langue()]
    return {
        "trop_petit": lambda: _("Trop petit : l'armoire ne descend qu'à %(t)s °C au lieu de %(c)s °C, le compresseur ne s'arrête jamais.")
        % {"t": fmt(v["t"], 1), "c": fmt(v["consigne"], 0)},
        "trop_gros": lambda: _("Trop gros : il ne tourne que %(m)s %% du temps. Cycles courts, évaporation à %(te)s °C : plus de givre et un moteur qui s'use.")
        % {"m": round(v["marche"] * 100), "te": fmt(v["te"], 1)},
        "hp_coupure": lambda: _("HP à %(hp)s bar, au-dessus de %(max)s bar : le boîtier coupe le compresseur.")
        % {"hp": fmt(v["hp"], 1), "max": fmt(v["max"], 0)},
        "hors_plage": lambda: _("Un compresseur %(p)s travaille entre %(min)s et %(max)s °C d'évaporation, ici %(te)s °C : le gaz aspiré ne refroidit plus assez le moteur.")
        % {"p": v["plage"], "min": fmt(v["min"], 0), "max": fmt(v["max"], 0), "te": fmt(v["te"], 1)},
        "bp_vide": lambda: _("BP à %(bp)s bar, presque le vide : la moindre fuite fait entrer de l'air et de l'humidité.") % {"bp": fmt(v["bp"], 2)},
        "retour_huile": lambda: _("%(v)s m/s dans l'aspiration, sous %(min)s m/s : l'huile remonte mal vers le compresseur.")
        % {"v": fmt(v["v"], 1), "min": fmt(v["min"], 1)},
        "condenseur": lambda: _("Le condenseur doit évacuer %(r)s W au lieu de %(ref)s W : il est trop petit, la HP monte.")
        % {"r": v["rejet"], "ref": v["ref"]},
        "capillaire": lambda: _("Le capillaire a été calculé pour %(ref)s g/s de %(fo)s, ici %(d)s g/s de %(f)s : il faut le recalculer.")
        % {"ref": fmt(v["ref"], 1), "fo": fo, "d": fmt(v["debit"], 1), "f": choix.fluide},
    }[c.code]()


def partie_banc(partie) -> dict:
    from .logique.selection import Choix, consequences, point_de
    banc, fh = donnees.banc_selection(), donnees.fluides_huiles()
    dernier = partie.essais[-1] if partie.essais else None
    choix = Choix(**{k: dernier[k] for k in ("fluide", "huile", "plage", "cv")}) if dernier else None
    contexte = {"partie": partie, "fini": partie.fin is not None, "nb_essais": len(partie.essais),
                "consigne": textes.formater(banc["armoire"]["t_consigne_c"], 0),
                "groupes": [
                    ("fluide", _("Fluide"), [(f, f) for f in banc["fluides"]]),
                    ("huile", _("Huile"), [(h, fh["huiles"][h]["libelle"][_langue()]) for h in fh["huiles"]]),
                    ("plage", _("Plage d'application"), [(p, p) for p in banc["plages"]]),
                    ("cv", _("Puissance (CV)"), [(c, c) for c in banc["puissances_cv"]])],
                "courant": choix.__dict__ if choix else {}}
    if choix:
        p = point_de(choix, donnees.selection())
        cons = consequences(choix, banc, donnees.selection(), fh, donnees.catalogue())
        fmt = textes.formater
        contexte.update(
            calque=_calque_banc(p, choix, [c.code for c in cons]),
            consequences=[{"code": c.code, "texte": _texte_consequence(c, choix)} for c in cons],
            mesures=[(_("BP"), _("%(v)s bar") % {"v": fmt(p["bp_bar"], 2)}), (_("HP"), _("%(v)s bar") % {"v": fmt(p["hp_bar"], 1)}),
                     (_("Évaporation"), f"{fmt(p['t_evap_c'], 1)} °C"), (_("Condensation"), f"{fmt(p['t_cond_c'], 1)} °C"),
                     (_("Armoire"), f"{fmt(p['t_armoire_c'], 1)} °C"), (_("Temps de marche"), f"{round(p['temps_marche'] * 100)} %"),
                     (_("Froid produit"), f"{p['puissance_froid_w']} W"), (_("Puissance absorbée"), f"{p['puissance_absorbee_w']} W"),
                     (_("Courant"), f"{fmt(p['courant_a'], 1)} A"), (_("Cylindrée"), f"{fmt(p['cylindree_cm3'], 1)} cm³")])
    contexte["historique"] = [{"libelle": f"{e['fluide']} · {fh['huiles'][e['huile']]['libelle'][_langue()]} · {e['plage']} · {e['cv']} CV",
                               "n": len(e["codes"])} for e in partie.essais]
    return contexte


def accueil_banc(request) -> dict:
    from .models import PartieBanc
    meilleure = PartieBanc.objects.filter(utilisateur=request.user, fin__isnull=False).order_by("-etoiles", "-fin").first()
    return {"meilleure": meilleure, "consigne": donnees.banc_selection()["armoire"]["t_consigne_c"]}


# ------------------------------------------------------------------ Moteur et cheval-vapeur (US-H5.6)
def questions_moteur(partie) -> list:
    from .logique.moteur import serie_moteur
    return serie_moteur(partie.graine, donnees.banc_selection(), donnees.regles()["moteur"])


def _ohm(v) -> str:
    return _("OL (infini)") if v is None else f"{textes.formater(v, 1)} Ω"


def _libelle_choix_moteur(q, c: str) -> str:
    if q.type == "watts":
        return f"{c} W"
    if q.type == "courant":
        return f"{textes.formater(float(c), 1)} A"
    if q.type == "bobinage":
        return {"sain": _("Bobinages sains"), "marche": _("Bobinage de marche coupé"),
                "demarrage": _("Bobinage de démarrage coupé")}[c]
    return _("Borne %(n)s") % {"n": c}


def _consigne_moteur(q) -> str:
    c = donnees.banc_selection()["compresseur"]
    return {"watts": _("Plaque : %(cv)s CV. Puissance mécanique ?"),
            "courant": _("Compresseur de %(cv)s CV sous %(u)s V : courant de marche, à peu près ?"),
            "commun": _("Bornes non marquées. Laquelle est le commun (C) ?"),
            "demarrage": _("Bornes non marquées. Laquelle est le démarrage (S) ?"),
            "bobinage": _("Ohmmètre sur les bornes repérées : les bobinages sont…")}[q.type] % {"cv": q.cv, "u": c["tension_v"]}


def _mesures_moteur(q) -> list:
    if q.type == "bobinage":
        return [(k.replace("-", "–"), _ohm(v)) for k, v in q.mesures.items()]
    if q.type in ("commun", "demarrage"):
        return [(f"{k[0]}–{k[1]}", _ohm(v)) for k, v in q.mesures.items()]
    return []


def _rappel_moteur(q) -> str:
    from fractions import Fraction

    from .logique.moteur import CV_W, watts
    c = donnees.banc_selection()["compresseur"]
    if q.type == "watts":
        return _("1 CV = %(cvw)s W : %(cv)s × %(cvw)s ≈ %(w)s W.") % {"cvw": textes.formater(CV_W, 1), "cv": q.cv, "w": watts(q.cv)}
    if q.type == "courant":
        return _("I ≈ P / (rendement × U × cos φ) = %(w)s / (%(eta)s × %(u)s × %(phi)s) ≈ %(i)s A. Ordre de grandeur : la plaque fait foi.") % {
            "w": watts(q.cv), "eta": textes.formater(c["rendement_moteur"], 1), "u": c["tension_v"],
            "phi": textes.formater(c["cos_phi"], 1), "i": textes.formater(float(q.reponse), 1)}
    if q.type == "bobinage":
        return {"sain": _("C–R + C–S = R–S : les deux bobinages sont sains."),
                "marche": _("C–R ouvert : le bobinage de marche est coupé, le moteur ne tourne pas."),
                "demarrage": _("C–S ouvert : le bobinage de démarrage est coupé, le moteur grogne sans démarrer.")}[q.reponse]
    m = q.mesures
    rs = max(m, key=m.get)
    commun = ({"1", "2", "3"} - set(rs)).pop()
    cs = max((k for k in m if commun in k), key=m.get)
    s = (set(cs) - {commun}).pop()
    texte = _("La plus grande lecture, %(a)s–%(b)s = %(v)s, traverse les deux bobinages (R–S) : la borne qui n'y est pas, %(c)s, est le commun.") % {
        "a": rs[0], "b": rs[1], "v": _ohm(m[rs]), "c": commun}
    if q.type == "demarrage":
        texte += " " + _("Depuis le commun, la plus grande résistance (%(v)s) mène au démarrage : borne %(s)s.") % {"v": _ohm(m[cs]), "s": s}
    return texte


def partie_moteur(partie) -> dict:
    questions = questions_moteur(partie)
    n, k = len(questions), len(partie.reponses)
    etapes = [{"etat": "juste" if r["juste"] else "faux"} for r in partie.reponses]
    if partie.fin is None:
        etapes.append({"etat": "courant"})
    etapes += [{"etat": "a-venir"}] * (n - len(etapes))
    retour = None
    if k and partie.fin is None:
        retour = {"juste": partie.reponses[-1]["juste"], "rappel": _rappel_moteur(questions[k - 1])}
    contexte = {"partie": partie, "n": n, "etapes": etapes, "retour": retour, "fini": partie.fin is not None}
    if partie.fin is None:
        q = questions[k]
        contexte.update(rang=k, numero=k + 1, consigne=_consigne_moteur(q), mesures=_mesures_moteur(q),
                        choix=[(c, _libelle_choix_moteur(q, c)) for c in q.choix])
        contexte["figure"] = figure_moteur(q)
        if q.type in ("commun", "demarrage"):
            fig = donnees.bornes_figure()
            w, h = fig["viewBox"]
            contexte["bornes"] = [{"code": c, "libelle": _libelle_choix_moteur(q, c),
                                   "x": textes.formater(100 * fig["broches"][c][0] / w, 2).replace(",", "."),
                                   "y": textes.formater(100 * fig["broches"][c][1] / h, 2).replace(",", ".")}
                                  for c in sorted(q.choix)]
    else:
        contexte["revoir"] = [{"situation": _consigne_moteur(q), "rappel": _rappel_moteur(q),
                               "choisi": _libelle_choix_moteur(q, r["choix"]) if r["choix"] in q.choix else "?"}
                              for q, r in zip(questions, partie.reponses) if not r["juste"]]
    return contexte


def accueil_moteur(request) -> dict:
    from .models import PartieMoteur
    meilleure = PartieMoteur.objects.filter(utilisateur=request.user, fin__isnull=False).order_by("-bonnes", "-fin").first()
    return {"n": donnees.regles()["moteur"]["nb_questions"], "meilleure": meilleure}


# ------------------------------------------------------------------ Figures des questions (G42)
FIGURES = {  # nom → (dossier statique, taille, source des ancrages)
    "coupe": ("compresseur/coupe", (480, 360)),
    "bouteille": ("fluides/bouteille", (480, 300)),
    "tube": ("fluides/tube", (480, 300)),
}


for _n in ("rotatif", "scroll", "vis", "semi", "ouvert"):  # types de compresseurs (US-H5.10, G43)
    FIGURES[_n] = (f"compresseurs/{_n}", (480, 300))


def _ancrages(nom: str) -> dict:
    if nom == "coupe":
        return donnees.compresseur_figure()
    if nom in donnees.fluides_figures():
        return donnees.fluides_figures()[nom]
    return donnees.compresseurs_figures()[nom]


def figure_question(nom: str, ecrits: dict, repere: str | None = None, alt: str | None = None) -> dict:
    """Figure statique + calque vivant : textes écrits sur la plaque, l'étiquette ou les afficheurs, repère de l'organe
    interrogé. Rien n'y donne la réponse : la page n'écrit que ce que l'élève lirait sur l'appareil."""
    from django.utils.html import escape
    f = _ancrages(nom)
    w, h = f["viewBox"]
    out = [f'<svg class="fig-calque" viewBox="0 0 {w} {h}" aria-hidden="true">']
    if repere:
        x, y = f["reperes"][repere]
        out.append(f'<circle class="fig-repere" data-repere="{repere}" cx="{x}" cy="{y}" r="14"/>')
    for cle, texte in ecrits.items():
        t = f["textes"][cle]
        out.append(f'<text class="fig-txt" data-texte="{cle}" transform="{t["transform"]}" font-size="{t["size"]}" '
                   f'text-anchor="{t["anchor"]}">{escape(texte)}</text>')
    out.append("</svg>")
    alt = {"coupe": _("Compresseur hermétique en coupe : huile au fond du carter, ressorts, stator et bobinages, cylindre, "
                      "boîte à bornes, relais, condensateur et plaque signalétique."),
           "bouteille": _("Bouteille de fluide frigorigène sur la balance de charge, robinet double liquide et vapeur."),
           "tube": _("Tube d'évaporateur à ailettes, une pince thermométrique à l'entrée et une à la sortie.")}.get(nom) if alt is None else alt
    dossier, (lw, lh) = FIGURES[nom]
    return {"clair": f"enquetes/{dossier}-clair.svg", "sombre": f"enquetes/{dossier}-sombre.svg", "largeur": lw, "hauteur": lh,
            "alt": alt, "calque": "".join(out)}


def _plaque(cv: str | None = None) -> dict:
    o = donnees.banc_selection()["origine"]
    return {"plaque1": o["fluide"], "plaque2": f"{cv or o['cv']} CV {o['plage']}"}


def figure_fluide(q) -> dict:
    if q.type == "huile":
        return figure_question("coupe", {"plaque1": q.fluide, "plaque2": _("Huile : ?")}, "huile")
    if q.type == "glissement":
        return figure_question("tube", {"entree": "-- °C", "sortie": "-- °C"})
    return figure_question("bouteille", {"etiquette": q.fluide})


def figure_moteur(q) -> dict:
    repere = {"watts": "plaque", "courant": "plaque", "commun": "bornes", "demarrage": "bornes", "bobinage": "bobinage"}[q.type]
    return figure_question("coupe", _plaque(q.cv or None), repere)


# ------------------------------------------------------------------ Types de compresseurs (US-H5.10, G43)
def questions_compresseurs(partie) -> list:
    from .logique.compresseurs import serie_compresseurs
    return serie_compresseurs(partie.graine, donnees.compresseurs_types(), donnees.regles()["compresseurs"])


def figure_compresseur(q) -> dict:
    """Coupe du modèle interrogé ; texte neutre pour les lecteurs d'écran (il ne nomme ni la technologie ni l'enveloppe)."""
    alt = _("Compresseur sur son banc, vu en coupe ou carter ouvert.")
    ecrits = _plaque() if q.figure == "coupe" else {}
    return figure_question(q.figure, ecrits, q.organe or None, alt)


def _libelle_choix_compresseur(q, c: str) -> str:
    d, lg = donnees.compresseurs_types(), _langue()
    table = {"technologie": d["technologies"], "enveloppe": d["enveloppes"], "organe": d["organes"],
             "panne": d["panne_moteur"]["choix"]}[q.type]
    return table[c][lg] if c in table else "?"


def _consigne_compresseur(q) -> str:
    return {"technologie": _("Comment ce compresseur comprime-t-il le gaz ?"),
            "enveloppe": _("Hermétique, semi-hermétique ou ouvert ?"),
            "organe": _("Quel est l'organe repéré ?"),
            "panne": _("Le moteur de ce compresseur a grillé. Que faites-vous ?")}[q.type]


def _rappel_compresseur(q) -> str:
    d, lg = donnees.compresseurs_types(), _langue()
    m = d["modeles"][q.figure]
    if q.type == "technologie":
        return d["technologies"][m["technologie"]]["explication"][lg]
    if q.type == "enveloppe":
        return d["enveloppes"][m["enveloppe"]]["explication"][lg]
    if q.type == "organe":
        o = d["organes"][q.organe]
        return f'{o[lg]} : {o["explication"][lg]}'
    return d["panne_moteur"]["explication"][m["enveloppe"]][lg]


def partie_compresseurs(partie) -> dict:
    questions = questions_compresseurs(partie)
    n, k = len(questions), len(partie.reponses)
    etapes = [{"etat": "juste" if r["juste"] else "faux"} for r in partie.reponses]
    if partie.fin is None:
        etapes.append({"etat": "courant"})
    etapes += [{"etat": "a-venir"}] * (n - len(etapes))
    retour = None
    if k and partie.fin is None:
        retour = {"juste": partie.reponses[-1]["juste"], "rappel": _rappel_compresseur(questions[k - 1])}
    contexte = {"partie": partie, "n": n, "etapes": etapes, "retour": retour, "fini": partie.fin is not None}
    if partie.fin is None:
        q = questions[k]
        contexte.update(rang=k, numero=k + 1, consigne=_consigne_compresseur(q), figure=figure_compresseur(q),
                        choix=[(c, _libelle_choix_compresseur(q, c)) for c in q.choix])
    else:
        contexte["revoir"] = [{"situation": _consigne_compresseur(q), "rappel": _rappel_compresseur(q),
                               "choisi": _libelle_choix_compresseur(q, r["choix"])}
                              for q, r in zip(questions, partie.reponses) if not r["juste"]]
    return contexte


def accueil_compresseurs(request) -> dict:
    from .models import PartieCompresseurs
    meilleure = PartieCompresseurs.objects.filter(utilisateur=request.user, fin__isnull=False).order_by("-bonnes", "-fin").first()
    return {"n": donnees.regles()["compresseurs"]["nb_questions"], "meilleure": meilleure}
