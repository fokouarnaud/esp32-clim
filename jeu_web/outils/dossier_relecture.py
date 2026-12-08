"""Dossier de relecture de l'encadreur : tous les contenus du jeu « à valider », en un seul document.

Généré depuis jeu_web/donnees/ (jamais recopié à la main) ; une case à cocher par contenu, la source en regard.
DoD US-H3 (PRD-8.7, critère 6) : 100 % des contenus relus et datés. Après relecture, passer `valide_encadreur` à
true dans le JSON concerné, avec la date, puis régénérer ce dossier.

Usage : python jeu_web/outils/dossier_relecture.py [--verifier]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "donnees"
SORTIE = RACINE.parent / "docs" / "relecture" / "relecture_encadreur.md"
CAS = ("NORMAL", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10")


def _lire(dossier: Path, nom: str) -> dict:
    return json.loads((dossier / nom).read_text(encoding="utf-8"))


def _etat(valide: bool) -> str:
    return "relu" if valide else "à relire"


def _geste(g: dict, actions: dict, defaut: str | None = None) -> str:
    if "catalogue" in g:
        defaut = g.get("defaut", defaut)
        return f"{actions[defaut][g['catalogue']]} *(geste du catalogue {defaut}, rang {g['catalogue']})*"
    return g["libelle"]


def construire(dossier: Path = DONNEES) -> str:
    cat = _lire(dossier, "catalogue.json")
    actions = {d["code"]: d["actions_depannage"] for d in cat["defauts"]}
    l = ["# Dossier de relecture de l'encadreur — jeu de dépannage", "",
         "Document **généré** par `jeu_web/outils/dossier_relecture.py` depuis `jeu_web/donnees/` : ne pas le modifier à la",
         "main. Cocher chaque contenu relu, noter la correction en marge, puis passer `valide_encadreur` à `true` (avec la",
         "date) dans le fichier indiqué et régénérer. Tant qu'un contenu n'est pas relu, le jeu affiche le bandeau",
         "« Contenu pédagogique en cours de validation ».", "",
         "Relu par : ____________________   Date : ____ / ____ / ________   Signature : ____________________", ""]

    f = _lire(dossier, "fiches.json")
    l += [f"## 1. Fiches d'explication (`fiches.json`, {_etat(f['valide_encadreur'])})", "", f"Source : {f['source']}", ""]
    for code in CAS:
        x = f["fiches"].get(code)
        if not x:
            continue
        l += [f"### {code}", "", f"- [ ] **Ce qui se passe** : {x['physique']}"]
        if x.get("trancher"):
            l.append(f"- [ ] **Face à {x['trancher']['confusable']}** : {x['trancher']['critere']}")
        if x.get("idee_recue"):
            l.append(f"- [ ] **Idée reçue** : « {x['idee_recue']['affirmation']} » → {x['idee_recue']['correction']}")
        l.append("")

    it = _lire(dossier, "indices_terrain.json")
    l += ["## 2. Indices terrain : toucher et regarder (`indices_terrain.json`)", "",
          "Les sensations et observations affichées pour chaque cas (teintes au toucher, givre, ventilateurs, huile,",
          "encrassement, porte) se relisent en jouant le cas ; une case par cas et par famille.", ""]
    for code in CAS:
        for fam, x in it["indices"].get(code, {}).items():
            l.append(f"- [ ] {code}, {'toucher' if fam == 'toucher' else 'regarder'} ({_etat(x['valide_encadreur'])}) — source : {x['source']}")
    l.append("")

    iv = _lire(dossier, "interventions.json")
    l += [f"## 3. Procédures d'intervention (`interventions.json`, {_etat(iv['valide_encadreur'])})", "",
          "Vérifier l'**ordre** des gestes et l'explication donnée quand un geste vient trop tôt.", ""]
    for code, proc in iv["procedures"].items():
        l += [f"### {code}", ""]
        for k, g in enumerate(proc, 1):
            l.append(f"- [ ] {k}. {_geste(g, actions, code)} — si trop tôt : {g['explication_erreur']}")
        l.append("")

    for nom, titre in (("mise_en_service.json", "4. Jeu « Mise en service »"), ("montage.json", "5. Jeu « Pose du boîtier »")):
        d = _lire(dossier, nom)
        l += [f"## {titre} (`{nom}`, {_etat(d['valide_encadreur'])})", "", f"Source : {d['source']}", ""]
        for k, g in enumerate(d["gestes"], 1):
            l.append(f"- [ ] {k}. {_geste(g, actions)} — si trop tôt : {g['explication_erreur']}")
        l.append("")

    e = _lire(dossier, "electricite.json")
    l += [f"## 6. Jeu « Électricité du groupe » (`electricite.json`, {_etat(e['valide_encadreur'])})", "", f"Source : {e['source']}", ""]
    for p in e["protections"]:
        faux = " ; ".join(d["fr"] for d in p["distracteurs"])
        l.append(f"- [ ] **{p['question']['fr']}** Réponse : {p['reponse']['fr']} Pourquoi : {p['explication']['fr']} "
                 f"(réponses fausses proposées : {faux}) — source : {p['source']}")
    l.append("")

    r = _lire(dossier, "reperes_terrain.json")
    l += ["## 7. Repères de terrain (`reperes_terrain.json`)", ""]
    for x in r["reperes"]:
        l.append(f"- [ ] {x['libelle']['fr']} : {x['ecart_min']} à {x['ecart_max']} {x['unite']} ({_etat(x['valide_encadreur'])}) — source : {x['source']['fr']}")
    l.append("")

    tv = _lire(dossier, "regles_jeu.json")["temps_virtuel"]
    l += [f"## 8. Temps virtuel du technicien (`regles_jeu.json`, `temps_virtuel`, {_etat(tv['valide_encadreur'])})", "",
          f"- [ ] Regarder {tv['regarder_min']} min, toucher {tv['toucher_min']} min, pince {tv['pince_min']} min par voie, "
          f"raccorder et purger le manifold {tv['raccordement_min']} min puis {tv['pression_min']} min par pression ; "
          f"budget {tv['budget_min']} min, 2 étoiles à {tv['seuil_2_min']} min au plus, 3 étoiles à {tv['seuil_3_min']} min au plus — "
          f"source : {tv['source']}", ""]

    l += ["## 9. Traductions anglaises", "",
          "- [ ] `fiches_en.json`, `catalogue_en.json`, `mise_en_service_en.json`, `montage_en.json`, `locale/en/` : relecture par",
          "  une personne qui lit l'anglais technique (le français reste la référence).", "",
          "## 10. Points du livre à trancher", "",
          "- [ ] Statut « Transition / 2015 » du R22 et des mélanges à HCFC (tableau p. 59) : à actualiser pour le Cameroun (G35).",
          "- [ ] Méthode « seringue » listée deux fois dans la vidange d'huile (p. 59) (G35).",
          "- [ ] Suivi par le formateur (US-H3.14) : dossier `docs/conception/US-H3.14_suivi_formateur.md` à valider avant tout code.", ""]
    return "\n".join(l)


def main(argv: list[str]) -> int:
    texte = construire()
    if "--verifier" in argv:
        if not SORTIE.exists() or SORTIE.read_text(encoding="utf-8") != texte:
            print("ERREUR : dossier de relecture périmé, relancer dossier_relecture.py")
            return 1
        print("OK : dossier de relecture à jour.")
        return 0
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(texte, encoding="utf-8")
    print(f"Écrit {SORTIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
