# Dossier de relecture de l'encadreur — jeu de dépannage

Document **généré** par `jeu_web/outils/dossier_relecture.py` depuis `jeu_web/donnees/` : ne pas le modifier à la
main. Cocher chaque contenu relu, noter la correction en marge, puis passer `valide_encadreur` à `true` (avec la
date) dans le fichier indiqué et régénérer. Tant qu'un contenu n'est pas relu, le jeu affiche le bandeau
« Contenu pédagogique en cours de validation ».

Relu par : ____________________   Date : ____ / ____ / ________   Signature : ____________________

## 1. Fiches d'explication (`fiches.json`, à relire)

Source : Brief F1/F6 du 04/12/2026, catalogue et matrice du firmware (catalogue.json) ; à relire par l'encadreur (US-H3.9)

### NORMAL

- [ ] **Ce qui se passe** : Le compresseur aspire la vapeur de l'évaporateur et la refoule chaude au condenseur, où elle se condense ; le capillaire fait chuter la pression et le liquide bout dans l'évaporateur. On juge ce cycle avec trois grandeurs. La température de saturation (Tsat) se lit dans la table du fluide à partir de la pression absolue (pression du manomètre + 1,013 bar) : côté BP au point de rosée (Tsat évaporation), côté HP au point de bulle (Tsat condensation). La surchauffe SH = T_ASP − Tsat évaporation dit si tout le liquide a bouilli avant la sortie de l'évaporateur : quelques °C, c'est sain. Le sous-refroidissement SC = Tsat condensation − T_LIQ dit s'il reste une réserve de liquide au bas du condenseur : quelques °C, c'est sain.
- [ ] **Face à F8** : Une enceinte qui remonte un peu après une ouverture de porte n'est pas une panne. Si toutes les grandeurs restent dans leur bande (=), ne concluez rien.
- [ ] **Idée reçue** : « Un évaporateur légèrement givré est toujours un défaut. » → Faux : un voile de givre est normal en froid négatif. C'est une prise en glace qui bloque les ailettes qui signale un défaut (F4, F5).

### F1

- [ ] **Ce qui se passe** : Il manque du fluide. Le peu de liquide qui arrive au capillaire bout dès l'entrée de l'évaporateur (givre au début seulement) ; le reste du serpentin ne voit que de la vapeur sèche qui se réchauffe, d'où une surchauffe très élevée. Le compresseur a peu de masse à comprimer : HP basse, courant faible, condenseur et filtre tièdes.
- [ ] **Face à F6** : Touchez le filtre et la sortie du condenseur : tièdes partout en F1, filtre très froid ou givré en F6. Le sous-refroidissement tranche : SC bas en F1 (pas de réserve de liquide), SC élevé en F6. Cherchez les traces d'huile aux brasures.
- [ ] **Idée reçue** : « Le filtre est tiède parce que le liquide est fortement sous-refroidi. » → Faux, c'est l'inverse : SC est très faible en F1. Le filtre est tiède parce que presque aucun fluide chaud n'y circule, et le peu qui passe est un mélange de liquide et de bulles.

### F2

