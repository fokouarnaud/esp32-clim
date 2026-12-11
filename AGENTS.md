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

**P1-bis — Jeu web de dépannage « armoire à capillaire » (US‑H3, Should, ne bloque pas `v1.0.0`)**
— ajouté le 04/12/2026 (grill G1–G15). Public : élèves APC Froid & climatisation.
- **Apprendre par enquêtes** à reconnaître NORMAL + F1–F10. Progression en niveaux, mécanique
  inspirée de TypingClub (carte de leçons, 1 à 3 étoiles, 2 étoiles pour débloquer le niveau
  suivant) : N0 bases (cycle, Tsat, SH, SC) → N1–N10 un défaut par niveau → paires confusables
  (F1/F6, F4/F5, F2/F3, F7/F1, F8/F4) → examen aléatoire chronométré avec NORMAL comme piège.
- **Une manche** : le joueur ouvre des indices, chacun coûte des points : mesures (les 10 grandeurs de
  la matrice, valeur + ↑/=/↓), toucher (chaud/tiède/froid par organe), observation (givre partiel ou
  total, huile, ventilateur arrêté, condenseur encrassé, porte), dans l'ordre du terrain (regarder, toucher, puis mesurer ; courbes retirées, G30). Il choisit
  ensuite le défaut **et** l'action de dépannage. Les étoiles dépendent du bon défaut, du nombre d'indices, de la bonne
  action et du temps.
- **Figure isométrique interactive** (skill `anatomy`) : un seul circuit complet de l'armoire à
  capillaire (compresseur, condenseur + ventilateur, filtre déshydrateur, capillaire, évaporateur
  1,5 m + ventilateur, aspiration, porte, résistance de dégivrage, manifold). Chaque défaut pilote son
  état animé : flux liquide/vapeur, front d'évaporation, givre, teintes thermiques, huile, arrêt
  des ventilateurs. Les organes sont cliquables et l'évaporateur a un zoom.
- **F9 et F10** : F9 se lit sur U_SEC ↓ et I_CMP ↑ (multimètre). En F10, le joueur doit repérer la
  voie `invalide` avant tout autre diagnostic (leçon US‑B3).
- **Fiche en 5 blocs** après chaque réponse : 1) physique organe par organe ; 2) symptômes ↑/=/↓
  de la matrice ; 3) comment trancher face au défaut confusable ; 4) actions de dépannage du catalogue ;
  5) idée reçue corrigée (ex. « filtre tiède en F1 parce que SC élevé » → faux, SC ↓).
- **Rapport** : section « Outil pédagogique » au Ch4, fiches des 10 défauts en annexe (prolonge
  US‑H2), essai auprès d'élèves au Ch5.
- **Évolutions inspirées de FrigoBase (Kotza), G27, 05/12/2026** : on reprend les **fonctionnalités**
  du didacticiel FrigoBase 4.6 (démo de tifi2006.free.fr, installée en local), jamais son contenu.
  Toutes les évolutions sont priorité S ou C et passent après les US‑H3.1 à .10 :
  1. **Intervention après le diagnostic (S)** : la manche ne s'arrête plus au choix d'une action.
     L'élève exécute la procédure du catalogue, geste par geste et dans l'ordre, sur la figure. Pour F1 :
     raccorder le manifold aux vannes Schrader, récupérer le fluide, rechercher la fuite (détecteur, eau
     savonneuse, mise sous azote), réparer, tirer au vide, recharger en R404A à la masse. Pour F6 :
     remplacer le filtre déshydrateur, souffler ou remplacer le capillaire, tirer au vide, recharger.
     Puis F3 et F5 (gestes sans circuit ouvert). La remise en service se vérifie par une nouvelle
     tournée, dont les grandeurs reviennent dans les écarts de la mise en service.
  2. **Trois difficultés par panne (C)** : guidée (consigne à chaque étape), aidée (rappels seulement si
     l'élève bloque), autonome (aucune aide). Le niveau suivant se débloque toujours à 2 étoiles.
  3. **Instruments réalistes (C)** : manifold à deux manomètres, pinces et multimètre dessinés comme de
     vrais appareils génériques (skill `anatomy`), aucune marque ; la valeur lue reste celle de la série.
  4. **Suivi par le formateur (C, à trancher)** : un compte formateur voit la progression de **son**
     groupe (étoiles, temps, confusions de l'examen). Aucun classement entre élèves, aucun nom réel
     (hors‑scope maintenu). Pas de code tant que l'encadreur n'a pas validé ce rôle.
  - **Non retenu** : choix de fluide ou de détendeur à la FrigoBase (R407C, R410A, détendeur) : le jeu
    reste sur l'armoire à capillaire et les fluides de `tables_fluides.h`.

- **Évolutions issues de l'état de l'art Kotza (G31, 07/12/2026)** : rapport
  `jeu_web/etat_de_l_art/etat_de_l_art.pdf` (démos FrigoBase et FrigoDep jouées, FrigoDiag et FrigoLec décrits
  par leurs sources). Toutes priorité S ou C, après les US‑H3.1 à .14 et jamais devant une US **M** de `v1.0.0` ;
  **la fluidité est la priorité absolue** (demande de l'utilisateur, 07/12/2026) : mieux vaut des pages web
  légères et fluides, avec une UI / UX parfaite et fidèle au terrain, qu'une mise en scène riche. En cas de
  conflit, fluidité et réalisme de terrain passent avant tout effet visuel (US‑H3.32, NJ14) :
  1. **Rythme court et retour immédiat** : tournée découpée en étapes (regarder, toucher, mesurer, calculer,
     comparer, conclure), correction à chaque étape ; questions éclair générées depuis le catalogue et les séries.
  2. **Motivation et mémorisation** : série de bonnes réponses, efficacité en %, difficulté adaptative, révision
     espacée des pannes ratées, idées reçues posées en vrai / faux, mesure avant / après pour le Ch5.
  3. **Terrain** : repères usuels (condensation ≈ air extérieur + 15 à 20 °C…) sourcés pour une armoire négative,
     **temps virtuel du technicien** à la place des points abstraits, thermomètres le long de la ligne liquide,
     tableau des symptômes à remplir, questions inversées et « trouver l'erreur ».
  4. **Mise en scène** : mains et gestes sur la figure, désigner et loupes, instruments qui oscillent à l'affichage,
     diagramme enthalpique sain / panne tracé côté serveur, libellés accentués.
  5. **Catalogue de jeux gradué** : Bases, Dépannage, Diagnostic, puis nouveaux jeux P/T éclair, Mise en service,
     Écran du CF‑DDF, Électricité du groupe, Montage de l'armoire.
  - **Moteur de jeu (Godot…)** : non retenu ; on reste sur Django + htmx et SVG (vérité calculée en Python depuis le
    firmware, poids et accessibilité). À reconsidérer seulement pour un mini‑jeu de gestes servi à part.
  - **Ordre des jeux du catalogue** (G32, 07/12/2026, demande de l'utilisateur) : d'abord **terminer complètement**
    le jeu actuel (armoire / chambre froide négative à capillaire, R404A) ; ensuite seulement, comme **jeux
    distincts** du catalogue, chacun avec son modèle de séries et ses données : réfrigérateur et congélateur à
    capillaire ; détendeur thermostatique à égalisation interne puis externe ; climatiseur split (P‑23) ;
    chambre froide positive (P‑24) ; choix du fluide par catégorie (HFC, HFO, HC, CO₂…). Ces sujets restent
    exclus du jeu actuel.
  - **Jeu « Fluides, huiles et moteurs » (US‑H5, G35, 08/12/2026, demande de l'utilisateur)** : jeu **distinct**
    du catalogue, qui élargit le « choix du fluide par catégorie » (G32) aux huiles et au moteur du compresseur.
    Public : élèves APC. Détail : **PRD‑8.10**. Objectifs, par ordre de livraison :
    1. **Catégories de fluides** : CFC, HCFC, HFC, HFO, HC, CO₂ (R744) ; corps pur, mélange azéotropique (R502,
       R507A) ou zéotropique (R404A, R407C, R410A) et **glissement de température** ; statut (ancien, transition,
       définitif) et pourquoi (couche d'ozone, effet de serre : protocoles de Montréal et de Kigali) ; groupe de
       sécurité (A1, A2L, A3).
    2. **Huile selon le fluide** (tableau « choix de l'huile en fonction du réfrigérant », `livre.pdf` p. 59) :
       minérale, alkylbenzène (AB), polyolester (POE), polyalkylène glycol (PAG) ; POE très hygroscopique ;
       retour d'huile ; **rétrofit** (passage d'un HCFC à un HFC : huile, filtre, charge).
    3. **Gestes de terrain** : charger un zéotrope **en phase liquide** (sinon la charge se fractionne) ; lire la
       rosée côté BP et la bulle côté HP (lien avec P/T éclair) ; identifier le fluide (plaque, étiquette, jamais la
       seule couleur) ; récupérer avant d'ouvrir (F‑gas) ; précautions des HC (inflammables) et du CO₂ (hautes
       pressions) ; **vidange d'huile** (seringue, gravité, dépression, pression) et sa procédure (isoler
       électriquement, isoler le compresseur ou récupérer le fluide, flexible au fond du carter, aspirer, tirer au
       vide, nouvelle huile par aspiration, remise en service).
    4. **Moteur du compresseur et cheval‑vapeur (CV)** : 1 CV ≈ 736 W de puissance mécanique ; puissance de plaque
       en CV ou en W ; puissance absorbée et puissance frigorifique ; ordre de grandeur du courant en monophasé ;
       bornes commun (C), marche (R) et démarrage (S), relais de démarrage, condensateur, protecteur thermique ;
       contrôle à l'ohmmètre (C‑R + C‑S = R‑S) ; plage d'application (LBP, MBP, HBP) ; **implications** :
       remplacer à CV, fluide, plage et tension identiques, comparer le courant mesuré à la plaque, calibre de
       protection, démarrage difficile sous tension basse (lien avec F9).
    5. **Figures `anatomy` interactives** : compresseur hermétique en coupe (carter et niveau d'huile, bobinages,
       bornes C/R/S, relais, condensateur, protecteur, plaque signalétique), bouteille de charge (phases liquide et
       vapeur, tube plongeur), tube d'évaporateur comparant un corps pur et un zéotrope (température qui monte le
       long du glissement), seringue de vidange d'huile.
    - **Données** : propriétés des fluides (température d'ébullition, glissement, pressions) **générées par
      CoolProp** par un outil de `jeu_web/outils/` contrôlé par `--verifier` (comme G34) ; catégories, huiles et
      statuts dans un JSON **sourcé** (`livre.pdf` p. 59, réglementation), « à valider par l'encadreur ». Numéros
      ASHRAE seulement, **aucun nom commercial** (Forane, Isceon…). Le firmware n'est pas modifié.
    - **Écarts du livre à faire trancher par l'encadreur** : statut « Transition / 2015 » du R22 et des mélanges
      à HCFC, à actualiser pour le Cameroun ; méthode « seringue » listée deux fois dans la vidange d'huile.
  - **Catalogue en 4 entrées (G39, 08/12/2026, demande de l'utilisateur)** : « les quiz ne sont pas des jeux ».
    L'accueil propose, dans cet ordre : 1) **Enquêtes au capillaire** (le jeu actuel) ; 2) **Quiz du technicien**,
    une seule entrée qui regroupe P/T éclair, Mise en service, Écran de surveillance, Électricité du groupe et
    Pose du boîtier (page `/quiz/`, adresses des quiz inchangées) ; 3) **Fluides, huiles et moteurs** (US‑H5,
    PRD‑8.10) ; 4) **Détendeur thermostatique à égalisation externe** (US‑H6, PRD‑8.11), codé **après** le jeu des
    huiles. Chaque entrée a une **vignette SVG** dessinée avec le skill `anatomy` (objet réel, statique, sans
    animation, deux thèmes) générée par `jeu_web/outils/vignettes.mjs` (`--verifier`) ; la capture d'écran de la
    carte des niveaux est retirée. Un jeu pas encore livré reste au catalogue, marqué « En préparation », sans lien.
  - **Jeu « Détendeur thermostatique à égalisation externe » (US‑H6, G39, 08/12/2026, demande de l'utilisateur)** :
    jeu **distinct**, après US‑H5. Même armoire négative R404A, dont le capillaire est remplacé par un **détendeur
    thermostatique à égalisation externe** (bulbe sur la sortie d'évaporateur, ligne d'égalisation piquée après le
    bulbe). Objectifs : comprendre la régulation de la surchauffe (pression du bulbe contre pression d'évaporation
    + ressort) et le rôle de l'égalisation externe (compenser la perte de charge de l'évaporateur) ; régler la
    surchauffe ; diagnostiquer les pannes propres au détendeur (bulbe mal fixé ou mal placé, charge du bulbe perdue,
    ligne d'égalisation bouchée ou écrasée, égalisation externe obturée, orifice givré par l'humidité, détendeur mal
    dimensionné qui pompe) en plus de F1–F10. Tournée sur le modèle de N1–N10 (regarder, toucher, mesurer, comparer,
    conclure). Détail : **PRD‑8.11**.

- **Parcours débutant (G45, 11/12/2026, retour d'un premier testeur)** : le testeur n'a pas compris l'accueil,
  s'est perdu sur la carte (« Continuer : N0 »), a abandonné en N0 (figure animée, onglets, texte qui défile,
  aller‑retour entre l'onglet Regarder et le formulaire de relevé) et Chrome s'est figé. Objectifs, dans cet ordre,
  audités avec le skill `design-taste-frontend` puis vérifiés avec `critique-ux-niveau` :
  1. **Plus aucun gel** : figure fixe par défaut au téléphone et sur appareil modeste, animation seulement sur
     « Animer » ; pas de figure animée sur l'accueil ; SVG de la carte non chargé s'il est masqué ; survol qui ne
     restyle plus toute la figure.
  2. **Accueil qui dit ce qu'on apprend** en une phrase (trouver la panne d'une armoire comme un technicien :
     regarder, toucher, mesurer, conclure), trois pictos, un bouton **« Jouer »** qui mène directement à la
     première manche non terminée (N0 au départ).
  3. **Carte lisible** : une seule action principale, titre du niveau avec son code ; l'aide ne s'ouvre plus d'office
     sur la carte, un bandeau court l'introduit au début de la première manche.
  4. **Une étape par écran, constat au même endroit** : en tournée, les onglets suivent l'étape ; une carte par
     organe ; « Regarder » ou « Toucher » ouvre, dans la même carte, l'observation **et** les choix de constat ;
     toucher un organe sur la figure mène à sa carte ; figure compacte en haut au téléphone ; une étape tient en
     ≤ 2 écrans à 360 px. Livré d'abord sur N0, puis N1–N10 sur le même modèle. Notation (G23, G24) inchangée.
- **Questionnaires d'évaluation (G45)** : recueillir les vraies réactions des utilisateurs, base d'amélioration et
  matière du Ch5. Quatre questionnaires papier **Word + PDF** (skill `questionnaire-enquete-word`), dans
  `docs/relecture/questionnaires/`, sources JSON versionnées :
  1. **Élève – jeu** (après une séance) : premier contact, tournée, facilité (échelle SUS en français simple),
     apprentissage et plaisir, questions ouvertes ;
  2. **Formateur / encadreur – jeu** : justesse physique par niveau, usage en classe, facilité ;
  3. **Encadreur / technicien – firmware**, en deux parties : A) **simulation velxio.dev** (scénarios NORMAL,
     F1–F10, diagnostic, délai, valeurs plausibles, tableau web) ; B) **essai réel sur l'armoire** (pose, câblage,
     écart au manifold, défauts provoqués F3/F5/F8/F9/F10, fausses alarmes, SMS, OLED, page web, bypass,
     sécurité positive) ;
  4. **Exploitant de l'armoire** : alertes comprises, délai ressenti, action conseillée claire, fausses alertes,
     confiance.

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
- **Dépôt** : `firmware/`, `simulation/`, `jeu_web/` (US‑H3, avec ses données `donnees/` et outils `outils/`), `rapport/` (= `tex_export_src` renommé, artefacts de
  compilation ignorés), `docs/schemas/`, `reference/` ; travail sur `develop`, fusion dans `main`
  par jalon, tags `v1.0.0` / `v2.0.0`, branche `release/v1` conservée.
