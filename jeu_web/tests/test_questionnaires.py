"""Questionnaires d'évaluation (PRD-9, US-H7.1 à H7.5, G45) : sources JSON au format du skill
questionnaire-enquete-word, rendus Word + PDF, mode d'emploi. Aucun nom réel ni numéro de téléphone (NQ4)."""
import json
import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / "docs" / "relecture" / "questionnaires"
SOURCES = DOSSIER / "sources"
CODES = ("eleve_jeu", "formateur_jeu", "technicien_firmware", "exploitant")

# Échelle SUS (Brooke, 1996) : 10 affirmations, impaires positives, paires négatives, ordre d'origine.
# Le texte est simplifié pour le niveau APC ; ces mots-clés vérifient que chaque affirmation garde son sens.
SUS_MOTS = ("souvent", "compliqué", "facile", "aide", "bien", "incohérent", "vite", "lourd", "confiance", "apprendre")


def _source(code):
    return json.loads((SOURCES / f"{code}.json").read_text(encoding="utf-8"))


def _questions(m):
    return [q for s in m["sections"] for ss in s["sous_sections"] for q in ss["questions"]]


def _texte(m):
    morceaux = [m["titre"], m["sujet"], m.get("formule_fin") or ""] + [f["libelle"] for f in m["fiche"]]
    for s in m["sections"]:
        morceaux.append(s["titre"])
        for ss in s["sous_sections"]:
            morceaux.append(ss["titre"] or "")
            for q in ss["questions"]:
                morceaux += [q["texte"]] + [o["libelle"] for o in q["options"]] + list(q.get("champs") or [])
    return "\n".join(morceaux)


@pytest.mark.parametrize("code", CODES)
def test_source_au_format_du_skill(code):
    m = _source(code)
    assert m["id"] == code and m["titre"] and m["titre_court"] and m["lieu"] and m["sujet"]
    assert len(m["fiche"]) % 2 == 0  # fiche en tableau de 2 colonnes
    ids = [q["id"] for q in _questions(m)]
    assert len(ids) == len(set(ids))
    for q in _questions(m):
        assert q["type"] in ("unique", "multiple", "ouverte", "numerique")
        assert q["sauts"] == [] and (q["options"] or q["type"] in ("ouverte", "numerique") or q.get("champs"))
        for o in q["options"]:
            assert set(o) >= {"code", "libelle", "est_autre"}


@pytest.mark.parametrize("code", CODES)
def test_aucune_donnee_personnelle_ni_marque_interdite(code):
    texte = _texte(_source(code))
    fiche = " ".join(f["libelle"] for f in _source(code)["fiche"]).lower()
    assert "nom" not in re.findall(r"\b\w+\b", fiche) and "téléphone" not in fiche and "numéro" not in fiche
    assert not re.search(r"\d{2}[ .]?\d{2}[ .]?\d{2}[ .]?\d{2}", texte)  # aucun numéro
    assert not re.search(r"…|\.{3}|\bQ\d\d\b|plusieurs réponses|passez à", texte)  # règles du skill


@pytest.mark.parametrize("code", ("eleve_jeu", "exploitant"))
def test_pas_de_jargon_interne_pour_les_eleves_et_l_exploitant(code):
    assert not re.search(r"CF.?DDF|firmware|matrice", _texte(_source(code)), re.I)


# ---------------------------------------------------------------- US-H7.1 élève
def test_eleve_fiche_avec_identifiant_de_jeu_seulement():
    libelles = [f["libelle"] for f in _source("eleve_jeu")["fiche"]]
    assert "Identifiant de jeu" in libelles and "Date" in libelles


def test_eleve_couvre_premier_contact_tournee_facilite_apprentissage_et_avis():
    titres = [s["titre"] for s in _source("eleve_jeu")["sections"]]
    for mot in ("Premier contact", "tournée", "Facilité", "Apprentissage", "avis"):
        assert any(mot.lower() in t.lower() for t in titres), mot
    texte = _texte(_source("eleve_jeu"))
    for mot in ("Moins de 30 secondes", "figée", "défiler", "jeu", "exercice"):
        assert mot.lower() in texte.lower(), mot