- [ ] **Ce qui se passe** : Trop de fluide : le condenseur se remplit de liquide, la HP et le sous-refroidissement montent. L'évaporateur est noyé jusqu'à la sortie : la surchauffe chute et l'aspiration peut givrer jusqu'au compresseur (risque de coup de liquide).
- [ ] **Face à F3** : Les deux font monter la HP. En F2 la surchauffe baisse et SC monte ; en F3 c'est l'approche condenseur qui monte (l'air ne refroidit plus le condenseur) et le refoulement chauffe.
- [ ] **Idée reçue** : « Une aspiration givrée prouve que le système produit beaucoup de froid. » → Faux : du givre jusqu'au compresseur signale du liquide qui revient à l'aspiration (surchauffe trop basse), dangereux pour le compresseur.

### F3

- [ ] **Ce qui se passe** : Le condenseur n'évacue plus assez de chaleur (encrassé, ventilateur arrêté, air chaud recyclé). La température de condensation monte au-dessus de l'air : approche condenseur, HP, courant et refoulement augmentent.
- [ ] **Face à F2** : Regardez le condenseur et son ventilateur. Une approche condenseur élevée pointe F3 ; un SC élevé avec une surchauffe basse pointe F2.
- [ ] **Idée reçue** : « Si la HP monte, il faut retirer du fluide. » → Faux : d'abord nettoyer le condenseur et vérifier son ventilateur. Retirer du fluide sur un condenseur encrassé crée un manque de fluide.

### F4

- [ ] **Ce qui se passe** : La glace bouche les ailettes de l'évaporateur : l'air ne passe plus, l'échange chute. La BP et la surchauffe baissent, l'enceinte remonte en température. Le ventilateur, lui, tourne.
- [ ] **Face à F5** : Les symptômes sont presque les mêmes. Le courant du ventilateur évaporateur tranche : normal en F4, nul ou anormal en F5. Contrôlez aussi la résistance de dégivrage.
- [ ] **Idée reçue** : « Un évaporateur pris en glace a trop de froid, il faut monter le thermostat. » → Faux : la glace isole l'évaporateur. Il faut un dégivrage et contrôler la résistance et la minuterie de dégivrage.

### F5

- [ ] **Ce qui se passe** : Le ventilateur évaporateur ne brasse plus l'air : l'évaporateur reçoit peu de chaleur, la BP et la surchauffe baissent et il prend en glace. L'enceinte remonte faute de circulation d'air.
- [ ] **Face à F4** : Écoutez et regardez le ventilateur, mesurez son courant (I_VEV) : il chute en F5 et reste normal en F4.
- [ ] **Idée reçue** : « Si l'évaporateur est glacé, la panne vient forcément du dégivrage. » → Pas forcément : un ventilateur à l'arrêt produit la même prise en glace. Vérifiez I_VEV avant de toucher au dégivrage.

### F6

- [ ] **Ce qui se passe** : Des impuretés, de l'huile altérée ou un bouchon d'humidité freinent le passage au filtre ou au capillaire. Le compresseur continue de refouler, le liquide s'accumule au condenseur (SC élevé). La détente commence à l'obstacle : le filtre devient très froid ou givré. L'évaporateur est sous-alimenté : BP très basse, surchauffe élevée.
- [ ] **Face à F1** : Filtre très froid ou givré et SC élevé : bouchon. Filtre et condenseur tièdes, SC bas, traces d'huile : fuite.
- [ ] **Idée reçue** : « BP basse et surchauffe élevée veulent toujours dire manque de fluide. » → Faux : un capillaire ou un filtre bouché donne aussi ces deux symptômes. Le sous-refroidissement et le toucher du filtre font la différence.

### F7

- [ ] **Ce qui se passe** : Le compresseur pompe mal (clapets usés, usure) : il ne crée plus l'écart de pression. La BP reste haute, la HP basse, le débit et le courant baissent, le froid ne se fait plus.
- [ ] **Face à F1** : Les deux ont une HP basse et un courant faible. En F7 la BP est haute (le compresseur n'aspire pas) ; en F1 la BP est basse.
- [ ] **Idée reçue** : « Un compresseur qui tourne et chauffe fonctionne. » → Faux : il peut tourner sans comprimer. Le taux de compression (HP/BP) et le courant le révèlent.

### F8

- [ ] **Ce qui se passe** : Porte mal fermée, joint abîmé ou isolation dégradée : l'air chaud et humide entre. L'enceinte remonte, l'évaporateur reçoit plus de chaleur (BP et surchauffe montent) et givre vite.
- [ ] **Face à F4** : En F8 la BP monte avec la charge et la porte ou le joint montrent le défaut ; en F4 la BP baisse car l'évaporateur est bouché par la glace.
- [ ] **Idée reçue** : « Le joint de porte n'a pas d'effet sur le compresseur. » → Faux : l'air qui entre fait tourner le compresseur en continu et accélère le givrage de l'évaporateur.

### F9

- [ ] **Ce qui se passe** : La tension secteur baisse : le moteur du compresseur force, son courant monte et il chauffe. Prolongée, la sous-tension arrête le froid et peut griller le moteur.
- [ ] **Face à F3** : Le courant monte dans les deux cas. Mesurez la tension au voltmètre : basse en F9, normale en F3 où c'est la HP qui monte.
- [ ] **Idée reçue** : « Une baisse de tension fait consommer moins de courant. » → Faux pour un moteur chargé : à puissance demandée égale, le courant augmente quand la tension baisse.

### F10

- [ ] **Ce qui se passe** : Une sonde est débranchée, coupée ou hors plage : sa mesure est invalide. Les grandeurs calculées à partir d'elle (Tsat, surchauffe, SC) le sont aussi. La machine peut être saine.
- [ ] **Face à F1** : Avant tout diagnostic, vérifiez qu'aucune voie n'est invalide. Une mesure absente n'est pas une mesure basse : ne concluez pas F1 sur une sonde muette.
- [ ] **Idée reçue** : « Une valeur absente vaut zéro, donc la pression est nulle. » → Faux : une voie invalide n'est jamais 0. Elle est marquée invalide et les règles qui l'utilisent sont désactivées.

## 2. Indices terrain : toucher et regarder (`indices_terrain.json`)

Les sensations et observations affichées pour chaque cas (teintes au toucher, givre, ventilateurs, huile,
encrassement, porte) se relisent en jouant le cas ; une case par cas et par famille.

- [ ] NORMAL, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] NORMAL, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F1, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F1, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F2, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F2, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F3, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F3, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F4, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F4, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F5, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F5, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F6, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F6, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F7, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F7, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F8, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F8, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F9, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F9, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur
- [ ] F10, toucher (à relire) — source : Teintes au toucher de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) et sensations de textes.py ; à relire par l'encadreur
- [ ] F10, regarder (à relire) — source : Givre, ventilateurs, huile, encrassement et porte de etat_figure.py (brief F1/F6 du 04/12/2026, catalogue du firmware) ; à relire par l'encadreur

