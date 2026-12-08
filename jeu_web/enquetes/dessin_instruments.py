"""Dessin des instruments du technicien (US-H3.13) : géométrie du SVG, vue de face, style du kit anatomy.

Vue de face : un cadran se lit de face, comme sur le terrain (en isométrique il devient une ellipse, illisible à
360 px). Les coordonnées sont mises en texte ici, avec un point décimal : le gabarit ne localise aucun nombre de dessin.
Seuls l'afficheur et la légende portent des nombres dans la langue active (même arrondi que le relevé, CA2).
Appareils génériques : aucune marque, aucun visuel de fabricant ni de FrigoBase (CA1, NJ8).
"""
from __future__ import annotations

import math

from django.utils.translation import gettext as _

from . import donnees, textes
from .logique.instruments import INSTRUMENT_DE, angle_aiguille, regle_instrument

CX, CY = 100.0, 100.0          # centre du cadran (viewBox 0 0 200 230)
DEPART = -135.0                # butée basse à 7 h 30, balayage dans le sens horaire
ECART_CHIFFRES_T = 14.0        # degrés entre deux chiffres de température (lisibles à 170 px de large)


def _f(x: float) -> str:
    return f"{x:.1f}"


def _point(angle: float, r: float) -> tuple[str, str]:
    """Point du cadran à `angle` degrés depuis la butée basse, à `r` du centre."""
    t = math.radians(DEPART + angle)
    return _f(CX + r * math.sin(t)), _f(CY - r * math.cos(t))


def _trait(angle: float, r1: float, r2: float) -> dict:
    (x1, y1), (x2, y2) = _point(angle, r1), _point(angle, r2)
    return {"x1": x1, "y1": y1, "x2": x2, "y2": y2}


def _arc(r: float, balayage: float) -> str:
    x1, y1 = _point(0, r)
    x2, y2 = _point(balayage, r)
    return f"M{x1} {y1} A{_f(r)} {_f(r)} 0 {1 if balayage > 180 else 0} 1 {x2} {y2}"


def _manometre(regle: dict, v: float | None) -> dict:
    graduations = [{**_trait(g["angle"], 78, 68 if g["majeure"] else 73), "majeure": g["majeure"]}
                   for g in regle["pression"]]
    chiffres = [{"x": x, "y": y, "texte": textes.formater(g["bar"], 0)}
                for g in regle["pression"] if g["majeure"] for x, y in [_point(g["angle"], 58)]]
    temperatures, dernier = [], None
    for t in regle["temperature"]:  # chaque repère a son trait ; un chiffre seulement s'il ne touche pas le précédent
        x, y = _point(t["angle"], 33)
        lisible = dernier is None or t["angle"] - dernier >= ECART_CHIFFRES_T
        temperatures.append({**_trait(t["angle"], 46, 41), "x": x, "y": y, "texte": f"{t['t']:d}" if lisible else ""})
        dernier = t["angle"] if lisible else dernier
    angle = angle_aiguille(v, regle["min"], regle["max"], regle["balayage"])
    pointe, queue = _point(angle, 70), _point(angle + 180, 14)
    vis = [_point(a, 89) for a in (regle["balayage"] / 2 - 180, regle["balayage"] / 2 - 90,
                                   regle["balayage"] / 2, regle["balayage"] / 2 + 90)]
    return {"graduations": graduations, "chiffres": chiffres, "temperatures": temperatures,
            "arc_pression": _arc(78, regle["balayage"]), "arc_temperature": _arc(46, regle["balayage"]),
            "angle": _f(angle), "rotation": _f(DEPART + angle),
            "pointe": {"x": pointe[0], "y": pointe[1]}, "queue": {"x": queue[0], "y": queue[1]},
            "vis": [{"x": x, "y": y} for x, y in vis],
            "cote": regle["cote"], "fluide": regle["fluide"],
            "cote_texte": _("rosée") if regle["cote"] == "rosee" else _("bulle")}


def instrument(voie: str, quoi: str, texte: str, valeur: float | None, decimales: int, unite: str) -> dict | None:
    """Contexte du gabarit _instrument.html, ou None si la voie n'a pas d'instrument (écran du CF-DDF)."""
    if voie not in INSTRUMENT_DE:
        return None
    regle = regle_instrument(voie, donnees.regles()["instruments"], donnees.catalogue()["fluides_pt"])
    contexte = {"type": regle["type"], "voie": voie, "aria": f"{quoi} : {texte}",
                "lcd": "----" if valeur is None else textes.formater(valeur, decimales), "unite": unite}
    if regle["type"].startswith("manometre"):
        contexte["cadran"] = _manometre(regle, valeur)
    return contexte


def manometre_pt(cote: str, p_rel: float | None, aria: str) -> dict:
    """Jeu P/T éclair (US-H4.2) : manomètre BP (rosée) ou HP (bulle) sans échelle de température, qui donnerait la réponse."""
    voie = "P_BP" if cote == "rosee" else "P_HP"
    regle = {**regle_instrument(voie, donnees.regles()["instruments"], donnees.catalogue()["fluides_pt"]), "temperature": []}
    cadran = {**_manometre(regle, p_rel), "sans_t": True, "arc_temperature": ""}
    return {"type": regle["type"], "voie": voie, "aria": aria, "cadran": cadran}
