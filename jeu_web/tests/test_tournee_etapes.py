"""US-H3.15 (PRD-8.9) : la tournée se joue en étapes, une par écran, avec un retour à chaque étape.

Ordre du terrain (G30) : regarder → toucher → mesurer → calculer → comparer (N1–N10) → conclure.
- CA1 : une étape à la fois ; barre d'avancement ; à la validation, retour « juste » / « à revoir » point par point,
  avec la méthode, **sans valeur attendue** (elle soufflerait les étapes suivantes et le diagnostic).
- CA2 : même note sur les compétences (G24) que l'ancien formulaire unique ; mêmes noms de champs ; une étape
  validée est verrouillée.
"""
import re

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.models import Manche
from enquetes.services import enquete, etapes_tournee

from .test_vues import _connecte, jouer

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(client):
    return _connecte(client)


def _page(client, m):
    return client.get(reverse("manche", args=[m.pk])).content.decode()


def _etape(client, m, nom, champs=None, hx=True):
    entetes = {"HTTP_HX_REQUEST": "true"} if hx else {}
    return client.post(reverse("etape", args=[m.pk]), {"etape": nom, **(champs or {})}, **entetes)


def _champs(html, prefixe):
    return sorted(set(re.findall(rf'name="({prefixe}[A-Z_]+)"', html)))


def test_les_etapes_suivent_l_ordre_du_terrain():
    assert etapes_tournee("N0") == ["regarder", "toucher", "mesurer", "calculer", "conclure"]
    assert etapes_tournee("N1") == ["regarder", "toucher", "mesurer", "calculer", "comparer", "conclure"]


def test_la_manche_ne_montre_que_la_premiere_etape(client):
    m = jouer(client, "N1")
    html = _page(client, m)
    assert 'data-etape="regarder"' in html and "Étape 1 sur 6" in html
    assert _champs(html, "regarder_") and not _champs(html, "toucher_")
    assert 'name="tsat_evap"' not in html and 'name="defaut"' not in html


def test_valider_une_etape_enregistre_verrouille_et_passe_a_la_suivante(client):
    m = jouer(client, "N1")
    champs = {n: "x" for n in _champs(_page(client, m), "regarder_")}
    r = _etape(client, m, "regarder", champs)
    html = r.content.decode()
    assert r.status_code == 200 and 'data-etape="toucher"' in html and "Étape 2 sur 6" in html
    assert 'data-retour="regarder"' in html and ("À revoir" in html or "Juste" in html)
    m.refresh_from_db()
    assert all(m.calculs["saisies"][n] == "x" for n in champs)
    # verrouillée : la renvoyer ne change rien, et sauter une étape est refusé
    _etape(client, m, "regarder", {n: "autre" for n in champs})
    m.refresh_from_db()
    assert all(m.calculs["saisies"][n] == "x" for n in champs)
    assert _etape(client, m, "calculer", {"tsat_evap": "1"}).status_code == 400


def test_sans_htmx_l_etape_renvoie_vers_la_page_de_la_manche(client):
    m = jouer(client, "N0")
    r = _etape(client, m, "regarder", {n: "x" for n in _champs(_page(client, m), "regarder_")}, hx=False)
    assert r.status_code == 302 and r["Location"] == reverse("manche", args=[m.pk])
    assert 'data-etape="toucher"' in _page(client, m)


def test_le_retour_d_etape_ne_donne_aucune_valeur_attendue(client):
    """Faux exprès : le retour dit « à revoir » et donne la méthode, jamais la bonne valeur."""
    m = jouer(client, "N1")
    _etape(client, m, "regarder", {n: "x" for n in _champs(_page(client, m), "regarder_")})
    _etape(client, m, "toucher", {n: "x" for n in _champs(_page(client, m), "toucher_")})
    _etape(client, m, "mesurer")
    html = _etape(client, m, "calculer", {"tsat_evap": "99", "tsat_cond": "99", "sh": "99", "sc": "99"}).content.decode()
    retour = re.search(r'<section class="etape-retour".*?</section>', html, re.S).group(0)
    assert "À revoir" in retour
    e = enquete(m)
    for q in ("BP", "HP", "SH", "SC"):  # valeurs de la série, formatées comme à l'écran
        assert f"{e.tiree.grandeurs[q]:.1f}".replace(".", ",") not in retour
    assert "attendu" not in retour.lower()
    assert "élevé" not in retour and "faible" not in retour  # pas de tendance avant l'étape « comparer »