- **Jeu de dépannage (US‑H3) — version Python (G17, 04/12/2026, sur demande de l'utilisateur)** : seule
  version du jeu. `jeu_web/` : Django 5.2 + SQLite + gabarits côté serveur + **htmx** (servi en local,
  aucun CDN), i18n Django (msgid français, `locale/en/`), comptes élèves (identifiant, adresse e‑mail **obligatoire et vérifiée** par lien — G18 —, mot de passe ;
  aucun nom réel ; clés UUID ; verrouillage après 5 échecs ; limite d'inscriptions par empreinte HMAC d'IP)
  et progression sauvegardée **en base SQLite uniquement** (G19 : accueil public avec catalogue des jeux ;
  jouer et gagner des étoiles exige un compte connecté ; aucun `localStorage`, aucune progression en session).
  Hébergé sur **PythonAnywhere** (`https://fokouelectronic.pythonanywhere.com/`, compte gratuit de
  l'utilisateur, déployé par `jeu_web/deploy.sh`) ; `SECRET_KEY` et réglages dans un `.env` du serveur,
  jamais dans git. Logique portée de l'ancienne version TypeScript (même graine = même manche),
  tests `pytest` (TDD). Les données sont **lues** dans `jeu_web/donnees/` (générées depuis le firmware) ;
  la figure `anatomy` (`jeu_web/outils/figure.mjs`, kit dans `jeu_web/vendor/anatomy/`) est exportée par
  `jeu_web/outils/exporter_figure.mjs` (`--verifier`).
- **Jeu de dépannage (US‑H3) — données et contenu** (repris de l'ancienne version statique, supprimée le
  05/12/2026 avec sa publication GitHub Pages, G21) :
  - Données : `jeu_web/donnees/catalogue.json` est **généré** depuis le C++ (`matrice.cpp`, `modele.cpp`,
    `depannage.cpp`) par `jeu_web/outils/extraire_catalogue.py` ; un contrôle `--verifier` échoue si le JSON
    est périmé. **La matrice firmware fait foi** ; les écarts avec le brief sont listés pour l'encadreur.
  - Valeurs des manches : séries `simulation/resultats/series/scenario_*.csv`, avec un instant tiré au
    hasard (graine affichée), **sans bruit ajouté** (révisé le 04/12/2026 : un bruit proportionnel créait
    de faux symptômes, p. ex. U_SEC ↑ sur NORMAL) ; le diagnostic attendu de chaque manche = celui du
    moteur DDF. `k_sigma`, `seuil_score`, planchers et courant nominal sont extraits du firmware.
  - Indices terrain (toucher, visuel) : sourcés (`livre.pdf`, littérature), marqués « à valider par
    l'encadreur » tant qu'il ne les a pas relus.
  - Accessibilité : un état n'est jamais codé par la seule couleur (icône + texte) ; jouable au clavier ;
    animations coupées si « réduire les animations » est activé. Interface **bilingue français / anglais**
    (G16) : sélecteur FR/EN ; traductions Django `locale/en/`, `jeu_web/donnees/catalogue_en.json`
    (empreinte du texte firmware traduit, pas de recopie) et `fiches_en.json` ; le français reste la
    référence et la langue par défaut.
- **Parcours débutant (G45)** : tests `pytest` écrits d'abord (TDD) ; budgets de fluidité de US‑H3.32 tenus (profil
  4G lent, processeur ×4) ; aucun gel après 5 min sur une page ; cibles ≥ 44 px ; FR + EN ; textes sans jargon
  (jamais « firmware », « matrice », « CF‑DDF ») ; captures et audit dans `docs/preuves/US-H3/ux_debutant/`.
- **Questionnaires (G45)** : construits par la chaîne du skill `questionnaire-enquete-word` (modèle JSON →
  `.docx` → PDF exporté par Word, contrôles `TOUT OK`, relecture visuelle) : options « a) ☐ », aucun code ni
  numéro Qnn, aucun fond de couleur, lisibles au téléphone ; langue simple, niveau APC ; **aucun nom réel, aucun
  numéro de téléphone** (identifiant de jeu seulement) ; dépouillement reporté au Ch5.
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
- **Jeu de dépannage (US‑H3)** : reproduire le visuel, la marque ou les leçons de TypingClub (seule sa
  mécanique de progression est reprise) ; classement en ligne entre élèves ; données personnelles autres que l'e‑mail de compte (nom réel…) ;
  service de la page par l'ESP32 ; hébergement en ligne autre que PythonAnywhere ; CDN ou ressource externe ; framework UI (React, Vue…) ;
  copie manuelle de la matrice ou du catalogue (toujours générés depuis le C++) ; modification de la
  matrice firmware pour coller au jeu ; niveaux « ↑↑ / ↓↓ » ; deuxième modèle R404A en JavaScript ;
  détendeur thermostatique, froid positif ou climatisation **dans le jeu actuel** (ce seront des jeux distincts
  du catalogue, après la fin du jeu actuel, G32) ; IA dans le jeu.
- **Parcours débutant et questionnaires (G45)** : formulaire d'avis en ligne ou stockage des réponses dans
  `jeu_web` ; nom réel ou numéro de téléphone sur un questionnaire ; refonte des paires, de l'examen et des quiz
  dans ce lot (après N0–N10) ; changement de la notation G23 / G24 ; modification du firmware pour les
  questionnaires.
- **FrigoBase (Kotza)** : reprendre ses textes, images, sons, écrans, exercices ou scénarios rédigés ;
  décoder ses fichiers chiffrés ; citer son nom autrement que comme référence de l'état de l'art.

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
- **US‑H3 (S)** — En tant qu'élève APC, je veux un jeu web d'enquêtes progressives sur une armoire à
  capillaire, afin d'apprendre à identifier NORMAL et F1–F10 et l'action de dépannage associée.
  - CA1 : 11 cas jouables ; `catalogue.json` identique au C++ (contrôle `--verifier`) ; réponse
    attendue de chaque manche = diagnostic du moteur DDF sur la même série.
  - CA2 : fichier unique hors‑ligne ≤ 2 Mo, ≤ 3 s sur smartphone, aucune requête réseau ; captures
    Playwright dans `docs/preuves/US-H3/`.
  - CA3 : accessibilité (pas de couleur seule, clavier, animations réduites).
  - CA4 : indices terrain et fiches relus par l'encadreur ; essai avec des élèves cité au Ch5.
  - Découpée en US‑H3.1 à US‑H3.10 : voir **PRD‑8** ; évolutions inspirées de FrigoBase US‑H3.11 à .14 : voir **PRD‑8.8** (G27).
  - Parcours débutant US‑H3.33 à .37 : voir **PRD‑8.12** (G45).
- **US‑H7 (S) Évaluation par les utilisateurs** — En tant qu'étudiant, je veux des questionnaires d'avis (élève, formateur,
  technicien pour le firmware en simulation velxio.dev et en réel, exploitant), afin de recueillir les vraies réactions
  et d'alimenter le Ch5. — Découpée en US‑H7.1 à .5 : voir **PRD‑9** (G45).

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

### PRD‑8. Jeu web de dépannage « armoire à capillaire » (US‑H3) — ajouté le 04/12/2026

Issu de GOALS §1 P1‑bis, §2 « Jeu de dépannage », §3 et du registre G1–G15. Priorité **S** : le jeu
ne passe jamais devant une US **M** de `v1.0.0` et ne fait pas partie du DoD Release `v1.0.0`.

#### PRD‑8.1 Problème et valeur

Les élèves connaissent le cycle frigorifique en théorie, mais confondent des défauts aux symptômes
voisins (F1 fuite / F6 capillaire bouché, F4 givre / F5 ventilateur HS…). Ils raisonnent sur un
indice isolé (« le filtre est tiède donc SC élevé ») au lieu de croiser mesures et observations.
Le jeu les entraîne à mener une **enquête** comme au manifold, à conclure sur le défaut **et** sur
l'action, puis il explique la physique. Indicateur clé : **taux de bon diagnostic à l'examen** et
gain entre un premier passage et un passage après entraînement.

#### PRD‑8.2 Personas

| Persona | Rôle | Besoin principal |
|---------|------|------------------|
| **Élève APC** (Froid & clim) | Joue, apprend | Progresser pas à pas, comprendre pourquoi sa réponse est juste ou fausse |
| **Formateur / encadreur** | Valide le contenu, fait jouer la classe | Contenu physiquement juste, aligné sur le moteur DDF ; examen sans triche facile |
| **Jury** | Évalue le rapport | Voir le lien jeu ↔ matrice ↔ moteur, et le résultat de l'essai élèves |

#### PRD‑8.3 User Stories

- **US‑H3.1 (M¹) Données générées depuis le firmware** — En tant que formateur, je veux que le jeu
  utilise la matrice et le catalogue du firmware, afin qu'il n'enseigne jamais autre chose que le moteur DDF.
  - CA1 : `jeu_web/outils/extraire_catalogue.py` produit `jeu_web/donnees/catalogue.json` depuis `matrice.cpp`,
    `modele.cpp`, `depannage.cpp` ; `--verifier` sort en erreur si le JSON diffère du C++.
  - CA2 : le même script produit `jeu_web/donnees/series.json` depuis `simulation/resultats/series/scenario_*.csv`
    (fenêtres hors inhibition, codes de voies PRD‑4).
  - CA3 : pour chaque série, `diagnostic_attendu` = résultat du moteur (`simulation/resultats/resultats.csv`).
- **US‑H3.2 (M¹) Carte des niveaux et progression** — En tant qu'élève, je veux une carte de niveaux
  qui se débloquent, afin de progresser des bases vers l'examen.
  - CA1 : niveaux N0 (bases), N1–N10 (un défaut), P1–P5 (paires F1/F6, F4/F5, F2/F3, F7/F1, F8/F4), EX (examen).
  - CA2 : un niveau se débloque quand le précédent a obtenu ≥ `etoiles_deblocage` étoiles (défaut 2).
  - CA3 : progression gardée en `localStorage`, survit à la fermeture du navigateur ; bouton « Recommencer ».
- **US‑H3.3 (M¹) Manche d'enquête à budget d'indices** — En tant qu'élève, je veux ouvrir des indices
  qui coûtent des points, puis choisir le défaut et l'action, afin d'apprendre à chercher l'indice utile.
  - CA1 : 3 familles d'indices dans l'ordre du terrain : `visuel`, `toucher`, `mesure` (courbes retirées, G30) ; coût par famille dans `regles_jeu.json`.
  - CA2 : une mesure affiche valeur, unité et tendance ↑/=/↓ vs référence saine (même codage `k·σ` /
    plancher que `coderSymptome`).
  - CA3 : réponse = défaut (NORMAL, F1–F10) + action parmi celles du catalogue ; étoiles calculées
    par `noterManche()` (bon défaut obligatoire pour ≥ 1 étoile ; indices, action et temps pour la suite).
  - CA4 : valeurs tirées d'une graine affichée ; même graine = même manche (rejouable).
- **US‑H3.4 (M¹) Figure isométrique animée** — En tant qu'élève, je veux voir le circuit réagir au
  défaut, afin de relier les chiffres à ce qui se passe dans les tubes.
  - CA1 : une figure `anatomy` : compresseur, condenseur + ventilateur, filtre déshydrateur, capillaire,
    évaporateur + ventilateur, aspiration, porte, résistance de dégivrage, manifold.
  - CA2 : `etatFigure(defaut)` règle le flux liquide/vapeur, le front d'évaporation, le givre, les
    teintes thermiques, l'huile et les ventilateurs ; les 11 états sont distincts.
  - CA3 : clic ou touche Entrée sur un organe = ouverture de l'indice `toucher`/`visuel` correspondant ;
    zoom sur l'évaporateur.
- **US‑H3.5 (M¹) Fiche d'explication en 5 blocs** — En tant qu'élève, je veux une explication après
  chaque réponse, afin de comprendre mon erreur.
  - CA : pour NORMAL et F1–F10 : physique, symptômes (lus dans `catalogue.json`), comment trancher
    face au défaut confusable, actions (catalogue), idée reçue corrigée.
- **US‑H3.6 (M¹) NORMAL, F9 et F10** — En tant que formateur, je veux que le jeu apprenne aussi à ne
  rien conclure, à lire la tension et à se méfier d'une sonde morte.
  - CA1 : NORMAL présent dans l'examen ; F9 lisible par U_SEC ↓ et I_CMP ↑.
  - CA2 : en F10, une voie est `invalide` ; répondre F1–F9 sans l'avoir ouverte coûte toutes les étoiles (leçon US‑B3).
- **US‑H3.7 (S) Examen chronométré** — En tant que formateur, je veux un examen aléatoire, afin de
  mesurer le niveau d'un élève.
  - CA : `nb_manches_examen` manches (défaut 11, chaque cas une fois, ordre tiré) ; score, temps et
    matrice de confusion affichés et exportables en CSV (`;`, décimale `.`).
- **US‑H3.8 (M¹) Fichier unique hors‑ligne** — En tant qu'élève sans data mobile, je veux ouvrir le
  jeu sans internet, afin de jouer partout.
  - CA (révisé G21 : vaut pour les pages servies par PythonAnywhere) : `jeu/dist/index.html` seul, ≤ 2 Mo, aucune requête réseau, ouverture ≤ 3 s sur Android
    d'entrée de gamme, utilisable de 360 px de large au bureau.
- **US‑H3.9 (M¹) Indices terrain sourcés** — En tant qu'encadreur, je veux relire chaque indice de
  toucher et d'observation, afin qu'aucune erreur physique ne soit enseignée.
  - CA : chaque `IndiceTerrain` a une `source` et un `valide_encadreur` ; le jeu affiche « contenu en
    cours de validation » tant qu'un indice n'est pas validé ; écarts brief/matrice dans `jeu/ECARTS_BRIEF_MATRICE.md`.
- **US‑H3.10 (S) Intégration au rapport** — En tant que jury, je veux voir l'outil et son effet, afin
  de juger sa valeur pédagogique.
  - CA : section au Ch4 avec capture de la figure ; annexe des 11 fiches générée depuis les JSON ;
    essai élèves (score avant/après, N élèves) au Ch5, limites discutées.

¹ « M » au sein de US‑H3 : obligatoire pour déclarer US‑H3 Done, sans effet sur `v1.0.0`.

#### PRD‑8.4 Modélisation logique des données

Stockage : fichiers JSON générés ou rédigés dans `jeu_web/donnees/` (intégrés au HTML à la construction),
`localStorage` pour la progression. Aucune base de données. Les entités **Defaut**, **Symptome**,
**Scenario** et les codes de **Voie** sont ceux du PRD‑4 (vocabulaire imposé, non redéfini ici).

```
Defaut 1──* Symptome            (catalogue.json, généré du C++)
Scenario 1──* SerieJeu          (series.json, généré des CSV)
Defaut 1──* IndiceTerrain *──1 Organe
Defaut 1──1 FicheExplication
Niveau 1──* Manche *──1 SerieJeu ; Manche 1──* IndiceOuvert ; Manche 1──1 ReponseJoueur
Profil 1──* ResultatNiveau *──1 Niveau ; Profil 1──* ResultatExamen
```

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **Defaut** (PRD‑4) | `code` PK (F1…F10), libelle, causes[], consequences[], actions_depannage[], gravite | Généré ; jamais édité à la main dans `jeu_web/` |
| **Symptome** (PRD‑4) | (`defaut_code`, grandeur) PK, tendance_attendue | Généré de `kMatrice` ; fait foi sur tout texte |
| **Organe** | `code` PK (`CMP`, `CDS`, `VCD`, `FDS`, `CAP`, `EVA`, `VEV`, `ASP`, `PORTE`, `RES_DEG`, `MANIFOLD`), libelle, voies[] (codes PRD‑4 mesurés) | Liste figée ; un organe = une zone cliquable de la figure |
| **SerieJeu** | `id` PK, `scenario_code` FK (NORMAL, F1…F10), pas_s, echantillons[{t, `T_REF`…`U_SEC`, qualite}], reference_saine{grandeur: moyenne, ecart_type}, diagnostic_attendu | Généré ; `diagnostic_attendu` = moteur DDF |
| **IndiceTerrain** | (`defaut_code`, `organe_code`, famille) PK, famille (toucher/visuel), observation, explication, source, valide_encadreur (bool) | NORMAL a aussi ses indices ; non validé = bandeau visible |
| **FicheExplication** | `defaut_code` PK (+ NORMAL), physique, trancher{confusable, critere}, idee_recue{affirmation, correction} | Symptômes et actions lus dans Defaut/Symptome, pas recopiés |
| **EtatFigure** | `defaut_code` PK, front_evaporation (0–1), givre{organe: niveau}, teintes{organe: chaud/tiede/froid/glace}, huile[], ventilateurs{VCD, VEV: marche/arret} | Dérivé de Defaut ; 11 états distincts |
| **Niveau** | `code` PK (N0, N1…N10, P1…P5, EX), titre, type (bases/defaut/paire/examen), cas_possibles[], prerequis FK, nb_manches | Ordre figé |
| **ReglesJeu** | budget_points, cout_par_famille{}, bareme_etoiles, etoiles_deblocage (=2), nb_manches_examen (=11), temps_cible_s | `regles_jeu.json` ; aucune valeur magique dans le code ; `k_sigma` interdit ici (vient de `catalogue.moteur`, extrait du firmware) |
| **ConstantesMoteur** | k_sigma, seuil_score, courant_nominal_a, planchers{grandeur} | Généré dans `catalogue.json` depuis `diagnostic.h`, `matrice.cpp`, `scenario.h` |
| **Manche** | `graine` PK, `niveau_code` FK, `serie_id` FK, instant_t, debut, fin | Recalculable depuis la graine ; en RAM |
| **IndiceOuvert** | (`graine`, ordre) PK, famille, cible (voie ou organe), cout | En RAM |
| **ReponseJoueur** | `graine` PK/FK, defaut_choisi, action_choisie, duree_s, etoiles, points | Résultat de `noterManche()` |
| **Profil** | `id` PK (local), pseudo (optionnel), cree_le | `localStorage` ; ni nom réel ni donnée personnelle exigés |
| **ResultatNiveau** | (`profil_id`, `niveau_code`) PK, meilleures_etoiles, tentatives, derniere_date | Débloque le niveau suivant |
| **ResultatExamen** | `id` PK, `profil_id` FK, date, score, duree_s, confusion[cas_reel][cas_choisi] | Export CSV : `date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s` |

