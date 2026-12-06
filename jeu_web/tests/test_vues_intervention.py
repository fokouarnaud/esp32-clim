"""Vues de l'intervention (US-H3.11, US-H3.12) et bandeau « contenu en cours de validation » (US-H3.9)."""
import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from enquetes import donnees
from enquetes.logique.intervention import procedure
from enquetes.models import Intervention, Manche

pytestmark = pytest.mark.django_db
BANDEAU = "Contenu pédagogique en cours de validation par l'encadreur."


def _eleve(client, nom="eleve"):
    u = get_user_model().objects.create_user(nom, email=f"{nom}@exemple.cm", password="givre-capillaire-2026")
    client.force_login(u)
    return u


def _manche_finie(u, niveau="N6", defaut="F6"):
    return Manche.objects.create(utilisateur=u, niveau_code=niveau, graine=3, defaut_choisi=defaut,
                                 action_choisie="x", etoiles=3, fin=timezone.now(), duree_s=60)


def _proc(code):
    return procedure(code, donnees.catalogue(), donnees.interventions())


@pytest.fixture
def eleve(client):
    return _eleve(client)


# ------------------------------------------------------------------ US-H3.9 : bandeau de validation
def test_le_resultat_signale_le_contenu_non_valide(client, eleve):
    m = _manche_finie(eleve)
    assert BANDEAU in client.get(reverse("resultat", args=[m.pk])).content.decode()


def test_le_bandeau_disparait_quand_tout_est_valide(client, eleve, monkeypatch):
    from enquetes import presentation
    monkeypatch.setattr(presentation, "contenu_a_valider", lambda: False)
    m = _manche_finie(eleve)
    assert BANDEAU not in client.get(reverse("resultat", args=[m.pk])).content.decode()


def test_le_contenu_reste_a_valider_tant_qu_un_fichier_n_est_pas_valide():
    from enquetes.presentation import contenu_a_valider
    assert donnees.interventions()["valide_encadreur"] is False
    assert contenu_a_valider() is True


# ------------------------------------------------------------------ US-H3.11 : démarrer depuis le résultat
def test_le_resultat_propose_d_intervenir_apres_un_bon_diagnostic(client, eleve):
    m = _manche_finie(eleve)
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert reverse("intervenir", args=[m.pk]) in html
    for d in ("guidee", "aidee", "autonome"):
        assert f'value="{d}"' in html


def test_pas_d_intervention_proposee_apres_un_mauvais_diagnostic(client, eleve):
    m = _manche_finie(eleve, defaut="F1")
    assert reverse("intervenir", args=[m.pk]) not in client.get(reverse("resultat", args=[m.pk])).content.decode()


def test_intervenir_cree_l_intervention_et_ouvre_sa_page(client, eleve):
    m = _manche_finie(eleve)
    r = client.post(reverse("intervenir", args=[m.pk]), {"difficulte": "guidee"})
    i = Intervention.objects.get(manche=m)
    assert r.status_code == 302 and r["Location"] == reverse("intervention", args=[i.pk])
    assert i.difficulte == "guidee"


def test_intervenir_sur_un_mauvais_diagnostic_est_refuse(client, eleve):
    m = _manche_finie(eleve, defaut="F1")
    assert client.post(reverse("intervenir", args=[m.pk]), {"difficulte": "autonome"}).status_code == 400


# ------------------------------------------------------------------ page et gestes
def _demarrer(client, u, difficulte="autonome"):
    m = _manche_finie(u)
    client.post(reverse("intervenir", args=[m.pk]), {"difficulte": difficulte})
    return Intervention.objects.get(manche=m)


def test_la_page_propose_tous_les_gestes_sans_reveler_leur_ordre(client, eleve):
    i = _demarrer(client, eleve)
    html = client.get(reverse("intervention", args=[i.pk])).content.decode()
    p = _proc("F6")
    positions = [html.index(f'value="{g.code}"') for g in p]
    assert positions != sorted(positions)  # ordre mélangé (graine de la manche), même ordre à chaque affichage
    encore = client.get(reverse("intervention", args=[i.pk])).content.decode()
    assert [encore.index(f'value="{g.code}"') for g in p] == positions
    assert BANDEAU in html


def test_un_geste_hors_ordre_est_refuse_et_explique(client, eleve):
    i = _demarrer(client, eleve)
    p = _proc("F6")
    r = client.post(reverse("geste", args=[i.pk]), {"geste": p[-1].code}, follow=True)
    html = r.content.decode()
    assert p[-1].explication_erreur.replace("'", "&#x27;") in html
    assert i.gestes.get().accepte is False


CONTROLE = donnees.regles()["intervention"]["controle"]


