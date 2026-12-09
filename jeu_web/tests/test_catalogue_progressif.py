"""G44 : les jeux du catalogue s'ouvrent au fil de la progression dans les Enquêtes au capillaire.

Capillaire ouvert d'emblée ; quiz à N10 débloqué ; fluides à EX débloqué ; seuils dans regles_jeu.json ; un jeu fermé
garde sa fiche (cadenas + condition en texte) et ses adresses renvoient vers le catalogue ; l'équipe voit tout."""
from datetime import date

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.modele import NIVEAUX
from enquetes.logique.progression import jeux_ouverts
from enquetes.models import ResultatNiveau

ORDRE = [n.code for n in NIVEAUX]


def _reussis_jusqua(code: str) -> dict:
    """Résultats où tous les niveaux avant `code` ont 2 étoiles : `code` est débloqué, pas réussi."""
    return {c: {"meilleures_etoiles": 2} for c in ORDRE[:ORDRE.index(code)]}


def test_seuils_dans_les_regles():
    assert donnees.regles()["catalogue"] == {"quiz": "N10", "fluides": "EX"}


@pytest.mark.parametrize("resultats, quiz, fluides", [
    ({}, False, False),
    (_reussis_jusqua("N9"), False, False),
    (_reussis_jusqua("N10"), True, False),
    (_reussis_jusqua("P5"), True, False),
    (_reussis_jusqua("EX"), True, True),
])
def test_jeux_ouverts(resultats, quiz, fluides):
    o = jeux_ouverts(resultats, donnees.regles())
    assert o == {"capillaire": True, "quiz": quiz, "fluides": fluides}


# ------------------------------------------------------------------ pages
@pytest.fixture
def verrous(settings):
    settings.JEUX_PROGRESSIFS = True


def _eleve(client, nom="eleve_g44", staff=False):
    u = get_user_model().objects.create_user(nom, email=f"{nom}@exemple.cm", password="givre-capillaire-2026", is_staff=staff)
    u.email_verifie = True
    u.save()
    client.force_login(u)
    return u


@pytest.mark.django_db
@pytest.mark.parametrize("nom", ["quiz", "pt", "ecran", "elec", "mes", "montage", "fluides", "banc", "moteur"])
def test_adresses_d_un_jeu_ferme_renvoient_au_catalogue(client, verrous, nom):
    _eleve(client)
    r = client.get(reverse(nom))
    assert r.status_code == 302 and r["Location"].startswith(reverse("accueil"))


@pytest.mark.django_db
def test_catalogue_montre_cadenas_et_condition(client, verrous):
    _eleve(client)
    page = client.get(reverse("accueil")).content.decode()
    assert 'data-jeu="capillaire"' in page and f'href="{reverse("carte")}"' in page
    for cle, code in (("quiz", "N10"), ("fluides", "EX")):
        bloc = page.split(f'data-jeu="{cle}"', 1)[1].split("</article>", 1)[0]
        assert "data-verrou" in bloc and code in bloc and "href=" not in bloc


@pytest.mark.django_db
def test_progression_ouvre_les_jeux(client, verrous):
    u = _eleve(client)
    for c in ORDRE[:ORDRE.index("N10")]:
        ResultatNiveau.objects.create(utilisateur=u, niveau_code=c, meilleures_etoiles=2, tentatives=1, derniere_date=date.today())
    assert client.get(reverse("pt")).status_code == 200
    assert client.get(reverse("fluides")).status_code == 302
    for c in ORDRE[ORDRE.index("N10"):ORDRE.index("EX")]:
        ResultatNiveau.objects.create(utilisateur=u, niveau_code=c, meilleures_etoiles=2, tentatives=1, derniere_date=date.today())
    assert client.get(reverse("fluides")).status_code == 200


@pytest.mark.django_db
def test_l_equipe_voit_tout(client, verrous):
    _eleve(client, "formateur_g44", staff=True)
    assert client.get(reverse("moteur")).status_code == 200


@pytest.mark.django_db
def test_visiteur_voit_le_catalogue(client, verrous):
    assert client.get(reverse("accueil")).status_code == 200
    assert client.get(reverse("quiz")).status_code == 200  # lecture libre, chaque quiz demande un compte


@pytest.mark.django_db
def test_le_verrou_dit_ou_en_est_l_eleve(client, verrous):
    u = _eleve(client)
    for c in ("N0", "N1", "N2"):
        ResultatNiveau.objects.create(utilisateur=u, niveau_code=c, meilleures_etoiles=2, tentatives=1, derniere_date=date.today())
    page = client.get(reverse("accueil")).content.decode()
    quiz = page.split('data-jeu="quiz"', 1)[1].split("</article>", 1)[0]
    assert "3 / 10" in quiz and "la panne n°\u00a010" in quiz and "🔒" not in page
