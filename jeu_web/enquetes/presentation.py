"""Contextes des gabarits : transforme l'état d'une partie en données prêtes à afficher (aucun calcul de jeu ici)."""
from __future__ import annotations

from functools import cache
from pathlib import Path

from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from . import donnees, services, textes
from .logique.atelier import QUESTIONS, encadrer, table_absolue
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


def _figure(etat: dict, revele: dict | None = None, interactif: bool = False, tout_visible: bool = False) -> dict:
    """tout_visible : figure entière d'emblée (N0, cycle sain) ; sinon, en manche, un organe se voit une fois regardé."""
    return {"svg": mark_safe(figure_svg()), "donnees": {"etat": etat, "titre": profil_titre(etat), "revele": revele,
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
                "code": n.code, "titre": textes.titre_niveau(n), "ouvert": ouvert, "suivant": n.code == suivant.code,
                "etoiles": etoiles(r["meilleures_etoiles"]) if r else None,
                "reussi": bool(r) and r["meilleures_etoiles"] >= seuil,
                "verrou": _("Verrouillé, %(n)s ★ en %(niveau)s") % {"n": seuil, "niveau": n.prerequis or ""},
            })
        groupes.append({"titre": titres[cle][0], "aide": titres[cle][1], "tuiles": tuiles})
    return {"groupes": groupes, "suivant": suivant.code, "deja_commence": "N0" in p,
            "figure": figure_reference()}


# ------------------------------------------------------------------ enquête
def _resume(e: services.Enquete, famille: str, cible: str) -> str:
    if famille == "mesure":
        v, info = e.tiree.grandeurs[cible], textes.INFO_GRANDEUR[cible]
        return _("%(libelle)s : %(valeur)s %(unite)s (%(tendance)s)") % {
            "libelle": textes.GRANDEURS[cible], "valeur": textes.formater(v, info.decimales),
            "unite": "" if v is None else info.unite, "tendance": textes.TENDANCE[e.tendances[cible]]}
    if famille == "courbe":
        return _("Courbe de %(libelle)s ajoutée au relevé.") % {"libelle": textes.GRANDEURS[cible]}
    nom = str(textes.ORGANES[cible])
    organe = nom[:1].lower() + nom[1:]  # « Toucher évaporateur : … »
    if famille == "toucher":
        return _("Toucher %(organe)s : %(teinte)s") % {"organe": organe, "teinte": textes.TEINTE[e.figure["teintes"][cible]]}
    return _("Regarder %(organe)s : %(obs)s") % {"organe": organe, "obs": textes.observation(cible, e.figure)}


def annonce(contexte: dict, indice, ok: bool, deja: bool) -> str:
    e = contexte["enquete"]
    if not ok:
        return _("Plus assez de points pour cet indice.")
    if deja:
        return _("Déjà relevé. %(resume)s") % {"resume": _resume(e, indice.famille, indice.cible)}
    return _("−%(cout)s pts. %(resume)s") % {"cout": donnees.regles()["cout_par_famille"][indice.famille],
                                            "resume": _resume(e, indice.famille, indice.cible)}


def courbe_svg(e: services.Enquete, g: str) -> dict:
    """Les 10 dernières minutes de la série ; bande = plage normale ±max(kσ, plancher)."""
    series, reference = donnees.series()
    s = next(x for x in series if x.id == e.tiree.serie_id)
    i_fin = next(i for i, x in enumerate(s.echantillons) if x.t == e.tiree.instant_t)
    vals = [x.g[g] for x in s.echantillons[max(0, i_fin - 59): i_fin + 1]]
    ref, moteur = reference[g], donnees.catalogue()["moteur"]
    bande = max(moteur["k_sigma"] * ref["ecart_type"], moteur["planchers"][g])
    finies = [v for v in vals if v is not None]
    lo, hi = min([ref["moyenne"] - bande, *finies]), max([ref["moyenne"] + bande, *finies])
    largeur, hauteur = 300, 56

    def y(v: float) -> float:
        return hauteur - 4 - ((v - lo) / ((hi - lo) or 1)) * (hauteur - 8)

    d, stylo = "", "M"
    for i, v in enumerate(vals):
        if v is None:
            stylo = "M"
            continue
        d += f"{stylo}{i / max(1, len(vals) - 1) * largeur:.1f} {y(v):.1f}"
        stylo = "L"
    dernier = vals[-1] if vals else None
    return {"largeur": largeur, "hauteur": hauteur, "d": d, "bande_y": f"{y(ref['moyenne'] + bande):.1f}",
            "bande_h": f"{y(ref['moyenne'] - bande) - y(ref['moyenne'] + bande):.1f}",
            "point_y": None if dernier is None else f"{y(dernier):.1f}",
            "aria": (_("Évolution de %(libelle)s, bande colorée = plage normale") % {"libelle": textes.GRANDEURS[g]}
                     if finies else _("Aucune valeur : voie invalide"))}


