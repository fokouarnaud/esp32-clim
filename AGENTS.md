# AGENTS.md — DDF (FDD) d'une enceinte frigorifique négative par ESP32

Projet de formation, spécialité **Froid et climatisation**, Centre de Formation Professionnelle
**« La Vocation »** (Approche Par Compétence), Odza, Yaoundé — année 2026‑2027.
Encadreur : M. Junior. Étudiants : Fokou Arnaud, Naoussi Leonel.

Cible : armoire frigorifique inox, groupe **Electrolux MR22T**, fluide **R404A**, **froid négatif (~ -18 °C)**,
détente par **tube capillaire**, dégivrage **électrique**.

> Règle absolue : aucun identifiant ni mot de passe (site de cours, WiFi, SIM) dans ce dépôt.

---

## GOALS

### 1. Objectifs fonctionnels prioritaires

Ordre de priorité = ordre de livraison.

**P1 — Phase 1 : prototype procédural hors‑ligne (release `v1.0.0`, ~4 semaines)**
1. **Acquérir en continu** (1 s) : 5 sondes DS18B20 étanches sur bus 1-Wire (refoulement, entrée capillaire / ligne liquide,
   sortie capillaire / entrée évaporateur, sortie évaporateur / aspiration, ambiance enceinte),
   DHT11 (air entrée condenseur + HR local), pressions **HP et BP** (0,5–4,5 V),
   courant compresseur, courant ventilateur évaporateur, tension secteur, contact de porte (ILS),
   état de la résistance de dégivrage (opto PC817).
2. **Calculer les grandeurs dérivées** : Tsat évap/cond (table R404A embarquée), surchauffe,
   sous‑refroidissement, approche condenseur (Tcond − Tair), ΔT refoulement, courant normalisé.
3. **Détecter et diagnostiquer** les 10 classes de défauts « mauvais refroidissement » par
   **matrice symptômes (↑/=/↓) → défauts**, filtre de persistance, inhibition au démarrage (5 min)
   et pendant le dégivrage ; références « saines » **apprises sur site (24–48 h)**, seuils de
   littérature par défaut :
   F1 manque de fluide / fuite · F2 surcharge · F3 mauvaise condensation (condenseur encrassé,
   ventilateur condenseur HS) · F4 évaporateur givré/encrassé · F5 ventilateur évaporateur HS ·
   F6 capillaire obstrué · F7 compresseur inefficace · F8 isolation / porte / joint ·
   F9 sous‑tension / coupure secteur · F10 défaut capteur.
   Pour chaque défaut : causes, conséquences (financières, sanitaires, matérielles), action de dépannage.
4. **Alerter sans internet** : SMS + appel (SIM800L), buzzer/voyant, écran OLED, page web.
5. **Protéger** : couper le compresseur **uniquement** sur HP excessive, surintensité compresseur
   ou sous‑tension sévère confirmées ; anti‑court‑cycle ≥ 5 min ; bypass manuel.
6. **Interface web locale** (AP « CF-DDF » + STA WiFi du site, mDNS `cf-ddf.local`) :
   mesures temps réel (WebSocket), diagnostic, historique, export CSV, étiquetage du mode/défaut ;
   lecture libre, réglages/étiquetage/bypass sous login.
