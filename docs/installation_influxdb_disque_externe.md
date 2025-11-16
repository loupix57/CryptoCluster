# Installation et configuration InfluxDB sur disque externe

## Vue d'ensemble

Guide complet pour installer et configurer InfluxDB sur Raspberry Pi avec un disque dur externe monté sur `/mnt/sda1`, optimisé pour la collecte de données crypto depuis plusieurs exchanges (CCXT) avec RedisTimeSeries.

## Architecture de stockage

### Flux de données

```
[RedisTimeSeries] → Buffer temps réel (1-3 jours en RAM)
    ↓ (batch toutes les 5-10s)
[InfluxDB] → Historique (7-15 jours sur /mnt/sda1)
```

### Disque externe sur /mnt/sda1

Le disque dur externe stocke toutes les données InfluxDB pour libérer l'espace de la carte SD du Raspberry Pi et améliorer les performances d'écriture.

**Structure** :
- `/mnt/sda1` : Point de montage du disque dur externe
- `/mnt/sda1/influxdb` : Répertoire principal InfluxDB
- Données, métadonnées, WAL (Write-Ahead Log) sur le disque externe

## Préparation du disque externe

### 1. Vérifier que le disque est détecté

```bash
# Lister les disques disponibles
lsblk

# Vérifier le disque sda1
sudo fdisk -l /dev/sda1
```

### 2. Formater le disque (si nécessaire)

Si le disque n'est pas formaté ou que tu veux repartir de zéro :

```bash
# ATTENTION : Cela efface toutes les données sur /dev/sda1
# Vérifie bien que c'est le bon disque avant !

# Formater en ext4 (recommandé pour Linux)
sudo mkfs.ext4 -F /dev/sda1

# Ou en ext4 avec label
sudo mkfs.ext4 -F -L influxdb /dev/sda1
```

### 3. Créer le point de montage

```bash
# Créer le répertoire de montage
sudo mkdir -p /mnt/sda1

# Donner les permissions au répertoire
sudo chown $USER:$USER /mnt/sda1
sudo chmod 755 /mnt/sda1
```

### 4. Monter le disque

```bash
# Monter le disque
sudo mount /dev/sda1 /mnt/sda1

# Vérifier le montage
df -h | grep sda1
```

### 5. Montage automatique au démarrage

Pour que le disque se monte automatiquement au démarrage :

```bash
# Obtenir l'UUID du disque
sudo blkid /dev/sda1

# Éditer /etc/fstab
sudo nano /etc/fstab

# Ajouter cette ligne (remplace UUID par celui de ton disque) :
# UUID=xxxx-xxxx-xxxx /mnt/sda1 ext4 defaults,noatime 0 2

# Ou avec le label si tu l'as créé :
# LABEL=influxdb /mnt/sda1 ext4 defaults,noatime 0 2
```

Les options importantes :
- `defaults` : Options de montage standard
- `noatime` : Ne pas mettre à jour les timestamps d'accès (améliore les performances)

**Tester le montage automatique** :
```bash
sudo mount -a
```

### 6. Optimisations du disque externe

Pour améliorer les performances d'écriture sur le disque externe :

```bash
# Vérifier les options de montage actuelles
mount | grep sda1

# Configurer les options dans /etc/fstab pour de meilleures performances :
# UUID=xxxx-xxxx-xxxx /mnt/sda1 ext4 defaults,noatime,commit=60 0 2
```

Option `commit=60` : Force l'écriture toutes les 60 secondes au lieu de 5 secondes par défaut. Réduit les écritures disque mais augmente le risque de perte en cas de panne (acceptable pour des données de marché).

## Installation d'InfluxDB

### Méthode 1 : Installation via apt (recommandé - plus simple)

InfluxDB 1.8 peut être installé via le dépôt officiel. C'est la méthode la plus simple et la plus fiable.

