"""US-H5.9 (G41) : banc de sélection du compresseur. Points de fonctionnement calculés hors ligne par CoolProp
(selection.json) ; la page ne fait que lire et juger. Seuil HP = sûreté du firmware (catalogue.json)."""
import json
from pathlib import Path

import pytest

from enquetes import donnees
from enquetes.logique.selection import CONSEQUENCES, Choix, consequences, point_de

DONNEES = Path(__file__).resolve().parents[1] / "donnees"
BANC = json.loads((DONNEES / "banc_selection.json").read_text(encoding="utf-8"))
SEL = json.loads((DONNEES / "selection.json").read_text(encoding="utf-8"))
ORIGINE = Choix(**BANC["origine"])


def _c(**k):
    return consequences(Choix(**{**BANC["origine"], **k}), BANC, SEL, donnees.fluides_huiles(), donnees.catalogue())


def test_chaque_combinaison_a_son_point():
    attendus = {(f, pl, cv) for f in BANC["fluides"] for pl in BANC["plages"] for cv in BANC["puissances_cv"]}
    assert {(p["fluide"], p["plage"], p["cv"]) for p in SEL["points"]} == attendus
    assert SEL["source"].startswith("CoolProp")


def test_le_groupe_d_origine_n_a_aucune_consequence():
    assert _c() == []
    p = point_de(ORIGINE, SEL)
    assert p["t_armoire_c"] == BANC["armoire"]["t_consigne_c"] and p["dans_plage"]


def test_trop_petit_l_armoire_ne_descend_pas():
    assert "trop_petit" in [c.code for c in _c(cv="1/4")]


def test_trop_gros_cycles_courts_et_hp_coupee():
    codes = [c.code for c in _c(cv="1")]
    assert "trop_gros" in codes and "hp_coupure" in codes and "condenseur" in codes and "capillaire" in codes


def test_plage_hbp_en_froid_negatif():
    assert "hors_plage" in [c.code for c in _c(plage="HBP")]


def test_huile_minerale_avec_un_hfc():
    assert "huile" in [c.code for c in _c(huile="MIN")]
    assert "huile" not in [c.code for c in _c(fluide="R290", huile="MIN")]


def test_r134a_bp_sous_vide():
    assert "bp_vide" in [c.code for c in _c(fluide="R134a")]


def test_retour_d_huile_lu_dans_le_tableau():
    p = point_de(Choix(**{**BANC["origine"], "cv": "1/4"}), SEL)
    codes = [c.code for c in _c(cv="1/4")]
    assert ("retour_huile" in codes) == (p["vitesse_aspiration_m_s"] < BANC["aspiration"]["v_min_montee_m_s"])


@pytest.mark.parametrize("p", SEL["points"], ids=lambda p: f'{p["fluide"]}-{p["plage"]}-{p["cv"]}')
def test_codes_connus_et_valeurs_physiques(p):
    assert -60 < p["t_evap_c"] < p["t_armoire_c"] < p["t_cond_c"]
    assert 0 < p["temps_marche"] <= 1 and p["courant_a"] > 0
    for c in consequences(Choix(p["fluide"], "POE", p["plage"], p["cv"]), BANC, SEL, donnees.fluides_huiles(), donnees.catalogue()):
        assert c.code in CONSEQUENCES


# ------------------------------------------------------------------ figure et page (US-H5.9)
import subprocess  # noqa: E402

from django.urls import reverse  # noqa: E402

from enquetes.models import PartieBanc  # noqa: E402

FIGURE = json.loads((DONNEES / "banc_figure.json").read_text(encoding="utf-8"))
BON = {"fluide": "R404A", "huile": "POE", "plage": "LBP", "cv": "1/2"}


def test_figure_a_jour_et_legere():
    import gzip
    r = subprocess.run(["node", str(Path(__file__).resolve().parents[1] / "outils" / "banc_figure.mjs"), "--verifier"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for theme in ("clair", "sombre"):
        svg = (Path(__file__).resolve().parents[1] / "enquetes/static/enquetes/banc" / f"banc-{theme}.svg").read_bytes()
        assert len(gzip.compress(svg)) < 80_000 and b"<animate" not in svg


def test_aiguille_suit_la_valeur():
    from enquetes.presentation import _angle_aiguille
    j = FIGURE["jauges"]["HP"]
    assert _angle_aiguille(j, j["min"]) == pytest.approx(-j["course"])
    assert _angle_aiguille(j, j["max"]) == pytest.approx(j["course"])
    assert _angle_aiguille(j, j["max"] + 50) == pytest.approx(j["course"])  # butée


def _connecte(client):
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.create_user("eleve_banc", email="eleve_banc@exemple.cm", password="givre-capillaire-2026")
    u.email_verifie = True
    u.save()
    client.force_login(u)
    return client


def _partie(client):
    client.post(reverse("banc_demarrer"))
    return PartieBanc.objects.get()


@pytest.mark.django_db
def test_avant_l_essai_rien_ne_tourne(client):
    client = _connecte(client)
    html = client.get(reverse("banc_partie", args=[_partie(client).pk])).content.decode()
    for nom in ("fluide", "huile", "plage", "cv"):
        assert f'name="{nom}"' in html
    assert "banc/banc-clair.svg" in html and "banc/banc-sombre.svg" in html
    assert 'data-aiguille' not in html


@pytest.mark.django_db
def test_un_mauvais_groupe_montre_ses_consequences(client):
    client = _connecte(client)
    p = _partie(client)
    html = client.post(reverse("banc_partie", args=[p.pk]), {**BON, "cv": "1", "huile": "MIN"}, follow=True).content.decode()
    p.refresh_from_db()
    assert p.fin is None and len(p.essais) == 1
    assert set(p.essais[0]["codes"]) >= {"trop_gros", "hp_coupure", "huile"}
    assert html.count("data-aiguille") == 2 and 'data-consequence="hp_coupure"' in html and 'data-led="coupure"' in html


@pytest.mark.django_db
def test_le_bon_groupe_finit_la_partie(client):
    client = _connecte(client)
    p = _partie(client)
    client.post(reverse("banc_partie", args=[p.pk]), {**BON, "cv": "1/4"})
    html = client.post(reverse("banc_partie", args=[p.pk]), BON, follow=True).content.decode()
    p.refresh_from_db()
    assert p.fin and p.etoiles == 3 and len(p.essais) == 2
    assert 'data-led="ok"' in html and "data-consequence" not in html


@pytest.mark.django_db
def test_etoiles_selon_le_nombre_d_essais(client):
    client = _connecte(client)
    p = _partie(client)
    for cv in ("1/4", "1/3", "3/4", "1"):
        client.post(reverse("banc_partie", args=[p.pk]), {**BON, "cv": cv})
    client.post(reverse("banc_partie", args=[p.pk]), BON)
    p.refresh_from_db()
    assert p.etoiles == 1


@pytest.mark.django_db
def test_choix_invalide_refuse_et_isolation(client):
    client = _connecte(client)
    p = _partie(client)
    assert client.post(reverse("banc_partie", args=[p.pk]), {**BON, "fluide": "R999"}).status_code == 400
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_banc", email="autre_banc@exemple.cm", password="givre-capillaire-2026")
    q = PartieBanc.objects.create(utilisateur=autre)
    assert client.get(reverse("banc_partie", args=[q.pk])).status_code == 404


@pytest.mark.django_db
def test_le_jeu_des_fluides_mene_au_banc(client):
    client = _connecte(client)
    assert reverse("banc") in client.get(reverse("fluides")).content.decode()
