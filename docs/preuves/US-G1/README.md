# Preuves US-G1 / US-G2 — simulation Velxio (27/11/2026)

Même coeur `ddf_core` que les envs PlatformIO, importé dans Velxio (Docker local) via
`python simulation/preparer_velxio.py <n>` puis compilé par Velxio (ESP-IDF, ESP32 DevKit V1)
et exécuté sous QEMU. 1 cycle = 10 s simulées toutes les 100 ms ; défaut à t = 3600 s ;
apprentissage de 24 h simulées au démarrage.

## Résultats des 11 scénarios (DoD « Moteur DDF » n°1 en simulation)

| Scénario | Résultat dans Velxio | Délai après apparition | Relais | Capture |
|---|---|---|---|---|
| NORMAL | aucune confirmation jusqu'à t = 5520 s | — | OK | `velxio_scenario_0.png` |
| F1 fuite | CONFIRME **F1** | 370 s | OK | `velxio_scenario_1.png` |
| F2 surcharge | CONFIRME **F2** | 370 s | OK | `velxio_scenario_2.png` |
| F3 condenseur encrassé | CONFIRME **F3** (SUSPECT dès 3650 s) | 340 s | OK, ALARME seule | `velxio_f3_alarme.png` |
| F4 évaporateur givré | CONFIRME **F4** | 370 s | OK | `velxio_scenario_4.png` |
| F5 ventilateur évap HS | CONFIRME **F5** | 370 s | OK | `velxio_scenario_5.png` |
| F6 capillaire obstrué | CONFIRME **F6** | 350 s | OK | `velxio_scenario_6.png` |
| F7 compresseur inefficace | CONFIRME **F7** | 370 s | OK | `velxio_scenario_7.png` |
| F8 joint de porte | CONFIRME **F8** | 370 s | OK | `velxio_scenario_8.png` |
| F9 sous-tension 175 V | CONFIRME **F9** à 3940 s ; **relais=COUPE dès 3900 s** (sûreté U_MIN, indépendante du diagnostic) | 340 s | COUPE | `velxio_f9_coupure.png` |
| F10 sonde BP débranchée | CONFIRME **F10** | 290 s | OK | `velxio_scenario_10.png` |

Bilan : **10/10 défauts bien classés, 0 alarme sur NORMAL, délais 290–370 s (≤ 900 s)**, et seul F9
commande le relais, par la sûreté. Identique aux tests natifs (`test_scenarios`, `test_controleur`).

Incident : un premier essai de F7 s'est interrompu à t = 600 s (blocage de l'outil de pilotage du
navigateur, avant l'apparition du défaut) ; relancé, il confirme F7 à +370 s.

Constat : sans apprentissage (seuils de littérature par défaut), F3 oscillait entre SUSPECT et
AUCUN sans jamais être confirmé sur 6000 s : l'apprentissage sur site (US-B1) est indispensable.
