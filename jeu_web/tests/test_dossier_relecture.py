"""Dossier de relecture de l'encadreur (PRD-8.7 DoD US-H3 critère 6 ; US-H3.9) : tous les contenus « à valider »
rassemblés en un document généré depuis les JSON, jamais recopié ; contrôle de fraîcheur comme extraire_catalogue."""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

from dossier_relecture import SORTIE, construire  # noqa: E402

DONNEES = RACINE / "donnees"


def _lire(nom):
    return json.loads((DONNEES / nom).read_text(encoding="utf-8"))


def test_le_dossier_est_a_jour():
    assert SORTIE.read_text(encoding="utf-8") == construire(DONNEES)


def test_chaque_contenu_a_valider_a_sa_case():
    texte = construire(DONNEES)
    attendus = []
    attendus += [f["physique"] for f in _lire("fiches.json")["fiches"].values()]
    attendus += [g["libelle"] for g in _lire("mise_en_service.json")["gestes"] if "libelle" in g]
    attendus += [g["libelle"] for g in _lire("montage.json")["gestes"]]
    attendus += [p["question"]["fr"] for p in _lire("electricite.json")["protections"]]
    attendus += [r["libelle"]["fr"] for r in _lire("reperes_terrain.json")["reperes"]]
    attendus += [g["libelle"] for proc in _lire("interventions.json")["procedures"].values() for g in proc if "libelle" in g]
    for a in attendus:
        assert a in texte, a[:60]
    assert texte.count("- [ ]") >= len(attendus)


def test_les_gestes_du_catalogue_sont_resolus_et_non_recopies():
    texte = construire(DONNEES)
    f1 = next(d for d in _lire("catalogue.json")["defauts"] if d["code"] == "F1")["actions_depannage"]
    assert f1[2] in texte  # tirer au vide : libellé lu dans le catalogue généré
    assert f1[2] not in (DONNEES / "mise_en_service.json").read_text(encoding="utf-8")