## 3. Procédures d'intervention (`interventions.json`, à relire)

Vérifier l'**ordre** des gestes et l'explication donnée quand un geste vient trop tôt.

### F1

- [ ] 1. Raccorder le manifold aux vannes Schrader HP et BP — si trop tôt : Sans manifold raccordé, on ne lit ni la pression ni la charge : aucune intervention sur le circuit n'est possible.
- [ ] 2. Récupérer le fluide restant dans une bouteille de récupération — si trop tôt : Le fluide se récupère avant d'ouvrir le circuit : le rejeter à l'air est interdit (règlement F-gas) et dangereux.
- [ ] 3. Rechercher la fuite (detecteur, eau savonneuse) *(geste du catalogue F1, rang 0)* — si trop tôt : La fuite se recherche sur le circuit vidé et remis sous azote sec, après la récupération du fluide.
- [ ] 4. Reparer *(geste du catalogue F1, rang 1)* — si trop tôt : On ne répare qu'une fuite localisée : réparer au hasard laisse la fuite en place.
- [ ] 5. Tirer au vide *(geste du catalogue F1, rang 2)* — si trop tôt : Tirer au vide un circuit encore fuyard ou non réparé ne tient pas : le vide remonte.
- [ ] 6. Recharger en R404A a la masse *(geste du catalogue F1, rang 3)* — si trop tôt : Recharger sans avoir tiré au vide laisse humidité et incondensables dans le circuit : HP trop haute, acide, glace dans le capillaire.

### F2

- [ ] 1. Raccorder le manifold aux vannes Schrader HP et BP — si trop tôt : Sans manifold raccordé, on ne lit ni la pression ni la charge : aucune intervention sur le circuit n'est possible.
- [ ] 2. Recuperer l'excedent de fluide et ajuster la charge a la masse constructeur *(geste du catalogue F2, rang 0)* — si trop tôt : La charge s'ajuste manifold raccordé : sans lui, on ne sait ni combien retirer ni où s'arrêter.

### F3

- [ ] 1. Mettre l'armoire hors tension et consigner — si trop tôt : On n'approche pas le condenseur ni son ventilateur sous tension : risque électrique et pales en rotation.
- [ ] 2. Nettoyer le condenseur *(geste du catalogue F3, rang 0)* — si trop tôt : Le condenseur se nettoie hors tension, armoire consignée.
- [ ] 3. Verifier le ventilateur condenseur *(geste du catalogue F3, rang 1)* — si trop tôt : Le ventilateur se contrôle une fois le condenseur nettoyé : un condenseur bouché fausse le diagnostic du ventilateur.
- [ ] 4. Degager la circulation d'air *(geste du catalogue F3, rang 2)* — si trop tôt : La circulation d'air se dégage après le contrôle du ventilateur, qui en est la source.
- [ ] 5. Déconsigner et remettre l'armoire sous tension — si trop tôt : On ne remet sous tension qu'une fois tous les gestes terminés et les outils retirés.