#### PRD‑8.5 Exigences non fonctionnelles

| Code | Exigence |
|------|----------|
| NJ1 | 100 % hors‑ligne, fichier unique ≤ 2 Mo, aucune requête réseau (vérifiée dans Playwright) |
| NJ2 | Chargement ≤ 3 s et animation fluide sur smartphone Android d'entrée de gamme ; 360 px à 1920 px |
| NJ3 | Accessibilité : état jamais codé par la couleur seule, contraste ≥ 4,5:1, jouable au clavier, `prefers-reduced-motion` respecté, cibles tactiles ≥ 44 px |
| NJ4 | Déterminisme : même graine ⇒ même manche ; logique pure séparée de l'affichage |
| NJ5 | Traçabilité : chaque contenu affiché vient d'un JSON identifié (généré ou sourcé) |
| NJ6 | Français et anglais (sélecteur FR/EN, aucun texte affiché hors dictionnaire, vérifié par test) ; unités °C (écarts compris), bar relatif, A, V ; codes de voies PRD‑4 affichés |
| NJ7 | Aucune donnée personnelle collectée ni transmise ; aucun identifiant dans le dépôt |

#### PRD‑8.6 Jalons (après les US **M** de `v1.0.0` en cours, jamais à leur place)

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| JJ1 | Extraction + `regles_jeu.json` + logique testée | US‑H3.1 ; `node --test` vert |
| JJ2 | Figure `anatomy` + 11 états | US‑H3.4 ; captures des 11 états |
| JJ3 | Carte, manche, fiches, NORMAL/F9/F10, fichier unique | US‑H3.2, .3, .5, .6, .8 |
| JJ4 | Indices relus par l'encadreur + examen + essai élèves + rapport | US‑H3.7, .9, .10 |

#### PRD‑8.7 Definition of Done — jeu (critères stricts)

**DoD — User Story US‑H3.x**
1. Tous ses CA vérifiés, preuve archivée dans `docs/preuves/US-H3/` (capture, sortie de test, log).
2. `python jeu_web/outils/extraire_catalogue.py --verifier` vert ; `node --test` vert ; construction
   esbuild sans erreur ni avertissement ; logique (`tirage`, `coderSymptome`, `noterManche`, déblocage) couverte à 100 % des branches.
3. Aucune valeur magique : coûts, barème et seuils dans `regles_jeu.json` ; constantes du moteur extraites du firmware.
4. Aucune donnée de matrice ou de catalogue écrite à la main dans `jeu_web/` (vérifié par le test de fraîcheur).
5. Firmware non modifié par le jeu : `pio test -e native` reste vert, diff `firmware/` vide.
6. Aucun secret, identifiant ou numéro dans le diff ; documentation mise à jour (`AGENTS.md`, `jeu_web/README.md`).
7. Revue par le binôme consignée dans le commit ou la PR.

**DoD — US‑H3 (jeu complet)**
1. US‑H3.1 à .6, .8 et .9 Done ; US‑H3.7 et .10 Done ou reportées explicitement.
2. Test de cohérence : pour les 11 séries, la réponse attendue du jeu = diagnostic du moteur DDF (11/11).
3. Les 11 états de la figure capturés et différents deux à deux (captures dans `docs/preuves/US-H3/`).
4. Parcours Playwright complet (N0 → N1 → P1 → EX) en 360×740 et 1366×768, 0 requête réseau,
   taille du fichier relevée ≤ 2 Mo, temps d'ouverture relevé.
5. Contrôle accessibilité : navigation clavier complète, rendu en niveaux de gris compréhensible, mode animations réduites.
6. 100 % des `IndiceTerrain` et `FicheExplication` marqués `valide_encadreur: true`, avec la date de relecture.
7. Essai avec ≥ 5 élèves (examen avant / après entraînement), résultats et limites au Ch5 ;
   à défaut, le dire explicitement : US‑H3 n'est pas Done.

#### PRD‑8.8 Évolutions inspirées de FrigoBase (US‑H3.11 à US‑H3.14), ajouté le 05/12/2026 (G27)

**Problème et valeur.** Le jeu apprend à **diagnostiquer** (tournée, comparaison au sain, défaut,
action), mais l'élève choisit l'action dans une liste et ne la réalise jamais. Sur le terrain, l'erreur
coûteuse vient souvent après le diagnostic : charge sans tirage au vide, fuite non retrouvée, filtre non
remplacé. Indicateur clé : **taux de procédures complètes dans le bon ordre** en mode autonome.

**Personas** : ceux de PRD‑8.2, plus le **formateur** pour US‑H3.14.

**User Stories**

- **US‑H3.11 (S) Intervention après le diagnostic** — En tant qu'élève, je veux exécuter la procédure
  de dépannage geste par geste après un bon diagnostic, afin d'apprendre à réparer et pas seulement à
  reconnaître la panne.
  - CA1 : les gestes et leur ordre sont **lus dans `actions_depannage` du catalogue généré** (jamais
    recopiés) ; seuls les gestes intermédiaires absents du catalogue (raccorder le manifold, récupérer le
    fluide) vivent dans `jeu_web/donnees/interventions.json`, sourcés, « à valider par l'encadreur ».
  - CA2 : prérequis : l'extracteur ne coupe plus une action sur une virgule placée entre parenthèses
    (aujourd'hui F1 donne « Rechercher la fuite (detecteur » et « Eau savonneuse) ») ; test de non‑régression.
  - CA3 : un geste hors ordre est refusé et expliqué (ex. recharger avant de tirer au vide : humidité et
    incondensables) ; chaque erreur coûte une étoile de l'intervention, notée à part du diagnostic.
  - CA4 : la remise en service se prouve par une tournée de contrôle sur la série NORMAL : les grandeurs
    comparées reviennent dans max(k·σ, plancher) ; aucun nouveau modèle physique.
  - CA5 : ordre de livraison F1, F6, F3, F5 ; F2, F4, F7, F8, F9 ensuite ; F10 : remplacer le
    transmetteur du CF‑DDF (le circuit n'est pas ouvert, G26).
- **US‑H3.12 (C) Trois difficultés par panne** — En tant qu'élève, je veux rejouer une panne en mode
  guidé, aidé puis autonome, afin de progresser sans être bloqué.
  - CA1 : `difficulte` ∈ {guidee, aidee, autonome} ; aides et barème par difficulté dans `regles_jeu.json`.
  - CA2 : en guidé, au plus 2 étoiles ; seule l'autonomie donne 3 étoiles ; le déblocage reste à 2 étoiles.
  - CA3 : les attendus (diagnostic, tendances, gestes) ne changent pas avec la difficulté.
- **US‑H3.13 (C) Instruments réalistes** — En tant qu'élève, je veux lire les mesures sur un manifold,
  des pinces et un multimètre dessinés, afin de reconnaître les appareils du terrain.
  - CA1 : figure `anatomy` d'appareils génériques, sans marque ni visuel de fabricant ou de FrigoBase.
  - CA2 : la valeur affichée est celle du relevé (même arrondi et même unité que le texte) ; le texte
    reste disponible pour les lecteurs d'écran.
  - CA3 : manomètres en bar relatif, double échelle de température marquée « à titre indicatif » ;
    seule l'appli P/T fait foi pour la Tsat (G23).
- **US‑H3.14 (C, à trancher) Suivi par le formateur** — En tant que formateur, je veux voir la
  progression de mon groupe, afin de cibler les pannes mal comprises.
  - CA1 : rôle `formateur` créé par l'administrateur ; un élève rejoint un groupe par un code.
  - CA2 : le formateur voit, pour son seul groupe : étoiles par niveau, temps, matrice de confusion de
    l'examen ; export CSV (`;`, décimale `.`).
  - CA3 : aucun classement entre élèves, aucun nom réel (identifiant seulement) ; un élève ne voit
    jamais les résultats d'un autre.
  - CA4 : **ne pas coder avant la validation de l'encadreur** (rôle nouveau, données d'élèves) ; dossier à
    faire valider : `docs/conception/US-H3.14_suivi_formateur.md` (06/12/2026).

**Modélisation logique des données** (SQLite, vocabulaire PRD‑4 et PRD‑8.4)

```
Defaut 1──* GesteIntervention (ordre lu dans actions_depannage)
Manche 1──0..1 Intervention 1──* GesteJoue
Groupe 1──* Utilisateur (eleve) ; Groupe *──1 Utilisateur (formateur)
```

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **GesteIntervention** | (`defaut_code`, ordre) PK, code, libelle (du catalogue), organe_code FK, explication_erreur, source, valide_encadreur | Libellé et ordre générés ; seuls les gestes intermédiaires sont rédigés |
| **Intervention** | `id` UUID PK, `manche_id` FK, difficulte, debut, fin, etoiles, remise_en_service_ok | Une par manche bien diagnostiquée |
| **GesteJoue** | (`intervention_id`, rang) PK, geste_code, accepte (bool), ts | Rejouable, aucune donnée personnelle |
| **Groupe** | `id` UUID PK, nom (classe), code_adhesion, `formateur_id` FK | US‑H3.14 seulement, après validation |
| **ReglesJeu** (ajouts) | difficultes{aides, plafond_etoiles}, intervention{cout_erreur, ordre_strict} | Aucune valeur magique dans le code |

**Exigences non fonctionnelles** : NJ1 à NJ7 s'appliquent, plus :

| Code | Exigence |
|------|----------|
| NJ8 | Propriété intellectuelle : aucun texte, image, son ou exercice de FrigoBase ; seules ses fonctionnalités inspirent le jeu, citées au Ch2 |
| NJ9 | Une intervention se joue au clavier et au toucher (cibles ≥ 44 px), sans glisser‑déposer obligatoire |
| NJ10 | Suivi formateur : un formateur ne lit que son groupe (test d'autorisation) ; aucun export de données d'un autre groupe |

**Jalons** (après JJ4, jamais devant une US **M** de `v1.0.0`)

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| JJ5 | Extracteur corrigé + intervention F1 et F6 + tournée de contrôle | US‑H3.11 (F1, F6) ; tests `pytest` verts |
| JJ6 | Interventions F3, F5 puis les autres + trois difficultés | US‑H3.11 complète, US‑H3.12 |
| JJ7 | Instruments réalistes | US‑H3.13 ; captures 360 px et bureau |
| JJ8 | Suivi formateur, **si l'encadreur le valide** | US‑H3.14 |

**Definition of Done** : celle de US‑H3.x (PRD‑8.7) s'applique, plus :
1. Chaque geste et son ordre tracés jusqu'à `actions_depannage` (test de fraîcheur) ; gestes rédigés sourcés.
2. Test de l'ordre : pour chaque défaut livré, la procédure correcte donne 3 étoiles en autonome et
   chaque inversion de deux gestes critiques est refusée.
3. Remise en service démontrée : la tournée de contrôle passe sur la série NORMAL.
4. Captures Playwright d'une intervention complète en 360×740 et 1366×768 dans `docs/preuves/US-H3/`.
5. Relecture des gestes par l'encadreur datée ; à défaut, bandeau « contenu en cours de validation ».
6. US‑H3.14 : validation écrite de l'encadreur avant tout code, puis test d'autorisation par groupe.

#### PRD‑8.9 Évolutions issues de l'état de l'art (US‑H3.15 à US‑H3.31), ajouté le 07/12/2026 (G31)

**Problème et valeur.** Le jeu est juste physiquement (données du firmware) mais long et peu rythmé : une tournée
fait 4 200 à 4 800 px à 360 px et la correction n'arrive qu'à la fin ; il n'a qu'un appareil, 11 cas, aucune
difficulté adaptative ni révision espacée, et compte en points abstraits. FrigoBase et FrigoDep montrent un rythme
d'une question par écran, un retour immédiat, une difficulté qui s'adapte et des gestes mis en scène.
Indicateurs clés : **temps médian d'une manche**, **taux de retour le lendemain** (révision espacée) et **gain
avant / après** à l'examen. Source : `jeu_web/etat_de_l_art/` (propositions P‑01 à P‑31).

**Personas** : ceux de PRD‑8.2.

**User Stories**

- **US‑H3.32 (S, priorité 1) Fluidité** — En tant qu'élève sur un Android d'entrée de gamme avec une data chère,
  je veux des pages qui s'ouvrent vite et répondent sans attendre, afin de jouer sans me lasser.
  - CA1 : budget par page mesuré (Playwright, profil 4G lent et processeur ralenti ×4) : premier affichage utile
    ≤ 2,5 s, réponse à un appui ≤ 200 ms (htmx, pas de rechargement complet), aucun décalage de mise en page
    visible (CLS < 0,1), HTML + CSS + JS d'une page ≤ 150 Ko compressés hors figure.
  - CA2 : animations ≥ 40 images/s ou figure fixe (gouverneur G20) ; rien ne bloque la saisie pendant une animation.
  - CA3 : test de non‑régression de la fluidité (poids des pages, nombre de requêtes) dans `pytest` ; mesures
    Playwright archivées dans `docs/preuves/US-H3/`.
  - CA4 : toute US de PRD‑8.9 qui dégrade ces seuils n'est pas Done ; la mise en scène (US‑H3.28) cède d'abord.
- **US‑H3.15 (S) Tournée en étapes (P‑01)** — En tant qu'élève, je veux avancer étape par étape avec une
  correction à chaque étape, afin de ne pas remplir une longue page avant de savoir si je me trompe.
  - CA1 : étapes regarder → toucher → mesurer → calculer → comparer → conclure, une par écran (htmx), barre
    d'avancement ; retour juste / à revoir + explication courte à chaque étape.
  - CA2 : même note sur 7 compétences (G24) ; mêmes noms de champs ; aucune réponse attendue affichée avant
    l'étape concernée.
  - CA3 : hauteur d'une étape ≤ 2 écrans à 360 px (mesurée par Playwright).
- **US‑H3.16 (S) Tableau des symptômes (P‑11)** — En tant qu'élève, je veux remplir HP, BP, SH, SC, I en ↑ / = / ↓
  avant de conclure, afin de raisonner comme sur la grille de dépannage.
  - CA : tendances attendues = codage du moteur sur la série ; chaque tendance a icône **et** texte (NJ3).
- **US‑H3.17 (S) Repères de terrain (P‑07)** — En tant qu'élève, je veux connaître les écarts usuels d'une
  armoire négative saine, afin de juger une mesure sans appareil de référence.
  - CA1 : repères dans `jeu_web/donnees/reperes_terrain.json`, chacun avec source et « à valider par l'encadreur ».
  - CA2 : cohérents avec la référence saine des séries (test) ; affichés dans la correction.
- **US‑H3.18 (S) Libellés accentués (P‑13)** — En tant qu'élève, je veux des libellés français corrects.
  - CA : solution à trancher (accents dans `modele.cpp` puis extraction, ou table d'affichage à empreinte comme
    `catalogue_en.json`) ; test qui échoue si le texte firmware change.
- **US‑H3.19 (S) Questions éclair (P‑02)** — En tant qu'élève, je veux des questions de 20 s entre deux tournées,
  afin de réviser vite.
  - CA1 : types : désigner l'organe, sens de l'air, Tsat d'une pression, « quelle panne est impossible ? » ;
    générées depuis le catalogue, les séries et `tables_fluides.h`, jamais écrites à la main pour la matrice.
  - CA2 : 2 à 5 choix, réponse en un appui, retour immédiat.
- **US‑H3.20 (S) Série et efficacité (P‑03)** — En tant qu'élève, je veux voir ma série de bonnes réponses et mon
  efficacité, afin d'avoir envie de continuer.
  - CA : bonus de série et efficacité % dans `regles_jeu.json` ; **aucun classement entre élèves** (§3).
- **US‑H3.21 (S) Révision espacée (P‑05) et entrelacement (P‑06)** — En tant qu'élève, je veux revoir une panne
  ratée quelques jours plus tard, afin de la retenir.
  - CA1 : file « À revoir aujourd'hui » sur la carte ; une panne ratée revient à J+1, J+3, J+7 (intervalles dans
    `regles_jeu.json`), stockée en SQLite (G19).
  - CA2 : après N10, mode « tournée surprise » mélangeant les pannes vues (C).
- **US‑H3.22 (S) Mesure de l'apprentissage (P‑17)** — En tant que formateur, je veux un pré‑test et un post‑test,
  afin de chiffrer l'effet du jeu au Ch5.
  - CA : examen court daté, résultats par élève sous identifiant seulement ; export CSV (`;`, décimale `.`).
- **US‑H3.23 (C) Difficulté adaptative (P‑04)** — En tant qu'élève, je veux des cas plus lisibles après des erreurs
  et plus subtils après des réussites.
  - CA : choix de l'instant de la série selon l'écart au seuil max(k·σ, plancher) ; les attendus restent ceux du
    moteur (US‑H3.1).
- **US‑H3.24 (S) Temps virtuel du technicien (P‑25)** — En tant qu'élève, je veux que chaque geste coûte le temps
  qu'il prend sur le terrain, afin d'apprendre à choisir la mesure utile.
  - CA : durées par geste dans `regles_jeu.json`, sourcées ; remplace les points dans les paires et l'examen ;
    étoiles sur justesse + temps virtuel.
  - Livrée le 08/12/2026 (G33) avec des **durées provisoires**, « à valider par l'encadreur ».
- **US‑H3.25 (S) Suivre la ligne liquide (P‑26)** — En tant qu'élève, je veux mesurer avant et après le filtre,
  afin de localiser une restriction (F6).
  - CA : valeurs dérivées des séries (`T_LIQ`) et de la figure, jamais inventées ; écart documenté dans la fiche F6.
  - **Reportée** (G33, 08/12/2026) : les séries n'ont qu'une température liquide ; attend que le modèle de `simulation/`
    produise la température avant et après le filtre.
- **US‑H3.26 (S) Questions inversées et « trouver l'erreur » (P‑27)** — En tant qu'élève, je veux compléter les
  tendances d'une panne donnée, ou repérer les erreurs d'un tableau, afin de vérifier que je connais la matrice.
  - CA : générées depuis la matrice du firmware (G3) ; 0 à 3 erreurs par tableau.
- **US‑H3.27 (S) Idées reçues en question (P‑28) et explication à deux niveaux (P‑29)** — En tant qu'élève, je
  veux être confronté aux idées reçues et pouvoir approfondir une correction.
  - CA : chaque idée reçue des fiches devient un vrai / faux ; correction courte puis « Pourquoi ? » qui déplie la fiche.
- **US‑H3.28 (C) Mise en scène (P‑08, P‑09, P‑10)** — En tant qu'élève, je veux voir la main qui touche, le ruban
  du sens de l'air, la pince posée, désigner un organe et zoomer sur les vannes.
  - CA : dessin `anatomy` propre, rien de FrigoBase (NJ8) ; oscillation d'affichage ±1 digit seulement, la note
    utilise la valeur de la série (G8).
  - Livrée le 08/12/2026 en **version légère** (G38) : repères des organes touchés / regardés, sans animation.
- **US‑H3.29 (C) Diagramme enthalpique (P‑12)** — En tant qu'élève, je veux voir le cycle sain et le cycle en panne
  sur le diagramme P‑h.
  - CA : tracé côté serveur depuis les tables du firmware (§3 : aucun modèle en JavaScript).
  - Livrée le 08/12/2026 (G34) : enthalpies d'une table R404A générée par CoolProp (`jeu_web/outils/extraire_enthalpie.py`,
    `--verifier`), bloc « Diagramme enthalpique » du résultat, chargé à l'ouverture.