def _jouer_en_etapes(client, m, reponses: dict):
    for nom in etapes_tournee(m.niveau_code)[:-1]:
        champs = {k: v for k, v in reponses.items() if k.startswith(nom[:4]) or (nom == "calculer" and k in ("tsat_evap", "tsat_cond", "sh", "sc"))}
        assert _etape(client, m, nom, champs).status_code == 200, nom
    return client.post(reverse("reponse", args=[m.pk]), {"defaut": reponses["defaut"], "action": reponses["action"]})


def test_la_note_est_la_meme_qu_avec_le_formulaire_unique(client):
    """CA2 : mêmes réponses, même graine → mêmes étoiles, que la tournée soit jouée en étapes ou d'un seul envoi."""
    m1 = jouer(client, "N1")
    m2 = Manche.objects.create(niveau_code="N1", graine=m1.graine, utilisateur=m1.utilisateur)
    e = enquete(m1)
    cas = e.tiree.diagnostic_attendu
    reponses = {"defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0] if cas != "NORMAL" else "aucune",
                "tsat_evap": f"{e.tiree.grandeurs['BP']:.1f}", "tsat_cond": f"{e.tiree.grandeurs['HP']:.1f}",
                "sh": f"{e.tiree.grandeurs['SH']:.1f}", "sc": f"{e.tiree.grandeurs['SC']:.1f}"}
    html = _page(client, m1)
    for n in _champs(html, "regarder_"):
        reponses[n] = "x"
    _jouer_en_etapes(client, m1, {**reponses, **{n: "chaud" for n in _champ_toucher(client, m1)}})
    client.post(reverse("reponse", args=[m2.pk]), {**reponses, **{n: "chaud" for n in _champ_toucher(client, m1)}})
    m1.refresh_from_db(); m2.refresh_from_db()
    assert m1.fin and m2.fin and m1.etoiles == m2.etoiles
    assert m1.calculs["saisies"] == m2.calculs["saisies"]


def _champ_toucher(client, m):
    from enquetes.presentation import atelier
    return [t["nom"] for t in atelier(enquete(m))["toucher"]]


def test_les_paires_et_l_examen_gardent_un_seul_formulaire(client):
    m = jouer(client, "P1")
    html = _page(client, m)
    assert "data-etape" not in html and 'name="defaut"' in html


def test_comparer_met_la_valeur_saine_dans_chaque_question(client):
    """CA3 (≤ 2 écrans à 360 px) : la fiche de mise en service n'est plus un tableau à part ; chaque grandeur à comparer
    porte sa valeur saine et son écart toléré, à côté des trois choix ↑ / = / ↓."""
    from enquetes.services import grandeurs_a_comparer, mise_en_service
    from tests.aide_tournee import pages_tournee
    m = jouer(client, "N3")
    html = pages_tournee(client, m, jusqu_a="comparer")["comparer"]
    assert 'class="mise-en-service-table"' not in html
    from enquetes.presentation import atelier
    questions = {c["nom"]: c for c in atelier(enquete(m))["comparer"]}
    assert set(questions) == {f"comparer_{g}" for g in grandeurs_a_comparer(m)} and mise_en_service(m)
    for nom, q in questions.items():
        bloc = re.search(rf'<fieldset class="choix-organe choix-comparer">\s*<legend[^>]*>((?:(?!</legend>).)*)</legend>\s*<div class="choix-options"><label class="bascule"><input type="radio" name="{nom}"', html, re.S)
        assert bloc, nom
        assert q["sain"] in bloc.group(1) and q["ecart"] in bloc.group(1), nom
