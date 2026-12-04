# Preuve US-E1 — point d'accès « CF-DDF », portail captif, `192.168.4.1` et `cf-ddf.local`

Essai du 03/12/2026 sur matériel réel.

- **ESP32** : DevKit 38 broches sur COM3, firmware `pio run -e real -t upload` (commit de travail
  `develop`), sans capteurs ni RTC branchés, `secrets.h` absent → valeurs de
  `secrets.example.h` (mot de passe de test, aucun identifiant réel).
- **Téléphone** : Infinix X6525D, **Android 14**, Chrome, données mobiles actives.

| Étape | Résultat | Capture |
|---|---|---|
| Rejoindre « CF-DDF » (WPA2) depuis Réglages > Wi-Fi | connecté, adresse 192.168.4.2 ; Android affiche « Sign in to network » (portail détecté) | `00_wifi_sign_in.png` |
| Toucher la notification « Sign in to Wi-Fi network » | « Sign in to CF-DDF — 192.168.4.1 » : tableau de bord ouvert, **En direct** | `01_portail_captif.png` |
| Chrome, `http://192.168.4.1` | tableau de bord **En direct** (≈ 0,6 s) | `02_chrome_192.168.4.1.png` |
| Chrome, `http://cf-ddf.local` | tableau de bord **En direct** ; premier chargement ≈ 4,7 s, puis ≈ 0,6 s | `03_chrome_cf-ddf.local.png` |

Mesures du délai jusqu'à « En direct » (DevTools de Chrome par ADB, 3 chargements chacun) :
`cf-ddf.local` 4,7 / 0,6 / 0,6 s ; `192.168.4.1` 0,8 / 0,6 / 0,6 s.

Observations :

- Lors du **tout premier** chargement par `cf-ddf.local`, Chrome a reçu un HTML tronqué
  (5 592 caractères sur 6 731, coupé dans le script) : la page est restée sur « Connexion à
  l'armoire… ». Un rechargement a suffi ; non reproduit sur 7 chargements suivants. À surveiller
  sur site (servir la page en flux `PROGMEM` si cela se reproduit).
- Sans capteurs, les sondes sont « invalide » (F10 confirmé) et les entrées analogiques en l'air
  donnent des valeurs fictives : la tension secteur lue basse a déclenché la coupure de sûreté
  `U_MIN` (relais non câblé pendant l'essai). **Corrigé ensuite** : la tension secteur est
  contrôlée (point milieu, écrêtage, < 80 V impossible) et un capteur débranché donne U_SEC
  invalide (F10), sans coupure (`tensionSecteur`, tests `test_capteurs` et `test_source_capteurs`).
- Non testé : Android 11 et antérieur (le Samsung A20s n'était plus branché), iPhone.
