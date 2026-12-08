"""US-H3.26 (PRD-8.9, P-27) : questions inversées et « trouver l'erreur », générées depuis la matrice (G3, NJ13).

- « completer » : une panne est donnée, l'élève coche ↑ / = / ↓ pour quelques grandeurs ; attendu = sa ligne de matrice.
- « erreurs » : un tableau de la panne où 0 à 3 tendances ont été changées ; l'élève coche les lignes fausses.
Même graine = même exercice ; rien n'est écrit à la main : tout vient de catalogue.json (généré du firmware)."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.tableau import corriger, generer_tableau

from .test_vues import _connecte

REGLES = {"nb_grandeurs": 5, "max_erreurs": 3}


def _cat():
    return donnees.catalogue()


def _ligne(code):
    return next(d for d in _cat()["defauts"] if d["code"] == code)["symptomes"]


def test_meme_graine_meme_exercice_et_les_deux_types_existent():
    assert generer_tableau(5, _cat(), REGLES) == generer_tableau(5, _cat(), REGLES)
    assert {generer_tableau(g, _cat(), REGLES).type for g in range(1, 60)} == {"completer", "erreurs"}


@pytest.mark.parametrize("graine", range(1, 120))
def test_tout_est_trace_jusqu_a_la_matrice(graine):
    t = generer_tableau(graine, _cat(), REGLES)
    vraie = _ligne(t.defaut)
    assert len(t.lignes) == REGLES["nb_grandeurs"] and len({l["grandeur"] for l in t.lignes}) == REGLES["nb_grandeurs"]
    assert sum(vraie[l["grandeur"]] in "HB" for l in t.lignes) >= 2  # au moins deux vrais symptômes à reconnaître
    for l in t.lignes:
        assert l["attendu"] == vraie[l["grandeur"]] and l["attendu"] in "HNB"  # jamais « indifférent »
        if t.type == "erreurs":
            assert (l["affiche"] != l["attendu"]) == l["fausse"]
    if t.type == "erreurs":
        assert 0 <= sum(l["fausse"] for l in t.lignes) <= REGLES["max_erreurs"]


def test_corriger_completer():
    t = next(generer_tableau(g, _cat(), REGLES) for g in range(1, 60) if generer_tableau(g, _cat(), REGLES).type == "completer")
    justes = {l["grandeur"]: l["attendu"] for l in t.lignes}
    assert corriger(t, justes).juste
    g0 = t.lignes[0]["grandeur"]
    faux = {**justes, g0: "H" if justes[g0] != "H" else "B"}
    c = corriger(t, faux)
    assert not c.juste and c.lignes[g0] is False and sum(c.lignes.values()) == len(t.lignes) - 1


def test_corriger_erreurs():
    t = next(generer_tableau(g, _cat(), REGLES) for g in range(1, 200)
             if generer_tableau(g, _cat(), REGLES).type == "erreurs" and any(l["fausse"] for l in generer_tableau(g, _cat(), REGLES).lignes))
    fausses = {l["grandeur"] for l in t.lignes if l["fausse"]}
    assert corriger(t, fausses).juste
    assert not corriger(t, set()).juste


def test_les_reglages_viennent_de_regles_jeu():
    assert donnees.regles()["tableau"] == REGLES


# ------------------------------------------------------------------ vues
@pytest.mark.django_db
def test_page_puis_correction(client):
    client = _connecte(client)
    r = client.get(reverse("tableau"))
    assert r.status_code == 302
    url = r["Location"]
    graine = int(url.rstrip("/").split("/")[-1])
    t = generer_tableau(graine, _cat(), donnees.regles()["tableau"])
    html = client.get(url).content.decode()
    assert t.defaut in html
    if t.type == "completer":
        data = {f"t_{l['grandeur']}": l["attendu"] for l in t.lignes}
    else:
        data = {"fausses": [l["grandeur"] for l in t.lignes if l["fausse"]]}
    html = client.post(url, data).content.decode()
    assert 'data-juste="oui"' in html
    assert "matrice" not in html.lower() and "firmware" not in html.lower()  # jargon interne jamais affiché


@pytest.mark.django_db
def test_saisie_inconnue_refusee(client):
    client = _connecte(client)
    url = reverse("tableau_exercice", args=[3])
    t = generer_tableau(3, _cat(), donnees.regles()["tableau"])
    data = {f"t_{l['grandeur']}": "Z" for l in t.lignes} if t.type == "completer" else {"fausses": ["XXX"]}
    assert client.post(url, data).status_code == 400


@pytest.mark.django_db
def test_lien_depuis_la_carte(client):
    client = _connecte(client)
    assert f'href="{reverse("tableau")}"' in client.get(reverse("carte")).content.decode()


@pytest.mark.django_db
def test_la_bonne_reponse_est_acceptee_pour_40_graines(client):
    """Régression : une case « indifférente » de la matrice rendait l'exercice impossible (400)."""
    client = _connecte(client)
    for g in range(1, 41):
        t = generer_tableau(g, _cat(), donnees.regles()["tableau"])
        data = ({f"t_{l['grandeur']}": l["attendu"] for l in t.lignes} if t.type == "completer"
                else {"fausses": [l["grandeur"] for l in t.lignes if l["fausse"]]})
        r = client.post(reverse("tableau_exercice", args=[g]), data)
        assert r.status_code == 200 and 'data-juste="oui"' in r.content.decode(), g
