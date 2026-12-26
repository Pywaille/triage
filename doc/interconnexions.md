# Interconnexions électriques et électroniques

Ce document décrit le câblage complet entre les **2 BeagleBone Black (Element14)**, la **caméra Logitech C910**, les **2 servomoteurs** (volets déviateurs), le **moteur du convoyeur** et l'**éclairage LED**.

---

## 1. Vue d'ensemble des connexions

```text
  [ Rosewill VMG750 ATX PSU ] ──► [ Distribution 5V protégée ] ──► [ BBB #1 : Vision ] ◄──(USB Host)── [ Logitech C910 ]
                                          │
                            UART4 (3,3 V) │  P9_13 (TX) ──► P9_11 (RX)
                            + GND commun  │  P9_11 (RX) ◄── P9_13 (TX)
                                          ▼
                  [ Distribution 5V protégée ] ──► [ BBB #2 : Contrôle ]
                                     │         │         │
                     P9_14 (PWM1A) ──┘         │         └── P8_13 (PWM2B)
                     P9_16 (PWM1B) ────────────┘             P8_11 / P8_12 (GPIO)
                          │                    │                     │
                          ▼                    ▼                     ▼
                     [ Servo 1 ]          [ Servo 2 ]        [ Driver Moteur ]
                          ▲                    ▲                     ▲
                          └──────┬─────────────┘                     │
                                 │                                   │
                     [ Branche 5V servos ]                [ Branche 12V moteur ]
                                 │                                   │
                                 └──────────► [ GND COMMUN ] ◄───────┘
                                              (relié à BBB #1 & #2)

  [ Branche 5V/12V LED ] ──(Interrupteur)──► [ Ruban LED Zone Caméra ]
```

