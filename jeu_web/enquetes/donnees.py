"""Données du jeu lues dans jeu_web/donnees (générées depuis le firmware et la simulation : source unique).

Rien n'est recopié ici : catalogue, matrice, séries, règles et fiches sont lus tels quels.
"""
from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from django.conf import settings

from .logique.series import decoder_series


def _lire(nom: str):
    return json.loads((Path(settings.JEU_DONNEES) / nom).read_text(encoding="utf-8"))


@cache
def catalogue() -> dict:
    return _lire("catalogue.json")


@cache
def catalogue_en() -> dict:
    return _lire("catalogue_en.json")["defauts"]


@cache
def regles() -> dict:
    return _lire("regles_jeu.json")


@cache
def series():
    return decoder_series(_lire("series.json"))


@cache
def fiches(langue: str) -> dict:
    return _lire("fiches_en.json" if langue == "en" else "fiches.json")["fiches"]


def defaut(code: str) -> dict | None:
    return next((d for d in catalogue()["defauts"] if d["code"] == code), None)


@cache
def fluides_huiles() -> dict:
    """Fluides, huiles et règles d'huile (US-H5, PRD-8.10), sourcés, à relire par l'encadreur."""
    return _lire("fluides_huiles.json")


@cache
def fluides_props() -> dict:
    """Propriétés des fluides calculées par CoolProp hors ligne (outils/extraire_fluides.py)."""
    return _lire("fluides.json")


@cache
def banc_selection() -> dict:
    """Armoire, échangeurs, compresseurs génériques et seuils du banc de sélection (US-H5.9), estimés, sourcés."""
    return _lire("banc_selection.json")


@cache
def selection() -> dict:
    """Points de fonctionnement du banc, calculés par CoolProp hors ligne (outils/extraire_selection.py)."""
    return _lire("selection.json")


@cache
def banc_figure() -> dict:
    """Ancrages des parties vivantes de la figure du banc (outils/banc_figure.mjs)."""
    return _lire("banc_figure.json")


@cache
def electricite() -> dict:
    """Protections du schéma de puissance (US-H4.5, G36), sourcées, à valider par l'encadreur."""
    return _lire("electricite.json")


@cache
def mise_en_service() -> dict:
    """Gestes de la mise en service (US-H4.3) ; vide et charge référencés dans le catalogue, jamais recopiés."""
    return _lire("mise_en_service.json")


@cache
def enthalpie() -> dict:
    """Table R404A générée par CoolProp hors ligne (US-H3.29, G34) : diagramme P-h tracé côté serveur."""
    return _lire("enthalpie_r404a.json")


@cache
def montage() -> dict:
    """Pose du boîtier de surveillance (US-H4.6, G37), gestes rédigés et sourcés, à valider par l'encadreur."""
    return _lire("montage.json")


@cache
def montage_en() -> dict:
    return _lire("montage_en.json")


@cache
def mise_en_service_en() -> dict:
    return _lire("mise_en_service_en.json")


@cache
def interventions() -> dict:
    """Gestes intermédiaires rédigés (US-H3.11) ; les gestes du catalogue y sont référencés, jamais recopiés."""
    return _lire("interventions.json")


@cache
def interventions_en() -> dict:
    return _lire("interventions_en.json")


def fiches_meta(langue: str) -> dict:
    """En-tête d'un fichier de fiches (source, valide_encadreur) sans les fiches."""
    return {k: v for k, v in _lire("fiches_en.json" if langue == "en" else "fiches.json").items() if k != "fiches"}


@cache
def indices_terrain() -> dict:
    """Registre des indices terrain (US-H3.9) : source et relecture par cas et par famille (toucher, visuel)."""
    return _lire("indices_terrain.json")


@cache
def reperes_terrain() -> dict:
    """Repères de terrain d'une armoire négative saine (US-H3.17), sourcés, à relire par l'encadreur."""
    return _lire("reperes_terrain.json")


@cache
def catalogue_fr() -> dict:
    """Affichage accentué du catalogue firmware (US-H3.18) : mêmes textes, accents en plus, vérifiés par empreinte."""
    return _lire("catalogue_fr.json")["defauts"]


@cache
def bornes_figure() -> dict:
    """Position des broches du gros plan des bornes (outils/bornes_figure.mjs), pour y poser les boutons."""
    return _lire("bornes_figure.json")


@cache
def compresseur_figure() -> dict:
    """Ancrages du calque de la coupe du compresseur (outils/compresseur_figure.mjs)."""
    return _lire("compresseur_figure.json")


@cache
def fluides_figures() -> dict:
    """Ancrages des calques de la bouteille et du tube d'évaporateur (outils/fluides_figures.mjs)."""
    return _lire("fluides_figures.json")


@cache
def compresseurs_types() -> dict:
    """Types de compresseurs (US-H5.10, G43) : technologies, enveloppes, organes, conduite si le moteur grille."""
    return _lire("compresseurs_types.json")


@cache
def compresseurs_figures() -> dict:
    """Repères des organes sur les coupes des types de compresseurs (outils/compresseurs_types.mjs)."""
    return _lire("compresseurs_figures.json")
