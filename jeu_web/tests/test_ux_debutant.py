"""Parcours débutant (PRD-8.12, G45, 11/12/2026) : un premier testeur s'est perdu puis Chrome s'est figé.

US-H3.33 plus aucun gel · US-H3.34 accueil « Jouer » · US-H3.35 carte à une action ·
US-H3.36 tournée en cartes d'organe · US-H3.37 bandeau de première manche."""
import re
from pathlib import Path

import pytest
from django.urls import reverse

from enquetes import donnees

from .test_vues import _connecte, jouer

STATIQUE = Path(__file__).resolve().parent.parent / "enquetes" / "static" / "enquetes"
JS = (STATIQUE / "jeu.js").read_text(encoding="utf-8")


# ---------------------------------------------------------------- US-H3.33 plus aucun gel
@pytest.mark.django_db
def test_l_accueil_ne_charge_plus_la_figure_animee(client):
    html = client.get(reverse("accueil")).content.decode()
    assert "data-figure" not in html and 'id="etat-figure"' not in html


def test_seuils_de_la_figure_fixe_dans_les_regles():
    f = donnees.regles()["figure"]
    assert f["largeur_min_animation_px"] == 960
    assert f["coeurs_max_fixe"] == 4 and f["memoire_max_fixe_go"] == 4


@pytest.mark.django_db
def test_la_page_de_manche_transmet_les_seuils_au_script(client):
    _connecte(client)
    m = jouer(client, "N0")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    f = donnees.regles()["figure"]
    bloc = re.search(r'<div class="scene-figure"[^>]*>', html).group(0)
    assert f'data-largeur-animation="{f["largeur_min_animation_px"]}"' in bloc
    assert f'data-coeurs-fixe="{f["coeurs_max_fixe"]}"' in bloc
    assert f'data-memoire-fixe="{f["memoire_max_fixe_go"]}"' in bloc


def test_la_figure_reste_fixe_par_defaut_au_telephone_et_sur_appareil_modeste():
    assert "hardwareConcurrency" in JS and "deviceMemory" in JS
    assert "dataset.largeurAnimation" in JS
    assert not re.search(r"let anime = true", JS)  # l'animation n'est plus lancée d'office


def test_la_figure_masquee_n_est_pas_telechargee():
    """Carte au téléphone : la figure est masquée en CSS, le SVG de 285 Ko ne doit pas être chargé."""
    chargement = JS[JS.index("// ---------------------------------------------------------------- figure"):JS.index("function figure(svg)")]
    assert "checkVisibility" in chargement
    assert chargement.index("checkVisibility") < chargement.index("fetch(")


def test_le_survol_ne_restyle_que_l_organe_survole():
    assert not re.search(r'querySelectorAll\("\[data-organe\]"\)\.forEach\(\(g\) => g\.toggleAttribute\("data-survol"', JS)
    assert "data-survol" in JS  # le repère de survol reste, posé sur l'organe seul


# ---------------------------------------------------------------- US-H3.34 accueil qui dit ce qu'on apprend
def _accueil(client):
    return client.get(reverse("accueil")).content.decode()


@pytest.mark.django_db
def test_l_accueil_dit_en_une_phrase_ce_qu_on_apprend(client):
    titre = re.search(r'<h1 id="titre-accueil">(.*?)</h1>', _accueil(client), re.S).group(1)
    assert "trouver la panne" in titre and "technicien" in titre


@pytest.mark.django_db
def test_l_accueil_montre_les_trois_gestes_du_terrain_avec_texte(client):
    gestes = re.search(r'<ol class="accueil-gestes"[^>]*>(.*?)</ol>', _accueil(client), re.S).group(1)
    textes = re.findall(r'<span class="geste-texte">([^<]+)</span>', gestes)
    assert textes == ["Regarder", "Toucher", "Mesurer"]
    assert gestes.count('aria-hidden="true"') == 3  # l'icône double le texte, jamais seule (NJ3)


