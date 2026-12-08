"""Textes affichés : libellés traduits (gettext, msgid français) et contenus des données dans la langue active.

Le catalogue français vient du firmware (catalogue.json, généré) ; catalogue_en.json et fiches_en.json en
sont les traductions, chacune vérifiée par empreinte (tests/test_i18n.py) pour qu'un changement du firmware
ne laisse jamais une traduction périmée passer inaperçue.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from django.utils import formats
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.utils.translation import pgettext_lazy

from . import donnees

ORGANES = {
    "CMP": gettext_lazy("Compresseur"), "CDS": gettext_lazy("Condenseur"), "VCD": gettext_lazy("Ventilateur condenseur"),
    "FDS": gettext_lazy("Filtre déshydrateur"), "CAP": gettext_lazy("Tube capillaire"), "EVA": gettext_lazy("Évaporateur"),
    "VEV": gettext_lazy("Ventilateur évaporateur"), "ASP": gettext_lazy("Ligne d'aspiration"), "PORTE": gettext_lazy("Porte et joint"),
    "RES_DEG": gettext_lazy("Résistance de dégivrage"), "MANIFOLD": gettext_lazy("Manifold HP/BP"),
}
GRANDEURS = {
    "BP": gettext_lazy("Tsat évaporation"), "HP": gettext_lazy("Tsat condensation"), "SH": gettext_lazy("Surchauffe"),
    "SC": gettext_lazy("Sous-refroidissement"), "APP_CD": gettext_lazy("Approche condenseur"), "DT_REF": gettext_lazy("Écart refoulement"),
    "I_CMP": gettext_lazy("Courant compresseur"), "I_VEV": gettext_lazy("Courant ventilateur évap."),
    "T_AMB": gettext_lazy("Température enceinte"), "U_SEC": gettext_lazy("Tension secteur"),
}
TENDANCE = {"H": gettext_lazy("↑ au-dessus de la normale"), "B": gettext_lazy("↓ en dessous de la normale"),
            "N": gettext_lazy("= normal"), "X": gettext_lazy("invalide")}
TENDANCE_COURT = {"H": pgettext_lazy("tendance", "haut"), "B": pgettext_lazy("tendance", "bas"),
                  "N": pgettext_lazy("tendance", "normal"), "X": pgettext_lazy("tendance", "invalide")}
FLECHE = {"H": "↑", "B": "↓", "N": "=", "X": "?"}
SYMBOLE = {"H": gettext_lazy("↑ haut"), "B": gettext_lazy("↓ bas"), "N": gettext_lazy("= norm."), "X": gettext_lazy("· indiff.")}
TEINTE = {"chaud": gettext_lazy("Chaud : on ne garde pas la main dessus."),
          "tiede": gettext_lazy("Tiède, proche de la température du local."),
          "froid": gettext_lazy("Froid au toucher."), "glace": gettext_lazy("Très froid, collant, couvert de givre.")}
# Sensations propres à un organe (cycle sain : refoulement ≈ 87 °C, condensation ≈ 42 °C, liquide au filtre ≈ 38 °C,
# air du local ≈ 30 °C) ; à valider par l'encadreur.
SENSATION_ORGANE = {
    ("CDS", "chaud"): gettext_lazy("Brûlant sur les premières passes (vapeur de refoulement), chaud mais supportable sur le reste du serpentin."),
    ("FDS", "tiede"): gettext_lazy("Tiède, un peu plus chaud que l'air du local : c'est le liquide qui sort du condenseur."),
}


def sensation(organe: str, teinte: str):
    """Ce que sent la main sur un organe : texte propre à l'organe s'il existe, sinon celui de la teinte."""
    return SENSATION_ORGANE.get((organe, teinte), TEINTE[teinte])


TEINTE_COURT = {"chaud": gettext_lazy("chaud"), "tiede": gettext_lazy("tiède"), "froid": gettext_lazy("froid"), "glace": gettext_lazy("glacé, givré")}
FAMILLES = {"visuel": gettext_lazy("Regarder"), "toucher": gettext_lazy("Toucher"), "mesure": gettext_lazy("Mesures")}
PHASES = {"vapeur-chaude": gettext_lazy("Vapeur chaude (refoulement)"), "liquide": gettext_lazy("Liquide (condenseur, filtre)"),
          "detente": gettext_lazy("Détente (capillaire)"), "evaporation": gettext_lazy("Ébullition (évaporateur)"),
          "liquide-evap": gettext_lazy("Liquide restant dans l'évaporateur (plus le trait est épais, plus il y a de liquide)"),
          "vapeur-surchauffee": gettext_lazy("Vapeur sèche surchauffée (évaporateur, après le front : ne produit plus de froid)"),
          "vapeur-froide": gettext_lazy("Vapeur froide (aspiration)")}
VOIES_MANIFOLD = {"P_BP": "BP", "P_HP": "HP"}


@dataclass(frozen=True)
class InfoGrandeur:
    unite: str
    decimales: int
    voie: str | None = None  # pression lue au manifold, affichée à côté
    unite_voie: str = ""


INFO_GRANDEUR = {
    "BP": InfoGrandeur("°C", 1, "P_BP", "bar"), "HP": InfoGrandeur("°C", 1, "P_HP", "bar"),
    "SH": InfoGrandeur("°C", 1), "SC": InfoGrandeur("°C", 1), "APP_CD": InfoGrandeur("°C", 1),
    "DT_REF": InfoGrandeur("°C", 1), "I_CMP": InfoGrandeur("A", 2), "I_VEV": InfoGrandeur("A", 2),
    "T_AMB": InfoGrandeur("°C", 1), "U_SEC": InfoGrandeur("V", 0),
}


def langue() -> str:
    return "en" if (get_language() or "fr").startswith("en") else "fr"


def formater(x: float | None, decimales: int) -> str:
    """Nombre dans la langue active (virgule en français) ; « invalide » pour une voie morte, jamais 0."""
    if x is None:
        return _("invalide")
    return formats.number_format(round(x, decimales), decimal_pos=decimales)


# ------------------------------------------------------------------ catalogue dans la langue active
def empreinte_defaut(d: dict) -> str:
    """FNV-1a 32 bits des textes français d'un défaut (identique à la version TypeScript : unités UTF-16)."""
    return _fnv1a(json.dumps([d["libelle"], d["causes"], d["consequences"], d["actions_depannage"]],
                             ensure_ascii=False, separators=(",", ":")))


