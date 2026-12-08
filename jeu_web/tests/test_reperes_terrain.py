"""US-H3.17 (PRD-8.9, P-07) : repères de terrain d'une armoire négative saine.

- CA1 : les repères vivent dans jeu_web/donnees/reperes_terrain.json, chacun avec sa source et « à valider par
  l'encadreur » ; ils se combinent à partir des grandeurs du moteur (aucune valeur saine écrite à la main).
- CA2 : ils sont cohérents avec la référence saine des séries (test ci-dessous) et affichés dans la correction,
  avec la valeur relevée pendant la manche."""
import html as html_lib
import re

import pytest
from django.urls import reverse

from enquetes import donnees, presentation
from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.services import enquete

from .test_vues import _connecte, jouer


def _reperes():
    return donnees.reperes_terrain()["reperes"]


def test_chaque_repere_est_complet_et_source():
    reperes = _reperes()
    assert len(reperes) >= 5
    codes = [r["code"] for r in reperes]
    assert len(codes) == len(set(codes))
    for r in reperes:
        assert r["libelle"]["fr"] and r["libelle"]["en"], r["code"]
        assert r["source"]["fr"] and r["source"]["en"], r["code"]
        assert r["unite"] in ("°C", "V"), r["code"]  # une seule unité de température : °C, écarts compris
        assert r["ecart_min"] < r["ecart_max"], r["code"]
        assert isinstance(r["valide_encadreur"], bool), r["code"]
        assert not r["valide_encadreur"] or r.get("date_relecture"), r["code"]


def test_un_repere_se_calcule_avec_les_grandeurs_du_moteur():
    _, reference = donnees.series()
    for r in _reperes():
        assert r["termes"], r["code"]
        for g, coef in r["termes"].items():
            assert g in reference, (r["code"], g)
            assert coef in (1, -1), (r["code"], g)


def test_les_reperes_sont_coherents_avec_la_reference_saine_des_series():
    """CA2 : l'armoire saine simulée tombe dans chaque repère ; sinon le repère ou le modèle est faux."""
    _, reference = donnees.series()
    for r in _reperes():
        sain = presentation.valeur_repere(r, {g: reference[g]["moyenne"] for g in r["termes"]})
        assert r["ecart_min"] <= sain <= r["ecart_max"], (r["code"], sain)


def test_une_voie_invalide_rend_le_repere_invalide():
    r = next(r for r in _reperes() if len(r["termes"]) == 2)
    g = next(iter(r["termes"]))
    assert presentation.valeur_repere(r, {g: None}) is None


@pytest.mark.django_db
@pytest.mark.parametrize("niveau", ["N0", "N3", "P1"])
def test_le_resultat_affiche_les_reperes_et_la_valeur_de_la_manche(client, niveau):
    client = _connecte(client)
    m = jouer(client, niveau)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    bloc = re.search(r'<section class="reperes".*?</section>', html, re.S)
    assert bloc, niveau
    bloc = bloc.group(0)
    g = enquete(m).tiree.grandeurs
    for r in _reperes():
        assert html_lib.escape(r["libelle"]["fr"]) in bloc, r["code"]
        valeur = presentation.valeur_repere(r, g)
        assert f'data-repere="{r["code"]}"' in bloc
        if valeur is not None:
            assert presentation.textes.formater(valeur, presentation.decimales_repere(r)).replace(" ", " ") in bloc.replace(" ", " ")


def test_le_bandeau_reste_tant_qu_un_repere_n_est_pas_relu(monkeypatch):
    tout_valide = {"valide_encadreur": True}
    for nom in ("interventions", "interventions_en"):
        monkeypatch.setattr(donnees, nom, lambda: tout_valide)
    monkeypatch.setattr(donnees, "fiches_meta", lambda langue: tout_valide)
    monkeypatch.setattr(donnees, "indices_terrain", lambda: {"indices": {}})
    regles = donnees.regles()  # US-H3.24 : durées des gestes supposées relues ici
    monkeypatch.setattr(donnees, "regles", lambda: {**regles, "temps_virtuel": {**regles["temps_virtuel"], "valide_encadreur": True}})
    reperes = {"reperes": [{"code": "SH", "valide_encadreur": False}]}
    monkeypatch.setattr(donnees, "reperes_terrain", lambda: reperes)
    monkeypatch.setattr(donnees, "mise_en_service", lambda: {"valide_encadreur": True})  # US-H4.3
    monkeypatch.setattr(donnees, "mise_en_service_en", lambda: {"valide_encadreur": True})
    monkeypatch.setattr(donnees, "electricite", lambda: {"valide_encadreur": True})  # US-H4.5
    monkeypatch.setattr(donnees, "montage", lambda: {"valide_encadreur": True})  # US-H4.6
    monkeypatch.setattr(donnees, "montage_en", lambda: {"valide_encadreur": True})
    assert presentation.contenu_a_valider() is True
    reperes["reperes"][0].update(valide_encadreur=True, date_relecture="2026-12-10")
    assert presentation.contenu_a_valider() is False
