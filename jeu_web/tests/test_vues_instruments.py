"""US-H3.13 : les relevés de la tournée se lisent sur des instruments dessinés (manifold, pinces, multimètre).

CA1 : appareils génériques, sans marque. CA2 : valeur affichée = valeur du relevé (même arrondi, même unité), texte
gardé pour les lecteurs d'écran. CA3 : manomètres en bar relatif, double échelle de température « à titre indicatif »."""
import re

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import translation

from enquetes import donnees
from enquetes.logique.instruments import angle_aiguille
from enquetes.models import Manche, ResultatNiveau
from enquetes.services import enquete

HTMX = {"HTTP_HX_REQUEST": "true"}
pytestmark = pytest.mark.django_db


@pytest.fixture
def eleve(client):
    u = get_user_model().objects.create_user("instruments", email="instr@exemple.cm", password="manifold-pince-2026")
    ResultatNiveau.objects.create(utilisateur=u, niveau_code="N0", meilleures_etoiles=3, tentatives=1,
                                  derniere_date="2026-12-06")
    client.force_login(u)
    return u


def _n1(client):
    assert client.post(reverse("jouer", args=["N1"])).status_code == 302
    return Manche.objects.latest("debut")


def _mesurer(client, m, cible):
    return client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": cible}, **HTMX).content.decode()


def _instrument(html, type_):
    m = re.search(rf'<svg[^>]*data-instrument="{type_}".*?</svg>', html, re.S)
    assert m, f"instrument {type_} absent"
    return m.group(0)


def _fr(x, d):
    return f"{x:.{d}f}".replace(".", ",")


def test_la_bp_se_lit_sur_le_manometre_bleu_du_manifold(client, eleve):
    m = _n1(client)
    v = enquete(m).tiree.voies["P_BP"]
    svg = _instrument(_mesurer(client, m, "P_BP"), "manometre_bp")
    i = donnees.regles()["instruments"]
    attendu = angle_aiguille(v, i["manometre_bp"]["min_bar"], i["manometre_bp"]["max_bar"], i["balayage_deg"])
    assert f'data-angle="{attendu:.1f}"' in svg
    assert 'role="img"' in svg and f"{_fr(v, 2)} bar relatif" in svg  # texte gardé pour les lecteurs d'écran
    assert 'data-cote="rosee"' in svg and "R404A" in svg and "à titre indicatif" in svg


def test_la_hp_se_lit_sur_le_manometre_rouge_echelle_de_bulle(client, eleve):
    m = _n1(client)
    svg = _instrument(_mesurer(client, m, "P_HP"), "manometre_hp")
    assert 'data-cote="bulle"' in svg and "bar" in svg


@pytest.mark.parametrize("voie,type_,dec,unite", [
    ("I_CMP", "pince_amperemetrique", 2, "A"), ("T_ASP", "pince_thermo", 1, "°C"),
    ("T_AMB", "thermometre", 1, "°C"), ("U_SEC", "multimetre", 0, "V"),
])
def test_l_afficheur_montre_le_releve_au_meme_arrondi_et_a_la_meme_unite(client, eleve, voie, type_, dec, unite):
    m = _n1(client)
    v = enquete(m).tiree.voies[voie]
    html = _mesurer(client, m, voie)
    svg = _instrument(html, type_)
    lcd = re.search(r'class="instr-lcd"[^>]*>([^<]*)<', svg).group(1)
    assert lcd == _fr(v, dec)
    assert re.search(r'class="instr-unite"[^>]*>([^<]*)<', svg).group(1) == unite
    assert f"{_fr(v, dec)} {unite}" in html  # le relevé en texte reste dans le journal


def test_l_ecran_du_cfddf_n_est_pas_un_instrument(client, eleve):
    m = _n1(client)
    assert "data-instrument" not in _mesurer(client, m, "CFDDF")


def test_aucune_marque_sur_les_instruments(client, eleve):
    m = _n1(client)
    for voie in ("P_BP", "P_HP", "T_ASP", "T_ACO", "I_CMP", "U_SEC"):
        _mesurer(client, m, voie)
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert html.count("data-instrument=") >= 6
    for marque in ("Testo", "Fluke", "Refco", "Fieldpiece", "Yellow Jacket", "FrigoBase", "Kotza"):
        assert marque not in html


def test_les_instruments_parlent_anglais(client, eleve):
    m = _n1(client)
    client.cookies["django_language"] = "en"
    with translation.override("fr"):
        svg = _instrument(_mesurer(client, m, "P_BP"), "manometre_bp")
    assert "for reference only" in svg and "bar gauge" in svg


@pytest.mark.parametrize("voie", ["P_BP", "P_HP"])
def test_les_chiffres_de_temperature_ne_se_chevauchent_pas(voie):
    from enquetes.dessin_instruments import ECART_CHIFFRES_T, instrument
    from enquetes.logique.instruments import regle_instrument
    c = instrument(voie, "x", "x", 1.0, 2, "bar")["cadran"]
    regle = regle_instrument(voie, donnees.regles()["instruments"], donnees.catalogue()["fluides_pt"])
    assert len(c["temperatures"]) == len(regle["temperature"])  # chaque repère garde son trait
    ecrits = [t["angle"] for t, d in zip(regle["temperature"], c["temperatures"]) if d["texte"]]
    assert len(ecrits) >= 4 and all(b - a >= ECART_CHIFFRES_T for a, b in zip(ecrits, ecrits[1:]))
