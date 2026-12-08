"""US-H4.2 (PRD-8.9, P-19) : jeu « P/T éclair », distinct du jeu capillaire, sur tous les fluides de tables_fluides.h.

- Une partie = `pt.nb_questions` questions tirées d'une graine (NJ4) : pression relative → Tsat, ou Tsat → pression,
  au point de rosée (BP) ou de bulle (HP). Valeurs et distracteurs = nœuds de la table du firmware (NJ13).
- Étoiles selon les bonnes réponses (`pt.etoiles`) ; parties en SQLite (G19), meilleur score sur l'accueil."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.pt import etoiles_pt, question_pt, serie_pt
from enquetes.models import PartiePT

from .test_vues import _connecte

REGLES = {"nb_questions": 10, "nb_choix": 4, "ecart_noeuds": 1, "etoiles": [5, 7, 9],
          "plage_c": {"rosee": [-45, 10], "bulle": [20, 60]}}


def _q(g):
    return question_pt(g, donnees.catalogue(), REGLES)


def test_meme_graine_meme_question_et_tous_les_cas_sortent():
    assert _q(7) == _q(7)
    qs = [_q(g) for g in range(1, 400)]
    assert {q.sens for q in qs} == {"p_vers_t", "t_vers_p"}
    assert {q.cote for q in qs} == {"rosee", "bulle"}
    assert {q.fluide for q in qs} == set(donnees.catalogue()["fluides_pt"])


@pytest.mark.parametrize("g", range(1, 300))
def test_reponse_tiree_de_la_table_et_choix_distincts(g):
    q = _q(g)
    table = donnees.catalogue()["fluides_pt"][q.fluide]
    col = table["rosee_abs_bar" if q.cote == "rosee" else "bulle_abs_bar"]
    t = table["t_min_c"] + table["pas_c"] * q.noeud
    p_rel = col[q.noeud] - table["p_atm_bar"]
    assert p_rel > 0.05  # lisible au manomètre (bar relatif)
    bas, haut = REGLES["plage_c"][q.cote]  # terrain : rosée = évaporation (BP), bulle = condensation (HP)
    assert bas <= t <= haut
    if q.sens == "p_vers_t":
        assert q.reponse == str(round(t)) and q.donnee == round(p_rel, 2)
    else:
        assert q.reponse == f"{p_rel:.2f}" and q.donnee == round(t)
    assert len(q.choix) == len(set(q.choix)) == REGLES["nb_choix"] and q.reponse in q.choix


@pytest.mark.parametrize("g", range(1, 60))
def test_une_partie_ne_pose_jamais_deux_fois_le_meme_point(g):
    serie = serie_pt(g, donnees.catalogue(), REGLES)
    assert len(serie) == REGLES["nb_questions"] == len({(q.fluide, q.cote, q.noeud) for q in serie})
    assert serie == serie_pt(g, donnees.catalogue(), REGLES)


def test_etoiles_selon_le_score():
    assert [etoiles_pt(n, REGLES) for n in (0, 4, 5, 7, 9, 10)] == [0, 0, 1, 2, 3, 3]


def test_les_reglages_viennent_de_regles_jeu():
    assert donnees.regles()["pt"] == REGLES


# ------------------------------------------------------------------ vues
def _partie(client):
    r = client.post(reverse("pt_demarrer"))
    assert r.status_code == 302
    return PartiePT.objects.latest("debut")


@pytest.mark.django_db
def test_une_partie_complete_puis_le_bilan(client):
    client = _connecte(client)
    p = _partie(client)
    for k in range(REGLES["nb_questions"]):
        q = serie_pt(p.graine, donnees.catalogue(), REGLES)[k]
        client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse if k < 8 else "faux"})
    p.refresh_from_db()
    assert p.fin is not None and p.bonnes == 8 and p.etoiles == 2
    html = client.get(reverse("pt_partie", args=[p.pk])).content.decode()
    assert 'data-bonnes="8"' in html and "8 / 10" in html


@pytest.mark.django_db
def test_on_ne_repond_pas_deux_fois_a_la_meme_question(client):
    client = _connecte(client)
    p = _partie(client)
    q = serie_pt(p.graine, donnees.catalogue(), REGLES)[0]
    client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse, "rang": 0})
    client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse, "rang": 0})  # double appui
    p.refresh_from_db()
    assert len(p.reponses) == 1


@pytest.mark.django_db
def test_la_partie_d_un_autre_eleve_est_introuvable(client):
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_eleve_pt", email="autre_eleve_pt@exemple.cm", password="givre-capillaire-2026")
    p = PartiePT.objects.create(utilisateur=autre, graine=5)
    client = _connecte(client)
    assert client.get(reverse("pt_partie", args=[p.pk])).status_code == 404


@pytest.mark.django_db
def test_l_accueil_presente_le_jeu_pt_et_le_meilleur_score(client):
    client = _connecte(client)
    html = client.get(reverse("accueil")).content.decode()
    assert 'data-jeu="pt"' in html and reverse("pt") in html
    p = _partie(client)
    for k in range(REGLES["nb_questions"]):
        q = serie_pt(p.graine, donnees.catalogue(), REGLES)[k]
        client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse})
    assert "10 / 10" in client.get(reverse("pt")).content.decode()


# ------------------------------------------------------------------ UX (critique du 08/12/2026)
def _graine_de_sens(sens):
    return next(g for g in range(1, 500) if _q(g).sens == sens)


@pytest.mark.django_db
def test_question_pression_montre_un_manometre_sans_echelle_de_temperature(client):
    client = _connecte(client)
    g = _graine_de_sens("p_vers_t")
    p = _partie(client)
    p.graine = g
    p.save()
    html = client.get(reverse("pt_partie", args=[p.pk])).content.decode()
    q = serie_pt(g, donnees.catalogue(), REGLES)[0]
    assert 'data-instrument="manometre_' in html  # le manomètre lu, comme sur le terrain
    assert "instr-chiffre-t" not in html and "à titre indicatif" not in html  # l'échelle °C donnerait la réponse
    assert f'data-fluide="{q.fluide}"' in html


@pytest.mark.django_db
def test_les_choix_sont_rangés_dans_l_ordre_croissant_avec_un_vrai_signe_moins(client):
    client = _connecte(client)
    p = _partie(client)
    g = next(g for g in range(1, 500) if _q(g).sens == "p_vers_t" and min(float(c) for c in _q(g).choix) < 0)
    p.graine = g
    p.save()
    html = client.get(reverse("pt_partie", args=[p.pk])).content.decode()
    import re
    valeurs = re.findall(r'name="choix" value="([^"]+)"', html)
    assert valeurs == sorted(valeurs, key=float)  # on cherche un nombre sur une échelle : ordre croissant
    libelles = re.findall(r'name="choix" value="[^"]+">([^<]+)</button>', html)
    assert any(l.startswith("−") for l in libelles) and not any("-" in l for l in libelles)


@pytest.mark.django_db
def test_progression_retour_et_bilan_des_erreurs(client):
    client = _connecte(client)
    p = _partie(client)
    q0 = serie_pt(p.graine, donnees.catalogue(), REGLES)[0]
    faux = next(c for c in q0.choix if c != q0.reponse)
    client.post(reverse("pt_partie", args=[p.pk]), {"choix": faux, "rang": 0})
    html = client.get(reverse("pt_partie", args=[p.pk])).content.decode()
    assert html.count('data-etat="faux"') == 1 and html.count('data-etat="courant"') == 1
    assert html.count('data-etat="a-venir"') == REGLES["nb_questions"] - 2
    retour = html.split('class="pt-retour', 1)[1].split("</div>", 1)[0]
    assert q0.fluide in retour  # le retour rappelle la question à laquelle il répond
    for k in range(1, REGLES["nb_questions"]):
        q = serie_pt(p.graine, donnees.catalogue(), REGLES)[k]
        client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse, "rang": k})
    html = client.get(reverse("pt_partie", args=[p.pk])).content.decode()
    revoir = html.split('class="pt-revoir', 1)[1].split("</ul>", 1)[0]
    assert revoir.count("<li") == 1 and q0.fluide in revoir


@pytest.mark.django_db
def test_la_fiche_du_catalogue_montre_un_manometre(client):
    client = _connecte(client)
    html = client.get(reverse("accueil")).content.decode()
    fiche = html.split('data-jeu="pt"', 1)[1].split("</article>", 1)[0]
    assert 'data-instrument="manometre_' in fiche
