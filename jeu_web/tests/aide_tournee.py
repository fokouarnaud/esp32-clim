"""Aide de test (US-H3.15) : la tournée se joue en étapes, une par écran.

Les tests écrits pour l'ancien formulaire unique lisent la tournée entière : `pages_tournee` parcourt les étapes
(chaque étape validée vide) et rend la page affichée à chacune ; `formulaires_tournee` n'en garde que les formulaires."""
import re

from django.urls import reverse

from enquetes.services import etapes_tournee


def pages_tournee(client, m, jusqu_a: str | None = None) -> dict[str, str]:
    """Page de la manche à chaque étape, jusqu'à `jusqu_a` comprise (par défaut jusqu'à « conclure »)."""
    pages = {}
    for nom in etapes_tournee(m.niveau_code):
        pages[nom] = client.get(reverse("manche", args=[m.pk])).content.decode()
        if nom in (jusqu_a, "conclure"):
            break
        client.post(reverse("etape", args=[m.pk]), {"etape": nom})
    return pages


def tournee_entiere(client, m, jusqu_a: str | None = None) -> str:
    return "\n".join(pages_tournee(client, m, jusqu_a).values())


def formulaires_tournee(client, m) -> str:
    return "\n".join(re.search(r'<form class="conclusion[^"]*".*?</form>', html, re.S).group(0)
                     for html in pages_tournee(client, m).values())