### F4

- [ ] 1. Lancer un degivrage manuel *(geste du catalogue F4, rang 0)* — si trop tôt : Le dégivrage manuel se lance armoire sous tension, avant toute consignation : sans courant, la résistance ne chauffe pas.
- [ ] 2. Mettre l'armoire hors tension et consigner — si trop tôt : On ne touche pas à la résistance de dégivrage ni à la minuterie sous tension : risque électrique.
- [ ] 3. Controler resistance et minuterie *(geste du catalogue F4, rang 1)* — si trop tôt : La résistance et la minuterie se contrôlent à l'ohmmètre, hors tension et armoire consignée, une fois la glace fondue.
- [ ] 4. Nettoyer l'evaporateur *(geste du catalogue F4, rang 2)* — si trop tôt : L'évaporateur se nettoie une fois dégivré et la cause du givre contrôlée, armoire consignée.
- [ ] 5. Déconsigner et remettre l'armoire sous tension — si trop tôt : On ne remet sous tension qu'une fois tous les gestes terminés et les outils retirés.

### F5

- [ ] 1. Mettre l'armoire hors tension et consigner — si trop tôt : On n'approche pas le moteur du ventilateur sous tension : risque électrique et hélice qui peut repartir.
- [ ] 2. Controler alimentation et bobinage du moteur *(geste du catalogue F5, rang 0)* — si trop tôt : Le bobinage se contrôle à l'ohmmètre, hors tension et armoire consignée.
- [ ] 3. Liberer l'helice *(geste du catalogue F5, rang 1)* — si trop tôt : On libère l'hélice après avoir contrôlé le moteur : une hélice bloquée peut avoir grillé le bobinage.
- [ ] 4. Remplacer le moteur *(geste du catalogue F5, rang 2)* — si trop tôt : On ne remplace le moteur qu'après l'avoir contrôlé et avoir libéré l'hélice.
- [ ] 5. Déconsigner et remettre l'armoire sous tension — si trop tôt : On ne remet sous tension qu'une fois tous les gestes terminés et les outils retirés.

### F6

- [ ] 1. Raccorder le manifold aux vannes Schrader HP et BP — si trop tôt : Sans manifold raccordé, on ne lit ni la pression ni la charge : aucune intervention sur le circuit n'est possible.
- [ ] 2. Récupérer le fluide restant dans une bouteille de récupération — si trop tôt : Le fluide se récupère avant d'ouvrir le circuit : le rejeter à l'air est interdit (règlement F-gas) et dangereux.
- [ ] 3. Remplacer le filtre deshydrateur *(geste du catalogue F6, rang 0)* — si trop tôt : Le filtre ne se dessoude qu'une fois le fluide récupéré : circuit sous pression, fluide rejeté.
- [ ] 4. Souffler ou remplacer le capillaire *(geste du catalogue F6, rang 1)* — si trop tôt : Le capillaire se souffle filtre déposé : sinon les impuretés repartent dans le filtre neuf.
- [ ] 5. Tirer au vide *(geste du catalogue F6, rang 2)* — si trop tôt : Le tirage au vide se fait circuit refermé : filtre neuf posé et capillaire dégagé.
- [ ] 6. Recharger *(geste du catalogue F6, rang 3)* — si trop tôt : Recharger sans avoir tiré au vide laisse humidité et incondensables dans le circuit : le nouveau filtre se sature et le capillaire se rebouche.

### F7