```bash
# Ajouter la clé GPG d'InfluxData
wget -qO- https://repos.influxdata.com/influxdb.key | sudo apt-key add -

# Détecter la version de Debian (pour le dépôt)
source /etc/os-release

# Ajouter le dépôt InfluxData (ajuster selon ta version de Debian)
echo "deb https://repos.influxdata.com/debian ${VERSION_CODENAME:-stable} stable" | sudo tee /etc/apt/sources.list.d/influxdb.list

# Pour Raspberry Pi OS (basé sur Debian), utiliser généralement :
# echo "deb https://repos.influxdata.com/debian stable main" | sudo tee /etc/apt/sources.list.d/influxdb.list

# Mettre à jour les paquets
sudo apt update

# Installer InfluxDB 1.8 (spécifier la version si besoin)
sudo apt install influxdb=1.8.10-1

# Si la version 1.8.10 n'est pas disponible, installer la dernière 1.8.x disponible
# sudo apt install influxdb

# Vérifier l'installation
influxd version
influx version
```

**Si la version installée est trop récente (2.x), tu peux forcer la version 1.8 :**

```bash
# Lister les versions disponibles
apt-cache madison influxdb

# Installer une version 1.8.x spécifique
sudo apt install influxdb=1.8.10-1
```

### Méthode 2 : Téléchargement direct du package .deb

Si apt ne fonctionne pas ou si tu veux installer directement un package .deb :

```bash
# Aller dans un répertoire temporaire
cd /tmp

# Vérifier ton architecture
uname -m
# Pour RPi 3B+ : armv7l (ARM 32 bits) → utiliser armhf
# Pour RPi 4 64 bits : aarch64 → utiliser arm64

# Pour ARM 32 bits (RPi 3B+) :
wget https://dl.influxdata.com/influxdb/releases/influxdb_1.8.10_armhf.deb

# Pour ARM 64 bits (RPi 4 64 bits) :
# wget https://dl.influxdata.com/influxdb/releases/influxdb_1.8.10_arm64.deb

# Installer le package .deb
sudo dpkg -i influxdb_1.8.10_armhf.deb

# Si erreur de dépendances, installer les dépendances manquantes
sudo apt-get install -f

# Vérifier l'installation
influxd version
influx version
```

**Alternative : Télécharger un fichier tar.gz depuis dl.influxdata.com**

Si le .deb ne fonctionne pas :

```bash
cd /tmp

# Télécharger l'archive tar.gz
wget https://dl.influxdata.com/influxdb/releases/influxdb-1.8.10_linux_armhf.tar.gz

# Extraire l'archive
tar xvfz influxdb-1.8.10_linux_armhf.tar.gz

# Copier les binaires dans /usr/local/bin
sudo cp influxdb-1.8.10_1/usr/bin/* /usr/local/bin/

# Vérifier l'installation
influxd version
influx version
```

### Méthode 3 : Compiler depuis les sources (avancé)

Si aucune autre méthode ne fonctionne, tu peux compiler depuis les sources (long et complexe) :

```bash
# Installer les dépendances de compilation
sudo apt install -y build-essential git golang-go

# Cloner le repo InfluxDB
cd /tmp
git clone https://github.com/influxdata/influxdb.git
cd influxdb

# Changer vers la version 1.8
git checkout v1.8.10

# Compiler (peut prendre 30-60 minutes sur un RPi)
make
```

**Recommandation :** Utilise la **Méthode 1 (apt)** en premier, c'est la plus simple et la plus fiable.

### Créer la structure de répertoires sur le disque externe

Après avoir installé InfluxDB (quelle que soit la méthode utilisée), créer la structure de répertoires sur le disque externe :

```bash
# Créer le répertoire principal InfluxDB sur le disque externe
sudo mkdir -p /mnt/sda1/influxdb

# Créer les sous-répertoires
sudo mkdir -p /mnt/sda1/influxdb/data
sudo mkdir -p /mnt/sda1/influxdb/meta
sudo mkdir -p /mnt/sda1/influxdb/wal

# Donner les permissions à l'utilisateur influxdb (sera créé ensuite)
# Pour l'instant, on donne les permissions au groupe pi
sudo chown -R $USER:$USER /mnt/sda1/influxdb
sudo chmod -R 755 /mnt/sda1/influxdb
```