@pytest.mark.django_db
def test_jouer_mene_un_compte_neuf_directement_a_n0(client):
    _connecte(client)
    actions = re.search(r'<div class="accueil-actions">(.*?)</div>', _accueil(client), re.S).group(1)
    principal = re.search(r'<form method="post" action="([^"]+)">.*?<button class="bouton bouton-principal"[^>]*>([^<]+)</button>', actions, re.S)
    assert principal and principal.group(1) == reverse("jouer", args=["N0"])
    assert principal.group(2).strip() == "Jouer"
    r = client.post(principal.group(1))
    assert r.status_code == 302 and "/manche/" in r["Location"]


@pytest.mark.django_db
def test_jouer_sans_compte_mene_a_l_inscription(client):
    actions = re.search(r'<div class="accueil-actions">(.*?)</div>', _accueil(client), re.S).group(1)
    assert re.search(rf'<a class="bouton bouton-principal" href="{reverse("inscription")}">Jouer</a>', actions)


# ---------------------------------------------------------------- US-H3.35 carte à une seule action
def _carte(client):
    return client.get(reverse("carte")).content.decode()


@pytest.mark.django_db
def test_le_bouton_de_la_carte_nomme_le_niveau_par_son_titre_et_son_code(client):
    from enquetes import textes
    from enquetes.logique.modele import niveau
    _connecte(client)
    intro = re.search(r'<div class="carte-intro">.*?</form>', _carte(client), re.S).group(0)
    bouton = re.search(r'<button class="bouton bouton-principal"[^>]*>([^<]+)</button>', intro).group(1)
    assert bouton.strip() == f"Commencer : {textes.titre_niveau(niveau('N0'))} (N0)"


@pytest.mark.django_db
def test_les_tuiles_ne_repetent_pas_l_action_principale(client):
    _connecte(client)
    assert 'class="bulle"' not in _carte(client)


@pytest.mark.django_db
def test_l_aide_de_depart_ne_parle_pas_encore_des_paires_ni_de_l_examen(client):
    from .test_vues import _aide
    _connecte(client)
    aide = _aide(_carte(client))
    etapes = re.sub(r"<details.*?</details>", "", re.search(r'<ol class="aide-etapes">(.*?)</ol>', aide, re.S).group(1), flags=re.S)
    assert "paires" not in etapes and "examen" not in etapes
    assert re.search(r'<details class="aide-plus">.*paires et l\'examen.*</details>', aide, re.S)  # gardé, replié


# ---------------------------------------------------------------- US-H3.36 tournée en cartes d'organe
def _page(client, m):
    return client.get(reverse("manche", args=[m.pk])).content.decode()


def _bloc(html, ident):
    return re.search(rf'<div class="constat" id="{ident}"[^>]*>.*?</div>', html, re.S).group(0)


@pytest.mark.django_db
def test_regarder_la_liste_d_indices_separee_est_masquee(client):
    _connecte(client)
    m = jouer(client, "N0")
    panneau = re.search(r'<div class="panneau-indices" id="panneau-indices"[^>]*>', _page(client, m)).group(0)
    assert " hidden" in panneau  # gardée dans la page (la figure y lit ce qui est vu), mais plus affichée


@pytest.mark.django_db
def test_regarder_chaque_organe_a_une_seule_carte_avec_son_bouton(client):
    from enquetes.services import champs_etape
    _connecte(client)
    m = jouer(client, "N0")
    html = _page(client, m)
    for nom in champs_etape(m, "regarder"):
        code = nom.split("_", 1)[1]
        assert html.count(f'id="constat-{code}"') == 1
        bouton = re.search(r'<button[^>]*class="bouton constat-ouvrir"[^>]*>', _bloc(html, f"constat-{code}")).group(0)
        assert f'value="{code}"' in bouton and "formnovalidate" in bouton
        assert f'hx-target="#constat-{code}"' in bouton
    assert '<input type="hidden" name="famille" value="visuel">' in html


