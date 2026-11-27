# Preuves US-G1 / US-G2 — simulation Velxio (27/11/2026)

Même coeur `ddf_core` que les envs PlatformIO, importé dans Velxio (Docker local) via
`python simulation/preparer_velxio.py <n>` puis compilé par Velxio (ESP-IDF, ESP32 DevKit V1)
et exécuté sous QEMU. 1 cycle = 10 s simulées toutes les 100 ms ; défaut à t = 3600 s ;
apprentissage de 24 h simulées au démarrage.

| Scénario | Sortie série (extrait) | Voyants | Capture |
|---|---|---|---|
| F3 condenseur encrassé | SUSPECT à 3650 s, **CONFIRME F3 à 3940 s** (+340 s), relais=OK | ALARME allumé, RELAIS éteint | `velxio_f3_alarme.png` |
| F9 sous-tension 175 V | **relais=COUPE à 3900 s** (sûreté U_MIN, avant le diagnostic), CONFIRME F9 à 3940 s | ALARME et RELAIS allumés | `velxio_f9_coupure.png` |

Constat : sans apprentissage (seuils de littérature par défaut), F3 oscillait entre SUSPECT et
AUCUN sans jamais être confirmé sur 6000 s : l'apprentissage sur site (US-B1) est indispensable.