### Créer l'utilisateur système pour InfluxDB

Si tu as installé via apt (Méthode 1), l'utilisateur `influxdb` est créé automatiquement. Sinon, le créer manuellement :

```bash
# Créer l'utilisateur influxdb (seulement si pas déjà créé)
sudo useradd -rs /bin/false influxdb

# Donner la propriété des répertoires à influxdb
sudo chown -R influxdb:influxdb /mnt/sda1/influxdb
```

### Générer la configuration

Si tu as installé via apt (Méthode 1), le fichier de configuration est déjà créé dans `/etc/influxdb/influxdb.conf`. Sinon, le générer :

```bash
# Créer le répertoire de configuration
sudo mkdir -p /etc/influxdb

# Générer le fichier de configuration par défaut
sudo influxd config > /etc/influxdb/influxdb.conf

# Éditer la configuration
sudo nano /etc/influxdb/influxdb.conf
```

## Configuration InfluxDB pour ce projet

### Configuration optimisée pour Raspberry Pi + disque externe

Voici les sections importantes à modifier dans `/etc/influxdb/influxdb.conf` :

```bash
# Éditer la configuration
sudo nano /etc/influxdb/influxdb.conf
```

#### Section [meta]

```conf
[meta]
  # Répertoire des métadonnées sur le disque externe
  dir = "/mnt/sda1/influxdb/meta"
  
  # Retention pour les métadonnées (7 jours)
  retention-autocreate = true
```

#### Section [data]

```conf
[data]
  # Répertoire des données sur le disque externe
  dir = "/mnt/sda1/influxdb/data"
  
  # Répertoire WAL (Write-Ahead Log) sur le disque externe
  wal-dir = "/mnt/sda1/influxdb/wal"
  
  # Optimisations pour Raspberry Pi
  # Taille max des fichiers de données (10 Mo au lieu de 268 Mo par défaut)
  # Plus petit = moins de RAM utilisée
  max-values-per-tag = 100000
  
  # Compression (recommandé pour économiser l'espace)
  index-version = "tsi1"
```

#### Section [coordinator]

```conf
[coordinator]
  # Délai max pour les requêtes (30s au lieu de 10s par défaut)
  # Permet de gérer les requêtes lourdes sur Pi
  query-timeout = "30s"
  
  # Nombre max de requêtes simultanées (limité pour Pi)
  max-concurrent-queries = 5
  
  # Taille max des requêtes SELECT (50 Mo)
  max-select-point = 50000000
  
  # Taille max des requêtes SELECT (series)
  max-select-series = 10000
```

#### Section [retention]

```conf
[retention]
  # Vérifier les politiques de rétention toutes les 30 minutes
  check-interval = "30m"
```

#### Section [monitor]

```conf
[monitor]
  # Désactiver le monitoring par défaut (économise des ressources)
  store-enabled = false
```

#### Section [http]

```conf
[http]
  # Activer le serveur HTTP (pour les requêtes API)
  enabled = true
  
  # Écouter sur toutes les interfaces (pour accès multi-Pi)
  bind-address = ":8086"
  
  # Auth désactivé par défaut (on peut l'activer plus tard)
  auth-enabled = false
  
  # Log des requêtes (utile pour debug)
  log-enabled = true
  
  # Timeout pour les requêtes HTTP (30s)
  write-timeout = "30s"
```

### Configuration complète optimisée

Voici un fichier de configuration complet optimisé pour ce projet :

