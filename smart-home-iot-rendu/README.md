# Plateforme IoT Smart Home

Projet de fin de module Cloud Computing et IoT, S5, 2026-2027

Réalisé par :

- Hajar El Himri (N° Apogée : 2402389)
- Riham Mokhles (N° Apogée : 2413974)
- Yassin Saddiki (N° Apogée : 2101256)

## Présentation

Ce projet est une plateforme IoT qui simule une maison intelligente. Des capteurs
virtuels (température, mouvement, porte) envoient leurs mesures, et des actionneurs
virtuels (lampe, chauffage) reçoivent des commandes. Les messages passent par un
broker MQTT, puis par une passerelle qui vérifie et nettoie les données, avant d'être
traités par Node-RED, enregistrés dans une base PostgreSQL et affichés sur un
dashboard web. Tout se lance avec Docker Compose.

## Architecture

![Architecture](captures/architecture.png)

La plateforme est composée de 9 conteneurs Docker, chacun avec un rôle précis :

| Conteneur | Technologie | Rôle |
|---|---|---|
| temp-salon, motion-salon, door-entree | Python | Simulent les capteurs et envoient leurs mesures à la passerelle. La température est envoyée toutes les 5 secondes ; le mouvement et la porte sont transmis lors d'un changement d'état, avec un rappel toutes les 60 secondes au minimum. |
| light-salon, heater-salon | Python | Simulent la lampe et le chauffage, exécutent les commandes et renvoient leur état réel |
| gateway | Python | Reçoit les mesures brutes des capteurs, vérifie qu'elles sont valides et refuse les valeurs hors limites, puis envoie les données propres à Node-RED |
| mosquitto | Eclipse Mosquitto | Reçoit tous les messages et les redirige vers les composants abonnés |
| nodered | Node-RED | Applique les scénarios, gère le mode présence ou absence et affiche le dashboard |
| postgres | PostgreSQL 16 | Enregistre les mesures, les états, les commandes et les événements |

## Prérequis

- Docker Desktop, lancé avant toute commande
- Un terminal (PowerShell sous Windows)
- Ports libres : 1883 (MQTT), 1880 (Node-RED), 5432 (PostgreSQL)

Python n'est pas nécessaire sur la machine : tout tourne dans des conteneurs.

## Installation

Ouvrir un terminal dans le dossier du projet (celui qui contient `docker-compose.yml`).

### 1. Créer le fichier `.env`

```
copy .env.example .env
```
Le fichier .env contient les mots de passe, séparés du code pour qu'ils ne soient pas partagés avec le projet. Il faut ouvrir le fichier copié et remplacer les valeurs du modèle par ses propres identifiants, sauf NODERED_CREDENTIAL_SECRET qui ne doit pas être modifié.

### 2. Créer l'utilisateur MQTT

```
docker run --rm -v "${PWD}/mosquitto/config:/mosquitto/config" eclipse-mosquitto mosquitto_passwd -b -c /mosquitto/config/passwd VOTRE_UTILISATEUR VOTRE_MOT_DE_PASSE
```

Mosquitto refuse les connexions sans identifiant. Cette commande crée l'utilisateur, avec le même nom et le même mot de passe que MQTT_USER et MQTT_PASS dans le fichier .env.

### 3. Lancer la plateforme

```
docker compose up -d --build
docker compose ps
```
La première construction prend quelques minutes, les 9 conteneurs doivent être `Up`.

Les flux Node-RED (scénarios, dashboard, enregistrement en base) sont fournis dans `nodered/flows.json` et chargés automatiquement au démarrage : il n'y a rien à configurer.

## Utilisation

| Interface | Adresse |
|---|---|
| Dashboard | http://localhost:1880/dashboard |
| Éditeur Node-RED | http://localhost:1880 |

Les identifiants sont ceux du fichier .env : DASHBOARD_USER et DASHBOARD_PASSWORD pour le dashboard, NODERED_USER et NODERED_PASSWORD pour l'éditeur Node-RED.

Le dashboard affiche l'état des équipements. Les boutons permettent d'allumer ou d'éteindre la lampe et le chauffage, et de passer du mode présence au mode absence. Un tableau affiche le journal des événements.

### Scénarios d'automatisation

Le scénario 1 : Quand un mouvement est détecté en mode présence, Node-RED envoie la commande ON à la lampe du salon.

Le scénario 2 : Quand la porte s'ouvre en mode absence, Node-RED publie une alerte d'intrusion et l'enregistre dans le journal des événements.

## Tests

Remplacer `UTILISATEUR`, `MOT_DE_PASSE` et `POSTGRES_USER` par les valeurs du fichier `.env`.

**1. Accès anonyme refusé**

```
docker exec -it iot-mosquitto mosquitto_sub -h localhost -t "home/#" -v
```

Résultat attendu : `Connection Refused: not authorised`.

**2. Écouter les messages**

```
docker exec -it iot-mosquitto mosquitto_sub -h localhost -t "home/#" -v -u UTILISATEUR -P MOT_DE_PASSE
```

**3. Commander la lampe**