- [ ] 1. Raccorder le manifold aux vannes Schrader HP et BP — si trop tôt : Sans manifold raccordé, on ne lit ni la pression ni la charge : aucune intervention sur le circuit n'est possible.
- [ ] 2. Controler le taux de compression et le courant *(geste du catalogue F7, rang 0)* — si trop tôt : Le taux de compression et le courant se mesurent compresseur en marche, manifold raccordé et pince au compresseur.
- [ ] 3. Mettre l'armoire hors tension et consigner — si trop tôt : On ne touche pas au compresseur sous tension : risque électrique.
- [ ] 4. Récupérer le fluide restant dans une bouteille de récupération — si trop tôt : Le fluide se récupère avant d'ouvrir le circuit : le rejeter à l'air est interdit (règlement F-gas) et dangereux.
- [ ] 5. Remplacer le compresseur si confirme *(geste du catalogue F7, rang 1)* — si trop tôt : Le compresseur se remplace seulement après le contrôle qui le confirme, armoire consignée et fluide récupéré.
- [ ] 6. Tirer le circuit au vide avec la pompe à vide — si trop tôt : Le tirage au vide se fait circuit refermé, compresseur neuf brasé en place.
- [ ] 7. Recharger le fluide à la masse de la plaque signalétique — si trop tôt : Recharger sans avoir tiré au vide laisse humidité et incondensables : le compresseur neuf s'use vite.
- [ ] 8. Déconsigner et remettre l'armoire sous tension — si trop tôt : On ne remet sous tension qu'une fois tous les gestes terminés et les outils retirés.

### F8

- [ ] 1. Fermer la porte *(geste du catalogue F8, rang 0)* — si trop tôt : On ferme d'abord la porte : tant qu'elle reste ouverte, on ne peut pas juger le joint.
- [ ] 2. Controler et remplacer le joint *(geste du catalogue F8, rang 1)* — si trop tôt : Le joint se contrôle porte fermée (feuille de papier coincée) avant d'être remplacé.
- [ ] 3. Inspecter l'isolation *(geste du catalogue F8, rang 2)* — si trop tôt : L'isolation s'inspecte une fois porte et joint mis hors de cause.

### F9

- [ ] 1. Verifier la tension *(geste du catalogue F9, rang 0)* — si trop tôt : La tension se mesure au multimètre, armoire sous tension, avant toute consignation.
- [ ] 2. Mettre l'armoire hors tension et consigner — si trop tôt : On ne touche pas au tableau ni aux bornes d'alimentation sous tension : risque électrique.
- [ ] 3. Installer un regulateur ou une protection de tension *(geste du catalogue F9, rang 1)* — si trop tôt : Le régulateur ou la protection se pose hors tension, armoire consignée, après la mesure qui le justifie.
- [ ] 4. Déconsigner et remettre l'armoire sous tension — si trop tôt : On ne remet sous tension qu'une fois tous les gestes terminés et les outils retirés.
- [ ] 5. Prevoir un secours *(geste du catalogue F9, rang 2)* — si trop tôt : Le secours se prévoit une fois l'armoire protégée et remise en service.

### F10

- [ ] 1. Lire sur l'écran de surveillance la voie signalée invalide — si trop tôt : On commence par l'écran de surveillance : il dit quelle sonde est muette. Le circuit frigorifique, lui, est sain.
- [ ] 2. Controler le cablage et la sonde signalee *(geste du catalogue F10, rang 0)* — si trop tôt : On contrôle le câblage de la sonde signalée par l'écran, pas une autre.
- [ ] 3. Remplacer si necessaire *(geste du catalogue F10, rang 1)* — si trop tôt : On ne remplace la sonde qu'après avoir contrôlé son câblage : un fil débranché ne justifie pas un remplacement.

## 4. Jeu « Mise en service » (`mise_en_service.json`, à relire)

Source : Pratique de la mise en service d'un circuit à capillaire (reference/chambre_froide/livre.pdf) ; règlement (UE) n° 517/2014 (F-gas) pour l'étanchéité et la récupération ; à valider par l'encadreur

