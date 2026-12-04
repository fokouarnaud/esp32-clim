"""Comptes : inscription, connexion, verrouillage, progression du visiteur rattachée au compte (G17)."""
import gc
import re
import uuid

import pytest
from django.core import mail
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes.models import ResultatNiveau

pytestmark = pytest.mark.django_db
MDP = "givre-capillaire-2026"


def inscrire(client, identifiant="aline", mdp=MDP, email=None, **extra):
    email = f"{identifiant}@exemple.cm" if email is None else email
    return client.post(reverse("inscription"), {"username": identifiant, "email": email, "password1": mdp, "password2": mdp, **extra})


def lien_de_verification() -> str:
    return re.search(r"https?://\S+/compte/verifier/\S+/", mail.outbox[-1].body).group(0)


def test_la_page_d_inscription_demande_l_adresse_e_mail(client):
    r = client.get(reverse("inscription"))
    assert r.status_code == 200 and b'name="username"' in r.content and b'name="email"' in r.content


def test_l_adresse_e_mail_est_obligatoire(client):
    r = inscrire(client, email="")
    assert r.status_code == 200 and not get_user_model().objects.exists()


def test_une_adresse_deja_utilisee_est_refusee(client):
    inscrire(client, "aline", email="Aline@Exemple.cm")
    r = inscrire(client, "aline2", email="aline@exemple.cm")
    assert r.status_code == 200 and get_user_model().objects.count() == 1


def test_inscription_compte_inactif_et_e_mail_de_verification(client):
    r = inscrire(client)
    assert r.status_code == 302 and r["Location"] == reverse("inscription_envoyee")
    u = get_user_model().objects.get(username="aline")
    assert not u.is_active and isinstance(u.pk, uuid.UUID)
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["aline@exemple.cm"]
    assert not client.get(reverse("carte")).context["user"].is_authenticated


def test_le_lien_active_le_compte_et_connecte_une_seule_fois(client):
    inscrire(client)
    lien = lien_de_verification()
    r = client.get(lien)
    assert r.status_code == 302 and r["Location"] == reverse("carte")
    assert get_user_model().objects.get(username="aline").is_active
    assert client.get(reverse("carte")).context["user"].is_authenticated
    client.post(reverse("deconnexion"))
    assert client.get(lien).status_code == 400


def test_un_compte_non_verifie_ne_peut_pas_se_connecter(client):
    inscrire(client)
    r = client.post(reverse("connexion"), {"username": "aline", "password": MDP})
    assert r.status_code == 200 and not r.context["user"].is_authenticated


def test_mot_de_passe_oublie_envoie_un_lien_par_e_mail(client):
    get_user_model().objects.create_user("bob", email="bob@exemple.cm", password=MDP)
    r = client.post(reverse("mot_de_passe"), {"email": "bob@exemple.cm"})
    assert r.status_code == 302 and len(mail.outbox) == 1 and "/compte/mot-de-passe/" in mail.outbox[0].body


def test_inscription_refuse_un_mot_de_passe_faible(client):
    r = inscrire(client, mdp="12345678")
    assert r.status_code == 200 and not get_user_model().objects.exists()


def test_le_piege_a_robots_ne_cree_rien(client):
    r = inscrire(client, site_web="http://spam.example")
    assert r.status_code == 302 and not get_user_model().objects.exists()


def test_inscriptions_limitees_par_adresse(client, settings):
    settings.INSCRIPTIONS_MAX_PAR_HEURE = 2
    inscrire(client, "a1")
    inscrire(client, "a2")
    r = inscrire(client, "a3")
    assert r.status_code == 429 and not get_user_model().objects.filter(username="a3").exists()


def test_connexion_et_deconnexion(client):
    get_user_model().objects.create_user("bob", password=MDP)
    r = client.post(reverse("connexion"), {"username": "bob", "password": MDP})
    assert r.status_code == 302
    assert client.get(reverse("carte")).context["user"].is_authenticated
    client.post(reverse("deconnexion"))
    assert not client.get(reverse("carte")).context["user"].is_authenticated


def test_verrouillage_apres_trop_d_echecs(client, settings):
    get_user_model().objects.create_user("bob", password=MDP)
    for _ in range(settings.CONNEXION_ECHECS_MAX):
        client.post(reverse("connexion"), {"username": "bob", "password": "faux"})
    r = client.post(reverse("connexion"), {"username": "bob", "password": MDP})
    assert r.status_code == 200 and not r.context["user"].is_authenticated
    assert "Trop de tentatives" in r.content.decode()


def test_la_progression_du_visiteur_rejoint_le_compte_a_l_inscription(client):
    gc.collect()  # un récepteur de signal tenu par référence faible disparaîtrait ici (bug vu en production)
    client.get(reverse("carte"))
    session = client.session
    session["progression"] = {"N0": {"meilleures_etoiles": 3, "tentatives": 1, "derniere_date": "2026-12-04"}}
    session.save()
    inscrire(client)
    client.get(lien_de_verification())
    r = ResultatNiveau.objects.get(utilisateur__username="aline", niveau_code="N0")
    assert r.meilleures_etoiles == 3 and r.tentatives == 1
    assert "progression" not in client.session


def test_la_connexion_fusionne_en_gardant_le_meilleur(client):
    u = get_user_model().objects.create_user("bob", password=MDP)
    ResultatNiveau.objects.create(utilisateur=u, niveau_code="N0", meilleures_etoiles=1, tentatives=2, derniere_date="2026-12-01")
    client.get(reverse("carte"))
    session = client.session
    session["progression"] = {"N0": {"meilleures_etoiles": 3, "tentatives": 1, "derniere_date": "2026-12-04"}}
    session.save()
    client.post(reverse("connexion"), {"username": "bob", "password": MDP})
    r = ResultatNiveau.objects.get(utilisateur=u, niveau_code="N0")
    assert (r.meilleures_etoiles, r.tentatives, str(r.derniere_date)) == (3, 3, "2026-12-04")


def test_le_recepteur_de_connexion_est_tenu_par_reference_forte():
    """En production (Python 3.12) le récepteur, fonction locale tenue par référence faible, avait disparu."""
    import weakref

    from django.contrib.auth.signals import user_logged_in

    entrees = [r for (cle, *_), r, *_ in user_logged_in.receivers if cle == "comptes.rattacher_progression"]
    assert len(entrees) == 1 and not isinstance(entrees[0], weakref.ReferenceType)