def test_eleve_dix_affirmations_sus_dans_l_ordre_avec_echelle_de_1_a_5():
    m = _source("eleve_jeu")
    facilite = next(s for s in m["sections"] if "Facilité" in s["titre"])
    sus = [q for ss in facilite["sous_sections"] for q in ss["questions"]]
    assert len(sus) == 10
    for q, mot in zip(sus, SUS_MOTS):
        assert mot in q["texte"].lower(), (mot, q["texte"])
        assert [o["libelle"] for o in q["options"]][0].startswith("1") and q["options"][-1]["libelle"].startswith("5")
        assert len(q["options"]) == 5


# ---------------------------------------------------------------- US-H7.2 formateur
def test_formateur_juge_chaque_niveau_n0_a_n10():
    texte = _texte(_source("formateur_jeu"))
    for k in range(11):
        assert re.search(rf"\bN{k}\b", texte), k
    for mot in ("juste", "à corriger", "classe", "suivi"):
        assert mot in texte.lower(), mot


# ---------------------------------------------------------------- US-H7.3 technicien
def test_technicien_partie_a_simulation_avec_les_onze_scenarios():
    m = _source("technicien_firmware")
    a = next(s for s in m["sections"] if "simulation" in s["titre"].lower())
    assert "velxio.dev" in a["titre"]
    texte = json.dumps(a, ensure_ascii=False)
    for c in ["NORMAL"] + [f"F{k}" for k in range(1, 11)]:
        assert re.search(rf"\b{c}\b", texte), c
    for mot in ("15 min", "HP", "BP", "SH", "SC", "tableau"):
        assert mot in texte, mot


def test_technicien_partie_b_reel_avec_les_cinq_defauts_provoques_et_la_surete():
    m = _source("technicien_firmware")
    b = next(s for s in m["sections"] if "réel" in s["titre"].lower())
    texte = json.dumps(b, ensure_ascii=False)
    for c in ("F3", "F5", "F8", "F9", "F10"):
        assert re.search(rf"\b{c}\b", texte), c
    for mot in ("Schrader", "contacteur", "manifold", "SMS", "OLED", "bypass", "fausse", "débranché"):
        assert mot.lower() in texte.lower(), mot


# ---------------------------------------------------------------- US-H7.4 exploitant
def test_exploitant_alertes_delai_action_fausses_alertes_confiance():
    texte = _texte(_source("exploitant")).lower()
    for mot in ("sms", "appel", "buzzer", "voyant", "écran", "délai", "action conseillée", "fausse", "confiance"):
        assert mot in texte, mot


# ---------------------------------------------------------------- rendus et US-H7.5
def _pages(pdf: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))


@pytest.mark.parametrize("code,maxi", [("eleve_jeu", 3), ("formateur_jeu", 4), ("technicien_firmware", 6), ("exploitant", 2)])
def test_rendus_word_et_pdf_dans_la_limite_de_pages(code, maxi):
    docx, pdf = DOSSIER / f"{code}.docx", DOSSIER / f"{code}.pdf"
    assert docx.exists() and pdf.exists()
    assert docx.stat().st_mtime >= (SOURCES / f"{code}.json").stat().st_mtime - 1  # rendu pas plus vieux que sa source
    assert 1 <= _pages(pdf) <= maxi


def test_mode_d_emploi_et_renvoi_depuis_le_protocole():
    lisez = (DOSSIER / "README.md").read_text(encoding="utf-8")
    for code in CODES:
        assert f"{code}.docx" in lisez and f"{code}.pdf" in lisez
    for mot in ("SUS", "× 2,5", "Ch5", "identifiant"):
        assert mot in lisez, mot
    protocole = (RACINE / "docs" / "relecture" / "protocole_essai_eleves.md").read_text(encoding="utf-8")
    assert "questionnaires/eleve_jeu" in protocole
