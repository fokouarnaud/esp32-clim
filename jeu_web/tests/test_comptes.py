"""Comptes : inscription, connexion, verrouillage, mot de passe oublié (G17, G18) ; jouer exige un compte (G19)."""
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
    assert not client.get(reverse("accueil")).context["user"].is_authenticated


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
    assert not client.get(reverse("accueil")).context["user"].is_authenticated


def test_verrouillage_apres_trop_d_echecs(client, settings):
    get_user_model().objects.create_user("bob", password=MDP)
    for _ in range(settings.CONNEXION_ECHECS_MAX):
        client.post(reverse("connexion"), {"username": "bob", "password": "faux"})
    r = client.post(reverse("connexion"), {"username": "bob", "password": MDP})
    assert r.status_code == 200 and not r.context["user"].is_authenticated
    assert "Trop de tentatives" in r.content.decode()


# ------------------------------------------------------------------ ergonomie des formulaires de compte
def test_inscription_aides_courtes_et_champs_typés(client):
    html = client.get(reverse("inscription")).content.decode()
    assert 'type="email"' in html and 'autocomplete="email"' in html
    assert "<ul>" not in html  # plus la liste des 4 règles Django
    assert "Identifiant" in html and 'autocomplete="new-password"' in html


def test_un_champ_en_erreur_est_relie_a_son_message(client):
    html = inscrire(client, email="pas-une-adresse").content.decode()
    assert 'aria-invalid="true"' in html
    assert re.search(r'id="id_email_erreur"', html) and "id_email_erreur" in re.search(r'<input[^>]*name="email"[^>]*>', html).group(0)


def test_la_page_de_connexion_ne_repete_pas_le_bouton_connexion_de_l_en_tete(client):
    html = client.get(reverse("connexion")).content.decode()
    assert 'class="bouton" href="/compte/connexion/"' not in html
    champ_mdp = re.search(r'<div class="champ"[^>]*data-champ="password".*?</div>', html, re.S).group(0)
    assert reverse("mot_de_passe") in champ_mdp  # lien « oublié ? » à côté du mot de passe


def test_les_pages_de_compte_montrent_la_figure_de_l_armoire(client):
    for nom in ("connexion", "inscription"):
        html = client.get(reverse(nom)).content.decode()
        assert 'class="compte-visuel"' in html and 'id="etat-figure"' in html


def test_mot_de_passe_oublie_parcours_complet_par_e_mail(client):
    get_user_model().objects.create_user("bob", email="bob@exemple.cm", password=MDP)
    client.post(reverse("mot_de_passe"), {"email": "BOB@exemple.cm"})
    assert mail.outbox[-1].to == ["bob@exemple.cm"]
    lien = re.search(r"https?://\S+/compte/mot-de-passe/\S+/\S+/", mail.outbox[-1].body).group(0)
    r = client.get(lien, follow=True)  # Django redirige vers l'adresse « set-password » (jeton retiré de l'URL)
    assert r.context["validlink"]
    nouveau = "nouveau-givre-2026"
    r = client.post(r.redirect_chain[-1][0], {"new_password1": nouveau, "new_password2": nouveau})
    assert r.status_code == 302 and r["Location"] == reverse("mot_de_passe_fait")
    assert client.login(username="bob", password=nouveau) and not client.login(username="bob", password=MDP)
    client.logout()
    assert not client.get(lien, follow=True).context["validlink"]  # le lien ne sert qu'une fois


def test_mot_de_passe_oublie_ne_revele_pas_si_l_adresse_existe(client):
    r = client.post(reverse("mot_de_passe"), {"email": "inconnu@exemple.cm"})
    assert r.status_code == 302 and r["Location"] == reverse("mot_de_passe_envoye") and len(mail.outbox) == 0


def test_pages_mot_de_passe_oublie_coherentes_avec_l_inscription(client):
    html = client.get(reverse("mot_de_passe")).content.decode()
    assert "Adresse e-mail" in html and "Courriel" not in html and 'autocomplete="email"' in html
    assert reverse("connexion") in html.split('<main', 1)[1]  # retour à la connexion, pas d'impasse
    envoye = client.post(reverse("mot_de_passe"), {"email": "x@exemple.cm"}, follow=True).content.decode()
    assert "indésirables" in envoye and reverse("connexion") in envoye.split('<main', 1)[1]


def test_nouveau_mot_de_passe_aide_courte(client):
    get_user_model().objects.create_user("bob", email="bob@exemple.cm", password=MDP)
    client.post(reverse("mot_de_passe"), {"email": "bob@exemple.cm"})
    lien = re.search(r"https?://\S+/compte/mot-de-passe/\S+/\S+/", mail.outbox[-1].body).group(0)
    html = client.get(lien, follow=True).content.decode()
    assert "<ul>" not in html and "8 caractères minimum" in html and 'class="mdp' not in html.split("<main", 1)[0]


def test_le_champ_piege_n_est_pas_atteignable_au_clavier(client, db):
    """Masqué et aria-hidden : il ne doit pas non plus recevoir le focus (Tab) ni être rempli par le navigateur."""
    import re as _re
    html = client.get("/compte/inscription/").content.decode()
    champ = _re.search(r'<input[^>]*name="site_web"[^>]*>', html).group(0)
    assert 'tabindex="-1"' in champ and 'autocomplete="off"' in champ


# Les e-mails de confirmation arrivent souvent dans les courriers indésirables : prévenir l'élève (G45).

def test_l_inscription_previent_avant_l_envoi_que_le_mail_peut_etre_en_spam(client):
    html = client.get(reverse("inscription")).content.decode()
    assert 'class="avis-spam"' in html and "courriers indésirables" in html
    assert html.index('class="avis-spam"') < html.index("Créer mon compte")


def test_la_page_envoyee_explique_ou_chercher_le_mail(client):
    html = client.get(reverse("inscription_envoyee")).content.decode()
    avis = html[html.index('class="avis-spam"'):]
    assert "courriers indésirables" in avis and "Spam" in avis
    assert "Confirmez votre inscription aux Enquêtes au capillaire" in avis  # objet du message à chercher
    assert "Non-spam" in avis  # pour que le mail suivant (mot de passe oublié) arrive dans la boîte principale


def test_compte_non_active_avec_le_bon_mot_de_passe_message_clair_sans_compter_d_echec(client):
    from comptes.models import EchecConnexion
    inscrire(client)
    r = client.post(reverse("connexion"), {"username": "aline", "password": MDP})
    html = r.content.decode()
    assert not r.context["user"].is_authenticated
    assert "pas encore activé" in html and "courriers indésirables" in html
    assert not EchecConnexion.objects.exists()


def test_compte_non_active_avec_un_mauvais_mot_de_passe_ne_revele_rien(client):
    inscrire(client)
    html = client.post(reverse("connexion"), {"username": "aline", "password": "faux-mot-de-passe-1"}).content.decode()
    assert "pas encore activé" not in html


def test_le_mail_mot_de_passe_oublie_previent_aussi_du_spam(client):
    html = client.get(reverse("mot_de_passe_envoye")).content.decode()
    assert 'class="avis-spam"' in html
