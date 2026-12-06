"""US-H3.8 (révisé G21) / NJ1 : une page servie par PythonAnywhere, ressources comprises, pèse au plus 2 Mo
et ne charge rien hors du site."""
import re

import pytest
from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.urls import reverse

from enquetes.models import Intervention, Manche, ResultatNiveau

pytestmark = pytest.mark.django_db
DEUX_MO = 2 * 1024 * 1024


@pytest.fixture
def eleve(client):
    u = get_user_model().objects.create_user("eleve", email="eleve@exemple.cm", password="givre-capillaire-2026")
    client.force_login(u)
    return u


def _poids_total(html: str) -> int:
    total = len(html.encode("utf-8"))
    for chemin in set(re.findall(r'(?:src|href)="/static/([^"?#]+)', html)):
        fichier = finders.find(chemin)
        assert fichier, f"ressource statique introuvable : {chemin}"
        with open(fichier, "rb") as f:
            total += len(f.read())
    return total


def _pages(client, u):
    ResultatNiveau.objects.create(utilisateur=u, niveau_code="N0", meilleures_etoiles=3, tentatives=1,
                                  derniere_date="2026-12-06")
    client.post(reverse("jouer", args=["N1"]))
    m = Manche.objects.get(utilisateur=u)
    yield reverse("carte")
    yield reverse("manche", args=[m.pk])
    m.defaut_choisi, m.action_choisie, m.etoiles = "F1", "x", 3
    from django.utils import timezone
    m.fin, m.duree_s = timezone.now(), 30
    m.save()
    yield reverse("resultat", args=[m.pk])
    client.post(reverse("intervenir", args=[m.pk]), {"difficulte": "guidee"})
    yield reverse("intervention", args=[Intervention.objects.get(manche=m).pk])


def test_chaque_page_ressources_comprises_pese_au_plus_2_mo(client, eleve):
    for url in _pages(client, eleve):
        r = client.get(url)
        assert r.status_code == 200, url
        assert _poids_total(r.content.decode()) <= DEUX_MO, url


def test_aucune_page_ne_charge_une_ressource_externe(client, eleve):
    for url in _pages(client, eleve):
        html = client.get(url).content.decode()
        assert not re.findall(r'(?:src|href)="(?:https?:)?//', html), url