- [ ] 1. Raccorder le manifold aux vannes Schrader HP et BP — si trop tôt : Tout passe par le manifold : sans lui, ni azote, ni vide, ni charge, ni lecture des pressions.
- [ ] 2. Mettre le circuit sous azote sec et vérifier que la pression tient (eau savonneuse sur les raccords) — si trop tôt : L'étanchéité se prouve sous azote, avant le vide : une petite fuite ne se voit pas au vide, et de l'air humide rentre ensuite.
- [ ] 3. Tirer au vide *(geste du catalogue F1, rang 2)* — si trop tôt : Le vide se tire sur un circuit étanche et vidé de son azote ; il retire l'humidité et les incondensables avant la charge.
- [ ] 4. Recharger en R404A a la masse *(geste du catalogue F1, rang 3)* — si trop tôt : Charger avant le vide laisse humidité et incondensables : HP trop haute, acide, glace dans le capillaire. Le R404A se charge en phase liquide, à la balance.
- [ ] 5. Remettre sous tension et démarrer le groupe — si trop tôt : Démarrer un compresseur sans charge le prive du fluide qui le refroidit : il chauffe et peut casser.
- [ ] 6. Après stabilisation, relever BP, HP, surchauffe, sous-refroidissement et courant — si trop tôt : Les valeurs ne veulent rien dire avant la mise en route et la stabilisation du cycle.
- [ ] 7. Déposer le manifold et remettre les bouchons des vannes — si trop tôt : On dépose le manifold en dernier, une fois le contrôle fait : chaque raccordement fait perdre un peu de fluide.

## 5. Jeu « Pose du boîtier » (`montage.json`, à relire)

Source : AGENTS.md GOALS §2 (Installation, Sûreté), PRD-7 DoD Sûreté (validation du câblage, test de débranchement), US-B1 (apprentissage) ; reference/chambre_froide/livre.pdf p. 4-5 ; à valider par l'encadreur

- [ ] 1. Mettre l'armoire hors tension et consigner — si trop tôt : On ne touche à rien sous tension : le 230 V se coupe et se consigne d'abord, par l'encadreur.
- [ ] 2. Fixer le boîtier hors du flux d'air chaud du condenseur — si trop tôt : Le boîtier se pose avant les câbles, qui partent de lui ; dans l'air chaud du condenseur, l'électronique vieillit vite.
- [ ] 3. Poser les capteurs : transmetteurs sur les vannes Schrader, sondes à la pâte thermique, colliers et Armaflex — si trop tôt : Les capteurs se posent avant le câblage ; sur les Schrader existantes, sans brasure ni ouverture du circuit.
- [ ] 4. Câbler le relais en série sur la bobine du contacteur, basse tension séparée du 230 V — si trop tôt : Le relais commande la bobine du contacteur, jamais le compresseur en direct ; thermostat et pressostats restent maîtres.
- [ ] 5. Faire valider le câblage par l'encadreur — si trop tôt : Aucune remise sous tension avant que l'encadreur ait validé le câblage du relais et du contacteur.
- [ ] 6. Déconsigner et remettre sous tension — si trop tôt : On ne remet sous tension qu'un câblage validé : une erreur sur le 230 V peut blesser ou détruire le compresseur.
- [ ] 7. Débrancher le boîtier : le compresseur doit continuer à tourner — si trop tôt : Ce contrôle demande l'armoire sous tension ; boîtier éteint ou planté = relais au repos = froid maintenu.
- [ ] 8. Lancer l'apprentissage de l'armoire saine (24 à 48 h) — si trop tôt : La référence se prend en dernier, sur l'armoire saine et le boîtier vérifié ; sinon elle apprendrait une erreur de pose.

## 6. Jeu « Électricité du groupe » (`electricite.json`, à relire)

Source : reference/chambre_froide/livre.pdf p. 4-5 (schéma de puissance, nomenclature des protections) ; durée avant redémarrage : anti-court-cycle du firmware (surete.h)

