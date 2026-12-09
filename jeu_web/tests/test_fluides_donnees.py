"""US-H5.1 (PRD-8.10) : données du jeu « Fluides, huiles et moteurs ».

`fluides.json` est généré par CoolProp (outils/extraire_fluides.py, hors ligne) ; `fluides_huiles.json` est rédigé et
sourcé (catégorie, type, statut, huiles, sécurité). Les deux doivent rester cohérents : le type déclaré d'un mélange
est vérifié contre le glissement calculé (CA3), chaque fluide rédigé a ses propriétés, aucun nom commercial (NJ16)."""
import json
import re
from pathlib import Path

import pytest

DONNEES = Path(__file__).resolve().parents[1] / "donnees"
PROPS = json.loads((DONNEES / "fluides.json").read_text(encoding="utf-8"))
REDIGE = json.loads((DONNEES / "fluides_huiles.json").read_text(encoding="utf-8"))
FLUIDES = REDIGE["fluides"]
CATEGORIES = {"CFC", "HCFC", "HFC", "HFO", "HC", "R744"}
TYPES = {"pur", "azeotrope", "quasi_azeotrope", "zeotrope"}
HUILES = {"MIN", "AB", "POE", "PAG"}
SEUIL = REDIGE["seuil_glissement_c"]


def test_chaque_fluide_redige_a_ses_proprietes_calculees():
    assert set(FLUIDES) == set(PROPS["fluides"])
    assert PROPS["source"].startswith("CoolProp")


@pytest.mark.parametrize("code", sorted(FLUIDES))
def test_fiche_complete_et_sourcee(code):
    f = FLUIDES[code]
    assert re.fullmatch(r"R\d+[A-Za-z]{0,2}(\([EZ]\))?", code)  # numéro ASHRAE seulement
    assert f["categorie"] in CATEGORIES and f["type"] in TYPES
    assert f["securite"] in {"A1", "A2L", "A3"}
    assert f["huiles"] and set(f["huiles"]) <= HUILES
    assert f["statut"] in {"interdit", "transition", "actuel"}
    assert f["source"] and f["valide_encadreur"] in (True, False)
    for cle in ("application", "statut_texte"):
        assert f[cle]["fr"] and f[cle]["en"]
    if f["type"] == "pur":
        assert len(f["composition"]) == 1
    else:
        assert len(f["composition"]) >= 2 and abs(sum(p for _, p in f["composition"]) - 100) < 0.5


@pytest.mark.parametrize("code", sorted(FLUIDES))
def test_type_coherent_avec_le_glissement(code):
    """CA3 : un zéotrope glisse de plus de SEUIL °C ; un corps pur, un azéotrope ou un quasi-azéotrope, non."""
    g = PROPS["fluides"][code]["glissement_c"]
    if FLUIDES[code]["type"] == "zeotrope":
        assert g > SEUIL, (code, g)
    else:
        assert g <= SEUIL, (code, g)


def test_les_huiles_sont_decrites():
    assert set(REDIGE["huiles"]) == HUILES
    assert REDIGE["huiles"]["POE"]["hygroscopique"] is True and REDIGE["huiles"]["MIN"]["hygroscopique"] is False
    for h in REDIGE["huiles"].values():
        assert h["libelle"]["fr"] and h["libelle"]["en"]


def test_aucun_nom_commercial():
    texte = json.dumps(REDIGE, ensure_ascii=False).lower()
    for marque in ("forane", "isceon", "freon", "fréon", "genetron", "suva", "klea", "opteon", "solstice"):
        assert marque not in texte


def test_valeurs_de_reference_plausibles():
    """Garde-fou sur l'outil : valeurs bien connues à 1,013 bar."""
    p = PROPS["fluides"]
    assert -27 < p["R134a"]["t_ebullition_c"] < -25
    assert -42 < p["R22"]["t_ebullition_c"] < -40
    assert 6 < p["R407C"]["glissement_c"] < 8
    assert p["R744"]["t_ebullition_c"] is None and p["R744"]["p_triple_bar"] > 5  # le CO2 sublime à la pression atmosphérique
