# Trieur de Lego — Architecture & Feuille de route

Ce document résume les choix mécaniques et logiciels retenus pour la première version du système de tri de Lego.

---

## 1. Architecture retenue

**Volets déviateurs sur convoyeur**

* **Capacité V1 :** 2 bacs de tri + 1 bac de rejet (en bout de tapis).
* **Vision :** **1 seule caméra** (vue de dessus) accompagnée d'un **miroir incliné à 45°** sur le côté du tapis pour obtenir simultanément une vue de profil dans la même image.
* **Synchronisation de l'aiguillage :** contrôle par **délai (temporisation)** calculé à partir de la vitesse du tapis et de la distance entre la zone caméra et chaque volet déviateur.

```text
  0 cm         15–25 cm         35 cm           50 cm          60 cm
  ┌────────────┬───────────┬──────┬──────┬────────┬──────┬──────┐
  │ Zone pose  │  Caméra   │      │Servo1│        │Servo2│      │ ══► [Bac Rejet]
  │            │ + Miroir  │      │  │   │        │  │   │      │
  └────────────┴───────────┴──────┴──┼───┴────────┴──┼───┴──────┘
                                     ▼               ▼
                                  [Bac 1]         [Bac 2]
```

---

## 2. Matériel mécanique (V1)

* **Convoyeur :** mini-tapis roulant (~60 cm × 10 cm) à bande **unie et mate** (noire ou blanche), entraîné à vitesse lente et régulière (~3 à 10 cm/s) avec plaque support rigide sous la bande.
* **Guides latéraux :** rails sur les bords du tapis pour centrer les pièces, ouverts devant les 2 zones d'éjection.
* **Éjection (aiguillage) :** 2 servomoteurs (`MG90S` ou `MG996R`) actionnant chacun un **volet déviateur pivotant à ~45°** en travers du tapis, muni d'une **lèvre souple** (caoutchouc fin, mousse ou feutre) qui effleure la bande à 0 mm pour dévier même les pièces plates (3,2 mm) sans freiner le tapis.
* **Zone d'inspection :**
  * 1 portique pour maintenir la **Logitech HD Webcam C910 (`046d:0821`)** à la verticale (~20–30 cm au-dessus du tapis).
  * 1 miroir incliné à 45° sur le bord du tapis (dans le champ de la caméra).
  * 1 éclairage LED constant sous petit capot anti-reflets.
* **Réception :** 2 bacs latéraux (Bac 1, Bac 2) + 1 bac de rejet en bout de bande.

---

## 3. Électronique & Contrôle (2 × BeagleBone Black)

L'architecture utilise **2 cartes BeagleBone Black (Element14)** pour séparer la vision du contrôle temps réel :

```text
  [ Webcam USB ] ──► [ BBB #1 : Vision ] ──(UART ou Ethernet)──► [ BBB #2 : Contrôle ]
                     - OpenCV (headless)                         - File d'attente + délais
                     - V1 Couleur (HSV)                          - PWM matériel Servo 1 & 2
                     - V2 Forme + Miroir                         - Moteur convoyeur
```

* **BBB #1 (Vision) :**
  * Système Debian IoT sans interface graphique (*headless*) sur carte microSD (16 Go+).
  * Caméra **Logitech C910 (`046d:0821`)** en format `MJPEG` (`640×480` à 10–15 ips), avec focus, exposition et balance des blancs verrouillés via V4L2.
  * Alimentation impérative via prise barillet 5V (2A+) pour supporter la consommation USB de la C910.
  * Envoie immédiatement la décision (`Bac 1` ou `Bac 2`) dès qu'une pièce est classifiée.
* **BBB #2 (Contrôle & Actionneurs) :**
  * Reçoit la décision et horodate l'événement avec son propre compteur local (pas de synchronisation d'horloge requise).
  * Pilote directement les 2 servomoteurs via ses broches **PWM matérielles**.
* **Liaison & Alimentation :**
  * Communication via **UART** (3 fils : TX/RX/GND en 3,3 V) ou **UDP sur Ethernet**.
  * Alimentation 5V dédiée pour les BeagleBone Black (prise barillet) et alimentation externe séparée pour les servos/moteur avec **masse (GND) commune**.
  * Détail complet du câblage : [Interconnexions électriques et électroniques](./doc/interconnexions.md).
  * Liste des composants et budget : [Liste des composants](./doc/liste-composants.md).

---

## 4. Étapes logicielles

### Étape 1 (V1) — Classification par couleurs
* Verrouiller les paramètres caméra (exposition, mise au point, balance des blancs).
* Isoler la pièce du fond uni par soustraction de fond / seuillage dans la zone d'intérêt (ROI).
* Déclencher la capture lorsque le contour est entièrement dans la ROI.
* Convertir les pixels de la pièce en espace **HSV** et calculer la couleur médiane pour router vers `Bac 1`, `Bac 2` ou `Rejet`.

### Étape 2 (V2) — Formes simples (`2x2x1`, `2x4x1`, etc.)
* Extraire les dimensions au sol via le contour (`minAreaRect` : longueur, largeur, aire) après calibrage en millimètres.
* Utiliser la vue latérale réfléchie par le **miroir à 45°** pour mesurer la hauteur de la pièce (ex. distinguer brique `x1` et plaque).
* Combiner couleur + dimensions simples pour affiner les règles de tri.

---

## 5. Principe de la boucle de contrôle

1. **Attente :** le tapis avance en continu ; **BBB #1** surveille la ROI.
2. **Capture & Classification :** dès qu'une pièce est centrée dans la ROI, **BBB #1** détermine le bac cible (`Bac 1`, `Bac 2` ou `Rejet`) et transmet l'ordre à **BBB #2**.
3. **Planification par délai :** à réception, **BBB #2** programme la fermeture du volet pour `Bac 1` ou `Bac 2` à `t_reception + delai_servo_N` (juste avant l'arrivée de la pièce).
4. **Déviation :** le volet à 45° reste en position fermée le temps que l'avance du tapis fasse glisser la pièce dans son bac, puis revient en position ouverte. Les pièces non reconnues ou destinées au rejet continuent jusqu'au bout du tapis.

---

## Preuve de concept — Détection de couleur sur PC

Une petite application Flask/OpenCV lit une webcam, affiche son flux et compare la zone centrale à une image de référence du fond vide. L'interface permet de capturer cette référence et le flux dessine un contour autour de l'objet détecté; la couleur est renvoyée seulement si un objet est détecté. L'API REST `GET /api/detection` renvoie `object_present: false` et `color: null` quand la zone est vide; `POST /api/reference` capture le fond vide.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Ouvrir ensuite <http://127.0.0.1:5000>. Place la caméra sans la déplacer, éclaire la zone de façon constante, retire tout objet du rectangle central puis clique **Calibrer le fond vide**. Par défaut, l'application essaie les périphériques vidéo Linux disponibles (`/dev/video*`); pour choisir un index différent, lancer avec `CAMERA_DEVICE=1 python app.py`. Sur Windows, par exemple, utiliser `set CAMERA_DEVICE=0` avant `python app.py`.

Pour lancer les tests : `python -m unittest discover -s tests`.
