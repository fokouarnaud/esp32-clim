"""US-H3.9 : chaque indice terrain (toucher, regarder) a une source et un drapeau valide_encadreur (PRD-8.4, G4b).

Le contenu des indices reste calculé par etat_figure.py (aucune recopie) ; donnees/indices_terrain.json déclare,
par cas et par famille, la source et l'état de relecture de ce contenu.
"""
import pytest

from enquetes import donnees
from enquetes.logique.modele import CODES_CAS, FAMILLES_TERRAIN


def test_chaque_cas_et_chaque_famille_terrain_est_source():
    registre = donnees.indices_terrain()["indices"]
    assert set(registre) == set(CODES_CAS)
    for cas in CODES_CAS:
        assert set(registre[cas]) == set(FAMILLES_TERRAIN), cas
        for famille, indice in registre[cas].items():
            assert indice["source"].strip(), (cas, famille)
            assert isinstance(indice["valide_encadreur"], bool), (cas, famille)


def test_un_indice_valide_porte_sa_date_de_relecture():
    for cas, familles in donnees.indices_terrain()["indices"].items():
        for famille, indice in familles.items():
            assert not indice["valide_encadreur"] or indice.get("date_relecture"), (cas, famille)


def test_le_bandeau_reste_tant_qu_un_indice_n_est_pas_relu(monkeypatch):
    from enquetes import presentation
    tout_valide = {"valide_encadreur": True}
    for nom in ("interventions", "interventions_en"):
        monkeypatch.setattr(donnees, nom, lambda: tout_valide)
    monkeypatch.setattr(donnees, "fiches_meta", lambda langue: tout_valide)
    monkeypatch.setattr(donnees, "reperes_terrain", lambda: {"reperes": []})  # US-H3.17 : testés à part
    monkeypatch.setattr(donnees, "mise_en_service", lambda: {"valide_encadreur": True})  # US-H4.3
    monkeypatch.setattr(donnees, "mise_en_service_en", lambda: {"valide_encadreur": True})
    monkeypatch.setattr(donnees, "electricite", lambda: {"valide_encadreur": True})  # US-H4.5
    monkeypatch.setattr(donnees, "montage", lambda: {"valide_encadreur": True})  # US-H4.6
    monkeypatch.setattr(donnees, "montage_en", lambda: {"valide_encadreur": True})
    regles = donnees.regles()
    monkeypatch.setattr(donnees, "regles", lambda: {**regles, "temps_virtuel": {**regles["temps_virtuel"], "valide_encadreur": True}})
    registre = {"indices": {c: {f: {"source": "s", "valide_encadreur": c != "F4"} for f in FAMILLES_TERRAIN}
                            for c in CODES_CAS}}
    monkeypatch.setattr(donnees, "indices_terrain", lambda: registre)
    assert presentation.contenu_a_valider() is True
    registre["indices"]["F4"] = {f: {"source": "s", "valide_encadreur": True, "date_relecture": "2026-12-10"}
                                 for f in FAMILLES_TERRAIN}
    assert presentation.contenu_a_valider() is False