*(Alternative à l'UART : si BBB #1 et BBB #2 sont reliés à un switch Ethernet pour le SSH, la communication peut aussi passer en UDP sur le réseau local. Dans ce cas, seul le câble Ethernet relie les deux cartes.)*

L'étiquette du Rosewill VMG750 indique une entrée secteur de **100–240 V AC, 9–4,5 A, 50–60 Hz** et une puissance totale maximale de **750 W**. Les sorties indiquées sont : **+5 V / 18 A**, **+12 V / 62,5 A**, **+3,3 V / 18 A**, **−12 V / 0,3 A** et **+5VSB / 3 A**. Les sorties **+3,3 V et +5 V sont limitées ensemble à 100 W**. Le bloc est largement surdimensionné pour la V1; dimensionner et protéger chaque branche selon les appareils réellement utilisés.

---

## 2. Câblage détaillé par composant

### A. BBB #1 (Vision)
| Élément | Broche / Port BBB #1 | Destination | Notes |
| :--- | :--- | :--- | :--- |
| Alimentation | Prise barillet `5V DC` | Branche `+5V` protégée du VMG750 | Vérifier une tension stable de 5 V au connecteur sous charge |
| Caméra C910 | Port `USB Host` (Type-A) | Câble USB Logitech C910 | Format `MJPEG 640×480` |
| Réseau (optionnel) | Port `Ethernet RJ45` | Switch / Routeur | Pour SSH et transfert d'ordres si UDP |
| UART TX | `P9_13` (`UART4_TXD`) | `P9_11` (`UART4_RXD`) sur BBB #2 | Logique **3,3 V** |
| UART RX | `P9_11` (`UART4_RXD`) | `P9_13` (`UART4_TXD`) sur BBB #2 | Logique **3,3 V** |
| Masse | `P9_01` ou `P9_02` (`GND`) | `GND` commun | Indispensable si liaison UART |

---

### B. BBB #2 (Contrôle & Actionneurs)
| Élément | Broche / Port BBB #2 | Destination | Notes |
| :--- | :--- | :--- | :--- |
| Alimentation | Prise barillet `5V DC` | Branche `+5V` protégée du VMG750 | Vérifier une tension stable de 5 V au connecteur sous charge |
| Servo 1 (Signal) | `P9_14` (`EHRPWM1A`) | Fil **Signal** (jaune/orange) Servo 1 | PWM matériel 50 Hz (3,3 V) |
| Servo 2 (Signal) | `P9_16` (`EHRPWM1B`) | Fil **Signal** (jaune/orange) Servo 2 | PWM matériel 50 Hz (3,3 V) |
| Driver Moteur (PWM) | `P8_13` (`EHRPWM2B`) | Entrée `PWM` / `ENA` du driver | Réglage vitesse du tapis |
| Driver Moteur (Sens) | `P8_11` / `P8_12` (`GPIO`) | Entrées `IN1` / `IN2` du driver | Marche avant / arrêt |
| Masse | `P9_01` ou `P9_02` (`GND`) | `GND` commun (servos, driver, BBB #1) | Référence commune |

---

### C. Alimentation des servomoteurs et du moteur convoyeur

* **Servomoteurs (`MG90S` ou `MG996R`) :**
  * **Fil rouge (`+V`) :** relié à une branche `+5V` dédiée et protégée du VMG750, dimensionnée selon le courant de pointe des servos.
  * **Fil brun/noir (`GND`) :** relié au `GND` commun et à celui de BBB #2.
  * **Fil orange/jaune (`Signal`) :** relié à `P9_14` (Servo 1) et `P9_16` (Servo 2).
* **Moteur CC du convoyeur :**
  * Piloté via un module driver adapté (ex. `TB6612FNG` ou `L298N` selon la tension/courant du moteur, souvent **12V**).
  * L'alimentation `+12V` du VMG750 entre sur le driver, jamais sur le BeagleBone Black.
  * *Option ultra-simple pour V1 :* si le convoyeur acheté possède déjà son propre variateur de vitesse manuel, il peut rester indépendant de BBB #2 tant que sa vitesse reste constante.
* **Éclairage LED :**
  * Alimenté par la branche `+5V` ou `+12V` du VMG750, selon le ruban LED, via un interrupteur manuel.

### D. Alimentation principale : Rosewill VMG750

* Le **Rosewill VMG750** est l'alimentation ATX envisagée pour alimenter le système depuis une seule prise murale. Sa puissance nominale est bien supérieure aux besoins de la V1; elle ne rend pas les sorties plus sûres par elle-même.
* D'après l'étiquette fournie : entrée **100–240 V AC, 9–4,5 A, 50–60 Hz**; puissance totale **750 W**; sorties **+5 V / 18 A**, **+12 V / 62,5 A**, **+3,3 V / 18 A**, **−12 V / 0,3 A** et **+5VSB / 3 A**. Les rails `+3,3V` et `+5V` ont une limite combinée de **100 W**.
* La sortie `+5VSB` est une alimentation de veille, disponible lorsque le bloc est alimenté même si ses rails principaux sont arrêtés : **ne pas l'utiliser** pour les BBB ou les servos.
* Un exemplaire neuf devrait être livré avec un câble secteur et un jeu de câbles modulaires (dont le câble ATX 24 broches), mais vérifier le contenu exact de l'offre, particulièrement pour un exemplaire usagé ou ouvert.
* Utiliser uniquement les câbles d'origine de ce bloc. Pour la machine, employer un **adaptateur de test/distribution ATX 24 broches** avec interrupteur et sorties identifiées, plutôt que de connecter des fils improvisés aux prises modulaires du bloc. Le brochage côté alimentation modulaire n'est pas universel.
* Un ATX démarre ses rails principaux lorsque le signal `PS_ON#` est activé, normalement par la carte mère. Pour un usage autonome, utiliser le bouton d'un testeur/distributeur ATX compatible; ne pas laisser de cavalier ou conducteur nu accessible.
* Utiliser des départs distincts et fusibles pour la logique 5 V, les servos 5 V et les consommateurs 12 V. Les départs séparés ne constituent **pas** une isolation électrique : les branches d'une même tension partagent le rail de l'alimentation.
* Un fil `+5V` ATX ne doit alimenter les BBB par leur prise barillet que si la tension mesurée au connecteur reste dans la plage spécifiée par la documentation BBB, y compris sous charge. Dimensionner fils et fusibles selon le courant attendu.
* Enfermer le bloc et les connexions de distribution dans un boîtier fermé, avec une retenue mécanique des câbles; aucune borne secteur ou sortie de puissance ne doit être accessible aux enfants.

---

## 3. Règles de sécurité électrique (BeagleBone Black)

1. **Logique 3,3 V uniquement :** les broches GPIO/UART du BeagleBone Black **ne tolèrent pas le 5V**. Ne jamais brancher un signal 5V sur `P8`/`P9` (la liaison UART entre deux BBB est nativement en 3,3 V, donc sûre).
2. **Ne jamais alimenter les servos par le BBB :** ne pas utiliser les broches `VDD_5V` ou `SYS_5V` du connecteur `P9` pour alimenter les servomoteurs — les pics de courant feraient redémarrer la carte.
3. **Masse commune obligatoire :** relier ensemble les masses (`GND`) de BBB #2, de l'alimentation servos, du driver moteur et de BBB #1 (si UART).
4. **Hors tension avant câblage :** toujours couper toutes les alimentations avant de brancher ou débrancher des fils sur les connecteurs `P8` / `P9`.
