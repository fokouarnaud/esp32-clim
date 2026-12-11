"""Bilinguisme FR/EN (NJ6, G16) : aucun texte affiché hors traduction, catalogue anglais complet et à jour.

Le français est la langue source (msgid) ; locale/en/LC_MESSAGES/django.po porte l'anglais.
"""
import gettext
import json
import re
from pathlib import Path

import pytest
from babel.messages.pofile import read_po
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.models import Manche
from enquetes.textes import empreinte_defaut

RACINE = Path(__file__).resolve().parent.parent
PO = RACINE / "locale" / "en" / "LC_MESSAGES" / "django.po"
MO = PO.with_suffix(".mo")
GABARITS = sorted(p for p in RACINE.glob("*/templates/**/*.html")) + sorted((RACINE / "templates").glob("**/*.html"))
SOURCES_PY = [p for d in ("enquetes", "comptes", "config") for p in (RACINE / d).glob("**/*.py") if "migrations" not in p.parts]


def catalogue_po():
    with PO.open("rb") as f:
        return read_po(f)


# ------------------------------------------------------------------ extraction des msgid des sources
def _msgids_gabarit(texte: str) -> set:
    ids = {m.group(2) for m in re.finditer(r'{%\s*translate\s+(["\'])(.*?)\1\s*%}', texte)}
    for m in re.finditer(r"{%\s*blocktranslate[^%]*%}(.*?){%\s*endblocktranslate\s*%}", texte, re.S):
        singulier = re.split(r"{%\s*plural\s*%}", m.group(1))[0]  # pluriel : le singulier est la clé du catalogue
        ids.add(re.sub(r"{{\s*(\w+)\s*}}", r"%(\1)s", singulier))
    return ids


def _msgids_python(texte: str) -> set:
    ids = {m.group(2) for m in re.finditer(r'\b(?:_|_l|gettext|gettext_lazy)\(\s*(["\'])(.*?)(?<!\\)\1\s*\)', texte)}
    ids |= {m.group(3) for m in re.finditer(r'\bpgettext_lazy\(\s*(["\'])(.*?)\1\s*,\s*(?:["\'])(.*?)["\']\s*\)', texte)}
    ids |= {m.group(2) for m in re.finditer(r'\bngettext\(\s*(["\'])(.*?)\1\s*,', texte)}
    return ids


def msgids_des_sources() -> set:
    ids = set()
    for p in GABARITS:
        ids |= _msgids_gabarit(p.read_text(encoding="utf-8"))
    for p in SOURCES_PY:
        ids |= _msgids_python(p.read_text(encoding="utf-8"))
    return ids


def test_les_sources_utilisent_bien_la_traduction():
    assert len(msgids_des_sources()) > 120


def test_chaque_texte_des_sources_est_dans_le_catalogue_anglais():
    presents = {m.id if isinstance(m.id, str) else m.id[0] for m in catalogue_po() if m.id}
    assert sorted(msgids_des_sources() - presents) == []


def test_chaque_entree_est_traduite_sans_marque_floue():
    manquantes = [m.id for m in catalogue_po() if m.id and (not m.string or (isinstance(m.string, tuple) and not all(m.string)) or m.fuzzy)]
    assert manquantes == []


def test_les_parametres_sont_identiques_dans_la_traduction():
    motif = re.compile(r"%\(\w+\)s|%s|%%")
    ecarts = []
    for m in catalogue_po():
        if not m.id:
            continue
        ids = m.id if isinstance(m.id, tuple) else (m.id,)
        chaines = m.string if isinstance(m.string, tuple) else (m.string,)
        for i, s in zip(ids * 2, chaines):
            if sorted(motif.findall(i)) != sorted(motif.findall(s)):
                ecarts.append((i, s))
    assert ecarts == []


def test_le_fichier_compile_est_a_jour():
    with MO.open("rb") as f:
        mo = gettext.GNUTranslations(f)
    perimes = []
    for m in catalogue_po():
        if m.id and isinstance(m.id, str):
            cle = f"{m.context}\x04{m.id}" if m.context else m.id
            if mo._catalog.get(cle) != m.string:
                perimes.append(m.id)
    assert perimes == []