```
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/light-salon/cmd" -m '{\"command\":\"ON\"}' -u UTILISATEUR -P MOT_DE_PASSE
```
L'état de la lampe passe à ON sur le topic home/light-salon/state, ce qui confirme qu'elle a exécuté la commande.

**4. Message invalide**

```
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/light-salon/cmd" -m "texte invalide" -u UTILISATEUR -P MOT_DE_PASSE
docker compose logs light-salon --tail 5
```
Le message est ignoré et un avertissement s'affiche dans les journaux, mais la lampe continue de fonctionner.

**5. Valeur aberrante rejetée par la passerelle**

```
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/temp-salon/sim" -m '{\"temperature\":999}' -u UTILISATEUR -P MOT_DE_PASSE
```
La passerelle refuse cette température, car elle est hors des limites, et le refus est publié sur le topic home/gateway/rejected. Remettre ensuite une valeur normale avec `{\"temperature\":21}`.

**6. Scénario 1 (mouvement en mode présence)**

Cliquer sur « Mode présence » sur le dashboard, puis éteindre la lampe et simuler l'absence de mouvement :

```
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/light-salon/cmd" -m '{\"command\":\"OFF\"}' -u UTILISATEUR -P MOT_DE_PASSE
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/motion-salon/sim" -m '{\"motion\":false}' -u UTILISATEUR -P MOT_DE_PASSE
```

Après une dizaine de secondes, simuler un mouvement :

```
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/motion-salon/sim" -m '{\"motion\":true}' -u UTILISATEUR -P MOT_DE_PASSE
```

La lampe passe à « Allumée » sur le dashboard, car un mouvement a été détecté en mode présence.

**7. Scénario 2 (alerte d'intrusion)**

Cliquer sur « Mode absence » sur le dashboard, puis :

```
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/door-entree/sim" -m '{\"open\":false}' -u UTILISATEUR -P MOT_DE_PASSE
docker exec iot-mosquitto mosquitto_pub -h localhost -t "home/door-entree/sim" -m '{\"open\":true}' -u UTILISATEUR -P MOT_DE_PASSE
```
Attendre une dizaine de secondes entre les deux commandes.

Une alerte d'intrusion apparaît dans le journal des événements du dashboard, car la porte s'est ouverte en mode absence.

**8. Persistance des données**

```
docker compose down
docker compose up -d
docker exec -it iot-postgres psql -U POSTGRES_USER -d smarthome -c "SELECT count(*) FROM measurements;"
```

Le nombre de mesures est conservé après le redémarrage, car la base de données est stockée dans un volume Docker.

**9. Dashboard protégé**

```
curl.exe -s -o NUL -w "%{http_code}" http://localhost:1880/dashboard
```

Résultat attendu : `401`.

## Topics MQTT

| Topic | Rôle |
|---|---|
| `home/{équipement}/raw` | Mesures brutes des capteurs |
| `home/{équipement}/telemetry` | Mesures nettoyées par la passerelle |
| `home/{équipement}/cmd` | Commande envoyée à un actionneur |
| `home/{équipement}/state` | État réel renvoyé par un actionneur |
| `home/{équipement}/sim` | Valeur forcée pour la démonstration |
| `home/system/mode` | Mode de la maison (`home` ou `away`) |
| `home/alerts` | Alertes d'intrusion |
| `home/gateway/rejected` | Messages refusés par la passerelle |

Tous les messages sont au format JSON et contiennent au minimum l'identifiant de l'équipement (device_id), un horodatage (ts) et les valeurs.

## Arrêt

```
docker compose down
```

Ne jamais ajouter l'option `-v` : elle supprime les volumes, donc les données.

## Répartition du travail

Le projet a été réalisé en trinôme.

| Membre | Parties réalisées |
|---|---|
| Hajar El Himri | simulateurs, passerelle, format des messages, gestion des erreurs |
| Riham Mokhles | Docker Compose, Mosquitto, PostgreSQL, sécurité, README, schéma |
| Yassin Saddiki | Node-RED, scénarios, mode présence et absence, dashboard |

## Dépannage

| Problème | Cause et solution |
|---|---|
| Docker ne trouve pas le `Dockerfile` | Windows l'avait nommé `Dockerfile.txt`. Le renommer en `Dockerfile`. |
| Les journaux d'un conteneur Python restent vides | Python gardait ses messages en mémoire. Ajout de `ENV PYTHONUNBUFFERED=1` dans le Dockerfile. |
| Le service `gateway` redémarre en boucle | La ligne `command: python gateway.py` manquait dans `docker-compose.yml`. |
| Le nœud PostgreSQL de Node-RED affiche « The server does not support SSL connections » | Désactiver l'option SSL dans la configuration du serveur PostgreSQL du nœud. |
| Un bouton du dashboard déclenche « Invalid topic » | Le topic n'arrivait pas depuis le bouton. L'équipement est maintenant indiqué dans le payload, et la fonction construit le topic. |
| Alertes d'intrusion répétées chaque minute | La passerelle renvoie l'état toutes les 60 s. Le scénario 2 retient l'état précédent de la porte. |