def empreinte_procedure(redige: list) -> str:
    """Empreinte des textes français rédigés d'une procédure (libellés intermédiaires, explications), US-H3.11."""
    return _fnv1a(json.dumps([[g.get("libelle"), g["explication_erreur"]] for g in redige], ensure_ascii=False,
                             separators=(",", ":")))


def _fnv1a(s: str) -> str:
    h = 0x811C9DC5
    octets = s.encode("utf-16-le")
    for i in range(0, len(octets), 2):
        h ^= octets[i] | (octets[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def texte_defaut(code: str) -> dict | None:
    fr = donnees.defaut(code)
    if fr is None:
        return None
    if langue() == "en":
        en = donnees.catalogue_en().get(code)
        return en or fr
    accentue = donnees.catalogue_fr().get(code)  # US-H3.18 : seulement si l'empreinte suit le firmware
    return accentue if accentue and accentue.get("empreinte") == empreinte_defaut(fr) else fr


def libelle_cas(code: str) -> str:
    if code == "NORMAL":
        return _("Fonctionnement normal")
    d = texte_defaut(code)
    return _("%(code)s : %(libelle)s") % {"code": code, "libelle": d["libelle"] if d else code}


def titre_niveau(n) -> str:
    if n.type == "defaut":
        return libelle_cas(n.cas_possibles[0])
    if n.type == "paire":
        return _("%(a)s ou %(b)s ?") % {"a": n.cas_possibles[0], "b": n.cas_possibles[1]}
    return _("Examen") if n.type == "examen" else _("Le cycle sain : Tsat, SH, SC")


def fiche(code: str) -> dict:
    fiches = donnees.fiches(langue())
    return fiches.get(code) or donnees.fiches("fr")[code]


def procedure_affichee(code: str, proc) -> list[dict]:
    """Gestes de la procédure dans la langue active : catalogue_en pour les gestes du catalogue,
    interventions_en.json pour les gestes rédigés et les explications (le français reste la référence)."""
    lignes = [{"code": g.code, "libelle": g.libelle, "explication": g.explication_erreur} for g in proc]
    actions = actions_affichees(code)
    if langue() != "en":  # US-H3.18 : gestes du catalogue accentués
        for ligne, g in zip(lignes, proc):
            if g.du_catalogue:
                ligne["libelle"] = actions[int(g.code.split("_")[1])]
        return lignes
    traduits = donnees.interventions_en()["procedures"].get(code, {}).get("gestes", [])
    for ligne, g, t in zip(lignes, proc, traduits):
        ligne["explication"] = t["explication_erreur"]
        if g.du_catalogue:
            ligne["libelle"] = actions[int(g.code.split("_")[1])]
        else:
            ligne["libelle"] = t["libelle"]
    return lignes


def actions_affichees(code: str) -> list[str]:
    if code == "NORMAL":
        return [_("Aucune intervention : fonctionnement normal")]
    d = texte_defaut(code)
    return list(d["actions_depannage"]) if d else []


# ------------------------------------------------------------------ indices terrain (onglet Regarder)
def _titre_eva(e: dict) -> str:
    """Mélange à l'entrée de l'évaporateur et point où le dernier liquide s'évapore (profil de titre de vapeur)."""
    entree = round(e["titre_entree"] * 100)
    texte = _("À l'entrée : environ %(liquide)s %% de liquide et %(vapeur)s %% de vapeur.") % {
        "liquide": 100 - entree, "vapeur": entree}
    if e["front_evaporation"] >= 1 and e.get("titre_sortie", 1.0) < 1:
        return texte + " " + _("Du liquide ressort encore à la sortie (%(liquide)s %%).") % {
            "liquide": round((1 - e["titre_sortie"]) * 100)}
    return texte + " " + _("Le dernier liquide s'évapore à %(front)s %% du serpentin ; ensuite, vapeur surchauffée.") % {
        "front": round(e["front_evaporation"] * 100)}


def observation(code: str, e: dict) -> str:
    """Ce que l'on voit en regardant un organe, d'après l'état de la figure (montré et dit restent identiques)."""
    constats = []
    givre = e["givre"].get(code)
    if code == "EVA":
        if givre == "entree":  # givre là où le liquide bout, jusqu'au front d'évaporation
            constats.append(_("Serpentin givré sur les %(front)s premiers %% seulement (là où le liquide bout) ; le reste est sec.")
                            % {"front": round(e["front_evaporation"] * 100)})
        else:
            constats.append({"total": _("Ailettes prises en glace sur toute la hauteur.")}.get(
                givre, _("Voile de givre léger et régulier sur les ailettes.")))
        constats.append(_titre_eva(e))
    elif givre == "total":
        constats.append(_("Le filtre est couvert de givre.") if code == "FDS" else _("Givre épais sur toute la ligne."))
    if code in e["huile"]:
        constats.append(_("Traces d'huile grasses aux brasures."))
    if code in ("VEV", "VCD"):
        constats.append(_("L'hélice est immobile.") if e["ventilateurs"][code] == "arret" else _("L'hélice tourne normalement."))
    if e["encrasse"] == code:
        constats.append(_("Ailettes bouchées par la poussière et les peluches."))
    if code == "PORTE":
        constats.append(_("La porte n'est pas plaquée : le joint laisse passer l'air.") if e["porte_ouverte"]
                        else _("Porte fermée, joint plaqué."))
    if code == "CMP" and e["alimentation"] == "sous_tension":
        constats.append(_("Le compresseur grogne et peine à démarrer, l'éclairage du local baisse."))
    if code == "ASP" and "P_BP" in e["sondes_debranchees"]:
        constats.append(_("Le connecteur du transmetteur BP pend, débranché."))
    return " ".join(constats) if constats else _("Rien d'anormal à l'œil.")