# ------------------------------------------------------------------ aucun texte en dur dans les gabarits
def _texte_visible_hors_traduction(texte: str) -> list[str]:
    t = re.sub(r"{%\s*blocktranslate.*?endblocktranslate\s*%}", " ", texte, flags=re.S)
    t = re.sub(r"{#.*?#}|{%.*?%}|{{.*?}}", " ", t, flags=re.S)
    t = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", t, flags=re.S)
    t = re.sub(r"<([a-z0-9]+)\b[^>]*translate=\"no\"[^>]*>[^<]*</\1>", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return [m for m in re.findall(r"[^\s·−≠★☆%/|]+(?:\s+[^\s·−≠★☆%/|]+)*", t) if re.search(r"[A-Za-zÀ-ÿ]{2,}", m)]


@pytest.mark.parametrize("gabarit", [p for p in GABARITS if p.name != "_decor.html"], ids=lambda p: p.name)
def test_aucun_texte_en_dur_dans_les_gabarits(gabarit):
    assert _texte_visible_hors_traduction(gabarit.read_text(encoding="utf-8")) == []


def test_aucun_attribut_lu_a_l_ecran_en_dur():
    fautifs = []
    for p in GABARITS:
        for m in re.finditer(r'\b(aria-label|aria-description|title|placeholder|alt|content|data-confirmer)="([^"{]*[A-Za-zÀ-ÿ]{3,}[^"{]*)"', p.read_text(encoding="utf-8")):
            if not (m.group(1) == "content" and m.group(2).startswith(("width", "light", "noindex"))):
                fautifs.append(f"{p.name}: {m.group(0)}")
    assert fautifs == []


# ------------------------------------------------------------------ pages rendues en anglais
FRANCAIS = None


def _phrases_francaises():
    global FRANCAIS
    if FRANCAIS is None:
        FRANCAIS = sorted({m.id for m in catalogue_po() if isinstance(m.id, str) and m.id != m.string
                           and len(m.id) >= 10 and "%(" not in m.id and "<" not in m.id})
    return FRANCAIS


@pytest.fixture
def client_en(client):
    client.force_login(get_user_model().objects.create_user("eleve", email="eleve@exemple.cm", password="givre-capillaire-2026"))
    client.post(reverse("set_language"), {"language": "en", "next": "/"})
    return client


def _sans_francais(html: str) -> list[str]:
    import html as h
    # les valeurs d'option (value="…") sont des valeurs machine comparées au texte du firmware, jamais affichées
    texte = h.unescape(re.sub(r'\svalue="[^"]*"', " ", html))
    return [p for p in _phrases_francaises() if p in texte]


@pytest.mark.django_db
def test_parcours_complet_en_anglais_sans_phrase_francaise(client_en):
    pages = [client_en.get(reverse("accueil")), client_en.get(reverse("carte")), client_en.get(reverse("connexion")),
             client_en.get(reverse("inscription"))]
    client_en.post(reverse("jouer", args=["N0"]))
    pages.append(client_en.get(reverse("manche", args=[Manche.objects.latest("debut").pk])))  # atelier N0
    from enquetes.models import ResultatNiveau
    for code in ("N0", "N1"):  # tournées N0 et N1 (G23, G24) supposées réussies
        ResultatNiveau.objects.create(utilisateur=Manche.objects.latest("debut").utilisateur, niveau_code=code,
                                      meilleures_etoiles=3, tentatives=1, derniere_date="2026-12-05")
    client_en.post(reverse("jouer", args=["N1"]))
    n1 = Manche.objects.latest("debut")
    pages.append(client_en.get(reverse("manche", args=[n1.pk])))  # tournée N1
    client_en.post(reverse("indice", args=[n1.pk]), {"famille": "mesure", "cible": "I_CMP"}, HTTP_HX_REQUEST="true")
    client_en.post(reverse("reponse", args=[n1.pk]), {"defaut": "F1", "action": ACTION_AUCUNE, "comparer_I_CMP": "B", "comparer_SH": "N"})
    pages.append(client_en.get(reverse("resultat", args=[n1.pk])))  # correction avec « comparer »
    for code in ("N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N10"):  # tournées N2–N10 (G25) supposées réussies
        ResultatNiveau.objects.create(utilisateur=n1.utilisateur, niveau_code=code, meilleures_etoiles=3, tentatives=1,
                                      derniere_date="2026-12-05")
    client_en.post(reverse("jouer", args=["N10"]))
    n10 = Manche.objects.latest("debut")
    pages.append(client_en.get(reverse("manche", args=[n10.pk])))  # tournée N10 : voie invalide
    client_en.post(reverse("reponse", args=[n10.pk]), {"defaut": "F10", "action": "x", "tsat_evap": "invalide", "comparer_BP": "X"})
    pages.append(client_en.get(reverse("resultat", args=[n10.pk])))
    client_en.post(reverse("jouer", args=["P1"]))  # indices payants : paires et examen
    m = Manche.objects.latest("debut")
    for famille, cible in (("mesure", "SC"), ("toucher", "FDS"), ("visuel", "EVA")):
        pages.append(client_en.post(reverse("indice", args=[m.pk]), {"famille": famille, "cible": cible}, HTTP_HX_REQUEST="true"))
    pages.append(client_en.get(reverse("manche", args=[m.pk])))
    client_en.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    pages.append(client_en.get(reverse("resultat", args=[m.pk])))
    client_en.post(reverse("examen"))
    ex = Manche.objects.latest("debut").examen
    for _ in range(11):
        client_en.post(reverse("reponse", args=[ex.manches.get(fin__isnull=True).pk]), {"defaut": "F1", "action": "x"})
    pages.append(client_en.get(reverse("bilan", args=[ex.pk])))
    trouvees = {p for r in pages for p in _sans_francais(r.content.decode())}
    assert sorted(trouvees) == []
    assert "Learn to find the fault in a refrigerated cabinet" in pages[0].content.decode() and "Find the fault" in pages[1].content.decode()


@pytest.mark.django_db
def test_la_fiche_anglaise_vient_des_donnees_traduites(client_en):
    get_user_model()
    client_en.post(reverse("jouer", args=["N0"]))
    m = Manche.objects.latest("debut")
    client_en.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    html = client_en.get(reverse("resultat", args=[m.pk])).content.decode()
    fiche_en = json.loads((donnees.settings.JEU_DONNEES / "fiches_en.json").read_text(encoding="utf-8"))["fiches"]["NORMAL"]
    assert fiche_en["physique"][:40] in html.replace("&#x27;", "'")


# ------------------------------------------------------------------ données traduites (catalogue_en, fiches_en)
def test_chaque_traduction_porte_l_empreinte_du_francais_du_firmware():
    en = donnees.catalogue_en()
    perimees = [d["code"] for d in donnees.catalogue()["defauts"] if en.get(d["code"], {}).get("empreinte") != empreinte_defaut(d)]
    assert perimees == []


def test_les_fiches_anglaises_couvrent_les_onze_cas():
    assert sorted(donnees.fiches("en")) == sorted(donnees.fiches("fr"))


def test_chaque_procedure_anglaise_porte_l_empreinte_du_francais():
    """US-H3.11 : gestes rédigés traduits ; un changement du français sans retraduction fait échouer ce test."""
    from enquetes import donnees, textes
    fr, en = donnees.interventions()["procedures"], donnees.interventions_en()["procedures"]
    assert set(en) == set(fr)
    perimes = [c for c in fr if en[c]["empreinte"] != textes.empreinte_procedure(fr[c])
               or len(en[c]["gestes"]) != len(fr[c])
               or any(("libelle" in g) != ("libelle" in t) for g, t in zip(fr[c], en[c]["gestes"]))]
    assert perimes == []