7. **Journaliser** : CSV toutes les 10 s sur microSD, horodatage RTC DS3231, étiquettes → dataset phase 2.
8. **Simuler** dans Velxio (velxio.dev en ligne, offre gratuite) : même firmware, env PlatformIO `sim` (HAL simulée, scénarios rejoués
   normal + F1–F10 issus d'un modèle R404A, potentiomètres pour la démo) puis env `real` sur l'armoire.
9. **Rapport v1 (LaTeX, style `tex_export_src`)** structuré en mémoire :
   Intro → Ch1 Revue (cycle frigorifique ; réfrigération / congélation / climatisation / chambre froide ;
   R404A ; diagramme enthalpique) → Ch2 État de l'art DDF (règles, modèles physiques, données/ML) →
   Ch3 Méthodologie & conception (schémas frigorifique, puissance, commande, blocs fonctionnels,
   nomenclature et prix FCFA) → Ch4 Réalisation (firmware, simulation, déploiement, dépannage) →
   Ch5 Résultats & discussion → Ch6 Perspectives phases 2–3 → Conclusion.

**P2 — Phase 2 : IA embarquée + cloud de support (release `v2.0.0`)**
10. Dataset **hybride** : réel étiqueté (sain + F3/F5/F8/F9/F10), simulé calibré (F1/F2/F6/F7),
    public si compatible ; validation finale sur données réelles uniquement.
11. Comparer petits modèles (RF/GBM, MLP, 1D‑CNN/LSTM + détecteur d'anomalie) en recettes publiées
    (Edge Impulse possible) ; déployer le meilleur compromis exactitude / mémoire / latence **sur l'ESP32**.
    Le moteur de règles v1 reste actif en secours.
12. Cloud de support : MQTT/TLS, envoi agrégé 1–5 min + immédiat sur défaut, tampon SD rejoué ;
    stack open‑source auto‑hébergée (ThingsBoard CE ou Node‑RED + InfluxDB + Grafana) ;
    notifications Telegram/WhatsApp/SMS ; diagramme enthalpique tracé à partir des mesures.

**P3 — Phase 3 : IA dans le cloud**
13. Modèles de fondation séries temporelles pré‑entraînés (Chronos / MOMENT / TimesFM, zero‑shot ou
    fine‑tuning) + LLM assistant produisant explication et procédure de dépannage en français.

**Critères d'acceptation (phase 1)** — scénarios F1–F10 simulés, puis F3/F5/F8/F9/F10 provoqués sur site :
détection ≤ 15 min · bonne classe ≥ 80 % · ≤ 1 fausse alarme / semaine en fonctionnement sain ·
SMS reçu ≤ 2 min après confirmation.

### 2. Contraintes techniques

- **Matériel** : ESP32‑WROOM‑32 DevKit 38 broches (possédé), relais 1 canal 5 V JQC‑3FF‑S‑Z (possédé),
  DHT11 (possédé, 0–50 °C → jamais dans l'enceinte). À acheter : 5 sondes DS18B20 étanches (3 fils),
  2 transmetteurs de pression, 2 SCT‑013, ZMPT101B, ILS, PC817, SIM800L, OLED SSD1306, DS3231,
  module microSD, HLK‑10M05 (5 V/2 A), buck 4 V/2 A, boîtier IP65. (PCF8574 retiré le 29/11/2026 :
  disponibilité locale non confirmée et inutile depuis les DS18B20, qui libèrent des GPIO.)
- **Composants** : **uniquement des composants réels, référencés et achetables** ; disponibilité au
  Cameroun vérifiée (source + date), sinon « à vérifier en boutique ». Carte : ESP32-DevKitC V4
  (clone 38 broches). Détail des interfaces : `docs/conception/interfaces.md`.
- **Brochage** : relais de coupure **GPIO2** vers l'entrée IN d'un **module relais** à déclenchement
  haut (transistor et diode intégrés), **10 kΩ de maintien au niveau bas** sur IN (relais nu : NPN,
  10 kΩ base-masse, diode de roue libre) ; bus 1-Wire des DS18B20 sur GPIO13 (tirage 4,7 kΩ) ; SPI 18/19/23 + CS 27 (microSD) ; I2C 21/22 (OLED, RTC) ;
  UART2 16/17 (SIM800L) ; entrées analogiques **ADC1 uniquement** (GPIO 32–36 ; ADC2 inutilisable
  avec le WiFi) ; buzzer GPIO25 et voyant GPIO26 (actifs haut), ILS de porte GPIO39/VN lu en tension
  (10 k / ILS + 10 k côté ILS, 100 k côté carte : câble absent = invalide), opto PC817 de dégivrage GPIO14 (tirage 10 kΩ
  côté opto ; opto retiré ou aucun dégivrage en 24 h = invalide) ; DHT11 sur GPIO4 ; lecture du bypass S2 sur GPIO5
  (tirage 10 kΩ). Carte ESP32 sur une plaque d'essai perforée en bakélite 10 x 20 cm (zones disposées comme le banc velxio.dev, pas de circuit imprimé), très basse tension seule, montée dans le coffret
  (schéma KiCad retiré le 04/12/2026, à refaire après validation du câblage par l'encadreur).
- **Adaptations électriques** (bonnes pratiques) : pont diviseur 10 k/12 k + RC sur les
  transmetteurs 0,5–4,5 V (4,5 V → 2,45 V) ; point milieu ≈ 1,3 V (15 k/10 k) pour les SCT-013 ; tirages 4,7 kΩ I2C (une paire),
  10 kΩ sur les CS SPI, le DHT11 et l'opto ; réseau 10 k / 10 k / 100 k de l'ILS ; 100 nF de découplage par module ; diviseur sur
  RXD du SIM800L (2,8 V) et alimentation 4 V/2 A + ≥ 1000 µF ; varistance/RC sur la bobine KM1.
- **Sûreté** : relais **NF fail‑safe en série** dans la chaîne existante (thermostat + pressostats restent
  maîtres) ; ESP32 planté, en reset ou hors tension = relais au repos (garanti par la résistance
  de 10 kΩ qui maintient IN au niveau bas) = compresseur autorisé ; watchdog ; relais → bobine de contacteur, jamais en
  direct sur le compresseur ; interventions 230 V hors tension par l'encadreur.
- **Installation** : pression sur vannes Schrader existantes (pas de brasure) ; DS18B20 avec pâte thermique,
  collier, Armaflex ; séparation nette basse tension / 230 V ; boîtier hors flux chaud du condenseur.
- **Fluide frigorigène** : configurable (constante `FLUIDE` de `main_real.cpp`) parmi les fluides tabulés par CoolProp (R404A, R507A, R22, R134a, R290, R407C) ; R448A/R449A/R452A absents de CoolProp, à ajouter depuis les abaques fabricants. Le seuil de sûreté `hp_max_bar` en découle (saturation bulle à 57 °C : 26,0 bar en R404A, 14,6 bar en R134a) et doit rester sous le pressostat HP.
- **Logiciel** : PlatformIO, framework Arduino, envs `sim` / `real` ; cœur sans Arduino
  `lib/ddf_core/src/ddf/` découpé par couche `hal/ modele/ acquisition/ diagnostic/ surete/
  alertes/ journal/ web/` (+ `controleur`), `src/` = un `main_*.cpp` par env + `hal_real/`
  (détail : `firmware/README.md`) ; ESPAsyncWebServer + WebSocket ; page web intégrée au programme
  (`ddf/web/page_tableau.cpp`, pas de LittleFS ; partition de fichiers libre pour la phase 2).
- **Hors‑ligne d'abord** : la phase 1 fonctionne sans internet ; la phase 2 continue à diagnostiquer
  pendant les coupures internet (inférence embarquée).
- **Contexte camerounais** : réseau électrique instable, data mobile coûteuse, prix en **FCFA**
  relevés en ligne, datés et sourcés + colonne « prix constaté » ; non vérifié = « estimation ».
- **Schémas en code versionné** : TikZ/circuitikz (frigo, puissance, commande, blocs),
  diagramme enthalpique Python (CoolProp + matplotlib) ; schéma électronique KiCad retiré le
  04/12/2026 (à reprendre après validation du câblage).
- **Terminologie** : « DDF (FDD) », taxonomie Katipamula & Brambley ; rédaction en français, niveau APC.
- **Dépôt** : `firmware/`, `simulation/`, `rapport/` (= `tex_export_src` renommé, artefacts de
  compilation ignorés), `docs/schemas/`, `reference/` ; travail sur `develop`, fusion dans `main`
  par jalon, tags `v1.0.0` / `v2.0.0`, branche `release/v1` conservée.
- **Sources** : photos et `livre.pdf` de `reference/chambre_froide/`, PDF/ZIP de `reference/`,
  cours ESP32 en ligne (consulté via Playwright, cité, jamais copié mot pour mot).

### 3. Périmètre strictement hors‑scope

- Régulation complète par l'ESP32 (thermostat, ventilateurs, pilotage du dégivrage) : l'ESP32
  surveille et ne coupe que sur les 3 défauts graves listés.
- Coupure du compresseur sur tout autre défaut (F1–F8, F10) : alerte uniquement.
- Provoquer sur l'armoire réelle F1 (fuite), F2 (surcharge), F6 (capillaire bouché), F7 (compresseur
  usé) : simulation uniquement.
- Triphasé / « absence de phase » réelle, détendeur thermostatique, chambres froides walk‑in,
  froid positif, climatisation : traités dans l'état de l'art seulement.
- Application mobile native (Android/iOS) : uniquement la page web servie par l'ESP32.
- IA, cloud ou internet en phase 1.
- Entraîner un modèle de fondation ou un réseau profond « from scratch ».
- Plateformes cloud payantes (AWS IoT, Azure IoT, GCP) et services managés propriétaires.
- Stocker identifiants, mots de passe ou numéros de SIM dans le dépôt.
- Reproduire tel quel du texte ou des figures du cours en ligne.

---

## PRD — Product Requirements Document

### PRD‑1. Problème et valeur

Une panne qui dégrade le froid d'une enceinte négative est souvent découverte trop tard (produits
décongelés, compresseur détruit, facture de dépannage). Le système **CF‑DDF** surveille le cycle
frigorifique en continu, reconnaît le défaut probable (F1–F10), en donne causes, conséquences et
action de dépannage, alerte le technicien sans internet et coupe le compresseur sur les seuls
défauts qui le détruiraient. Indicateur clé : **délai entre l'apparition du défaut et l'alerte reçue**.

### PRD‑2. Utilisateurs (personas)

| Persona | Rôle | Besoin principal |
|---------|------|------------------|
| **Technicien frigoriste** (étudiant, encadreur) | Installe, met en service, dépanne | Grandeurs fiables (SH, SC, HP/BP), diagnostic argumenté, export CSV |
| **Exploitant** (propriétaire de l'armoire) | Stocke la marchandise | Être prévenu vite, savoir quoi faire, ne pas perdre le stock |
| **Encadreur / jury** | Évalue le projet | Rapport rigoureux, résultats chiffrés, démonstration reproductible |
| **Data scientist** (phase 2–3) | Entraîne et compare les modèles | Dataset étiqueté, horodaté, propre |

### PRD‑3. User Stories

Format : *En tant que … je veux … afin de …* — critères d'acceptation (CA) vérifiables.
Priorité : **M** = Must (v1.0.0 bloquant), **S** = Should, **C** = Could. Phase entre crochets.

#### EPIC A — Acquisition et grandeurs dérivées [P1]

- **US‑A1 (M)** — En tant que technicien, je veux lire en temps réel les 6 températures, HP, BP,
  les 2 courants, la tension, l'état porte et l'état dégivrage, afin de connaître l'état du cycle.
  - CA1 : période d'acquisition 1 s ± 100 ms, toutes voies.
  - CA2 : températures DS18B20 : résolution 0,0625 °C ; erreur ≤ ± 0,5 °C entre −10 et +85 °C après étalonnage
    (bain glace 0 °C) ; ± 2 °C au-delà (refoulement), limite assumée et discutée au Ch5.
  - CA3 : pression : erreur ≤ ± 2 % pleine échelle après étalonnage au manomètre du manifold.
  - CA4 : toute voie hors plage, sonde DS18B20 absente ou CRC faux → valeur marquée `invalide`, jamais 0.
- **US‑A2 (M)** — En tant que technicien, je veux voir Tsat évap, Tsat cond, surchauffe,
  sous‑refroidissement, approche condenseur et ΔT refoulement, afin de raisonner comme au manifold.
  - CA1 : Tsat issue de la table R404A embarquée (point de rosée côté BP, point de bulle côté HP),
    écart ≤ 0,5 °C vs CoolProp sur la plage −45…+60 °C.
  - CA2 : une grandeur dérivée dont une entrée est `invalide` est elle‑même `invalide`.
- **US‑A3 (S)** — En tant que technicien, je veux étalonner chaque voie (offset/gain) depuis la page
  web, afin de compenser sondes et câbles. — CA : coefficients persistés en NVS, survivent au reboot.

#### EPIC B — Diagnostic procédural (DDF) [P1]

- **US‑B1 (M)** — En tant que technicien, je veux lancer un **apprentissage de la référence saine**
  (24–48 h), afin que les symptômes soient jugés par rapport à cette armoire.
  - CA1 : référence = moyenne et écart‑type par grandeur, par régime (compresseur ON stabilisé).
  - CA2 : apprentissage refusé si un défaut est actif ou si < 80 % d'échantillons valides.
  - CA3 : avant apprentissage, seuils de littérature par défaut, signalés « mode par défaut » à l'écran.
- **US‑B2 (M)** — En tant qu'exploitant, je veux que le système identifie le défaut parmi F1–F10,
  afin de savoir quoi faire.
  - CA1 : chaque symptôme codé ↑ / = / ↓ selon la référence (seuil k·σ paramétrable).
  - CA2 : score par défaut = concordance avec sa ligne de matrice ; diagnostic = meilleur score ≥ seuil.
  - CA3 : persistance ≥ N cycles (paramétrable) avant confirmation ; disparition ≥ N cycles avant acquittement auto.
  - CA4 : diagnostic inhibé 5 min après démarrage compresseur, pendant dégivrage + égouttage, et
    F8 seul possible pendant porte ouverte.
  - CA5 : chaque diagnostic affiche causes, conséquences, action de dépannage (texte du catalogue).
- **US‑B3 (M)** — En tant que technicien, je veux que F10 (défaut capteur) soit traité en priorité,
  afin qu'une sonde débranchée ne produise pas un faux F1–F9. — CA : toute règle utilisant une voie
  invalide est désactivée et F10 levé.
- **US‑B4 (S)** — En tant que technicien, je veux modifier seuils, k, N, temporisations depuis la page
  web (rôle admin), afin d'ajuster sans reflasher.

#### EPIC C — Sûreté et coupure [P1]

- **US‑C1 (M)** — En tant qu'exploitant, je veux que le compresseur soit coupé sur HP excessive,
  surintensité compresseur ou sous‑tension sévère confirmées, afin de protéger la machine.
  - CA1 : aucune autre condition ne commande le relais (test unitaire exhaustif F1–F10).
  - CA2 : relais NF fail‑safe : ESP32 hors tension, en reset ou planté → compresseur autorisé (testé).
  - CA3 : réarmement automatique après disparition + anti‑court‑cycle ≥ 5 min ; 3 coupures en 1 h → verrouillage, réarmement manuel.
  - CA4 : watchdog matériel ≤ 8 s.
- **US‑C2 (M)** — En tant que technicien, je veux un bypass manuel (interrupteur physique + commande
  web admin), afin de garder le froid si le système DDF est en cause. — CA : bypass journalisé et affiché en permanence.

#### EPIC D — Alertes [P1]

- **US‑D1 (M)** — En tant qu'exploitant, je veux recevoir un SMS puis un appel si le défaut n'est pas
  acquitté, afin d'être prévenu la nuit sans internet.
  - CA1 : SMS ≤ 2 min après confirmation, contenu : armoire, défaut Fx, T ambiance, action conseillée.
  - CA2 : appel si non acquitté après T minutes (paramétrable) ; jusqu'à 3 contacts en escalade.
  - CA3 : anti‑spam : 1 SMS par défaut et par changement d'état ; rappel au plus toutes les 60 min.
  - CA4 : acquittement par SMS de réponse « OK » ou depuis la page web.
- **US‑D2 (M)** — En tant que personne sur place, je veux buzzer + voyant + OLED, afin de voir le
  défaut sans téléphone. — CA : OLED affiche T ambiance, HP/BP, état, code défaut ; buzzer coupable 30 min.
- **US‑D3 (S)** — En tant que technicien, je veux un SMS de « retour secteur » et un SMS quotidien de
  bon fonctionnement (option), afin de savoir que le système vit. — CA (ajouté le 02/12/2026) :
  un SMS « ETAT » d'un contact actif reçoit en réponse les mesures clés (T enceinte, HP, BP, SH, SC,
  approche, U, état du compresseur) en ≤ 160 caractères ; tout autre numéro est ignoré.

#### EPIC E — Interface web locale [P1]

- **US‑E1 (M)** — En tant que technicien, je veux me connecter au WiFi « CF‑DDF » et ouvrir
  `cf-ddf.local` ou `192.168.4.1`, afin d'accéder au système sans routeur.
  - CA : AP toujours actif, STA optionnel avec reconnexion auto ; page chargée ≤ 3 s sur smartphone.
  - CA (ajouté le 03/12/2026) : portail captif — le téléphone qui rejoint « CF-DDF » ouvre seul le
    tableau de bord (DNS de l'ESP32 + redirection des tests de connexion) ; étiquette QR (WiFi + page)
    dans le coffret, générée hors dépôt avec le vrai mot de passe.
- **US‑E2 (M)** — En tant que technicien, je veux un tableau de bord temps réel (WebSocket ≤ 2 s)
  des mesures, grandeurs dérivées, état et défaut actif.
- **US‑E3 (M)** — En tant que technicien, je veux l'historique des alarmes et l'export CSV filtré par
  date, afin d'analyser et d'alimenter le dataset.
- **US‑E4 (M)** — En tant qu'admin, je veux que réglages, étiquetage, bypass et apprentissage soient
  protégés par login, afin qu'un visiteur ne puisse rien modifier. — CA : lecture sans login ;
  écriture refusée (HTTP 401) sans session valide ; mot de passe changeable, jamais en clair dans le firmware publié.
- **US‑E5 (S)** — En tant que technicien, je veux une page « Dépannage » qui affiche, pour le défaut
  actif, la procédure pas à pas et les mesures à contrôler au manifold.

#### EPIC F — Journalisation et dataset [P1 → P2]

- **US‑F1 (M)** — En tant que data scientist, je veux une ligne CSV toutes les 10 s sur microSD
  horodatée par le RTC, afin de disposer d'historiques longs.
  - CA1 : aucune ligne perdue sur 7 j hors coupure ; fichier journalier ; en‑tête versionné.
  - CA2 : après coupure secteur, reprise sans corruption (fichier fermé/flush ≤ 60 s).
  - CA3 : carte absente/pleine → alarme technique, le diagnostic continue.
- **US‑F2 (M)** — En tant que technicien, je veux étiqueter une période (normal, dégivrage, défaut
  provoqué Fx, maintenance), afin de produire un dataset supervisé. — CA : étiquette début/fin écrite dans chaque ligne concernée.

#### EPIC G — Simulation [P1]

- **US‑G1 (M)** — En tant qu'étudiant, je veux compiler le même firmware en env `sim` et l'exécuter
  dans Velxio, afin de démontrer le DDF sans armoire.
  - CA : seul le pilote HAL change entre `sim` et `real` ; le module `ddf/` est identique au bit près.
- **US‑G2 (M)** — En tant que jury, je veux rejouer les scénarios normal + F1–F10, afin de vérifier
  le diagnostic de chaque défaut. — CA : 11 scénarios générés par `simulation/` (modèle R404A),
  rejoués de façon déterministe, résultat attendu documenté.
- **US‑G3 (C)** — En tant qu'étudiant, je veux des potentiomètres simulés pour faire varier HP/BP et
  températures en direct pendant la démonstration.

#### EPIC H — Rapport [P1]

- **US‑H1 (M)** — En tant que jury, je veux un rapport LaTeX en 6 chapitres (voir GOALS §1‑9), avec
  tous les schémas (frigorifique, puissance, commande, blocs fonctionnels, enthalpique), la
  nomenclature chiffrée en FCFA et les résultats chiffrés vs critères d'acceptation.
- **US‑H2 (M)** — En tant que lecteur, je veux une matrice symptômes‑causes‑conséquences‑actions des
  10 défauts, afin de l'utiliser comme fiche de dépannage.

#### EPIC I — IA embarquée et cloud de support [P2]

- **US‑I1 (M)** — En tant que data scientist, je veux un dataset hybride (réel + simulé calibré +
  public) découpé en train/validation/test sans fuite temporelle, test = réel uniquement.
- **US‑I2 (M)** — En tant que data scientist, je veux comparer RF/GBM, MLP, 1D‑CNN/LSTM et un
  détecteur d'anomalie sur macro‑F1, latence, RAM et flash, afin de choisir le modèle embarqué.
- **US‑I3 (M)** — En tant qu'exploitant, je veux que l'ESP32 diagnostique par IA même sans internet,
  avec le moteur de règles actif en secours. — CA : en cas de désaccord IA/règles, les deux sont affichés ; la sûreté (EPIC C) reste pilotée par les règles uniquement.
- **US‑I4 (M)** — En tant que technicien, je veux les données envoyées en MQTT/TLS, stockées et
  visibles sur un tableau de bord, avec notification Telegram/WhatsApp, afin de suivre à distance.
  - CA : envoi agrégé 1–5 min + immédiat sur défaut ; tampon SD rejoué sans doublon après coupure.
- **US‑I5 (S)** — En tant que technicien, je veux le cycle tracé sur le diagramme enthalpique R404A
  (sain vs actuel), afin de visualiser le défaut.

#### EPIC J — IA cloud [P3]

- **US‑J1 (S)** — En tant que technicien, je veux une détection d'anomalie par modèle de fondation
  séries temporelles (zero‑shot / fine‑tuning), afin de repérer des dérives inconnues.
- **US‑J2 (S)** — En tant qu'exploitant, je veux une explication en français et une procédure de
  dépannage générées par un LLM à partir du diagnostic et des mesures. — CA : le LLM ne commande
  jamais l'armoire ; ses réponses citent les mesures utilisées.

### PRD‑4. Modélisation logique des données

Notation : `PK` clé primaire, `FK` clé étrangère. Stockage P1 : NVS (configuration), microSD
(séries, journaux), RAM (état courant). P2–3 : base séries temporelles + base relationnelle cloud.

```
Installation 1──* Voie 1──* Mesure *──1 Echantillon 1──1 GrandeursDerivees
Installation 1──* ReferenceSaine            Echantillon *──0..1 Etiquette
Defaut 1──* Symptome (matrice)              Echantillon 1──* EvaluationDefaut *──1 Defaut
Diagnostic *──1 Defaut ; Diagnostic 1──* Alarme 1──* Notification *──1 Contact
ActionSurete *──1 Diagnostic ; Utilisateur 1──* JournalAudit
Scenario 1──* Echantillon (sim) ; Dataset *──* Echantillon ; ModeleIA 1──* Inference
```

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **Installation** | `id` PK, nom, lieu, fluide (=R404A), régime (négatif), consigne_°C, type_detente (=capillaire), type_degivrage (=électrique), alimentation (mono 230 V) | 1 seule en P1 ; prévue N en cloud |
| **Voie** (capteur) | `id` PK, `installation_id` FK, code (`T_REF`, `T_LIQ`, `T_EVI`, `T_ASP`, `T_AMB`, `T_ACO`, `HR_LOC`, `P_HP`, `P_BP`, `I_CMP`, `I_VEV`, `U_SEC`, `PORTE`, `DEGIV`), type, unité, bus/broche, plage_min/max, offset, gain, date_etalonnage | Codes figés ; offset/gain en NVS |
| **Echantillon** | `ts` PK (UTC, RTC), `installation_id` FK, compresseur_on, mode (normal/demarrage/degivrage/porte/bypass/apprentissage) | 1 s en RAM, 1/10 s sur SD |
| **Mesure** | (`ts`, `voie_id`) PK, valeur, qualite (`ok`/`invalide`/`hors_plage`) | `invalide` ≠ 0 ; jamais d'interpolation silencieuse |
| **GrandeursDerivees** | `ts` PK/FK, tsat_evap, tsat_cond, surchauffe, sous_refroid, approche_cond, dt_refoulement, i_cmp_norm, qualite | Calculées depuis table R404A |
| **ReferenceSaine** | `id` PK, `installation_id` FK, grandeur, moyenne, ecart_type, n_echantillons, debut, fin, active | Une seule active par grandeur |
| **Defaut** (catalogue) | `code` PK (F1…F10), libelle, causes[], consequences[], actions_depannage[], gravite (info/alerte/critique), coupure_autorisee (bool) | `coupure_autorisee` = false pour F1–F8, F10 ; coupure via conditions de sûreté seulement |
| **Symptome** (matrice) | (`defaut_code`, grandeur) PK, tendance_attendue (↑/=/↓/indifférent), poids | Source unique de la matrice, partagée firmware + rapport |
| **EvaluationDefaut** | (`ts`, `defaut_code`) PK, score, cycles_persistance | En RAM ; tracé en debug |
| **Diagnostic** | `id` PK, `defaut_code` FK, debut, fin, score_max, source (`regles`/`ia`/`cloud`), etat (suspect/confirme/acquitte/clos) | Machine à états documentée |
| **Alarme** | `id` PK, `diagnostic_id` FK (nullable pour alarmes techniques), type (process/technique/surete), priorite, acquittee_par, acquittee_le | Journal SD `alarms.csv` |
| **ActionSurete** | `id` PK, ts, cause (HP_MAX/I_MAX/U_MIN), etat_relais, duree, verrouillage, bypass | Toute action journalisée |
| **Contact** | `id` PK, nom, numero_tel, rang_escalade, actif | NVS ; numéros jamais dans le dépôt |
| **Notification** | `id` PK, `alarme_id` FK, `contact_id` FK, canal (sms/appel/telegram/whatsapp), ts_envoi, statut, ts_ack | Anti‑spam appliqué ici |
| **Etiquette** | `id` PK, debut, fin, classe (normal/degivrage/Fx/maintenance), auteur, commentaire | Recopiée dans les lignes CSV |
| **Parametre** | `cle` PK, valeur, type, min, max, defaut, modifie_par, modifie_le | Validation min/max obligatoire |
| **Utilisateur** | `login` PK, role (lecteur/admin), hash_mdp (salé) | Pas de mot de passe en clair |
| **JournalAudit** | `id` PK, ts, login, action, ancienne_valeur, nouvelle_valeur | Toute écriture admin |
| **Scenario** (sim) | `code` PK (NORMAL, F1…F10), description, duree, fichier_profil, diagnostic_attendu, delai_max | Généré par `simulation/` |
| **Dataset** [P2] | `id` PK, version, sources (reel/simule/public), periode, split, nb_lignes_par_classe, hash | Immuable une fois versionné |
| **ModeleIA** [P2–3] | `id` PK, architecture, version, dataset_id FK, macro_f1, ram_ko, flash_ko, latence_ms, deploye (bool) | 1 seul déployé par installation |
| **Inference** [P2–3] | (`ts`, `modele_id`) PK, classe_predite, probabilites, score_anomalie | Comparée au Diagnostic `regles` |

**Format CSV P1 (`/log/AAAAMMJJ.csv`)** : `ts_iso;mode;cmp_on;T_REF;T_LIQ;T_EVI;T_ASP;T_AMB;T_ACO;HR_LOC;P_HP;P_BP;I_CMP;I_VEV;U_SEC;PORTE;DEGIV;TSAT_EV;TSAT_CD;SH;SC;APP_CD;DT_REF;defaut_actif;etiquette;qualite_flags`
— séparateur `;`, décimale `.`, unités SI pratiques (°C, bar relatif, A, V), version du format en en‑tête.

**Topics MQTT P2** : `cfddf/{installation}/mesures` (agrégé), `…/diagnostic`, `…/alarme`,
`…/etat` (retain, LWT « offline »), `…/config` (descendant, admin uniquement).

### PRD‑5. Exigences non fonctionnelles

| Code | Exigence |
|------|----------|
| NF1 | Fonctionnement 100 % hors internet en P1 ; diagnostic local maintenu en P2–3 sans internet |
| NF2 | Redémarrage complet ≤ 15 s après retour secteur ; état restauré depuis NVS/SD |
| NF3 | Charge CPU boucle principale < 70 %, tas libre > 40 Ko en régime établi (WiFi + web + SD actifs) |
| NF4 | Aucune fonction bloquante > 100 ms dans la boucle d'acquisition ; tâches FreeRTOS séparées |
| NF5 | Sécurité : AP WPA2, login admin, aucun secret dans le dépôt (`secrets.h` ignoré par git, modèle `secrets.example.h`) |
| NF6 | Traçabilité : tout diagnostic explicable par les symptômes qui l'ont déclenché |
| NF7 | Coût matériel ajouté documenté en FCFA, cible ≤ 100 000 FCFA hors armoire (estimation à confirmer) |

### PRD‑6. Jalons

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| J1 | Revue + état de l'art + catalogue F1–F10 + matrice | Ch1–Ch2 rédigés, `Defaut`/`Symptome` figés |
| J2 | Firmware env `sim` + scénarios + Velxio | US‑A*, B*, C*, E*, G* vertes en simulation |
| J3 | Câblage réel, étalonnage, apprentissage 24–48 h, tests sur site | US‑D*, F* vertes ; Ch4–Ch5 |
| J4 | Rapport v1 complet + tag `v1.0.0` + branche `release/v1` | PDF final |
| J5 | Dataset + comparaison modèles + IA embarquée + cloud | `v2.0.0` |
| J6 | Modèles de fondation + LLM assistant | Phase 3 |

### PRD‑7. Definition of Done (critères stricts)

Un élément n'est **Done** que si **tous** les critères de son niveau sont remplis et prouvés
(capture, log, test ou PDF). « Ça marche chez moi » n'est pas une preuve.

**DoD — User Story**
1. Tous ses CA sont vérifiés, chacun avec une preuve archivée dans `docs/preuves/US-xx/`.
2. Code compilé sans warning en `sim` **et** `real` (`pio run -e sim && pio run -e real`).
3. Tests unitaires natifs (`pio test -e native`) ajoutés/à jour et verts ; logique `ddf/` et sûreté couvertes à 100 % des branches de règles.
4. Aucune valeur magique : seuils dans `Parametre` ou catalogue, unités nommées.
5. Aucun secret, aucun identifiant, aucun numéro de téléphone dans le diff.
6. Documentation mise à jour : `AGENTS.md` si le périmètre bouge, chapitre concerné du rapport.
7. Revue par le binôme (l'autre étudiant) consignée dans la PR ou le commit.

**DoD — Moteur DDF (v1.0.0)**
1. Les 11 scénarios (NORMAL + F1–F10) rejoués en simulation : **10/10 défauts bien classés**,
   0 alarme sur NORMAL, chaque délai ≤ 15 min.
2. Sur site, défauts provoqués F3, F5, F8, F9, F10 : ≥ 80 % bien classés (sur ≥ 3 essais chacun),
   délai ≤ 15 min, SMS ≤ 2 min après confirmation.
3. ≤ 1 fausse alarme sur 7 jours consécutifs de fonctionnement sain journalisés.
4. Matrice de confusion et tableau des délais publiés au Ch5.

**DoD — Sûreté**
1. Test débranchement ESP32 / reset / blocage volontaire (boucle infinie) : compresseur continue → preuve vidéo.
2. Test unitaire : pour chaque défaut F1–F10 hors conditions de sûreté, relais jamais commandé.
3. Anti‑court‑cycle ≥ 5 min et verrouillage après 3 coupures/h démontrés.
4. Schéma de câblage relais → contacteur validé et signé par l'encadreur avant mise sous tension.

**DoD — Simulation Velxio**
1. Le skill `velxio-sim` existe et lance compile + run + capture de façon reproductible.
2. Captures d'écran de chaque scénario intégrées au rapport.
3. Diff `ddf/` entre envs `sim` et `real` = vide.

**DoD — Rapport v1**
1. Compilation LaTeX sans erreur ni référence indéfinie (`latexmk` propre), aucune trace « Plomberie sanitaire ».
2. Couverture conforme : CFP La Vocation, spécialité, 2026‑2027, encadreur, deux étudiants.
3. Tous les schémas listés en GOALS présents, générés depuis le dépôt (TikZ / CoolProp ; KiCad à reprendre).
4. Nomenclature FCFA avec source et date pour chaque prix ; estimations marquées.
5. Chaque affirmation de l'état de l'art citée (biblatex) ; cours en ligne cité, pas recopié.
6. Résultats confrontés aux critères d'acceptation, limites explicitement discutées.
7. Relu et validé par l'encadreur.

**DoD — Release `v1.0.0`**
1. Toutes les US **M** des EPIC A–H sont Done.
2. Tag annoté `v1.0.0` sur `main`, branche `release/v1` créée, binaire `.bin` + PDF du rapport attachés.
3. `CHANGELOG.md` et procédure de flashage/mise en service rédigés.

**DoD — Release `v2.0.0`**
1. Toutes les US **M** de l'EPIC I sont Done.
2. Modèle embarqué : macro‑F1 sur jeu de test **réel** > macro‑F1 des règles v1, RAM ≤ 100 Ko, latence ≤ 200 ms.
3. 72 h de fonctionnement avec coupures internet simulées : 0 perte de données après rejeu, diagnostic local ininterrompu.
4. Dataset et modèle versionnés (hash), expérience reproductible depuis le dépôt.

---

## Registre des questions du grill (Q1–Q28)

| # | Question | Décision |
|---|----------|----------|
| Q1 | Quelle installation, quel régime ? | Armoire MR22T/R404A des photos, froid négatif ~ -18 °C — **fluide configurable depuis le 28/11/2026** : R404A (défaut), R507A, R22, R134a, R290, R407C ; à confirmer sur la plaque de l'armoire |
| Q2 | Capteurs de pression HP/BP ? | Oui, dès la phase 1 |
| Q3 | Quelles sondes, quel convertisseur ? | 5 PT100 3 fils / MAX31865 + 6e sonde air condenseur — **révisé le 28/11/2026 : 5 DS18B20 étanches (disponibles localement)** |
| Q4 | Mesures électriques ? « Absence de phase » sur un monophasé ? | I compresseur, I ventilo évap, U secteur ; absence de phase → sous‑tension |
| Q5 | Organe de détente ? | Tube capillaire |
| Q6 | Rôle de l'ESP32 (relais possédé) ? DHT11 ? | Surveillance + coupure compresseur ; DHT11 → air condenseur |
| Q7 | Modèle de sûreté de la coupure ? | NF fail‑safe en série, liste fermée de 3 défauts, anti‑court‑cycle, bypass |
| Q8 | « DPA » ? | DDF (FDD), 3 familles Katipamula & Brambley |
| Q9 | Catalogue de défauts ? | 10 classes F1–F10 ; manque d'entretien = cause racine |
| Q10 | Moteur procédural ? | Matrice symptômes→défauts, persistance, inhibitions, références apprises sur site |
| Q11 | Détection dégivrage / porte ? | Résistance électrique lue par PC817 + ILS de porte |
| Q12 | Réseau / app ? | AP+STA, page web WebSocket, mDNS, pas d'app native |
| Q13 | Alerte sans internet ? | SIM800L SMS/appel + buzzer + OLED |
| Q14 | Journalisation ? | microSD CSV 10 s, RTC DS3231, étiquetage via web |
| Q15 | Simulation (skill `velxio-sim` absent) ? | HAL sim/real + scénarios F1–F10 ; skill `velxio-sim` créé — **révisé le 29/11/2026 : velxio.dev en ligne** (DS18B20 réel, gratuit), Docker local abandonné |
| Q16 | Critères d'acceptation ? | ≤ 15 min, ≥ 80 %, ≤ 1 FA/sem, SMS ≤ 2 min |
| Q17 | Structure du rapport ? | Mémoire en 6 chapitres, style du gabarit conservé |
| Q18 | Cadre académique ? | CFP La Vocation (APC), encadreur M. Junior, Fokou Arnaud & Naoussi Leonel |
| Q19 | Calendrier ? | 2026‑2027, v1 sous ~4 semaines |
| Q20 | Prix camerounais ? | En ligne, datés, sourcés + colonne prix constaté |
| Q21 | Usage du cours en ligne ? | Extraction + citation, identifiants hors dépôt |
| Q22 | Organisation du dépôt ? | firmware/ simulation/ rapport/ docs/ ; tags v1.0.0 / v2.0.0 |
| Q23 | Données d'entraînement ? | Hybride réel + simulé calibré + public |
| Q24 | Où tourne l'IA ? | Phase 2 embarquée ; phase 3 dans le cloud ; réutiliser l'existant |
| Q25 | Modèles pré‑entraînés ? | Phase 2 petits modèles ; phase 3 modèles de fondation + LLM |
| Q26 | Plateforme cloud ? | MQTT + stack open‑source auto‑hébergée |
| Q27 | Outils de schémas ? | TikZ/circuitikz + CoolProp + KiCad — **KiCad retiré le 04/12/2026** (à reprendre après validation du câblage) |
| Q28 | Intégration physique ? | HLK‑10M05, buck SIM800L, IP65, Schrader, Armaflex, web sous login |

## Points à vérifier sur site

- Confirmer le capillaire, la présence de vannes Schrader HP/BP, le câblage de la minuterie de dégivrage.
- Relever les prix réels d'achat.
- Vérifier l'existence d'un dataset public de réfrigération compatible (état de l'art).
- Identifier la sonde d'origine de l'armoire à l'ohmmètre (à 25 °C : ≈ 10 kΩ CTN, ≈ 1 kΩ CTP, ≈ 110 Ω PT100) avant toute réutilisation.
- Pince SCT-013 débranchée d'une plaque câblée : lue 0 A (point milieu présent), non détectée comme F10 ; solution à arrêter avec l'encadreur.
