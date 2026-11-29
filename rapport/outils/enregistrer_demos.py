"""Pilote OBS Studio (WebSocket 5) pour enregistrer les démonstrations du projet CF-DDF.

Usage :
  python rapport/outils/enregistrer_demos.py preparer
  python rapport/outils/enregistrer_demos.py debut <id> "<titre affiché>"
  python rapport/outils/enregistrer_demos.py fin <id>

- Mot de passe du WebSocket : variable OBS_WS_PASSWORD ou fichier désigné par OBS_WS_PASSWORD_FILE
  (jamais dans le dépôt).
- « preparer » ajoute à la scène courante un bandeau de titre (texte OBS) et coupe micro et son du
  bureau : les vidéos sont muettes, le commentaire se fait en direct pendant la soutenance.
- « debut » écrit le titre dans le bandeau puis démarre l'enregistrement ; « fin » l'arrête et range
  le fichier sous rapport/videos/<id>.mp4 (dossier ignoré par git, fichiers volumineux).
"""
from __future__ import annotations

import os
import shutil
import sys
import time
from pathlib import Path

import obsws_python as obs

RACINE = Path(__file__).resolve().parents[2]
VIDEOS = RACINE / "rapport" / "videos"
BANDEAU = "CF-DDF titre"


def client() -> obs.ReqClient:
    mdp = os.environ.get("OBS_WS_PASSWORD")
    if not mdp and os.environ.get("OBS_WS_PASSWORD_FILE"):
        mdp = Path(os.environ["OBS_WS_PASSWORD_FILE"]).read_text().strip()
    return obs.ReqClient(host="localhost", port=4455, password=mdp, timeout=10)


def preparer(c: obs.ReqClient) -> None:
    scene = c.get_current_program_scene().current_program_scene_name
    noms = [i["inputName"] for i in c.get_input_list().inputs]
    if BANDEAU not in noms:
        c.create_input(scene, BANDEAU, "text_gdiplus_v3", {
            "text": "CF-DDF", "font": {"face": "Arial", "size": 30, "style": "Bold"},
            "color": 0xFFFFFFFF, "bk_color": 0xFF2E7D32, "bk_opacity": 92,
            "extents": True, "extents_cx": 1366, "extents_cy": 46, "align": "center", "valign": "center",
        }, True)
        item = c.get_scene_item_id(scene, BANDEAU).scene_item_id
        video = c.get_video_settings()
        c.set_scene_item_transform(scene, item, {"positionX": 0.0,
                                                 "positionY": float(video.base_height - 46)})
    for nom in ("Mic/Aux", "Audio du bureau"):
        if nom in noms:
            c.set_input_mute(nom, True)
    VIDEOS.mkdir(parents=True, exist_ok=True)
    print("OBS prêt : scène", scene, "| bandeau", BANDEAU, "| audio coupé")


def debut(c: obs.ReqClient, ident: str, titre: str) -> None:
    if c.get_record_status().output_active:
        sys.exit("un enregistrement est déjà en cours")
    c.set_input_settings(BANDEAU, {"text": titre}, True)
    time.sleep(0.5)
    c.start_record()
    print("enregistrement démarré :", ident)


def fin(c: obs.ReqClient, ident: str) -> None:
    chemin = Path(c.stop_record().output_path)
    for _ in range(40):  # attendre la fermeture du fichier par OBS
        time.sleep(0.5)
        try:
            with open(chemin, "rb+"):
                break
        except OSError:
            continue
    VIDEOS.mkdir(parents=True, exist_ok=True)
    cible = VIDEOS / f"{ident}{chemin.suffix}"
    shutil.move(str(chemin), cible)
    print("vidéo :", cible, f"({cible.stat().st_size / 1e6:.1f} Mo)")


def main() -> None:
    action = sys.argv[1]
    c = client()
    if action == "preparer":
        preparer(c)
    elif action == "debut":
        debut(c, sys.argv[2], sys.argv[3])
    elif action == "fin":
        fin(c, sys.argv[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
