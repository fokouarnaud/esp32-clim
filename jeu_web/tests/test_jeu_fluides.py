"""Jeu « Fluides, huiles et moteurs », JF2 : classer les fluides (US-H5.2) et choisir l'huile (US-H5.3).

Questions tirées de la graine (NJ4) ; réponse attendue lue dans fluides_huiles.json ou fluides.json (DoD PRD-8.10 §2) ;
une seule bonne réponse parmi les boutons, ordre tiré ; partie en base (G19)."""
import json
from pathlib import Path

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.fluides import TYPES, question_fluide, serie_fluides
from enquetes.models import PartieFluides

DONNEES = Path(__file__).resolve().parents[1] / "donnees"
REDIGE = json.loads((DONNEES / "fluides_huiles.json").read_text(encoding="utf-8"))
PROPS = json.loads((DONNEES / "fluides.json").read_text(encoding="utf-8"))
REGLES = donnees.regles()["fluides"]


def _q(g):
    return question_fluide(g, REDIGE, PROPS)


def test_meme_graine_meme_question():
    assert _q(42) == _q(42)


def test_tous_les_types_tombent():
    assert {_q(g).type for g in range(1, 400)} == set(TYPES)


@pytest.mark.parametrize("g", range(1, 300))
def test_une_seule_bonne_reponse_tracable(g):
    q = _q(g)
    f = REDIGE["fluides"][q.fluide]
    assert q.reponse in q.choix and len(set(q.choix)) == len(q.choix) >= 2
    attendu = {"categorie": f["categorie"], "type": f["type"], "statut": f["statut"], "securite": f["securite"],
               "glissement": "monte" if f["type"] == "zeotrope" else "constante"}
    if q.type == "huile":
        assert q.reponse in f["huiles"]
        assert not (set(q.choix) - {q.reponse}) & set(f["huiles"])  # aucun autre bouton n'est juste
    else:
        assert q.reponse == attendu[q.type]


def test_les_boutons_changent_de_place():
    """Appuyer toujours sur le premier bouton ne doit pas rapporter (moins de 45 %)."""
    qs = [_q(g) for g in range(1, 400)]
    assert sum(q.choix[0] == q.reponse for q in qs) / len(qs) < 0.45


def test_serie_sans_repetition():
    s = serie_fluides(7, REDIGE, PROPS, REGLES)
    assert len(s) == REGLES["nb_questions"]
    assert len({(q.type, q.fluide) for q in s}) == len(s)


def test_regle_d_huile_par_categorie():
    for cat in REDIGE["categories"]:
        assert REDIGE["regle_huile"][cat]["fr"] and REDIGE["regle_huile"][cat]["en"]


# ------------------------------------------------------------------ pages
def _connecte(client):
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.create_user("eleve_fl", email="eleve_fl@exemple.cm", password="givre-capillaire-2026")
    u.email_verifie = True
    u.save()
    client.force_login(u)
    return client


@pytest.mark.django_db
def test_partie_complete_trois_etoiles_et_bilan(client):
    client = _connecte(client)
    assert client.get(reverse("fluides")).status_code == 200
    client.post(reverse("fluides_demarrer"))
    p = PartieFluides.objects.get()
    s = serie_fluides(p.graine, REDIGE, PROPS, REGLES)
    for k, q in enumerate(s):
        page = client.get(reverse("fluides_partie", args=[p.pk])).content.decode()
        assert q.fluide in page
        client.post(reverse("fluides_partie", args=[p.pk]), {"choix": q.reponse, "rang": k})
    p.refresh_from_db()
    assert p.fin and p.bonnes == len(s) and p.etoiles == 3


@pytest.mark.django_db
def test_mauvaise_huile_explique_la_consequence(client):
    client = _connecte(client)
    client.post(reverse("fluides_demarrer"))
    p = PartieFluides.objects.get()
    p.graine = next(g for g in range(1, 500) if any(q.type == "huile" for q in serie_fluides(g, REDIGE, PROPS, REGLES)))
    p.save()
    s = serie_fluides(p.graine, REDIGE, PROPS, REGLES)
    k = next(i for i, q in enumerate(s) if q.type == "huile")
    for i in range(k):
        client.post(reverse("fluides_partie", args=[p.pk]), {"choix": s[i].reponse, "rang": i})
    faux = next(c for c in s[k].choix if c != s[k].reponse)
    html = client.post(reverse("fluides_partie", args=[p.pk]), {"choix": faux, "rang": k}, follow=True).content.decode()
    cat = REDIGE["fluides"][s[k].fluide]["categorie"]
    assert REDIGE["regle_huile"][cat]["fr"][:40].replace("'", "&#x27;") in html


@pytest.mark.django_db
def test_isolation_entre_eleves(client):
    client = _connecte(client)
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_fl", email="autre_fl@exemple.cm", password="givre-capillaire-2026")
    p = PartieFluides.objects.create(utilisateur=autre, graine=3)
    assert client.get(reverse("fluides_partie", args=[p.pk])).status_code == 404


@pytest.mark.django_db
def test_le_catalogue_ouvre_le_jeu(client):
    html = client.get(reverse("accueil")).content.decode()
    fiche = html.split('data-jeu="fluides"', 1)[1].split("</article>", 1)[0]
    assert reverse("fluides") in fiche and "En préparation" not in fiche


def test_le_rappel_ne_repete_pas_le_libelle():
    """UX sobre : « Interdit. Interdit : … » est une répétition."""
    libelles = {"interdit": ("interdit",), "transition": ("en fin de vie", "being phased out"), "actuel": ("utilisé aujourd", "in use today")}
    for f in REDIGE["fluides"].values():
        for langue in ("fr", "en"):
            assert not f["statut_texte"][langue].lower().startswith(libelles[f["statut"]] + ("banned",))


@pytest.mark.django_db
def test_titre_d_onglet_et_anglais(client):
    client = _connecte(client)
    html = client.get(reverse("fluides")).content.decode()
    assert "<title>Fluides, huiles et moteurs</title>" in html
    client.post(reverse("fluides_demarrer"))
    p = PartieFluides.objects.get()
    client.cookies["django_language"] = "en"
    page = client.get(reverse("fluides_partie", args=[p.pk])).content.decode()
    assert "<title>Refrigerants, oils and motors</title>" in page