def _reparer(client, i):
    r = None
    for g in _proc("F6"):
        r = client.post(reverse("geste", args=[i.pk]), {"geste": g.code}, follow=True)
    return r.content.decode()


def _mesurer_tout(client, i):
    r = None
    for g in CONTROLE:
        r = client.post(reverse("controle_mesure", args=[i.pk]), {"grandeur": g}, follow=True)
    return r.content.decode()


def test_la_procedure_finie_ouvre_la_tournee_de_controle(client, eleve):
    i = _demarrer(client, eleve)
    html = _reparer(client, i)
    assert "Tournée de contrôle" in html and "Intervention terminée" not in html
    for g in CONTROLE:
        assert f'name="grandeur" value="{g}"' in html


def test_une_mesure_de_controle_affiche_la_valeur_et_la_fiche_de_mise_en_service(client, eleve):
    i = _demarrer(client, eleve)
    _reparer(client, i)
    html = client.post(reverse("controle_mesure", args=[i.pk]), {"grandeur": "SH"}, follow=True).content.decode()
    assert 'data-mesure="SH"' in html and "Mise en service" in html


def test_conclure_juste_affiche_les_etoiles_et_la_remise_en_service(client, eleve):
    i = _demarrer(client, eleve)
    _reparer(client, i)
    _mesurer_tout(client, i)
    r = client.post(reverse("controle_conclure", args=[i.pk]), {f"jugement_{g}": "N" for g in CONTROLE}, follow=True)
    html = r.content.decode()
    assert "Intervention terminée" in html and "Remise en service réussie" in html
    assert 'aria-label="3 étoiles sur 3"' in html


def test_conclure_sans_tout_mesurer_est_refuse_et_explique(client, eleve):
    i = _demarrer(client, eleve)
    _reparer(client, i)
    r = client.post(reverse("controle_conclure", args=[i.pk]), {f"jugement_{g}": "N" for g in CONTROLE}, follow=True)
    html = r.content.decode()
    assert "Mesurez d&#x27;abord" in html or "Mesurez d'abord" in html
    assert "Intervention terminée" not in html


def test_une_mesure_hors_de_la_tournee_est_refusee(client, eleve):
    i = _demarrer(client, eleve)
    _reparer(client, i)
    assert client.post(reverse("controle_mesure", args=[i.pk]), {"grandeur": "U_SEC"}).status_code == 400


# ------------------------------------------------------------------ gestes sur la figure
def test_la_page_montre_la_figure_et_range_les_gestes_par_organe(client, eleve):
    i = _demarrer(client, eleve)
    r = client.get(reverse("intervention", args=[i.pk]))
    html = r.content.decode()
    assert "data-figure" in html and 'data-intervention' in html
    for organe in ("MANIFOLD", "FDS", "CAP"):
        assert f'id="gestes-{organe}"' in html
    from enquetes.logique.etat_figure import etat_figure
    assert r.context["figure"]["donnees"]["etat"] == etat_figure("F6")


def test_la_figure_redevient_saine_quand_la_procedure_est_finie(client, eleve):
    i = _demarrer(client, eleve)
    _reparer(client, i)
    from enquetes.logique.etat_figure import etat_figure
    r = client.get(reverse("intervention", args=[i.pk]))
    assert r.context["figure"]["donnees"]["etat"] == etat_figure("NORMAL")


def test_en_guide_la_consigne_du_prochain_geste_est_affichee(client, eleve):
    i = _demarrer(client, eleve, "guidee")
    html = client.get(reverse("intervention", args=[i.pk])).content.decode()
    assert "Prochain geste" in html


def test_un_geste_inconnu_est_refuse(client, eleve):
    i = _demarrer(client, eleve)
    assert client.post(reverse("geste", args=[i.pk]), {"geste": ""}).status_code == 400


def test_une_intervention_n_est_visible_que_par_son_eleve(client, eleve):
    i = _demarrer(client, eleve)
    autre = Client()
    _eleve(autre, "autre")
    assert autre.get(reverse("intervention", args=[i.pk])).status_code == 404
    assert autre.post(reverse("geste", args=[i.pk]), {"geste": "CONSIGNER"}).status_code == 404


def test_l_intervention_existe_en_anglais(client, eleve):
    i = _demarrer(client, eleve)
    from django.utils import translation
    client.cookies["django_language"] = "en"
    with translation.override("fr"):  # la requête active l'anglais : ne pas le laisser fuir vers les tests suivants
        html = client.get(reverse("intervention", args=[i.pk]), HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert "Recover the remaining refrigerant" in html and "Replace the filter drier" in html
    assert "Raccorder le manifold" not in html and "Récupérer le fluide" not in html