- **US‑H3.30 (C) Recherche par symptôme et fiches imprimables (P‑15, P‑16)** — En tant qu'élève ou formateur, je
  veux retrouver les pannes compatibles avec un symptôme et imprimer les fiches.
  - CA : lues dans la matrice générée ; PDF des 11 fiches générées depuis les JSON.
- **US‑H3.31 (C) Mode hors‑ligne (P‑18)** — En tant qu'élève sans data, je veux revoir les pages déjà ouvertes
  sans réseau.
  - CA : application web installable, cache des pages vues ; aucune progression hors SQLite (G19).
  - Livrée le 08/12/2026 : manifeste, service worker à la racine (GET de navigation et fichiers statiques seulement),
    page « Pas de réseau », bandeau hors ligne ; la déconnexion vide le cache du téléphone (`Clear-Site-Data`).
- **US‑H4.1 à US‑H4.6 (S/C) Catalogue de jeux gradué (P‑19 à P‑22, P‑30, P‑31)** — En tant qu'élève, je veux
  choisir un jeu par compétence, afin de progresser des bases au diagnostic.
  - H4.1 (S) accueil en gamme : Bases, Dépannage, Diagnostic, Électricité, Mise en service ;
  - H4.2 (S) **P/T éclair** (tous les fluides de `tables_fluides.h`), livré le 08/12/2026 (rosée côté BP de −45 à +10 °C,
    bulle côté HP de +20 à +60 °C, nœuds de la table seulement) ; H4.3 (S) **Mise en service** (manifold,
    vide, étanchéité, charge à la masse, tournée de contrôle ; réutilise US‑H3.11), livré le 08/12/2026 en procédure
    ordonnée de 7 gestes (contenu « à valider par l'encadreur ») ;
  - H4.4 (S) **Écran du CF‑DDF** (voies invalides, alarmes), livré le 08/12/2026 sous le nom « Écran de surveillance » (G34) ; H4.5 (S) **Électricité du groupe** (plaque, U, I,
    relais, protection ; sources `livre.pdf`, validation encadreur), livré le 08/12/2026 sans la plaque (G36, plaque dans US‑H5.6) ; H4.6 (C) **Montage de l'armoire**, livré le 08/12/2026 comme « Pose du boîtier » (G37).
  - Jeux suivants du catalogue, **après** la fin complète du jeu actuel (G32) : réfrigérateur / congélateur à
    capillaire, détendeur thermostatique (égalisation interne, externe), climatiseur split (P‑23), chambre froide
    positive (P‑24), choix du fluide par catégorie (HFC, HFO, HC, CO₂) ; un PRD par jeu, le moment venu.

**Modélisation logique des données** (SQLite, vocabulaire PRD‑4 et PRD‑8.4)

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **EtapeTournee** | dans `Manche.calculs["etapes"]` (JSON) : étape → {juste, points [code, état]} ; saisies dans `calculs["saisies"]` | Livré le 07/12/2026 sans nouvelle table ; étape validée verrouillée ; note identique à G24 |
| **QuestionEclair** | `id` UUID PK, type, graine, cible, choix[], reponse_attendue, source | Générée ; jamais de matrice recopiée |
| **Revision** | (`utilisateur_id`, `cas_code`) PK, prochaine_date, intervalle_j, ratees | Intervalles dans `regles_jeu.json` |
| **TestApprentissage** | `id` UUID PK, utilisateur_id, type (pre/post), date, score, duree_s | Identifiant seulement |
| **RepereTerrain** | `code` PK, grandeur, ecart_min, ecart_max, unite, source, valide_encadreur | JSON sourcé |
| **ReglesJeu** (ajouts) | temps_geste_s{}, serie{bonus}, revision{intervalles_j}, eclair{duree_s} | Aucune valeur magique |

**Exigences non fonctionnelles** : NJ1 à NJ10 s'appliquent, plus :

| Code | Exigence |
|------|----------|
| NJ11 | Pile inchangée : Django + htmx + SVG ; aucun moteur de jeu ni framework d'interface (G31) |
| NJ12 | Une étape ou une question éclair tient en ≤ 2 écrans à 360 px et répond en ≤ 300 ms côté serveur |
| NJ13 | Toute question générée est traçable jusqu'au catalogue, aux séries ou aux tables du firmware (test) |
| NJ14 | **Fluidité prioritaire** : seuils de US‑H3.32 tenus sur chaque page ; en cas de conflit, fluidité et réalisme de terrain l'emportent sur la mise en scène |

**Jalons** (après JJ8, jamais devant une US **M** de `v1.0.0`)

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| JJ9 | **Fluidité d'abord**, puis rythme et repères | US‑H3.32, puis US‑H3.15 à .18 |
| JJ10 | Motivation et rétention | US‑H3.19 à .22 |
| JJ11 | Diagnostic de terrain | US‑H3.23 à .27 |
| JJ12 | Mise en scène et outils | US‑H3.28 à .31 |
| JJ13 | Catalogue gradué | US‑H4.1 à .6 |

**Definition of Done** : celle de PRD‑8.7 (US‑H3.x) s'applique, plus :
1. Tests `pytest` écrits avant le code (TDD) ; traçabilité des questions générées testée (NJ13).
2. Parcours Playwright à 360×740 et 1366×768 : hauteur, cibles ≥ 44 px, aucun débordement ; captures dans
   `docs/preuves/US-H3/`.
3. Repères, gestes et indices rédigés : source et relecture par l'encadreur, ou bandeau « en cours de validation ».
4. Effet mesuré : US‑H3.22 alimente le Ch5 ; sans essai élèves, le dire explicitement.
5. Rapport `jeu_web/etat_de_l_art/` mis à jour quand une proposition est livrée ou abandonnée.

#### PRD‑8.10 Jeu « Fluides, huiles et moteurs » (US‑H5.1 à US‑H5.8), ajouté le 08/12/2026 (G35)

**Problème et valeur.** Sur le terrain, l'élève rencontre plusieurs fluides (R22 encore présent, R404A, R134a,
R290…) et plusieurs compresseurs. Les erreurs coûteuses sont connues : charger un zéotrope en vapeur, mélanger
huile minérale et HFC, rétrofiter sans changer l'huile, remplacer un compresseur par un modèle de CV ou de plage
d'application différente. Le jeu fait raisonner sur la **catégorie du fluide**, l'**huile** et la **plaque du
moteur**, figures à l'appui. Indicateurs clés : **taux de bon choix d'huile** et **taux de bon compresseur de
remplacement**, avant / après entraînement.

**Personas** : ceux de PRD‑8.2 ; le formateur valide les données sourcées.

**User Stories**