def _journal(e: services.Enquete) -> list[dict]:
    lignes = []
    for i in e.etat.indices:
        if i.famille == "mesure":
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
        elif i.famille == "courbe":
            lignes.append({"famille": "courbe", "quoi": _("Courbe : %(libelle)s") % {"libelle": textes.GRANDEURS[i.cible]},
                           "courbe": courbe_svg(e, i.cible)})
        elif i.famille == "toucher":
            teinte = e.figure["teintes"][i.cible]
            lignes.append({"famille": "toucher", "quoi": _("Toucher : %(organe)s") % {"organe": textes.ORGANES[i.cible]},
                           "teinte": teinte, "note": textes.TEINTE[teinte]})
        else:
            lignes.append({"famille": "visuel", "quoi": _("Regarder : %(organe)s") % {"organe": textes.ORGANES[i.cible]},
                           "note": textes.observation(i.cible, e.figure)})
    lignes.reverse()  # le plus récent en haut
    return lignes


# ------------------------------------------------------------------ atelier N0 (G22)
def _releves_atelier() -> dict:
    return {"P_BP": (_("BP au manifold"), _("bar relatif"), 2),
            "P_HP": (_("HP au manifold"), _("bar relatif"), 2),
            "T_ASP": (_("Sonde en sortie d'évaporateur (aspiration)"), "°C", 1),
            "T_LIQ": (_("Sonde sur la ligne liquide (sortie du filtre)"), "°C", 1)}


def _questions_atelier() -> dict:
    return {"tsat_evap": _("Tsat évaporation"), "tsat_cond": _("Tsat condensation"),
            "sh": _("Surchauffe SH"), "sc": _("Sous-refroidissement SC")}


def atelier(e: services.Enquete) -> dict:
    """Ce qu'a un technicien sur le terrain : manomètres, sondes, table du fluide. Pas la formule (compétence évaluée)."""
    table, plages = donnees.catalogue()["table_saturation"], donnees.regles()["atelier"]
    releves = [{"code": c, "libelle": lib, "valeur": textes.formater(e.tiree.voies.get(c), dec), "unite": u}
               for c, (lib, u, dec) in _releves_atelier().items()]

    def lignes(cote, plage):
        return [{"t": textes.formater(t, 0), "p": textes.formater(p, 2)} for t, p in table_absolue(table, cote, *plage)]
    return {"releves": releves, "fluide": table["fluide"],
            "tables": [{"cote": "rosee", "titre": _("Côté BP : point de rosée"), "lignes": lignes("rosee", plages["table_bp_c"])},
                       {"cote": "bulle", "titre": _("Côté HP : point de bulle"), "lignes": lignes("bulle", plages["table_hp_c"])}],
            "questions": [{"nom": q, "libelle": lib} for q, lib in _questions_atelier().items()]}


def _demarche_tsat(table: dict, cote: str, p_rel: float | None, tsat: float, nom: str) -> str:
    if p_rel is None:
        return _("Pression invalide : la Tsat ne se calcule pas.")
    p_abs = p_rel + table["p_atm_bar"]
    colonne = _("rosée") if cote == "rosee" else _("bulle")
    cadre = encadrer(table, cote, p_abs)
    base = _("%(p)s bar relatif + %(atm)s = %(abs)s bar absolue.") % {
        "p": textes.formater(p_rel, 2), "atm": textes.formater(table["p_atm_bar"], 3), "abs": textes.formater(p_abs, 2)}
    if cadre is None:
        return base
    (t0, p0), (t1, p1) = cadre
    return base + " " + _("Colonne %(colonne)s : entre %(t0)s °C (%(p0)s bar) et %(t1)s °C (%(p1)s bar), donc %(nom)s ≈ %(tsat)s °C.") % {
        "colonne": colonne, "t0": textes.formater(t0, 0), "p0": textes.formater(p0, 2), "t1": textes.formater(t1, 0),
        "p1": textes.formater(p1, 2), "nom": nom, "tsat": textes.formater(tsat, 1)}