```conf
reporting-disabled = false
bind-address = ":8088"

[meta]
  dir = "/mnt/sda1/influxdb/meta"
  retention-autocreate = true
  logging-enabled = true

[data]
  dir = "/mnt/sda1/influxdb/data"
  wal-dir = "/mnt/sda1/influxdb/wal"
  wal-fsync-delay = "0s"
  index-version = "tsi1"
  trace-logging-enabled = false
  query-log-enabled = true
  cache-max-memory-size = 104857600
  cache-snapshot-memory-size = 26214400
  cache-snapshot-write-cold-duration = "10m"
  compact-full-write-cold-duration = "4h"
  max-concurrent-compactions = 2
  compact-throughput = 50331648
  compact-throughput-burst = 50331648
  max-index-log-file-size = 1048576
  series-id-set-cache-size = 100

[coordinator]
  write-timeout = "10s"
  max-concurrent-queries = 5
  query-timeout = "30s"
  log-queries-after = "10s"
  max-select-point = 50000000
  max-select-series = 10000
  max-select-buckets = 0

[retention]
  enabled = true
  check-interval = "30m"

[shard-precreation]
  enabled = true
  check-interval = "10m"
  advance-period = "30m"

[monitor]
  store-enabled = false
  store-database = "_internal"
  store-interval = "10s"

[http]
  enabled = true
  bind-address = ":8086"
  auth-enabled = false
  log-enabled = true
  write-tracing = false
  pprof-enabled = false
  pprof-auth-enabled = false
  debug-pprof-enabled = false
  ping-auth-enabled = false
  max-row-limit = 10000
  max-connection-limit = 0
  shared-secret = ""
  realm = "InfluxDB"
  access-log-path = ""
  
[logging]
  format = "auto"
  level = "info"
  suppress-logo = false
```

## Création du service systemd

**Si tu as installé via apt (Méthode 1) :** Le service `influxdb.service` est déjà créé automatiquement. Tu n'as pas besoin de créer le fichier de service. Si le binaire est dans `/usr/bin/influxd` (standard avec apt), tout devrait fonctionner directement.

**Si tu as installé depuis les binaires (Méthode 2) ou compilé (Méthode 3) :** Créer le fichier de service manuellement :

```bash
sudo nano /etc/systemd/system/influxdb.service
```

Contenu du fichier :

```ini
[Unit]
Description=InfluxDB is an open-source, distributed, time series database
Documentation=https://docs.influxdata.com/influxdb/
After=network-online.target
Wants=network-online.target

[Service]
User=influxdb
Group=influxdb
LimitNOFILE=65536
EnvironmentFile=-/etc/default/influxdb
ExecStart=/usr/local/bin/influxd -config /etc/influxdb/influxdb.conf
KillMode=control-group
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

**Si tu as installé via apt mais que le binaire est dans `/usr/local/bin/influxd` :** Modifier le service existant avec un override :

```bash
# Créer un override pour le service influxdb
sudo systemctl edit influxdb
```

Dans l'éditeur, ajouter :

```ini
[Service]
ExecStart=
ExecStart=/usr/local/bin/influxd -config /etc/influxdb/influxdb.conf
```

### Activer et démarrer le service

```bash
# Recharger systemd pour prendre en compte le nouveau service
sudo systemctl daemon-reload

# Activer InfluxDB au démarrage
sudo systemctl enable influxdb

# Démarrer InfluxDB
sudo systemctl start influxdb

# Vérifier le statut
sudo systemctl status influxdb
```

### Vérifier que InfluxDB fonctionne

```bash
# Vérifier que le processus tourne
ps aux | grep influxd

# Vérifier que le port 8086 est en écoute
sudo netstat -tlnp | grep 8086

# Tester la connexion
curl -i http://localhost:8086/ping
```

## Configuration de l'accès externe et firewall

### Configurer InfluxDB pour accepter les connexions externes

Par défaut, InfluxDB écoute sur toutes les interfaces (`0.0.0.0`) au port 8086. Vérifier la configuration :

```bash
# Vérifier la configuration InfluxDB
sudo nano /etc/influxdb/influxdb.conf
```

Dans la section `[http]`, vérifier que :

```conf
[http]
  enabled = true
  bind-address = ":8086"  # Écoute sur toutes les interfaces (0.0.0.0:8086)
  
  # OU pour écouter sur une IP spécifique :
  # bind-address = "192.168.1.10:8086"
