"""Revue UX du 08/12/2026 (demande de l'utilisateur) : une page claire, efficace, peu fatigante.

- Aucun terme interne à l'écran : « firmware », « matrice », « moteur » (du diagnostic), « CF-DDF » (le jeu parle
  d'un écran de surveillance de l'armoire). Le français et l'anglais sont contrôlés.
- Pas de répétition au résultat d'une tournée : les tendances se corrigent une fois (« Comparer à la mise en
  service »), sans grille en double ; le cycle et le tableau des symptômes se déplient à la demande ; la règle
  « un relevé ne compte que si… » n'est dite qu'une fois ; les sources des repères sont regroupées.
La notation ne change pas : seuls les textes et la mise en page bougent."""
import html as html_lib
import re

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.services import enquete

from .aide_tournee import pages_tournee
from .test_vues import _connecte, jouer

pytestmark = pytest.mark.django_db
INTERNES = re.compile(r"firmware|matrice|moteur DDF|codage du moteur|CF.?DDF|state of the art|état de l'art|P-07", re.I)


def _visible(page: str) -> str:
    t = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page, flags=re.S)
    t = re.sub(r'\svalue="[^"]*"', " ", t)
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", t))


def _tournee_jouee(client, code="N1"):
    m = jouer(client, code)
    pages = pages_tournee(client, m)
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0]})
    return m, pages, client.get(reverse("resultat", args=[m.pk])).content.decode()


@pytest.fixture
def client(client):
    return _connecte(client)


@pytest.mark.parametrize("code", ["N1", "N10"])
def test_aucun_terme_interne_dans_la_tournee_et_son_resultat(client, code):
    m, pages, resultat = _tournee_jouee(client, code)
    for nom, page in {**pages, "resultat": resultat}.items():
        assert not INTERNES.findall(_visible(page)), (code, nom, INTERNES.findall(_visible(page)))


def test_aucun_terme_interne_dans_une_paire_et_une_question_eclair(client):
    m = jouer(client, "P1")
    pages = [client.get(reverse("manche", args=[m.pk])).content.decode()]
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "F1", "action": "x", "grille_SH": "H"})
    pages.append(client.get(reverse("resultat", args=[m.pk])).content.decode())
    from .test_questions_eclair import _q
    for g in range(1, 30):
        url = reverse("eclair_question", args=[g])
        client.get(url)
        pages.append(client.post(url, {"choix": _q(g).choix[0]}, HTTP_HX_REQUEST="true").content.decode())
    trouves = sorted({t for p in pages for t in INTERNES.findall(_visible(p))})
    assert trouves == []


def test_le_resultat_d_une_tournee_ne_repete_pas_les_tendances(client):
    _, _, resultat = _tournee_jouee(client)
    assert 'class="grille-symptomes"' not in resultat  # la ligne « Comparer » suffit en tournée
    assert resultat.count("Un relevé ne compte que si") <= 1
    cycle = re.search(r'<details class="cycle".*?</details>', resultat, re.S)
    assert cycle, "le cycle se déplie à la demande"
    assert re.search(r'<details class="[^"]*fiche-symptomes[^"]*".*?<table class="symptomes"', resultat, re.S)


def test_les_reperes_sont_courts_et_leurs_sources_regroupees(client):
    _, _, resultat = _tournee_jouee(client)
    bloc = re.search(r'<section class="reperes".*?</section>', resultat, re.S).group(0)
    assert bloc.count("Source") <= 1 and "<details" in bloc
    assert "valider par l" not in bloc  # le bandeau du pied de page le dit déjà
    texte = _visible(re.sub(r"<details\b.*?</details>", " ", bloc, flags=re.S))  # sources repliées
    assert len(texte.split()) < 100, " ".join(texte.split())  # 265 mots avant la revue


def test_le_titre_du_resultat_n_a_qu_un_deux_points(client):
    _, _, resultat = _tournee_jouee(client)
    titre = html_lib.unescape(re.search(r'<h1 id="titre-resultat">(.*?)</h1>', resultat, re.S).group(1)).strip()
    assert titre.count(":") == 1, titre


def test_la_page_de_resultat_d_une_tournee_reste_courte(client):
    _, _, resultat = _tournee_jouee(client)
    replie = re.sub(r"<details\b.*?</details>", " ", resultat, flags=re.S)  # ce qui est replié ne fatigue pas
    mots = len(_visible(re.search(r"<main\b.*?</main>", replie, re.S).group(0)).split())
    assert mots < 800, mots


def test_le_releve_de_l_ecran_de_surveillance_ne_montre_pas_de_code_interne(client):
    """Défaut relevé le 09/12/2026 : le relevé de l'écran affichait le code « CFDDF » à côté de son libellé."""
    m = jouer(client, "N10")
    client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "CFDDF"}, HTTP_HX_REQUEST="true")
    page = client.get(reverse("manche", args=[m.pk]) + "?onglet=mesure").content.decode()
    assert "Écran de surveillance" in _visible(page)
    assert not INTERNES.findall(_visible(page)), INTERNES.findall(_visible(page))
