"""Accès et stockage (G19) : accueil et catalogue publics ; jouer et gagner des étoiles exige un compte
connecté ; la progression vit uniquement en base SQLite, rien dans le localStorage du navigateur."""
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.models import Examen, Manche, ResultatNiveau

pytestmark = pytest.mark.django_db
RACINE = Path(__file__).resolve().parent.parent


@pytest.fixture
def eleve(client):
    u = get_user_model().objects.create_user("eleve", email="eleve@exemple.cm", password="givre-capillaire-2026")
    client.force_login(u)
    return u


def test_l_accueil_public_presente_le_catalogue_et_le_compte(client):
    r = client.get("/")
    html = r.content.decode()
    assert r.status_code == 200
    assert 'data-jeu="capillaire"' in html and reverse("carte") in html  # catalogue : le jeu et son lien
    assert reverse("inscription") in html and reverse("connexion") in html
    assert "étoiles" not in html.split("<main", 1)[0]  # pas de compteur d'étoiles sans compte


def test_la_carte_des_niveaux_est_sous_le_catalogue():
    assert reverse("carte") == "/jeux/capillaire/"


@pytest.mark.parametrize("url", ["/jeux/capillaire/"])
def test_sans_compte_la_carte_renvoie_a_la_connexion(client, url):
    r = client.get(url)
    assert r.status_code == 302 and r["Location"].startswith(reverse("connexion") + "?next=")


def test_sans_compte_on_ne_peut_ni_jouer_ni_passer_l_examen(client):
    for url in (reverse("jouer", args=["N0"]), reverse("examen")):
        r = client.post(url)
        assert r.status_code == 302 and r["Location"].startswith(reverse("connexion"))
    assert Manche.objects.count() == 0 and Examen.objects.count() == 0


def test_les_etoiles_d_un_eleve_connecte_sont_en_base_et_pas_en_session(client, eleve):
    client.post(reverse("jouer", args=["N0"]))
    m = Manche.objects.get()
    assert m.utilisateur == eleve
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    r = ResultatNiveau.objects.get(utilisateur=eleve, niveau_code="N0")
    assert r.meilleures_etoiles >= 0  # N0 sans calcul : 0 ★ (G23), mais bien enregistré en base
    assert "progression" not in client.session and "visiteur" not in client.session
    entete = client.get(reverse("carte")).content.decode().split("<main", 1)[0]
    assert f"{r.meilleures_etoiles} / 51 étoiles" in entete


def test_plus_de_joueur_visiteur_dans_les_tables():
    noms = {f.name for f in Manche._meta.fields} | {f.name for f in Examen._meta.fields}
    assert "visiteur" not in noms
    assert not Manche._meta.get_field("utilisateur").null and not Examen._meta.get_field("utilisateur").null


def test_aucun_stockage_dans_le_navigateur():
    js = (RACINE / "enquetes" / "static" / "enquetes" / "jeu.js").read_text(encoding="utf-8")
    assert "localStorage" not in js and "sessionStorage" not in js


def test_l_aide_ne_s_ouvre_plus_d_office_sur_la_carte(client, eleve):
    """US-H3.35 CA2 (G45) : l'aide ouverte d'office cachait la carte au débutant ; un bandeau court la remplace
    au début de la première manche (US-H3.37)."""
    for _ in range(2):
        assert "data-aide-auto" not in client.get(reverse("carte")).content.decode()


def test_htmx_ne_garde_ni_historique_ni_copie_de_page_dans_le_navigateur(client):
    """Sans ce réglage, htmx copie des pages entières dans le localStorage (cache d'historique, jusqu'à 10 pages).
    Seul reste le repère que htmx écrit au chargement (adresse courante, ~45 octets, sessionStorage de l'onglet)."""
    import json
    import re
    html = client.get("/").content.decode()
    config = json.loads(re.search(r"<meta name=\"htmx-config\" content='([^']*)'>", html).group(1))
    assert config == {"historyEnabled": False, "historyCacheSize": 0}
