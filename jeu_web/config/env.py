"""Lecture minimale d'un fichier .env (CLE=VALEUR), sans dépendance. N'écrase jamais l'environnement."""
import os
from pathlib import Path


def charger_env(chemin) -> None:
    chemin = Path(chemin)
    if not chemin.exists():
        return
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, _, valeur = ligne.partition("=")
        valeur = valeur.strip()
        if len(valeur) >= 2 and valeur[0] == valeur[-1] and valeur[0] in "\"'":
            valeur = valeur[1:-1]
        os.environ.setdefault(cle.strip(), valeur)