```

Si besoin de modifier, redémarrer InfluxDB :

```bash
sudo systemctl restart influxdb
```

### Configurer ufw (firewall) pour InfluxDB

```bash
# Vérifier si ufw est installé et activé
sudo ufw status

# Si ufw n'est pas installé :
sudo apt install ufw

# Activer ufw si pas déjà fait
sudo ufw enable

# Autoriser le port InfluxDB (8086) depuis le réseau local uniquement
# Remplacer 192.168.1.0/24 par ton réseau local
sudo ufw allow from 192.168.1.0/24 to any port 8086 proto tcp

# OU autoriser depuis une IP spécifique uniquement (plus sécurisé)
# sudo ufw allow from 192.168.1.10 to any port 8086 proto tcp

# OU autoriser depuis toutes les IP (moins sécurisé, à éviter)
# sudo ufw allow 8086/tcp

# Vérifier les règles ajoutées
sudo ufw status numbered

# Tester depuis une autre machine (remplacer par l'IP du Pi)
# curl -i http://192.168.1.10:8086/ping
```

**Sécurité recommandée :**
- Limiter l'accès au réseau local uniquement (`192.168.1.0/24`)
- Activer l'authentification InfluxDB si exposé sur le réseau (voir section authentification ci-dessous)
- N'exposer InfluxDB sur Internet que si vraiment nécessaire (et avec authentification + HTTPS)

### Activer l'authentification InfluxDB (optionnel mais recommandé)

Si tu exposes InfluxDB sur le réseau, activer l'authentification :

```bash
# Éditer la configuration
sudo nano /etc/influxdb/influxdb.conf
```

Modifier dans `[http]` :

```conf
[http]
  auth-enabled = true
```

Redémarrer InfluxDB :

```bash
sudo systemctl restart influxdb
```

Créer un utilisateur admin :

```bash
influx
CREATE USER admin WITH PASSWORD 'ton_mot_de_passe_securise' WITH ALL PRIVILEGES
GRANT ALL PRIVILEGES ON crypto TO admin
exit
```

Pour se connecter avec authentification :

```bash
# En ligne de commande
influx -username admin -password 'ton_mot_de_passe_securise'

# Depuis Python
from influxdb import InfluxDBClient
client = InfluxDBClient(
    host='192.168.1.10',
    port=8086,
    username='admin',
    password='ton_mot_de_passe_securise',
    database='crypto'
)
```

## Configuration de la base de données crypto

### Créer la base de données

```bash
# Se connecter au shell InfluxDB
influx

# Dans le shell InfluxDB :
# Créer la base de données
CREATE DATABASE crypto

# Vérifier que la base existe
SHOW DATABASES

# Utiliser la base crypto
USE crypto

# Quitter
exit
```

### Créer les politiques de rétention

Les politiques de rétention définissent combien de temps les données sont conservées.

```bash
# Se connecter au shell InfluxDB
influx

# Dans le shell InfluxDB :
USE crypto

# Politique de rétention pour les ticks (15 jours)
CREATE RETENTION POLICY "ticks_15d" ON "crypto" DURATION 15d REPLICATION 1 DEFAULT

# Politique de rétention pour les bougies (90 jours)
CREATE RETENTION POLICY "candles_90d" ON "crypto" DURATION 90d REPLICATION 1

# Vérifier les politiques
SHOW RETENTION POLICIES ON crypto

exit
```

### Schémas de données pour ce projet

#### Measurement : ticks

Structure pour stocker les ticks (prix instantanés) :

```sql
-- Tags (indexés pour requêtes rapides)
exchange  : binance, coinbase, kraken, etc.
symbol    : BTC/USDT, ETH/USDT, etc.