- [ ] **Pourquoi un disjoncteur courbe D sur la ligne du compresseur ?** Réponse : Il laisse passer le courant d'appel du démarrage sans déclencher. Pourquoi : Au démarrage, le moteur appelle 10 à 14 fois son courant nominal pendant quelques millisecondes ; la courbe D le tolère. (réponses fausses proposées : Il protège les personnes contre les fuites de courant. ; Il coupe plus vite qu'un autre disjoncteur en cas de surcharge. ; Il remplace le contacteur du compresseur.) — source : livre.pdf p. 5 : disjoncteur magnétothermique courbe D
- [ ] **Que commande le relais du boîtier de surveillance ?** Réponse : La bobine du contacteur, qui coupe la puissance du compresseur. Pourquoi : Les contacts d'un petit relais soudent avec le courant d'appel d'un moteur ; le contacteur est fait pour couper cette puissance. (réponses fausses proposées : Le compresseur, en direct. ; Le thermostat de l'armoire. ; Le ventilateur du condenseur seulement.) — source : livre.pdf p. 4-5 : le relais commande la bobine d'un contacteur de puissance
- [ ] **À quoi sert l'interrupteur différentiel 30 mA en tête de l'armoire ?** Réponse : Protéger les personnes : il coupe si du courant fuit vers la terre. Pourquoi : Une carcasse en défaut met la personne qui la touche sous tension ; 30 mA est le seuil qui la protège. La surintensité, c'est le disjoncteur. (réponses fausses proposées : Protéger le compresseur contre la surintensité. ; Laisser passer le courant d'appel du démarrage. ; Absorber les parasites des bobines.) — source : livre.pdf p. 5 : interrupteur différentiel 30 mA en tête du schéma ; rôle : règle générale de protection des personnes
- [ ] **Pourquoi un filtre RC aux bornes de la bobine du contacteur ?** Réponse : Absorber la surtension à la coupure de la bobine. Pourquoi : Une bobine qu'on coupe renvoie une pointe de tension ; sans filtre, elle peut faire redémarrer ou planter le boîtier. (réponses fausses proposées : Réduire la consommation du compresseur. ; Aider le moteur à démarrer. ; Mesurer le courant de la bobine.) — source : livre.pdf p. 5 : filtres antiparasites RC (100 Ω + 100 nF / 400 V) aux bornes des bobines
- [ ] **Le compresseur vient de s'arrêter. Pourquoi attendre avant de le relancer ?** Réponse : Pour laisser HP et BP s'égaliser : le boîtier attend %(min)s min. Pourquoi : Sans égalisation, le moteur démarre contre la HP, force et peut griller. (réponses fausses proposées : Pour laisser refroidir l'huile du carter. ; Pour laisser fondre le givre. ; Inutile : on peut le relancer tout de suite.) — source : livre.pdf p. 4 : délai avant redémarrage (égalisation des pressions) ; durée : anti-court-cycle du firmware

## 7. Repères de terrain (`reperes_terrain.json`)

- [ ] Enceinte − évaporation : 8 à 14 °C (à relire) — source : Évaporateur ventilé de froid négatif : Stoecker & Jones (1982) ; ASHRAE Handbook Refrigeration (2022).
- [ ] Approche du condenseur : 10 à 20 °C (à relire) — source : Condenseur à air ventilé propre : Stoecker & Jones (1982) ; ASHRAE Handbook Refrigeration (2022).
- [ ] Surchauffe SH : 4 à 10 °C (à relire) — source : Circuit à capillaire bien chargé : Stoecker & Jones (1982).
- [ ] Sous-refroidissement SC : 3 à 8 °C (à relire) — source : Circuit à capillaire sans bouteille liquide : Stoecker & Jones (1982).
- [ ] Tension secteur : 207 à 253 V (à relire) — source : 230 V ± 10 % : CEI 60038, NF EN 50160.

## 8. Temps virtuel du technicien (`regles_jeu.json`, `temps_virtuel`, à relire)

- [ ] Regarder 1 min, toucher 2 min, pince 3 min par voie, raccorder et purger le manifold 10 min puis 1 min par pression ; budget 60 min, 2 étoiles à 35 min au plus, 3 étoiles à 20 min au plus — source : Estimation provisoire de pratique de dépannage (raccorder et purger le manifold, poser une pince, toucher, regarder), G33 du 08/12/2026

## 9. Traductions anglaises

- [ ] `fiches_en.json`, `catalogue_en.json`, `mise_en_service_en.json`, `montage_en.json`, `locale/en/` : relecture par
  une personne qui lit l'anglais technique (le français reste la référence).

## 10. Points du livre à trancher

- [ ] Statut « Transition / 2015 » du R22 et des mélanges à HCFC (tableau p. 59) : à actualiser pour le Cameroun (G35).
- [ ] Méthode « seringue » listée deux fois dans la vidange d'huile (p. 59) (G35).
- [ ] Suivi par le formateur (US-H3.14) : dossier `docs/conception/US-H3.14_suivi_formateur.md` à valider avant tout code.
