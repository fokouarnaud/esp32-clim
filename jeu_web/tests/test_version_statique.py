"""Fichiers statiques versionnés (?v=) : un déploiement qui modifie jeu.css ou jeu.js change leur adresse,
le navigateur de l'élève ne garde donc pas l'ancienne copie en cache."""
import hashlib
import re

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

from enquetes.templatetags.version import empreinte

FICHIERS = ("enquetes/kit.css", "enquetes/jeu.css", "enquetes/htmx-2.0.11.min.js", "enquetes/jeu.js")


def _attendue(chemin):
    with open(finders.find(chemin), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


@pytest.mark.django_db
def test_chaque_ressource_de_la_page_porte_l_empreinte_de_son_contenu(client):
    html = client.get(reverse("accueil")).content.decode()
    for chemin in FICHIERS:
        assert re.search(rf'/static/{re.escape(chemin)}\?v={_attendue(chemin)}"', html), chemin


def test_l_empreinte_change_quand_le_contenu_change(tmp_path, settings):
    settings.STATICFILES_DIRS = [str(tmp_path)]
    f = tmp_path / "essai.css"
    f.write_text("a{}", encoding="utf-8")
    avant = empreinte("essai.css")
    f.write_text("a{color:red}", encoding="utf-8")
    assert empreinte("essai.css") != avant


def test_un_fichier_introuvable_n_a_pas_d_empreinte():
    assert empreinte("enquetes/absent.css") == ""