-- Fields (valeurs numériques)
price     : float (prix)
volume    : float (volume)
bid       : float (prix d'achat)
ask       : float (prix de vente)

-- Time
timestamp : nanosecondes (fourni automatiquement)
```

#### Measurement : candles

Structure pour stocker les bougies OHLCV :

```sql
-- Tags (indexés)
exchange  : binance, coinbase, kraken, etc.
symbol    : BTC/USDT, ETH/USDT, etc.
timeframe : 1s, 1m, 5m, 1h, etc.

-- Fields
open      : float (prix d'ouverture)
high      : float (prix maximum)
low       : float (prix minimum)
close     : float (prix de clôture)
volume    : float (volume)

-- Time
timestamp : début de la bougie (nanosecondes)
```

## Optimisations pour Raspberry Pi

### Limites matérielles du Pi

- **RAM** : 1-4 Go selon le modèle (limiter la consommation mémoire)
- **CPU** : 4 cœurs ARM (éviter les requêtes trop lourdes)
- **USB 2.0** : ~35 Mo/s (bottleneck pour écritures disque)
- **Carte SD** : Limité en écritures (d'où l'utilisation d'un disque externe)

### Optimisations de configuration

Dans `/etc/influxdb/influxdb.conf` :

```conf
[data]
  # Réduire la taille du cache mémoire (100 Mo au lieu de 1 Go par défaut)
  cache-max-memory-size = 104857600
  
  # Réduire les snapshots mémoire (25 Mo)
  cache-snapshot-memory-size = 26214400
  
  # Compactions moins fréquentes (toutes les 4h)
  compact-full-write-cold-duration = "4h"
  
  # Limiter les compactions simultanées (2 au lieu de 4)
  max-concurrent-compactions = 2
```

### Optimisations d'écriture

Pour améliorer les performances d'écriture depuis RedisTimeSeries :

1. **Écrire par batch** : Regrouper plusieurs points avant d'écrire
2. **Utiliser la compression** : Les données sont compressées automatiquement
3. **Limiter la précision** : Utiliser des timestamps en microsecondes plutôt qu'en nanosecondes si possible

## Script de test d'écriture

Créer un script pour tester les performances d'écriture :

```bash
nano ~/test_influxdb_write.py
```

```python
#!/usr/bin/env python3
"""Script de test d'écriture dans InfluxDB"""

from influxdb import InfluxDBClient
import time
import random

# Connexion à InfluxDB
client = InfluxDBClient(
    host='localhost',
    port=8086,
    database='crypto'
)

# Générer des points de test
points = []
for i in range(1000):
    point = {
        "measurement": "ticks",
        "tags": {
            "exchange": "binance",
            "symbol": "BTC/USDT"
        },
        "fields": {
            "price": 50000 + random.uniform(-100, 100),
            "volume": random.uniform(10, 100)
        },
        "time": int(time.time() * 1000000000) + i  # nanosecondes
    }
    points.append(point)

# Test d'écriture
start = time.time()
client.write_points(points)
end = time.time()

print(f"Écrit {len(points)} points en {end - start:.2f} secondes")
print(f"Taux : {len(points) / (end - start):.0f} points/seconde")
```

Exécuter le test :

```bash
chmod +x ~/test_influxdb_write.py
python3 ~/test_influxdb_write.py
```

## Monitoring et maintenance

### Vérifier l'espace disque

```bash
# Vérifier l'espace utilisé sur /mnt/sda1
df -h /mnt/sda1

# Vérifier la taille des données InfluxDB
du -sh /mnt/sda1/influxdb/*
```

### Vérifier les statistiques InfluxDB

```bash
# Se connecter au shell
influx

# Voir les statistiques de la base crypto
USE crypto
SHOW STATS

# Voir le nombre de points par measurement
SHOW MEASUREMENTS

# Compter les points dans ticks (peut être long)
SELECT COUNT(*) FROM ticks
```

### Nettoyage manuel des données anciennes

Si tu veux supprimer des données avant la fin de la rétention :

```bash
influx

USE crypto

# Supprimer les ticks plus anciens que 10 jours
DELETE FROM ticks WHERE time < now() - 10d

# Supprimer les bougies plus anciennes que 60 jours
DELETE FROM candles WHERE time < now() - 60d
```

## Configuration multi-Pi (optionnel)

Si tu utilises plusieurs Raspberry Pi avec InfluxDB sur chacun :

### Pi avec InfluxDB (Worker)

Chaque Pi Worker a son propre InfluxDB sur son disque externe local.

**Configuration** :
- InfluxDB écoute sur `0.0.0.0:8086` (toutes les interfaces)
- Firewall ouvert pour le port 8086 depuis le réseau local
- Base de données `crypto` créée sur chaque Pi

### Accès depuis le Pi orchestrateur

Depuis le Pi orchestrateur (qui a RedisTimeSeries), se connecter à InfluxDB distant :

```python
from influxdb import InfluxDBClient

# Connexion à InfluxDB distant (Pi 2)
influx_pi2 = InfluxDBClient(
    host='192.168.1.12',  # IP du Pi 2
    port=8086,
    database='crypto'
)

# Écrire des données
influx_pi2.write_points([...])
```

### Ouvrir le firewall

Sur chaque Pi avec InfluxDB, suivre la section **"Configuration de l'accès externe et firewall"** ci-dessus pour configurer ufw. La commande principale est :

```bash
# Autoriser le port 8086 depuis le réseau local
sudo ufw allow from 192.168.1.0/24 to any port 8086 proto tcp

# Ou autoriser depuis une IP spécifique
sudo ufw allow from 192.168.1.10 to any port 8086 proto tcp
```

## Dépannage

### InfluxDB ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u influxdb -n 50

# Vérifier les permissions
ls -la /mnt/sda1/influxdb

# Vérifier que le disque est monté
df -h | grep sda1
```

### Erreur de permissions

```bash
# Donner les bonnes permissions
sudo chown -R influxdb:influxdb /mnt/sda1/influxdb
sudo chmod -R 755 /mnt/sda1/influxdb
```

### Disque plein

```bash
# Vérifier l'espace
df -h /mnt/sda1

# Nettoyer les données anciennes (voir section nettoyage)
# Ou réduire la rétention dans les politiques
```

### Performances lentes

1. Vérifier les écritures simultanées (limiter à 5-10 batch/seconde)
2. Vérifier l'espace disque (moins de 10% libre = performances dégradées)
3. Vérifier les compactions (si trop fréquentes, augmenter `compact-full-write-cold-duration`)

## Commandes utiles

### Gestion du service

```bash
# Démarrer InfluxDB
sudo systemctl start influxdb

# Arrêter InfluxDB
sudo systemctl stop influxdb

# Redémarrer InfluxDB
sudo systemctl restart influxdb

# Voir les logs en temps réel
sudo journalctl -u influxdb -f

# Vérifier le statut
sudo systemctl status influxdb
```

### Requêtes InfluxDB

```bash
# Se connecter au shell
influx

# Dans le shell :
USE crypto

# Voir les 10 derniers ticks de BTC/USDT sur Binance
SELECT * FROM ticks WHERE exchange='binance' AND symbol='BTC/USDT' ORDER BY time DESC LIMIT 10

# Voir les bougies 1m
SELECT * FROM candles WHERE timeframe='1m' ORDER BY time DESC LIMIT 10

# Compter les points par exchange
SELECT COUNT(*) FROM ticks GROUP BY exchange
```

## Prochaines étapes

1. Installer InfluxDB selon ce guide
2. Configurer le disque externe sur /mnt/sda1
3. Créer la base de données `crypto`
4. Configurer les politiques de rétention
5. Tester les écritures avec le script de test
6. Intégrer avec le code de synchronisation RedisTimeSeries → InfluxDB
7. Configurer les agrégations continues pour créer les bougies automatiquement

Une fois InfluxDB installé et configuré, tu peux développer le code Python pour synchroniser les données depuis RedisTimeSeries vers InfluxDB toutes les 5-10 secondes.