@pytest.mark.django_db
def test_regarder_l_observation_arrive_dans_la_carte_au_dessus_des_choix(client):
    from enquetes import textes
    from enquetes.services import enquete
    _connecte(client)
    m = jouer(client, "N0")
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "visuel", "cible": "EVA", "vue": "carte"},
                    HTTP_HX_REQUEST="true")
    fragment = r.content.decode()
    from django.utils.html import escape
    note = escape(textes.observation("EVA", enquete(m).figure))
    assert re.search(r'<div class="constat" id="constat-EVA" data-ouvert>', fragment) and str(note) in fragment
    assert 'id="panneau-indices"' in fragment and 'hx-swap-oob="true"' in fragment  # la figure se met à jour
    html = _page(client, m)
    carte = re.search(r'<div class="constat" id="constat-EVA" data-ouvert>.*?</fieldset>', html, re.S).group(0)
    assert str(note) in carte and 'name="regarder_EVA"' in carte  # observation puis constat, même carte


@pytest.mark.django_db
def test_toucher_la_sensation_arrive_dans_la_carte(client):
    _connecte(client)
    m = jouer(client, "N0")
    client.post(reverse("etape", args=[m.pk]), {"etape": "regarder"})
    html = _page(client, m)
    assert '<input type="hidden" name="famille" value="toucher">' in html
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "toucher", "cible": "CMP", "vue": "carte"},
                    HTTP_HX_REQUEST="true")
    assert re.search(r'<div class="constat" id="constat-CMP" data-ouvert>\s*<p class="constat-observation"><span class="pastille"',
                     r.content.decode())


@pytest.mark.django_db
def test_l_avancement_nomme_l_etape(client):
    _connecte(client)
    m = jouer(client, "N0")
    assert re.search(r'<p class="etape-avancement">Étape 1 sur \d · Regarder</p>', _page(client, m))


def test_toucher_un_organe_sur_la_figure_ouvre_sa_carte():
    inspecter = JS[JS.index("function inspecter(code)"):JS.index("if (donnees.interactif)")]
    assert "constat-" in inspecter and ".constat-ouvrir" in inspecter


@pytest.mark.django_db
@pytest.mark.parametrize("etape", ["regarder", "toucher"])
def test_les_consignes_ne_renvoient_plus_vers_des_onglets_caches(client, etape):
    _connecte(client)
    m = jouer(client, "N0")
    if etape == "toucher":
        client.post(reverse("etape", args=[m.pk]), {"etape": "regarder"})
    html = _page(client, m)
    consigne = re.search(r'<p class="atelier-consigne">([^<]+)</p>', html).group(1)
    legende = re.search(r'<figcaption class="scene-legende" id="annonce"[^>]*>([^<]+)<', html).group(1)
    assert "onglet" not in consigne and "onglet" not in legende


# ---------------------------------------------------------------- US-H3.37 bandeau de première manche
def _bandeau(html):
    m = re.search(r'<aside class="bandeau-debut".*?</aside>', html, re.S)
    return m.group(0) if m else None


@pytest.mark.django_db
def test_la_premiere_manche_n0_ouvre_sur_un_bandeau_de_trois_lignes(client):
    _connecte(client)
    m = jouer(client, "N0")
    b = _bandeau(_page(client, m))
    assert b and 1 <= len(re.findall(r"<li>", b)) <= 3
    assert re.search(r'<button class="bouton bandeau-fermer"', b)


@pytest.mark.django_db
def test_le_bandeau_ferme_ne_revient_pas(client):
    _connecte(client)
    m = jouer(client, "N0")
    r = client.post(reverse("bandeau_n0_vu"), HTTP_HX_REQUEST="true")
    assert r.status_code == 200 and client.session["bandeau_n0_vu"] is True
    assert _bandeau(_page(client, m)) is None


@pytest.mark.django_db
def test_pas_de_bandeau_hors_n0_ni_apres_une_n0_terminee(client):
    from enquetes.models import Manche
    _connecte(client)
    assert _bandeau(_page(client, jouer(client, "N1"))) is None
    m = jouer(client, "N0")
    Manche.objects.filter(pk=m.pk).update(etoiles=1)
    from django.utils import timezone
    Manche.objects.filter(pk=m.pk).update(fin=timezone.now())
    assert _bandeau(_page(client, jouer(client, "N0"))) is None


@pytest.mark.django_db
def test_fermer_le_bandeau_sans_javascript_ne_renvoie_pas_hors_du_site(client):
    _connecte(client)
    r = client.post(reverse("bandeau_n0_vu"), {"retour": "https://exemple.invalid/"})
    assert r.status_code == 302 and r["Location"] == reverse("carte")