def correction_atelier(e: services.Enquete) -> dict:
    c = services.corriger_atelier(e, e.manche.calculs or {})
    v, g, table = e.tiree.voies, e.tiree.grandeurs, donnees.catalogue()["table_saturation"]
    f = textes.formater
    demarches = {
        "tsat_evap": _demarche_tsat(table, "rosee", v.get("P_BP"), g["BP"], _("Tsat évaporation")),
        "tsat_cond": _demarche_tsat(table, "bulle", v.get("P_HP"), g["HP"], _("Tsat condensation")),
        "sh": _("SH = T_ASP − Tsat évaporation = %(a)s − (%(b)s) = %(r)s °C. Quelques °C : tout le liquide a bouilli juste avant la sortie de l'évaporateur.") % {
            "a": f(v.get("T_ASP"), 1), "b": f(g["BP"], 1), "r": f(g["SH"], 1)},
        "sc": _("SC = Tsat condensation − T_LIQ = %(a)s − %(b)s = %(r)s °C. Quelques °C : il reste une réserve de liquide au bas du condenseur.") % {
            "a": f(g["HP"], 1), "b": f(v.get("T_LIQ"), 1), "r": f(g["SC"], 1)},
    }
    libelles = _questions_atelier()
    lignes = [{"nom": q, "libelle": libelles[q], "juste": c[q].juste,
               "verdict": _("Juste") if c[q].juste else _("Faux"),
               "saisie": _("non renseigné") if c[q].saisie is None else f"{f(c[q].saisie, 1)} °C",
               "attendu": f"{f(c[q].attendu, 1)} °C", "demarche": demarches[q]} for q in QUESTIONS]
    n = sum(l["juste"] for l in lignes)
    return {"lignes": lignes, "bilan": ngettext("%(n)s calcul juste sur 4.", "%(n)s calculs justes sur 4.", n) % {"n": n}}


def enquete(request, e: services.Enquete, onglet: str) -> dict:
    regles = donnees.regles()
    onglet = onglet if onglet in FAMILLES_INDICE else "mesure"
    cibles = {"mesure": [(g, textes.GRANDEURS[g]) for g in GRANDEURS],
              "courbe": [(g, textes.GRANDEURS[g]) for g in textes.COURBES],
              "toucher": [(o, textes.ORGANES[o]) for o in ORGANES_TERRAIN],
              "visuel": [(o, textes.ORGANES[o]) for o in ORGANES_TERRAIN]}
    ouverts = {(i.famille, i.cible) for i in e.etat.indices}
    panneaux = []
    for f in FAMILLES_INDICE:
        cout = regles["cout_par_famille"][f]
        panneaux.append({"famille": f, "libelle": textes.FAMILLES[f], "cout": cout, "actif": f == onglet,
                         "choix": [{"cible": c, "libelle": lib, "deja": (f, c) in ouverts,
                                    "desactive": (f, c) not in ouverts and cout > e.etat.points} for c, lib in cibles[f]]})
    m = e.manche
    examen = m.examen if m.examen_id else None
    titre = (_("Examen : manche %(i)s sur %(n)s") % {"i": m.rang + 1, "n": len(examen.ordre)} if examen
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
        "figure": _figure(e.figure, revele, interactif=not services.est_atelier(m),
                          tout_visible=not examen and e.niveau.type == "bases"),
        "atelier": atelier(e) if services.est_atelier(m) else None,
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
        titre = _("Bien vu : %(cas)s") % {"cas": textes.libelle_cas(cas)}
    else:
        raisons = [_("Vous avez répondu %(cas)s.") % {"cas": textes.libelle_cas(m.defaut_choisi)}]
        titre = _("C'était %(cas)s") % {"cas": textes.libelle_cas(cas)}
    if correction:
        raisons.insert(0, correction["bilan"])
    return {"manche": m, "etoiles": etoiles(m.etoiles or 0), "titre": titre, "detail": " ".join(raisons),
            "fiche": fiche(cas), "figure": _figure(e.figure), "correction": correction}


# ------------------------------------------------------------------ bilan d'examen
def bilan(request, ex) -> dict:
    b = bilan_examen(services.manches_passees(ex))
    lignes = []
    for r in CODES_CAS:
        cellules = [{"n": b["confusion"][r][c], "diag": r == c} for c in CODES_CAS]
        lignes.append({"code": r, "cellules": cellules})
    n = ex.etoiles or 0
    return {"examen": ex, "bonnes": b["bonnes"], "total": b["total"], "score": b["score_pct"],
            "duree": _("%(min)s min %(s)s") % {"min": b["duree_s"] // 60, "s": f"{int(b['duree_s'] % 60):02d}"},
            "codes": CODES_CAS, "lignes": lignes,
            "note": ngettext("Examen noté %(n)s étoile sur 3 (%(etoiles)s)", "Examen noté %(n)s étoiles sur 3 (%(etoiles)s)", n)
            % {"n": n, "etoiles": "★" * n + "☆" * (3 - n)}}