- **US‑H5.1 (M¹) Données sourcées et générées** — En tant que formateur, je veux des données de fluides justes et
  traçables, afin que le jeu n'enseigne aucune erreur.
  - CA1 : `jeu_web/outils/extraire_fluides.py` produit `jeu_web/donnees/fluides.json` par CoolProp (température
    d'ébullition à 1,013 bar, glissement à pression donnée, pressions de rosée et de bulle) ; `--verifier` échoue
    si le JSON est périmé ; CoolProp n'est jamais appelé par une page (calcul hors ligne).
  - CA2 : `jeu_web/donnees/fluides_huiles.json` : catégorie, type (pur, azéotrope, zéotrope), statut, huile(s),
    application, groupe de sécurité ; chaque ligne porte `source` et `valide_encadreur`.
  - CA3 : test de cohérence : un mélange déclaré zéotropique a un glissement CoolProp > 0,5 °C, un corps pur, un
    azéotrope ou un quasi‑azéotrope ≤ 0,5 °C (G40) ; un écart échoue et se liste pour l'encadreur.
- **US‑H5.2 (M¹) Classer les fluides** — En tant qu'élève, je veux ranger un fluide dans sa famille et son type,
  afin de savoir ce qu'il implique sur le terrain.
  - CA : questions générées (fluide → catégorie, pur / azéotrope / zéotrope, statut, sécurité) ; figure du tube
    d'évaporateur : température constante (pur) ou qui monte (zéotrope, glissement lu dans `fluides.json`).
- **US‑H5.3 (M¹) Choisir l'huile** — En tant qu'élève, je veux associer fluide et application à la bonne huile,
  afin de ne pas détruire un compresseur.
  - CA : réponse attendue lue dans `fluides_huiles.json` ; chaque erreur reçoit sa conséquence (huile non miscible
    qui ne revient pas, POE qui absorbe l'humidité, acidité).
- **US‑H5.4 (S) Charger sur le terrain** — En tant qu'élève, je veux choisir la phase de charge selon le fluide,
  afin d'éviter le fractionnement d'un zéotrope.
  - CA : figure `anatomy` de la bouteille (phases liquide et vapeur, tube plongeur ou bouteille retournée) ;
    zéotrope chargé en vapeur = refusé et expliqué ; HC : précautions d'inflammabilité ; CO₂ : pressions.
- **US‑H5.5 (S) Rétrofit et vidange d'huile** — En tant qu'élève, je veux exécuter la vidange et le rétrofit dans
  l'ordre, afin de reproduire le geste du technicien.
  - CA : procédure ordonnée jouée avec le moteur d'intervention (US‑H3.11, comme US‑H4.3) ; méthodes de vidange
    du livre ; figure de la seringue et du carter ; gestes « à valider par l'encadreur ».
- **US‑H5.6 (M¹) Moteur et cheval‑vapeur** — En tant qu'élève, je veux lire la plaque d'un compresseur et relier
  CV, watts et courant, afin de juger une mesure à la pince.
  - CA1 : conversions CV ↔ W (constante nommée, 1 CV = 735,5 W) ; ordre de grandeur du courant en monophasé
    I ≈ P / (U · cos φ · η), facteurs dans `regles_jeu.json`, marqués « ordre de grandeur ».
  - CA2 : figure `anatomy` du compresseur en coupe : bornes C, R, S cliquables ; mesures ohmiques générées
    (C‑R + C‑S = R‑S) ; trouver le commun et le démarrage.
- **US‑H5.7 (S) Remplacer un compresseur** — En tant qu'élève, je veux choisir le compresseur de remplacement
  parmi plusieurs plaques, afin de ne pas monter un appareil inadapté.
  - CA : plaques génériques (CV, fluide, LBP / MBP / HBP, tension) ; une seule convient ; chaque écart expliqué
    (CV trop faible : froid insuffisant ; plage HBP sur une armoire négative : moteur mal refroidi…).
- **US‑H5.8 (C) Sécurité par catégorie** — En tant qu'élève, je veux connaître les précautions de chaque famille,
  afin de travailler sans danger.
  - CA : groupe de sécurité, charge limitée des HC, pressions du CO₂, récupération obligatoire ; contenu sourcé.
- **US‑H5.9 (S) Banc de sélection du compresseur** (G41) — En tant qu'élève, je veux choisir le fluide, l'huile et le
  compresseur (CV, plage LBP / MBP / HBP) de l'armoire et voir le circuit réagir, afin de comprendre les conséquences
  d'un mauvais choix sur tout le circuit.
  - CA1 : figure `anatomy` interactive du circuit complet sur un banc (compresseur avec voyant d'huile et plaque,
    condenseur et ventilateur, capillaire, évaporateur dans l'armoire, manomètres BP / HP, pince) ; elle montre le
    point de fonctionnement : aiguilles BP / HP, courant, givre, huile qui reste dans l'évaporateur si elle n'est pas
    miscible, temps de marche.
  - CA2 : point d'équilibre calculé **hors ligne par CoolProp** (`outils/extraire_selection.py`, `--verifier`) : la
    puissance du compresseur (cylindrée, rendement volumétrique et isentropique) rencontre celle de l'évaporateur
    (UA × écart) et du condenseur ; la page ne fait que lire le tableau (NJ15).
  - CA3 : conséquences lues dans le tableau : puissance trop faible = armoire qui ne descend pas à −18 °C ; trop forte =
    BP trop basse, cycles courts, condenseur et capillaire sous‑dimensionnés ; plage HBP en froid négatif = moteur mal
    refroidi ; huile non miscible = huile piégée, compresseur qui manque d'huile ; vitesse dans l'aspiration pour le
    retour d'huile.
  - CA4 : besoin frigorifique de l'armoire, tailles d'échangeurs et rendements : **estimations sourcées**, « à valider
    par l'encadreur » ; plaques génériques, aucune marque (NJ16).

- **US‑H5.10 (S) Types de compresseurs** (G43) — En tant qu'élève, je veux reconnaître un compresseur à piston, rotatif, scroll ou à vis, hermétique, semi‑hermétique ou ouvert, afin de savoir ce qu'il implique sur le terrain (réparation, étanchéité, application).
  - CA1 : une figure `anatomy` en coupe par type (outil de `jeu_web/outils/`, `--verifier`), statique par thème, calque vivant qui ne donne jamais la réponse avant le choix ; organes distinctifs visibles (soupapes, piston roulant et palette, rotors à vis, culasse boulonnée, garniture d'arbre et poulie, spirales fixe et orbitale du scroll).
  - CA2 : technologie et enveloppe dans un JSON sourcé (`compresseurs_types.json`), chaque ligne avec `source` et `valide_encadreur` ; questions générées depuis ce JSON, aucune marque (NJ16).
  - CA3 : chaque erreur reçoit sa conséquence de terrain (ex. hermétique non réparable : on remplace le compresseur entier).
  - Livrée le 09/12/2026 : `/jeux/fluides/compresseurs/`, cinq coupes (rotatif, scroll, vis, semi‑hermétique, ouvert) plus la coupe hermétique de G42 ; questions technologie, enveloppe, organe repéré et conduite si le moteur grille ; plaque du banc neutre (« Compresseur »), contenu « à relire par l'encadreur ».

¹ « M » au sein de US‑H5 : obligatoire pour déclarer US‑H5 Done, sans effet sur `v1.0.0`.

**Modélisation logique des données** (vocabulaire PRD‑4 et PRD‑8.4)

```
CategorieFluide 1──* Fluide 1──* CompatibiliteHuile *──1 Huile
Fluide 1──1 ProprietesFluide (CoolProp) ; PlaqueCompresseur *──1 Fluide
PartieFluides *──1 Utilisateur ; PartieFluides 1──* ReponseFluide
```

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **CategorieFluide** | `code` PK (CFC, HCFC, HFC, HFO, HC, R744), libelle, effet (ozone, serre), statut | JSON sourcé |
| **Fluide** | `ashrae` PK (R22, R404A…), categorie FK, type (pur / azeotrope / zeotrope), composition[], securite (A1, A2L, A3), application[] | Numéro ASHRAE seulement, aucun nom commercial |
| **ProprietesFluide** | `ashrae` PK, t_ebullition_c, glissement_c, rosee / bulle (bar relatif) | Généré par CoolProp, `--verifier` |
| **Huile** | `code` PK (MIN, AB, POE, PAG), libelle, hygroscopique (bool) | JSON sourcé |
| **CompatibiliteHuile** | (`ashrae`, `huile`) PK, application, source, valide_encadreur | Tableau du livre p. 59 |
| **PlaqueCompresseur** | `id` PK, puissance_cv, puissance_w, fluide FK, plage (LBP / MBP / HBP), tension_v, courant_a | Générique, aucune marque |
| **PartieFluides** | `id` UUID PK, utilisateur FK, graine, type de jeu, reponses JSON, bonnes, etoiles | SQLite (G19) |

**Exigences non fonctionnelles** : NJ1 à NJ14 s'appliquent, plus :

| Code | Exigence |
|------|----------|
| NJ15 | CoolProp seulement dans les outils hors ligne ; aucune propriété thermodynamique calculée par une page ni en JavaScript |
| NJ16 | Aucun nom commercial ni marque de fluide, d'huile ou de compresseur à l'écran |
| NJ17 | Contenus de sécurité (inflammabilité, hautes pressions, récupération) relus par l'encadreur avant publication |

**Jalons** (après la fin du jeu actuel, G32, sauf décision de l'utilisateur ; jamais devant une US **M** de `v1.0.0`)

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| JF1 | Données CoolProp + JSON sourcé + test de cohérence | US‑H5.1 |
| JF2 | Classer les fluides, choisir l'huile, figure du tube | US‑H5.2, US‑H5.3 |
| JF3 | Moteur et CV, figure du compresseur en coupe, remplacement | US‑H5.6, US‑H5.7 |
| JF4 | Charge, rétrofit et vidange, sécurité | US‑H5.4, US‑H5.5, US‑H5.8 |
| JF5 | Banc de sélection du compresseur (G41), avant JF3 sur demande de l'utilisateur | US‑H5.9 |
| JF6 | Types de compresseurs en coupe (G43) | US‑H5.10 |

**Definition of Done** : celle de PRD‑8.7 (US‑H3.x) s'applique, plus :
1. `extraire_fluides.py --verifier` vert ; test de cohérence glissement / type vert.
2. Chaque réponse attendue traçable jusqu'à `fluides.json` ou `fluides_huiles.json` (test).
3. Figures `anatomy` capturées à 360 × 740 et 1366 × 768, jouables au clavier, animations coupées si demandé.
4. Données sourcées relues par l'encadreur, ou bandeau « contenu en cours de validation ».

#### PRD‑8.11 Jeu « Détendeur thermostatique à égalisation externe » (US‑H6.1 à US‑H6.7), ajouté le 08/12/2026 (G39)

**Problème et valeur.** Hors des petits appareils à capillaire, l'élève rencontre surtout des détendeurs
thermostatiques. Les erreurs de terrain sont connues : bulbe posé n'importe où ou mal serré, vis de surchauffe
tournée au hasard pour « faire du froid », ligne d'égalisation oubliée ou bouchée, confusion entre manque de fluide
et détendeur qui ne s'ouvre plus. Le jeu fait raisonner sur l'**équilibre des forces** du détendeur et sur la
**surchauffe**. Indicateurs clés : **taux de bon diagnostic** sur les pannes du détendeur et **taux de réglage de la
surchauffe dans la plage**, avant / après entraînement.

**Personas** : ceux de PRD‑8.2.

**User Stories**

- **US‑H6.1 (M¹) Séries du détendeur** — En tant que formateur, je veux des valeurs calculées par un modèle, afin
  que le jeu n'enseigne pas une physique inventée.
  - CA1 : un modèle de `simulation/` (armoire R404A, détendeur thermostatique à égalisation externe) produit des
    séries `scenario_tx_*.csv` (NORMAL, pannes du détendeur, F1, F2, F3, F5) avec les codes de voies PRD‑4, plus
    `P_EQ` (pression à la ligne d'égalisation) ; propriétés par CoolProp, hors ligne.
  - CA2 : l'extracteur produit `jeu_web/donnees/series_tx.json` avec `--verifier` ; le firmware n'est pas modifié.
  - CA3 : les tendances attendues de chaque panne sont tirées des séries (codage `coderSymptome`), jamais écrites
    à la main ; la matrice firmware F1–F10 reste intacte.
- **US‑H6.2 (M¹) Équilibre des forces** — En tant qu'élève, je veux voir le détendeur en coupe s'ouvrir ou se
  fermer, afin de comprendre ce qui le commande.
  - CA : figure `anatomy` en coupe : bulbe et tube capillaire du bulbe, membrane, ressort et vis de réglage, pointeau,
    raccord d'égalisation externe ; pression du bulbe (Pb), d'évaporation à la sortie (Pe) et du ressort (Pr) ;
    ouverture si Pb > Pe + Pr ; questions générées depuis les séries.
- **US‑H6.3 (M¹) Égalisation interne ou externe** — En tant qu'élève, je veux savoir quand l'égalisation externe
  est nécessaire, afin de choisir et de raccorder le bon détendeur.
  - CA : la perte de charge de l'évaporateur (série) fait monter la surchauffe réelle d'un détendeur à égalisation
    interne ; la ligne d'égalisation se pique **après le bulbe** ; raccord obturé ou ligne écrasée expliqués.
- **US‑H6.4 (M¹) Régler la surchauffe** — En tant qu'élève, je veux tourner la vis de réglage et lire la
  surchauffe, afin d'apprendre le geste.
  - CA : sens de la vis et pas de réglage dans `regles_jeu.json` (sourcés, « à valider par l'encadreur ») ; la
    surchauffe suit la série la plus proche ; plage cible d'une armoire négative sourcée.
- **US‑H6.5 (M¹) Tournée sur panne** — En tant qu'élève, je veux diagnostiquer une panne du détendeur comme en
  N1–N10, afin de ne pas confondre détendeur et manque de fluide.
  - CA : trousse commune (manifold, pinces, thermomètres) ; toucher le bulbe et la sortie d'évaporateur, regarder
    le givre ; comparer à la mise en service ; défaut et action ; notation sur le modèle de G24.
- **US‑H6.6 (S) Paires confusables** — Manque de fluide / bulbe qui a perdu sa charge, bulbe mal fixé / surcharge,
  égalisation bouchée / filtre colmaté ; le critère qui tranche dans la fiche.
- **US‑H6.7 (S) Pose du bulbe** — En tant qu'élève, je veux poser le bulbe au bon endroit, afin d'éviter le
  pompage et le retour de liquide.
  - CA : procédure ordonnée (moteur d'intervention) : position sur la sortie d'évaporateur, horizontale, à « 4 h » ou
    « 8 h » selon le diamètre, collier, isolation, égalisation après le bulbe ; sourcée, « à valider par l'encadreur ».

¹ « M » au sein de US‑H6 : obligatoire pour déclarer US‑H6 Done, sans effet sur `v1.0.0`.

**Modélisation logique des données** (vocabulaire PRD‑4 et PRD‑8.4)

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **SerieTX** | `id` PK, `scenario_code` (NORMAL, TX1…, F1, F2, F3, F5), echantillons[{t, voies PRD‑4, `P_EQ`}], reference_saine, diagnostic_attendu | Généré par `simulation/` ; jamais édité à la main |
| **PanneTX** | `code` PK (TX1…), libelle, causes[], actions[], confusable, source, valide_encadreur | JSON sourcé ; les tendances viennent des séries |
| **ReglageTX** | pas_vis, sens, surchauffe_cible{min, max}, source, valide_encadreur | `regles_jeu.json` |
| **PartieTX** | `id` UUID PK, utilisateur FK, graine, type, reponses JSON, etoiles | SQLite (G19) |

**Exigences non fonctionnelles** : NJ1 à NJ17 s'appliquent ; CoolProp seulement hors ligne (NJ15).

**Jalons** (après JF4, jamais devant une US **M** de `v1.0.0`)

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| JT1 | Modèle et séries du détendeur, extraction | US‑H6.1 |
| JT2 | Figure en coupe, forces, égalisation | US‑H6.2, US‑H6.3 |
| JT3 | Réglage de la surchauffe, tournée sur panne | US‑H6.4, US‑H6.5 |
| JT4 | Paires, pose du bulbe | US‑H6.6, US‑H6.7 |

**Definition of Done** : celle de PRD‑8.7 (US‑H3.x) s'applique, plus :
1. Séries régénérées et `--verifier` vert ; tendances des pannes tirées des séries (test).
2. Figure en coupe capturée à 360 × 740 et 1366 × 768, jouable au clavier.
3. Pannes, réglages et gestes sourcés, relus par l'encadreur ou bandeau « contenu en cours de validation ».

#### PRD‑8.12 Parcours débutant du jeu (US‑H3.33 à US‑H3.37), ajouté le 11/12/2026 (G45)

**Problème et valeur.** Un premier testeur, sans explication, a passé une minute sur l'accueil sans comprendre ce
que fait le site, s'est perdu sur la carte (« Continuer : N0 »), a abandonné en N0 (« ce n'est pas un jeu ») et a
trouvé la tournée fatigante : onglet Regarder, descendre à la liste des organes, lire la description, remonter au
formulaire pour cocher le constat. Chrome s'est figé. Cause probable du gel (exploration du 11/12/2026) : figure de
285 Ko (≈ 1 400 éléments, 56 tracés animés repeints 12 fois/s, ≈ 700 ms par repaint mesurés sur Infinix), chargée
aussi sur l'accueil et sur la carte même masquée, et survol qui restyle toute la figure. Un élève qui abandonne en
deux minutes n'apprend rien : la valeur pédagogique du jeu passe par ce premier parcours. Indicateurs clés :
**temps pour savoir quoi faire à l'arrivée** (< 30 s visé), **taux d'élèves qui terminent N0** à la première séance,
**zéro gel** signalé (questionnaire élève, PRD‑9).

**Personas** : ceux de PRD‑8.2, avec un cas limite : **élève qui découvre le site seul**, sans explication du
formateur, sur un Android d'entrée de gamme.

**User Stories**

- **US‑H3.33 (M², priorité 1) Plus aucun gel** — En tant qu'élève sur un téléphone modeste, je veux que la page ne se
  fige jamais, afin de pouvoir jouer sans redémarrer mon navigateur.
  - CA1 : figure **fixe par défaut** sous 960 px de large et quand `navigator.hardwareConcurrency ≤ 4` ou
    `navigator.deviceMemory ≤ 4` ; l'animation ne démarre que sur « Animer » (G20 et WCAG 2.2.2 conservés).
  - CA2 : l'accueil ne charge plus `_figure.svg` (vignette statique de `outils/vignettes.mjs`) ; la carte ne le
    télécharge pas quand il est masqué (< 720 px).
  - CA3 : le survol d'un organe ne modifie que le groupe survolé (plus d'attribut posé sur tous les groupes).
  - CA4 : la page de manche reste réactive 5 min (enregistrement de performance, processeur ralenti ×4 : aucune
    tâche > 200 ms après le chargement) ; seuils de US‑H3.32 tenus.
- **US‑H3.34 (M²) Accueil qui dit ce qu'on apprend** — En tant qu'élève qui arrive, je veux comprendre en quelques
  secondes ce que fait le site et comment commencer, afin de ne pas repartir.
  - CA1 : en haut de page, une phrase : apprendre à trouver la panne d'une armoire frigorifique comme un technicien
    (regarder, toucher, mesurer, conclure), et trois pictos avec texte (jamais la couleur ni l'icône seules, NJ3).
  - CA2 : un bouton principal **« Jouer »** : connecté → première manche non terminée du jeu capillaire (N0 au
    départ) ; non connecté → inscription, puis retour à ce même chemin.
  - CA3 : aucun terme interne à l'écran (firmware, matrice, CF‑DDF) ; FR + EN.
- **US‑H3.35 (M²) Carte à une seule action** — En tant qu'élève, je veux savoir quel niveau jouer maintenant, afin de
  ne pas hésiter devant des codes.
  - CA1 : une seule action principale, libellée par le **titre** du niveau et son code (ex. « Commencer : Première
    tournée (N0) ») ; les tuiles ne répètent pas l'action.
  - CA2 : l'aide « Comment jouer » ne s'ouvre plus d'office sur la carte ; elle reste accessible par son bouton et
    est raccourcie au débutant (paires et examen retirés de l'aide de départ).
- **US‑H3.36 (M²) Tournée en étapes avec constat dans la carte de l'organe** — En tant qu'élève, je veux regarder,
  toucher et noter ce que j'observe au même endroit, afin de ne plus monter et descendre dans la page.
  - CA1 : en tournée (N0 d'abord, puis N1–N10), l'onglet affiché suit l'étape ; la liste d'indices séparée du
    formulaire disparaît : **chaque organe apparaît une seule fois par étape**, sous forme de carte.
  - CA2 : « Regarder » ou « Toucher » (htmx, sur la vue d'indice existante) remplace la carte par l'observation
    **et** les choix de constat juste dessous (boutons ≥ 44 px) ; aucun défilement nécessaire entre les deux.
  - CA3 : toucher un organe sur la figure mène à sa carte ; au téléphone, figure compacte en haut de l'écran.
  - CA4 : barre « Étape k / n · nom de l'étape » ; à la validation, l'écran revient en haut de l'étape suivante
    (retour de correction visible), sans autre saut ; une étape tient en ≤ 2 écrans à 360 px (US‑H3.15 CA3).
  - CA5 : mêmes noms de champs, même notation (G23, G24, G25), même règle « un relevé n'est juste que si l'organe a
    été touché ou regardé » ; aucune réponse attendue visible avant la validation.
- **US‑H3.37 (S) Bandeau de première manche** — En tant qu'élève qui ouvre N0 pour la première fois, je veux savoir
  en trois lignes ce que j'ai à faire, afin de commencer sans lire une aide longue.
  - CA : bandeau de 3 lignes au plus (regarder, toucher, mesurer, puis conclure), fermable, affiché tant que la
    première manche N0 n'est pas terminée ; repère « vu » en session Django (G19), jamais en `localStorage`.

² « M » au sein de PRD‑8.12 : obligatoire pour déclarer le parcours débutant Done, sans effet sur `v1.0.0`.

**Modélisation logique des données** (vocabulaire PRD‑4 et PRD‑8.4 ; **aucune nouvelle table**)

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **Manche** (existante) | `calculs["etapes"]`, `calculs["saisies"]` (EtapeTournee, PRD‑8.9) | Inchangée ; la carte d'organe lit l'indice ouvert et la saisie de l'étape |
| **IndiceOuvert** (existant) | famille, cible (organe), ordre | Ouvrir l'indice depuis la carte d'organe crée le même enregistrement qu'avant |
| **CarteOrgane** (vue, non stockée) | organe_code FK, etape, indice_ouvert (bool), observation, choix_constat[], constat_saisi | Calculée par `presentation.py` ; un organe = une carte par étape |
| **ParcoursDebutant** (session Django) | `bandeau_n0_vu` (bool), `aide_vue` (existant, ne déclenche plus l'ouverture sur la carte) | En session (en base), jamais en `localStorage` |
| **ReglesJeu** (ajouts) | `figure{animation_par_defaut, largeur_min_animation_px, coeurs_min, memoire_min_go}` | Seuils dans `regles_jeu.json`, aucune valeur magique dans `jeu.js` |
| **ChoixJouer** (vue) | utilisateur, niveau_cible (première manche non terminée) | Calculé depuis `ResultatNiveau` ; N0 si aucun |

**Exigences non fonctionnelles** : NJ1 à NJ17 s'appliquent, plus :

| Code | Exigence |
|------|----------|
| NJ18 | Aucun gel : aucune tâche > 200 ms après chargement d'une page de jeu, sur 5 min, processeur ralenti ×4 |
| NJ19 | Compréhension : un débutant sait quoi faire en < 30 s depuis l'accueil (questionnaire élève, PRD‑9) |
| NJ20 | Une observation et son constat sont visibles dans le même écran à 360 px |

**Jalons** (à la demande de l'utilisateur, G45 ; ne bloque pas `v1.0.0`)

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| JD1 | Audit `design-taste-frontend` (accueil, carte, N0, 390 px et 1366 px, deux thèmes) | `docs/preuves/US-H3/ux_debutant/audit.md` |
| JD2 | Gel corrigé | US‑H3.33 |
| JD3 | Accueil « Jouer » et carte à une action | US‑H3.34, US‑H3.35 |
| JD4 | Tournée N0 en cartes d'organe, bandeau de première manche | US‑H3.36 (N0), US‑H3.37 |
| JD5 | Même modèle sur N1–N10 | US‑H3.36 complète |

**Definition of Done** : celle de PRD‑8.7 (US‑H3.x) s'applique, plus :
1. Tests `pytest` écrits **avant** le code (TDD), dans `tests/test_ux_debutant.py` et `tests/test_fluidite*.py`,
   verts avec toute la suite ; `test_ux_sobre.py` et `test_i18n.py` verts ; `makemessages` puis `compilemessages`.
2. Tests de non‑régression : accueil sans `_figure.svg` ; animation non démarrée par défaut ; un seul exemplaire de
   chaque organe par étape ; observation et constat dans le même fragment htmx ; « Jouer » mène à N0 pour un compte
   neuf ; aide non ouverte d'office sur la carte ; notation G23 / G24 identique avant / après (mêmes manches de test).
3. Enregistrement de performance de 5 min (processeur ×4, profil 4G lent) archivé : aucune tâche > 200 ms après
   chargement ; mesures US‑H3.32 tenues sur accueil, carte et manche.
4. Parcours rejoué avec `critique-ux-niveau` à 390 × 844 (clair et sombre) et 1366 × 768 : accueil → Jouer → N0
   étape 1 → constat, sans défilement entre observation et constat ; captures dans `docs/preuves/US-H3/ux_debutant/`.
5. Au moins un **nouvel essai** avec un débutant (questionnaire élève, PRD‑9) : temps pour savoir quoi faire,
   N0 terminé ou non, gel ou non ; à défaut, le dire explicitement : le parcours débutant n'est pas Done.
6. `git diff firmware/` vide ; `extraire_catalogue.py --verifier` vert ; aucun secret dans le diff.

### PRD‑9. Évaluation par les utilisateurs : questionnaires (US‑H7.1 à US‑H7.5), ajouté le 11/12/2026 (G45)

**Problème et valeur.** Les seuls retours sur le jeu viennent d'un essai improvisé, et le firmware n'a encore aucun
retour structuré de ceux qui le verront (encadreur, technicien, jury, exploitant). Sans questionnaire, les réactions
réelles se perdent et le Ch5 ne peut pas les citer. Quatre questionnaires papier, imprimables et modifiables au
téléphone, recueillent ces avis de façon comparable d'une séance à l'autre. Indicateurs clés : **score de facilité
(SUS)** du jeu avant / après le parcours débutant, **taux de défauts jugés bien reconnus** en simulation et sur
site, **taux d'alertes comprises** par l'exploitant.

**Personas**

| Persona | Rôle | Questionnaire |
|---------|------|---------------|
| **Élève APC** | Joue une séance | Élève – jeu |
| **Formateur / encadreur** | Juge le contenu, fait jouer la classe | Formateur – jeu |
| **Encadreur / technicien / jury** | Suit la démo velxio.dev, puis l'essai sur l'armoire | Technicien – firmware |
| **Exploitant** | Reçoit les alertes au quotidien | Exploitant |
| **Étudiants (auteurs)** | Distribuent, dépouillent, rédigent le Ch5 | Tous (dépouillement) |

**User Stories**

- **US‑H7.1 (M³) Questionnaire élève – jeu** — En tant qu'étudiant, je veux recueillir l'avis des élèves après une
  séance, afin de savoir ce qui les bloque et ce qu'ils apprennent.
  - CA : fiche (date, première séance ou après entraînement, téléphone ou ordinateur, **identifiant de jeu**, jamais
    le nom) ; I. Premier contact (compris à quoi sert le site ; temps pour savoir quoi faire : < 30 s, < 1 min,
    > 1 min, jamais ; ce qui a bloqué) ; II. Tournée (regarder, toucher, mesurer compris ; défilement ; lenteur, page
    figée ou plantage, et où) ; III. Facilité : les **10 affirmations SUS** en français simple, échelle 1 à 5 ;
    IV. Apprentissage et plaisir (reconnaître une panne, « jeu » ou « exercice », envie de rejouer, niveau atteint) ;
    V. Ce qui aide, ce qui gêne, ce qui manque. Au plus 3 pages A4.
- **US‑H7.2 (M³) Questionnaire formateur – jeu** — En tant qu'encadreur, je veux juger la justesse et l'usage en
  classe, afin que le jeu n'enseigne aucune erreur.
  - CA : justesse physique par niveau N0–N10 (juste / à corriger + ligne) ; indices terrain et fiches ; adéquation au
    niveau APC ; usage en classe (durée, matériel) ; SUS ; besoin du suivi formateur (US‑H3.14) ; remarques.
- **US‑H7.3 (M³) Questionnaire technicien – firmware** — En tant qu'encadreur ou technicien, je veux évaluer le système
  en simulation puis sur l'armoire, afin de valider le DDF par ceux qui dépannent.
  - CA1 — **A. Simulation velxio.dev** : scénarios suivis (NORMAL, F1–F10 cochés) ; pour chacun, diagnostic jugé
    juste, délai acceptable (≤ 15 min), valeurs plausibles (HP, BP, SH, SC) ; lisibilité du tableau web ; confiance
    dans la démonstration ; ce qui manque.
  - CA2 — **B. Essai réel sur l'armoire** : pose (Schrader, sondes, coffret), câblage relais → contacteur validé,
    écart aux mesures du manifold, défauts provoqués **F3, F5, F8, F9, F10** reconnus (grille par défaut et par
    essai), fausses alarmes sur la semaine, SMS reçu et délai, écran OLED, page web, bypass, sécurité positive
    constatée (boîtier débranché = compresseur autorisé).
  - CA3 — C. Avis global et améliorations. Les parties A et B se remplissent séparément (dates différentes).
- **US‑H7.4 (S) Questionnaire exploitant** — En tant qu'exploitant, je veux dire si les alertes m'ont été utiles,
  afin que le système réponde à mon vrai besoin.
  - CA : alertes reçues et comprises (SMS, appel, buzzer, voyant, écran) ; délai ressenti ; action conseillée claire ;
    fausses alertes gênantes ; confiance ; usage de la page web ; remarques. Au plus 2 pages A4.
- **US‑H7.5 (S) Mode d'emploi et dépouillement** — En tant qu'étudiant, je veux savoir qui remplit quoi et comment
  reporter les réponses, afin d'alimenter le Ch5 sans perte.
  - CA : `docs/relecture/questionnaires/README.md` (public, moment, durée, consignes de distribution, calcul du score
    SUS, report au Ch5) ; renvoi depuis `docs/relecture/protocole_essai_eleves.md` (étape Collecte).

³ « M » au sein de PRD‑9 : obligatoire pour déclarer PRD‑9 Done, sans effet sur `v1.0.0`.

**Modélisation logique des données** (fichiers versionnés ; **aucune base, aucune réponse stockée dans le dépôt**)

```
Questionnaire 1──* Section 1──* Question 1──* Option
Questionnaire *──1 Public ; Questionnaire 1──* Rendu (docx, pdf)
Question 0..1──1 ItemSUS ; Question *──0..1 Voie / Defaut / Scenario (PRD‑4, vocabulaire)
Reponse (papier, dépouillée hors dépôt) *──1 Question
```

| Entité | Attributs principaux | Règles |
|--------|----------------------|--------|
| **Questionnaire** | `code` PK (`eleve_jeu`, `formateur_jeu`, `technicien_firmware`, `exploitant`), titre, titre_court, public, lieu, version, date | Modèle JSON du skill `questionnaire-enquete-word`, dans `sources/` |
| **Public** | `code` PK (eleve, formateur, technicien, exploitant), libelle | Un questionnaire par public |
| **Section** | (`questionnaire`, rang) PK, titre (SECTION I…), partie (A simulation / B réel / —) | Numérotation automatique Word |
| **Question** | (`section`, rang) PK, texte, type (choix unique, choix multiple, échelle 1–5, ouverte, champ), multiple, lignes_reponse, unite | Aucun code ni numéro Qnn imprimé |
| **Option** | (`question`, rang) PK, libelle, autre (bool) | « Autre » en dernier ; lettres a), b)… |
| **ItemSUS** | rang (1–10), polarite (positive / négative), texte simplifié | Ordre et polarité du SUS d'origine conservés ; score calculé au dépouillement |
| **Rendu** | (`questionnaire`, format) PK, chemin (`.docx`, `.pdf`), nb_pages, empreinte | Généré par la chaîne du skill ; PDF exporté par Word |
| **Reponse** | (questionnaire, identifiant répondant, question) — papier | **Hors dépôt** : identifiant de jeu seulement, aucun nom ni numéro ; synthèse anonyme au Ch5 |

Les questions du firmware emploient le vocabulaire imposé du PRD‑4 (codes de voies, F1–F10, scénarios NORMAL…).

**Exigences non fonctionnelles**

| Code | Exigence |
|------|----------|
| NQ1 | Mise en forme du skill : options « a) ☐ » en tableaux sans bordure, aucune tabulation, Times New Roman, aucun fond de couleur, pied de page « Page X / Y », A4, marges 2 cm |
| NQ2 | Lisible et modifiable sur téléphone (Word mobile) comme sur papier |
| NQ3 | Langue simple, niveau APC, phrases courtes ; aucun jargon interne (firmware, matrice, CF‑DDF) dans les questionnaires élève et exploitant |
| NQ4 | Aucun nom réel, aucun numéro de téléphone, aucune réponse remplie dans le dépôt |
| NQ5 | Durée de remplissage ≤ 10 min (élève, exploitant), ≤ 20 min par partie (technicien) |

**Jalons** (en parallèle de JD1–JD5 ; le questionnaire élève sert à l'essai du parcours débutant)

| Jalon | Contenu | Sortie |
|-------|---------|--------|
| JQ1 | Questionnaire élève | US‑H7.1 |
| JQ2 | Questionnaires formateur et technicien (simulation, réel) | US‑H7.2, US‑H7.3 |
| JQ3 | Questionnaire exploitant, mode d'emploi | US‑H7.4, US‑H7.5 |

**Definition of Done — questionnaire (critères stricts)**
1. Source JSON dans `docs/relecture/questionnaires/sources/`, `.docx` et `.pdf` dans `docs/relecture/questionnaires/`,
   produits par la chaîne du skill (`3_construire.py --final`, `4_finaliser.ps1`) ; aucun fichier édité à la main.
2. `6_controle_final.py` affiche `TOUT OK` ; relecture visuelle de **chaque page** du PDF (`5_grille.py`) : aucune
   question coupée de ses options, lettres attachées aux cases, colonnes non serrées.
3. Nombre de pages dans la limite de sa US ; durée de remplissage chronométrée une fois par un relecteur.
4. Couverture : chaque CA de la US a au moins une question ; questionnaire technicien : les 11 scénarios et les
   5 défauts provoqués présents ; questionnaire élève : les 10 items SUS dans l'ordre d'origine.
5. Aucun nom, numéro ni secret dans le diff (NQ4) ; vocabulaire PRD‑4 dans le questionnaire technicien.
6. Ouverture du `.docx` vérifiée sur téléphone (adb) si un appareil est branché, sinon le dire explicitement.
7. Relu par l'encadreur avant la première distribution ; à défaut, version marquée « provisoire ».

**Definition of Done — PRD‑9** : US‑H7.1 à .3 Done ; US‑H7.4 et .5 Done ou reportées explicitement ; au moins une
distribution réelle (élèves) dépouillée et citée au Ch5, sinon le Ch5 le dit.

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

## Registre du grill — jeu de dépannage (G1–G15, 04/12/2026)

| # | Question | Décision |
|---|----------|----------|
| G1 | Rattachement au PRD (pas d'US) ? | Nouvelle **US‑H3 (S)**, EPIC H, liée à US‑H2 ; ne bloque pas `v1.0.0` |
| G2 | Public et niveau ? | Élèves APC Froid & climatisation, des bases au diagnostic |
| G3 | Source des données (règle de source unique) ? | `catalogue.json` généré depuis le C++ + contrôle de fraîcheur |
| G4 | Indices offerts au joueur ? | Mesures (10 grandeurs, ↑/=/↓), toucher, observation visuelle, courbes |
| G4b | Où vivent les indices terrain absents du C++ ? | `jeu_web/donnees/indices_terrain.json`, sourcés, à valider par l'encadreur, cités au rapport |
| G5 | Découpage des niveaux ? | N0 bases → N1–N10 un défaut → paires confusables → examen aléatoire + NORMAL |
| G6 | Déroulé d'une manche et notation ? | Enquête à budget d'indices, défaut + action, 1–3 étoiles, 2 pour débloquer |
| G7 | Matérialisation par `anatomy` ? | Une figure isométrique du circuit complet, animée selon le défaut, organes cliquables, zoom évaporateur |
| G8 | Origine des valeurs ? | Séries `scenario_*.csv` + instant tiré (graine affichée) — **bruit ajouté abandonné le 04/12/2026** (faux symptômes détectés par test) |
| G9 | Emplacement et ouverture ? | `jeu/` → `jeu/dist/index.html` autonome hors‑ligne, progression `localStorage` — **révisé le 04/12/2026 : aussi publié sur GitHub Pages** (workflow, sur demande de l'utilisateur) |
| G10 | Forme des explications ? | Fiche en 5 blocs par défaut, sur le modèle du brief F1/F6 |
| G11 | Écart brief / matrice C++ ? | La matrice C++ fait foi ; gradations seulement dans les textes et les valeurs ; écarts listés |
| G12 | F9 et F10 ? | Inclus, mécanique adaptée (U_SEC/I_CMP ; voie invalide à repérer d'abord) |
| G13 | Pile technique ? | TypeScript sans framework + esbuild ; tests `node --test` |
| G14 | Critères d'acceptation ? | Couverture/cohérence, usage réel, accessibilité, validation pédagogique (voir US‑H3) |
| G15 | Place dans le rapport ? | Section au Ch4 + annexe des fiches + essai élèves au Ch5 |
| G17 | Réécriture serveur (04/12/2026, demande de l'utilisateur) ? | **Python + SQLite** : Django 5.2, htmx, i18n Django, comptes et progression sauvegardée, hébergé sur PythonAnywhere (ancien site du compte sauvegardé puis remplacé) ; la version GitHub Pages reste en ligne comme **sauvegarde figée**, on n'évolue plus que la version Python. Révise G9 et G13 ; lève le hors‑scope « serveur, base de données, comptes » |
| G18 | Comptes (04/12/2026, demande de l'utilisateur) ? | **Adresse e‑mail obligatoire**, unique, vérifiée par lien (compte inactif avant) ; mot de passe oublié par e‑mail ; envoi Gmail SMTP comme electroschool (`EMAIL_*` dans le `.env` du serveur, mot de passe d'application saisi par l'utilisateur, jamais dans git) ; identifiants **UUID** (utilisateurs, manches, examens). Évaporateur : titre de vapeur à l'entrée (NORMAL 20 % vapeur / 80 % liquide) évaporé progressivement jusqu'au front, variable selon le défaut. Révise NJ7 |
| G19 | Stockage de la progression (05/12/2026, demande de l'utilisateur) ? | Ne pas charger le `localStorage` du navigateur : **accueil public** avec **catalogue des jeux** (`/`, un jeu aujourd'hui : `/jeux/capillaire/`) ; **inscription et connexion obligatoires avant de jouer** ; manches, examens et étoiles (« 3 / 51 étoiles ») uniquement en **SQLite**, rattachés au compte ; plus de joueur visiteur (champ supprimé, parties de visiteurs effacées à la migration) ; repère « aide vue » dans la session Django (en base). Révise G17 (progression du visiteur fusionnée) |
| G20 | Évaporateur et fluidité mobile (05/12/2026, demande de l'utilisateur) ? | La **zone liquide / vapeur du serpentin** (trait épais à l'entrée côté capillaire, de plus en plus fin vers l'aspiration, front d'évaporation, vapeur sèche surchauffée en pointillés ambre) et le **givre de l'évaporateur** (ex. F1 : givre au début seulement) sont **toujours dessinés**, à tous les niveaux (N0–N10, paires, examen) ; teintes au toucher, givre du filtre et de l'aspiration, ventilateurs restent des indices. Animation de la figure par une horloge unique (~12 pas/s), en pause pendant le geste, hors écran ou onglet caché ; figure sur son propre calque ; **gouverneur** de cadence (sonde après 2 s de chauffe, figure fixe après 2 mesures sous 40 images/s) et bouton Animer / Arrêter (WCAG 2.2.2). Mesuré sur Infinix X6525D |
| G21 | Ancienne version statique (05/12/2026, demande de l'utilisateur) ? | **Supprimée** : dossier `jeu/` (TypeScript, esbuild, tests `node --test`) et publication **GitHub Pages** (workflow `jeu-pages.yml`, site désactivé). Les données, l'extracteur, ses tests, la figure et le kit `anatomy` sont déplacés dans `jeu_web/` (`donnees/`, `outils/`, `vendor/`). Révise G9, G13 et G17 ; les critères de PRD‑8 propres au fichier unique (`jeu/dist/index.html`, `node --test`, `localStorage`) sont remplacés par ceux de la version Python |
| G22 | N0 apprend-il Tsat, SH et SC (05/12/2026, parcours UX, demande de l'utilisateur) ? | Non : les grandeurs arrivaient calculées, sans T_ASP ni T_LIQ, et 3 étoiles s'obtenaient sans ouvrir d'indice. **N0 devient un atelier** : aucun coût d'indice, ni chronomètre, ni graine affichés ; relevés bruts de la série tirée (`P_BP`, `P_HP`, `T_ASP`, `T_LIQ`) ; table R404A réduite (rosée côté BP, bulle côté HP, pression relative) **générée depuis `tables_fluides.h`** ; l'élève **saisit** Tsat évaporation, Tsat condensation, SH = T_ASP − Tsat évap et SC = Tsat cond − T_LIQ, puis conclut (défaut + action). Le jeu **évalue la compétence** : aucune formule ni valeur calculée n'est affichée avant la réponse (elles le sont dans la correction). Valeurs attendues = grandeurs du firmware dans la série ; tolérances dans `regles_jeu.json` ; SH/SC acceptés aussi s'ils sont cohérents avec la Tsat saisie. Étoiles = calculs justes (4 → 3, 3 → 2, 1–2 → 1, 0 → 0 ; au plus 1 si le défaut est faux). Le résultat corrige chaque calcul pas à pas ; la fiche NORMAL explique Tsat, SH et SC. Les autres niveaux ne changent pas |
| G23 | N0 trop loin du terrain (05/12/2026, demande de l'utilisateur) ? | Sur le terrain, **mesurer, toucher et regarder** sont les compétences de base ; l'interpolation d'une table en pression absolue ne se fait pas. **L'atelier N0 devient une tournée de technicien** : 1) **appli P/T** sur le modèle des applis de fabricant (aucun nom ni visuel repris) : l'élève choisit le fluide parmi ceux de `tables_fluides.h`, saisit la pression **relative** lue au manifold et bascule **rosée / bulle** ; la Tsat est calculée côté serveur depuis la table du firmware, même interpolation que `thermo.cpp` (pas de modèle en JavaScript) ; chaque consultation est enregistrée ; une Tsat n'est juste que si l'élève a consulté le bon fluide au bon point (rosée à la pression BP, bulle à la pression HP) — le glissement du R404A (≈ 0,5 °C) passerait sinon inaperçu ; 2) **mesurer, toucher et regarder par les onglets habituels du jeu** (Mesures, Toucher, Regarder), gratuits : en N0 l'onglet Mesures donne les **relevés bruts** (manifold P_BP, P_HP en bar relatif ; pinces T_ASP, T_LIQ), jamais les grandeurs calculées ; une Tsat n'est juste que si la pression a été mesurée, SH / SC que si T_ASP / T_LIQ l'ont été ; toucher et regarder sont notés : la figure n'est plus révélée d'emblée (teintes au toucher, ventilateurs, givre du filtre et de l'aspiration se découvrent en touchant / regardant, comme en N1–N10 ; zone liquide / vapeur et givre de l'évaporateur toujours dessinés, G20) ; l'élève reporte sur sa fiche de relevé ce qu'il a senti (refoulement / compresseur, condenseur, filtre, aspiration) et vu (givre de l'évaporateur, ventilateurs) ; un relevé n'est juste que si l'organe a réellement été touché ou regardé et si la valeur reportée est celle de la figure ; 3) SH et SC saisis comme en G22, aucune formule avant la réponse. Note sur 6 compétences (4 calculs + toucher + regarder) : 6 → 3 ★, 4–5 → 2, 1–3 → 1, 0 → 0, au plus 1 si le cycle est mal jugé. Tolérances et tournée dans `regles_jeu.json`. Révise G22 (table absolue retirée, figure révélée retirée) |
| G24 | N1 apprend-il à diagnostiquer F1 sur le terrain (05/12/2026, demande de l'utilisateur : « niveaux liés aux compétences avec mesures, toucher, regarder ») ? | **N1 devient une tournée sur panne**, sur le modèle de N0 (G23) : onglets Mesures, Toucher, Regarder gratuits, relevés bruts (`P_BP`, `P_HP`, `T_ASP`, `T_LIQ`) plus la **pince ampèremétrique** sur le compresseur (`I_CMP` en A), appli P/T, relevé de tournée, 4 calculs ; aucun coût, chronomètre ni graine affichés, aucune tendance ni grandeur calculée avant la réponse. Nouvelle compétence **comparer au sain** : une **fiche de mise en service** de l'armoire donne les valeurs saines (moyennes de la référence saine des séries pour Tsat évap, Tsat cond, SH, SC ; courant nominal `courant_nominal_a` du firmware) et l'écart toléré (max(k·σ, plancher) du firmware) ; l'élève coche ↑ / = / ↓ pour Tsat évap, Tsat cond, SH, SC et I_CMP ; attendu = codage du moteur (`coderSymptome`) sur la série ; juste si les 5 sont justes et les voies nécessaires mesurées. Puis défaut (tous les cas proposés) et action. Note sur 7 compétences : 7 → 3 ★, 5–6 → 2, 1–4 → 1, 0 → 0, au plus 1 si le défaut ou l'action est faux. Niveaux en tournée et grandeurs à comparer dans `regles_jeu.json` (`atelier.niveaux_tournee`, `atelier.comparer`). La correction explique chaque calcul selon la tendance (SH élevé : le liquide a fini de bouillir tôt ; SC faible : plus de réserve de liquide). N2–N10, paires et examen inchangés |
| G25 | Tournée sur N2–N10 (05/12/2026, demande de l'utilisateur : « même modèle de tournée à N2–N10, avec les gestes propres à chaque défaut ») ? | **N1–N10 sont tous des tournées sur panne** (G24 généralisée), N0 inchangé. **Trousse commune**, gratuite : manifold (`P_BP`, `P_HP`), pinces thermométriques (`T_ASP`, `T_LIQ`, `T_REF` au refoulement), thermomètres (`T_ACO` air d'entrée du condenseur, `T_AMB` enceinte), pinces ampèremétriques (`I_CMP`, `I_VEV`), multimètre (`U_SEC`). **Gestes propres au niveau** (`regles_jeu.json`, `atelier.comparer` et `atelier.gestes_niveau`) : grandeurs à comparer à la mise en service — N1 et N2 : Tsat évap, Tsat cond, SH, SC, I_CMP ; N3 : Tsat évap, Tsat cond, approche condenseur (Tsat cond − T_ACO), écart refoulement (T_REF − Tsat cond), I_CMP, et regarder le condenseur (propre / encrassé) ; N4 et N5 : Tsat évap, SH, I_VEV, T_AMB (l'I_VEV tranche F4 / F5) ; N6 : Tsat évap, SH, SC, I_CMP, et toucher le capillaire ; N7 : Tsat évap, Tsat cond, SC, écart refoulement, I_CMP ; N8 : Tsat évap, SH, T_AMB, et regarder la porte (plaquée / mal fermée) ; N9 : U_SEC, I_CMP ; N10 : Tsat évap, Tsat cond, SH, SC. Choix « ✕ voie invalide » en plus de ↑ / = / ↓ ; un calcul dont une voie est invalide attend la réponse « invalide », sans consultation de l'appli ; en F10 (US‑H3.6 CA2), ne pas avoir relevé la voie invalide coûte toutes les étoiles. Attendus : codage du moteur sur la série (jamais la matrice recopiée), états de la figure. Barème de G24 (7 compétences). Révise G24 (liste `comparer` par niveau). Paires et examen inchangés |
| G26 | Tournée : instruments du technicien ou CF‑DDF ? Titres qui donnent le défaut (05/12/2026, demande de l'utilisateur : « les défauts sur le terrain ne concernent pas CF‑DDF mais le circuit frigorigène ») ? | **Les instruments de la tournée mesurent le circuit**, jamais les transmetteurs du CF‑DDF : en F10 le circuit est sain (`scenario.cpp` : aucune dérive, seul le transmetteur BP devient invalide ; série F10 identique à la série NORMAL hors `P_BP`), le manifold lit donc la pression de la série NORMAL au même instant et calculs et comparaisons portent sur ce circuit sain. **Nouvel instrument de la trousse N1–N10 : l'écran du CF‑DDF** (voies muettes : « toutes les voies répondent » ou « transmetteur BP (P_BP) : invalide ») ; en F10, ne pas l'avoir consulté coûte toutes les étoiles (US‑H3.6 CA2). Retirés : choix « ✕ voie invalide » et réponse « invalide » aux calculs (G25). **Titres** : pendant une manche de N1–N10, « Nk · Panne à identifier » ; sur la carte, « Panne n° k » tant que le niveau n'a pas d'étoile, le défaut seulement ensuite ; résultat et fiche nomment le défaut. Paires (le titre annonce les deux défauts confusables) et examen inchangés. Révise G25 |
| G27 | S'inspirer de FrigoBase (Kotza) (05/12/2026, demande de l'utilisateur : « peut‑on s'inspirer de ses fonctionnalités et scénarios ? », puis « enregistre ses goals dans AGENTS.md puis transforme en PRD ») ? | **Fonctionnalités oui, contenu non** : démo FrigoBase 4.6 installée en local (hors dépôt) et analysée par ses noms de fichiers ; ses textes sont chiffrés et ne sont pas décodés. Objectifs retenus (GOALS §1 P1‑bis, PRD‑8.8) : **intervention après le diagnostic** (S, US‑H3.11, gestes lus dans `actions_depannage`), **trois difficultés par panne** (C, US‑H3.12), **instruments réalistes** (C, US‑H3.13), **suivi par le formateur** (C, US‑H3.14, à trancher avec l'encadreur, sans classement entre élèves). Non retenu : fluides et détendeur de FrigoBase. Prérequis relevé : l'extracteur coupe l'action F1 sur la virgule entre parenthèses. FrigoBase cité au Ch2 comme outil pédagogique comparable |
| G28 | Livrer US‑H3.11 et US‑H3.12 en TDD (06/12/2026, objectif de l'utilisateur : « TDD pour chaque User Story backend ») ? | **Fait côté serveur** : l'extracteur ne coupe plus une action entre parenthèses (F1 : « Rechercher la fuite (detecteur, eau savonneuse) », le firmware garde son découpage) ; procédure = gestes du catalogue **référencés par rang** + gestes rédigés de `jeu_web/donnees/interventions.json` (F1, F6, F7 : raccorder le manifold, récupérer le fluide ; F3, F4, F5, F7, F9 : consigner, déconsigner ; F7 : vide puis recharge à la masse ; F10 : écran du CF‑DDF d'abord, circuit jamais ouvert — ordre « à valider par l'encadreur ») ; tables `Intervention` / `GesteJoue` ; ordre strict, 1 erreur = 1 étoile ; remise en service sur la série NORMAL ; difficultés dans `regles_jeu.json` (`intervention`, `difficultes`). US‑H3.9 : registre `jeu_web/donnees/indices_terrain.json` (source et relecture par cas et famille) et bandeau du pied de page affiché seulement tant qu'un contenu n'est pas relu. US‑H3.14 non codée (attend l'encadreur) |
| G29 | Instruments réalistes : quelle vue, quelle échelle (06/12/2026, objectif de l'utilisateur : « point 3, US‑H3.13 ») ? | **Livré côté serveur, en TDD** : en tournée (N0–N10), chaque relevé s'accompagne d'un instrument générique sans marque, **dessiné de face** (un cadran isométrique devient une ellipse illisible à 360 px) aux tons du kit `anatomy`, dans les deux thèmes : manomètres BP (lunette bleue) et HP (rouge) en bar relatif, aiguille calculée côté serveur, double échelle de température « à titre indicatif » prise aux points exacts de la table du firmware (rosée côté BP, bulle côté HP ; chiffres espacés d'au moins 14°, chaque repère garde son trait) ; pinces thermométrique et ampèremétrique, thermomètre, multimètre à afficheur portant le texte exact du relevé. Réglages dans `regles_jeu.json` (`instruments`). L'écran du CF‑DDF reste un texte |
| G30 | Ordre des indices et courbes (07/12/2026, demande de l'utilisateur : « enlever courbes », « classer regarder, toucher et mesures dans cet ordre pour simuler le terrain ») ? | **Regarder → Toucher → Mesures** partout (onglets, onglet ouvert par défaut, relevé de tournée « À l'œil » avant « Au toucher », aide, consignes) : sur une armoire à capillaire la charge est faible, chaque raccordement du manifold perd du fluide et peut faire entrer de l'humidité, on le raccorde en dernier. **Courbes retirées** (aucun enregistreur dans la trousse du technicien) ; une courbe ouverte avant le retrait reste comptée mais n'est plus affichée. Revue des paires et de l'examen : en paire, la réponse se prend entre les **deux** défauts annoncés (boutons) ; à 2 étoiles, le résultat dit ce qui manque pour la 3e (points ou temps) ; le bilan d'examen liste les **pannes ratées à revoir** avec « Rejouer Nk ». La comparaison à la mise en service se coche aussi d'un appui (boutons). Révise G4 et US‑H3.3 CA1 |
| G31 | Étendre le jeu au niveau des logiciels Kotza (07/12/2026, demande de l'utilisateur : « parcourir toutes les apps Kotza, faire un état de l'art, identifier les limites et proposer des fonctionnalités », puis « oui pour tout ») ? | Démos testées : FrigoBase 4.6 et FrigoDep (RefRepair 4.5) jouées ; FrigoDiag (RefriDiag 3.5) bloqué sous Windows 10 ; FrigoLec corrompu sur le site depuis 2006 ; rapport LaTeX `jeu_web/etat_de_l_art/`. Toutes les propositions P‑01 à P‑31 deviennent GOALS (§1 P1‑bis) et **PRD‑8.9** : US‑H3.15 à .31 et US‑H4.1 à .6, jalons JJ9 à JJ13. **Moteur de jeu (Godot) non retenu** : Django + htmx + SVG (NJ11). **Fluidité = priorité absolue** (US‑H3.32, NJ14). US‑H3.14 attend toujours l'encadreur |
| G32 | Autres installations et fluides (07/12/2026, demande de l'utilisateur : « P‑23 et P‑24 seront d'autres jeux du catalogue ; finissons d'abord complètement la chambre froide négative ; plus tard congélateur / réfrigérateur à capillaire, détendeur thermostatique à égalisation externe, interne, choix des gaz comme CO₂ ou par catégorie HFC ») ? | **Jeu actuel d'abord**, jusqu'à US‑H3 Done (PRD‑8.7) ; puis **jeux distincts** du catalogue, chacun avec ses séries et son PRD : réfrigérateur / congélateur à capillaire, détendeur thermostatique (égalisation interne, externe), climatiseur split, chambre froide positive, choix du fluide par catégorie (HFC, HFO, HC, CO₂). Révise le hors‑scope §3 (exclus du jeu actuel, permis comme jeux futurs) et G31 |
| G33 | Temps virtuel et ligne liquide (08/12/2026, réponses de l'utilisateur : « durées provisoires », puis « annule et fais le choix recommandé » pour US‑H3.25) ? | **US‑H3.24 livrée** : dans les paires et l'examen, le temps virtuel remplace les points (P‑25, état de l'art Kotza). Regarder 1 min, toucher 2 min, pince (température, courant, tension) 3 min par voie, première pression 10 min (raccorder et purger le manifold, coûteux comme en G30) puis 1 min par pression ; une voie déjà relevée ne coûte rien. Budget 60 min ; 2 étoiles à 35 min au plus, 3 étoiles à 20 min au plus et dans le temps réel cible. Durées dans `regles_jeu.json` (`temps_virtuel`), **estimation provisoire à valider par l'encadreur**. Les tournées N0–N10 restent gratuites. **US‑H3.25 reportée** jusqu'à une évolution du modèle de `simulation/` (température avant et après le filtre) |
| G34 | Écran du boîtier et diagramme P‑h (08/12/2026, réponses de l'utilisateur) ? | **US‑H4.4** s'appelle « **Écran de surveillance** » à l'écran (règle d'UX : aucun terme interne comme « CF‑DDF ») ; il montre l'écran OLED du boîtier (T ambiance, HP / BP, état, code défaut, voie invalide) et fait lire ce qu'il affiche. **US‑H3.29** : les enthalpies viennent d'une **table R404A générée par CoolProp** par un outil de `jeu_web/outils/` (comme le diagramme du rapport), contrôlée par `--verifier` ; le diagramme reste tracé côté serveur, le firmware n'est pas modifié, aucun modèle en JavaScript |
| G35 | Jeu sur les fluides, les huiles et le moteur (08/12/2026, demande de l'utilisateur : « un jeu ou simulation avec anatomy sur les catégories de fluide HFC etc. et leurs spécificités, comment les utiliser sur le terrain, la notion de moteur et de CV et leur implication sur le terrain », avec la page 59 de `livre.pdf`) ? | **Nouveau jeu distinct US‑H5** (GOALS §1 P1‑bis, **PRD‑8.10**) : catégories et types de fluides, glissement, huile selon le fluide, gestes de charge, rétrofit et vidange d'huile, moteur du compresseur (CV, W, courant, bornes C/R/S, plage LBP / MBP / HBP) et remplacement ; figures `anatomy` ; propriétés générées par CoolProp hors ligne, catégories et huiles sourcées (`livre.pdf` p. 59), noms commerciaux exclus. Il prend la place du « choix du fluide par catégorie » de G32. Ordre de codage : après la fin du jeu actuel (G32), sauf décision contraire de l'utilisateur |
| G36 | Contenu du jeu « Électricité du groupe » (US‑H4.5, 08/12/2026 ; choix recommandé pris pendant la boucle « continu », à confirmer par l'utilisateur) ? | **Jeu distinct** `/jeux/electricite/`, 8 questions, sur le modèle de l'Écran de surveillance (US‑H4.4) : lire le **multimètre** (`U_SEC`) et les **pinces** (`I_CMP`, `I_VEV`) d'une série à un instant tiré et les comparer à la mise en service (codage du moteur, `coderSymptome`) ; dire si le **boîtier coupe le compresseur** (seuils `ParametresSurete` **extraits du firmware** par `extraire_catalogue.py` : HP 26 bar, I 8 A, U 180 V ; coupure sur ces 3 conditions seulement, US‑C1) ; **protections du schéma de puissance** (`livre.pdf` p. 4‑5 : disjoncteur courbe D, contacteur commandé par le relais, différentiel 30 mA, filtre RC ; délai avant redémarrage = anti‑court‑cycle du firmware) dans `jeu_web/donnees/electricite.json`, sourcé, « à valider par l'encadreur ». Le `livre.pdf` du dépôt est un dossier technique de 5 pages sans plaque signalétique : **plaque, CV et bornes C/R/S passent dans US‑H5.6** |
| G37 | Que couvre « Montage de l'armoire » (US‑H4.6, 08/12/2026 ; choix recommandé pris pendant la boucle « continu », à confirmer par l'utilisateur) ? | **Pose du boîtier de surveillance sur une armoire en service**, jouée comme la Mise en service (US‑H4.3, moteur d'intervention, ordre strict, 1 erreur = 1 étoile) : consigner, fixer le boîtier hors du flux chaud du condenseur, poser les capteurs (transmetteurs sur les Schrader existantes sans brasure, sondes à la pâte thermique, collier et Armaflex), câbler le relais en série sur la bobine du contacteur (basse tension séparée du 230 V), faire valider le câblage par l'encadreur, remettre sous tension, vérifier la sécurité positive (boîtier débranché = compresseur autorisé), lancer l'apprentissage de la référence saine. Contenu tiré de GOALS §2 (Installation, Sûreté), PRD‑7 (DoD Sûreté) et US‑B1, dans `jeu_web/donnees/montage.json` + `montage_en.json`, « à valider par l'encadreur ». L'assemblage du circuit frigorifique n'est pas traité (aucune source) |
| G38 | Mise en scène (US‑H3.28, 08/12/2026 ; choix recommandé pris pendant la boucle « continu », à confirmer par l'utilisateur) ? | **Version légère seulement**, au nom de NJ14 (fluidité d'abord) : la figure **désigne les organes déjà touchés (rond plein) ou regardés (anneau)**, repères fixes sans animation, légende FR / EN. Mains, ruban du sens de l'air, pince posée, loupes sur les vannes et oscillation d'affichage **non faits** : à reprendre seulement sur demande de l'utilisateur, avec une mesure de fluidité (US‑H3.32) |
| G39 | Catalogue, quiz et vignettes (08/12/2026, demande de l'utilisateur : « les quiz ne sont pas des jeux ; améliorer la vignette du jeu capillaire avec un bon SVG ; regrouper les quiz avec une vignette commune ; créer le jeu du détendeur thermostatique à égalisation externe après celui des huiles ; au total 4 jeux au catalogue en incluant les quiz ») ? | **4 entrées** : Enquêtes au capillaire, **Quiz du technicien** (page `/quiz/` qui regroupe P/T éclair, Mise en service, Écran de surveillance, Électricité du groupe, Pose du boîtier), Fluides, huiles et moteurs (US‑H5), **Détendeur thermostatique à égalisation externe** (nouveau jeu **US‑H6**, PRD‑8.11, après US‑H5). Vignettes **SVG `anatomy`** statiques, deux thèmes, générées par `outils/vignettes.mjs` (`--verifier`) ; capture d'écran de la carte retirée. Jeu non livré : « En préparation », sans lien. Révise G32 (le détendeur thermostatique devient le jeu n° 4) |
| G40 | Données du jeu des fluides (US‑H5.1, 09/12/2026, choix pris pendant la boucle « continu », à confirmer par l'utilisateur) ? | **13 fluides** calculés par CoolProp (`outils/extraire_fluides.py`, `--verifier`) : R12, R22, R134a, R404A, R407C, R410A, R507A, R32, R1234yf, R1234ze(E), R290, R600a, R744. R502 et R448A **écartés** (absents de CoolProp). Type **« quasi‑azéotrope »** ajouté pour le R410A (série 400, glissement 0,08 °C à 1,013 bar). CO₂ : pas de température d'ébullition à 1,013 bar (il sublime, point triple 5,2 bar) ni de bulle à 40 °C (au‑dessus du point critique, 31 °C). Huiles, statut, sécurité et PRP dans `fluides_huiles.json`, sourcés (livre photographié p. 59, ASHRAE 34, Montréal, Kigali, GIEC AR4), « à relire par l'encadreur » |
| G41 | Simulation `anatomy` du choix de l'huile et du compresseur (09/12/2026, demande de l'utilisateur : « la simulation avec anatomy skill ? choisir l'huile, moteur compresseur et CV compresseur et conséquence sur dimensionnement du circuit ») ? | **Nouvelle US‑H5.9, jalon JF5, codée en premier** : banc de sélection interactif (figure `anatomy` du circuit de l'armoire). L'élève choisit fluide, huile, compresseur (CV, plage) ; le point de fonctionnement (BP, HP, Tsat, puissance frigorifique, courant, temps de marche, retour d'huile) vient d'un tableau **généré par CoolProp hors ligne** (modèle de compresseur à cylindrée, évaporateur et condenseur à UA fixes), jamais calculé par la page. Données d'armoire et rendements estimés, sourcés, « à valider par l'encadreur ». Les questions de JF2 restent ; JF3 (bornes C / R / S, plaque) suit |
| G42 | Figures des jeux de simulation (09/12/2026, demande de l'utilisateur : « la coupe complète est nécessaire ; critique et améliore l'UX / UI de chacun des nouveaux jeux ; c'est mieux que chaque quiz ait une figure anatomy pour ne pas être un simple quiz ») ? | **Chaque question des jeux Fluides, huiles et moteurs s'appuie sur une figure `anatomy`** générée par un outil de `jeu_web/outils/` (`--verifier`), statique par thème, avec un calque vivant placé par le serveur (comme le banc, US‑H5.9) et **jamais la réponse avant le choix** : **compresseur hermétique en coupe complète** (carter ouvert, stator et bobinages, rotor, vilebrequin, piston, huile du carter, boîte à bornes ouverte C / R / S, relais, condensateur, protecteur, plaque) pour le moteur (US‑H5.6 CA2, plaque en CV, bobinages, bornes touchables avec une loupe) et pour les questions d'huile ; **bouteille de fluide** (étiquette du numéro ASHRAE, robinets liquide / vapeur) pour famille, type, statut et sécurité ; **tube d'évaporateur avec deux thermomètres** pour le glissement (valeurs montrées après la réponse). Critique UX / UI des trois jeux (fluides, banc, moteur) avec le skill `design-taste-frontend`, au téléphone et au bureau, deux thèmes. Fluidité d'abord (NJ14) : figure mise en cache, calque léger |
| G43 | Types de compresseurs (09/12/2026, demande de l'utilisateur : « il y a les types de compresseurs à intégrer dans anatomy : à rotation, à piston, à vis, hermétique, semi‑ouvert (semi‑hermétique), ouvert ») ? | **Nouvelle US‑H5.10 (S), jalon JF3** : reconnaître un compresseur par **deux critères indépendants**, la **technologie de compression** (piston alternatif, rotatif à piston roulant, **scroll (spirales)**, ajouté le 09/12/2026 à la demande de l'utilisateur, vis) et l'**enveloppe** (hermétique soudé, semi‑hermétique boulonné et réparable, ouvert entraîné par courroie ou accouplement avec garniture d'étanchéité d'arbre). Une figure `anatomy` en coupe par type, statique par thème, même calque vivant que G42 (repère de l'organe interrogé, jamais la réponse avant le choix) ; la coupe hermétique à piston de G42 est réutilisée. Questions générées : technologie, enveloppe, organe qui les distingue (soupapes, palette, spirales fixe et orbitale, rotors mâle / femelle, culasse boulonnée, garniture d'arbre), application usuelle (petite armoire, climatiseur, chambre froide, grosse installation) et conséquence de terrain (réparable ou non, fuite à la garniture, moteur refroidi par les gaz aspirés). Contenu sourcé, « à valider par l'encadreur », aucune marque (NJ16). Après la fin de G42 |
| G44 | Ouvrir les jeux du catalogue au fil de la progression (09/12/2026, demande de l'utilisateur : « vu que les jeux du catalogue dépendent les uns des autres, activer par défaut le jeu capillaire et débloquer les autres au fur et à mesure, ex. après la panne 10 déverrouillée, accès au jeu quiz ») ? | **Enquêtes au capillaire ouvert d'emblée** ; **Quiz du technicien** s'ouvre quand **N10** est débloqué ; **Fluides, huiles et moteurs** quand **EX** (examen) est débloqué, c'est‑à‑dire les paires réussies ; le Détendeur reste « En préparation ». Seuils dans `regles_jeu.json` (`catalogue`), jamais dans le code ; règle de déblocage des niveaux inchangée (2 étoiles). Au catalogue, un jeu fermé garde sa vignette, grisée, avec un cadenas **et** le texte de la condition (jamais la couleur seule) ; ses adresses renvoient vers le catalogue. Les comptes de l'équipe (formateur, administrateur) voient tout. Les outils de révision de la carte (questions éclair, tableau, recherche, fiches) restent dans le jeu capillaire. Carte allégée le même jour (critique `design-taste-frontend`) : une seule action principale en tête, révision sous les niveaux, tuiles fermées réduites à « Verrouillé », figure masquée au téléphone |
| G45 | Premier testeur perdu et Chrome figé ; questionnaires d'avis (11/12/2026, demande de l'utilisateur) ? | **Parcours débutant** d'abord (gel corrigé, accueil « Jouer », carte à une action, tournée N0 une étape par écran avec le constat dans la carte de l'organe ; N1–N10 ensuite), audité avec `design-taste-frontend`. **Quatre questionnaires** Word + PDF dans `docs/relecture/questionnaires/` : élève (jeu), formateur (jeu), encadreur / technicien (firmware : simulation velxio.dev puis essai réel), exploitant. Pas de formulaire en ligne. PRD : **PRD‑8.12** (US‑H3.33 à .37) et **PRD‑9** (US‑H7.1 à .5). Le jeu passe ici devant les US **M** de `v1.0.0` à la demande explicite de l'utilisateur |
| G16 | Langue du jeu ? | **Bilingue FR/EN (04/12/2026, sur demande de l'utilisateur)** : français par défaut ; le catalogue anglais porte l'empreinte du français du firmware et échoue au test si celui-ci change ; traductions « à valider par l'encadreur » |

## Points à vérifier sur site

- Confirmer le capillaire, la présence de vannes Schrader HP/BP, le câblage de la minuterie de dégivrage.
- Relever les prix réels d'achat.
- Vérifier l'existence d'un dataset public de réfrigération compatible (état de l'art).
- Identifier la sonde d'origine de l'armoire à l'ohmmètre (à 25 °C : ≈ 10 kΩ CTN, ≈ 1 kΩ CTP, ≈ 110 Ω PT100) avant toute réutilisation.
- Pince SCT-013 débranchée d'une plaque câblée : lue 0 A (point milieu présent), non détectée comme F10 ; solution à arrêter avec l'encadreur.
