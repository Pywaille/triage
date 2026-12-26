# Liste des composants et budget estimatif

Prix indicatifs en **dollars canadiens (CAD)**, hors taxes et livraison. Ils servent à planifier le projet, pas de devis : le prix varie selon le fournisseur, l'expédition et les caractéristiques exactes des pièces.

Les composants déjà en possession sont comptés à **0 $**. Les prix des autres composants sont des fourchettes à vérifier avant l'achat.

## Électronique et alimentation

| Composant | Qté | État / prix estimatif | Sous-total estimatif | Notes |
| :--- | :---: | :---: | :---: | :--- |
| BeagleBone Black Element14 | 2 | Déjà possédés — **0 $** | **0 $** | BBB #1 pour la vision, BBB #2 pour le contrôle |
| Webcam Logitech HD C910 (`046d:0821`) | 1 | Déjà possédée — **0 $** | **0 $** | Vérifier que le câble USB est disponible |
| Alimentation ATX Rosewill VMG750 | 1 | 109,99 $ | 109,99 $ | Étiquette fournie : `+5V 18A`, `+12V 62,5A`; limites combinées et précautions dans [Interconnexions](./interconnexions.md) |
| Adaptateur de test/distribution ATX 24 broches avec interrupteur | 1 | 15–30 $ | 15–30 $ | Connecter avec le câble ATX d'origine fourni avec le bloc |
| Carte microSD, 16 Go ou plus | 1–2 | 10–20 $ chacune | 10–40 $ | Une carte par BBB si les deux démarrent sur microSD |
| Porte-fusibles et fusibles pour branches 5 V / 12 V | 1 lot | 10–25 $ | 10–25 $ | Calibres à choisir selon les charges et les fils |
| Fils, borniers/connecteurs et cosses | 1 lot | 15–30 $ | 15–30 $ | Réutiliser uniquement les câbles modulaires d'origine du VMG750 |
| Boîtier fermé, presse-étoupes et retenue des câbles | 1 lot | 20–40 $ | 20–40 $ | Pour protéger le bloc et les connexions des enfants |
| Liaison BBB–BBB (fils UART ou câble Ethernet) | 1 | 5–15 $ | 5–15 $ | Choisir une seule méthode; fils de liaison UART en logique 3,3 V |

## Mécanique, vision et réception

| Composant | Qté | Prix estimatif | Sous-total estimatif | Notes |
| :--- | :---: | :---: | :---: | :--- |
| Mini-convoyeur assemblé, env. 60 × 10 cm | 1 | 100–250 $ | 100–250 $ | Chercher une bande mate, une vitesse réglable et un moteur/contrôleur compatibles avec l'alimentation choisie |
| Servomoteur (`MG90S` ou équivalent) | 2 | 10–20 $ chacun | 20–40 $ | Suffisant à valider en prototype; le couple requis dépend du volet |
| Volets déviateurs, pivots/supports et lèvre souple | 2 | 8–15 $ chacun | 16–30 $ | Fabrication maison en plastique/bois léger, petite charnière et caoutchouc/mousse |
| Miroir pour vue de profil | 1 | 5–15 $ | 5–15 $ | Petit miroir plat placé à environ 45° |
| Portique/support de caméra | 1 | 15–35 $ | 15–35 $ | Bois, profilé ou support fabriqué maison |
| Éclairage LED et petit capot/diffuseur | 1 lot | 10–25 $ | 10–25 $ | Éclairage stable; tension à choisir selon le ruban (5 V ou 12 V) |
| Bacs de tri | 3 | 3–8 $ chacun | 9–24 $ | Deux bacs latéraux et un bac de rejet en bout |
| Guides latéraux du convoyeur | 1 lot | 10–25 $ | 10–25 $ | Peut être inclus avec le convoyeur ou fabriqué maison |
| Visserie et quincaillerie | 1 lot | 10–25 $ | 10–25 $ | Vis, écrous, rondelles et attaches pour les supports |

## Logiciel

| Composant | Prix |
| :--- | :---: |
| Linux, Python et OpenCV | **0 $** (logiciels libres) |

## Budget préliminaire

En comptant le matériel déjà possédé à **0 $** et le VMG750 à **109,99 $**, le total estimatif des achats listés est d'environ **380 à 759 $ CAD**, avant taxes et livraison.

Ce budget suppose un convoyeur assemblé avec son propre contrôle de vitesse. Si le convoyeur est livré sans contrôleur compatible, prévoir un pilote moteur adapté à ses caractéristiques (environ **15–35 $**, estimation à confirmer). Si la bande, les guides ou les bacs sont inclus dans le convoyeur, déduire les éléments déjà fournis.

## À confirmer avant de commander

1. Vérifier que le VMG750 comprend son câble secteur et ses câbles modulaires d'origine, notamment le câble ATX 24 broches; ne jamais mélanger des câbles modulaires d'autres blocs.
2. Les valeurs d'étiquette du VMG750 sont documentées dans [Interconnexions](./interconnexions.md); mesurer la tension sous charge avant le branchement des cartes et actionneurs.
3. Obtenir la tension et le courant du moteur du convoyeur ainsi que la consommation de pointe des servos; dimensionner les fils, fusibles et éventuel pilote moteur d'après ces valeurs.
4. Vérifier que les deux BeagleBone reçoivent une tension de 5 V stable à leur prise barillet, caméra USB branchée.
