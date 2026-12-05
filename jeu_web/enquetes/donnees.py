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
