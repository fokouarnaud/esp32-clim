"""{% static_v 'chemin' %} : adresse du fichier statique suivie de ?v=<empreinte du contenu>.

L'empreinte change dès que le fichier change : après un déploiement, le navigateur recharge jeu.css / jeu.js
au lieu de garder l'ancienne copie en cache (les adresses /static/ sont fixes sur PythonAnywhere).
"""
import hashlib
import os
from functools import lru_cache

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@lru_cache(maxsize=64)
def _hacher(fichier: str, mtime_ns: int, taille: int) -> str:
    with open(fichier, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def empreinte(chemin: str) -> str:
    """12 premiers caractères du SHA-256 du fichier ; chaîne vide s'il est introuvable."""
    fichier = finders.find(chemin)
    if not fichier:
        return ""
    st = os.stat(fichier)
    return _hacher(fichier, st.st_mtime_ns, st.st_size)


@register.simple_tag
def static_v(chemin: str) -> str:
    v = empreinte(chemin)
    return f"{static(chemin)}?v={v}" if v else static(chemin)
