# Database cursor bases for data
_Exported on 11/3/2025 at 00:57:49 GMT+1 from Cursor (2.0.43)_

---

**User**

@cursor_bases_de_donn_es_pour_donn_es_fi.md 

---

**Cursor**

Lecture du fichier pour voir ce qu'on peut en faire.


C’est une conversation exportée de Cursor sur les bases de données pour données financières, notamment pour un Raspberry Pi 3B+.

Que veux-tu en faire ?
- Réorganiser ou améliorer le format (structurer en sections)
- Créer un guide/résumé plus pratique
- Extraire les recommandations clés sous forme de checklist
- Autre (précise)

Tu peux aussi m’indiquer le contexte de ce projet pour que je propose quelque chose de plus ciblé.

---

**User**

InfluxDB 1.8 (armhf) c'est quoi, comment ça marche, etc ...

---

**Cursor**

Vérification dans le projet de références à InfluxDB ou à des configurations de bases de données pour données financières.


Résumé sur InfluxDB 1.8 (armhf) :

C’est quoi ?

InfluxDB est une base de données spécialisée dans les séries temporelles (Time Series Database). Elle stocke des données associées à un timestamp (ex. prix, température, métriques), ce qui convient bien aux données financières (ticks, bougies).

Pourquoi la version 1.8 ?

- 1.8 est la dernière de la branche 1.x (open source, stable).
- 2.x change le modèle (licence, API) ; pour un Pi 3B+, 1.8 est plus simple et suffisant.
- armhf signifie ARM hard float (ARMv7), adapté au Raspberry Pi 3B+.

Comment ça marche ?

1) Structure :
- Database : conteneur principal.
- Retention Policy (RP) : durée de conservation des données.
- Measurement : équivalent d’une table (ex. "ticks", "candles").
- Tags : métadonnées indexées (ex. symbol="BTC/USD").
- Fields : valeurs numériques (ex. price, volume).
- Points : une mesure à un instant donné.

2) Exemple pour des données financières :

```python
# Un point de données ressemble à ça :
measurement: "ticks"
tags: symbol=BTC/USD, exchange=binance
fields: price=45000.50, volume=1.234
timestamp: 2025-01-15T10:30:45Z
```

3) Écriture :
- Par lots (batch) pour de meilleures performances.
- Compression automatique sur disque.
- Indexation rapide par timestamp.

Avantages sur un Raspberry Pi 3B+ :
- Léger en mémoire (tourne avec ~100-200 Mo).
- Binaire ARM natif disponible.
- Ingestion rapide avec écriture par batch.
- Continuous Queries (CQ) : agrégation automatique (ex. ticks → bougies 1m).
- Retention Policy : suppression automatique des vieilles données.

Installation sur Raspberry Pi :

Je peux préparer un guide d’installation et de configuration adapté au Pi 3B+ avec des exemples concrets. Je le crée ?


```python
# Un point de données ressemble à ça :
measurement: "ticks"
tags: symbol=BTC/USD, exchange=binance
fields: price=45000.50, volume=1.234
timestamp: 2025-01-15T10:30:45Z
```

**Exemple concret d'utilisation :**

Imagine que tu collectes des ticks de crypto. Avec InfluxDB 1.8, ça donnerait ça :

**Écriture de données (en Python) :**
```python
# Batch de ticks à envoyer
points = [
    {
        "measurement": "ticks",
        "tags": {"symbol": "BTC/USD", "exchange": "binance"},
        "fields": {"price": 45000.50, "volume": 1.234},
        "time": timestamp1
    },
    {
        "measurement": "ticks",
        "tags": {"symbol": "BTC/USD", "exchange": "binance"},
        "fields": {"price": 45001.20, "volume": 0.567},
        "time": timestamp2
    },
    # ... plus de ticks
]
# Tu envoies tout d'un coup (batch), pas un par un
client.write_points(points)
```

**Requête pour récupérer des données :**
```sql
-- Récupérer les ticks d'aujourd'hui pour BTC/USD
SELECT price, volume 
FROM "ticks" 
WHERE "symbol" = 'BTC/USD' 
AND time > now() - 1d
```

**Continuous Query (CQ) pour créer des bougies automatiquement :**
```sql
-- Cette requête s'exécute automatiquement toutes les minutes
-- et crée des bougies OHLCV à partir des ticks
CREATE CONTINUOUS QUERY "candles_1m" 
ON "crypto_db"
BEGIN
  SELECT mean(price) as open,
         max(price) as high,
         min(price) as low,
         last(price) as close,
         sum(volume) as volume
  INTO "candles_1m"
  FROM "ticks"
  GROUP BY time(1m), symbol
END
```

**Retention Policy :**
```sql
-- Supprime automatiquement les ticks de plus de 7 jours
CREATE RETENTION POLICY "ticks_7d" 
ON "crypto_db" 
DURATION 7d 
REPLICATION 1 
DEFAULT
```

En résumé, InfluxDB 1.8 (armhf) est une TSDB légère pour Raspberry Pi, avec binaire ARM natif, ingestion rapide par batch, agrégations automatiques (bougies), et suppression automatique des vieilles données.

Tu veux que je t'aide à l'installer ou à configurer un schéma adapté à ton cas ? Dis-moi quel volume de données tu prévois et ce que tu veux faire avec.

```python
# Batch de ticks à envoyer
points = [
    {
        "measurement": "ticks",
        "tags": {"symbol": "BTC/USD", "exchange": "binance"},
        "fields": {"price": 45000.50, "volume": 1.234},
        "time": timestamp1
    },
    {
        "measurement": "ticks",
        "tags": {"symbol": "BTC/USD", "exchange": "binance"},
        "fields": {"price": 45001.20, "volume": 0.567},
        "time": timestamp2
    },
    # ... plus de ticks
]
# Tu envoies tout d'un coup (batch), pas un par un
client.write_points(points)
```

```python
# Batch de ticks à envoyer
points = [
    {
        "measurement": "ticks",
        "tags": {"symbol": "BTC/USD", "exchange": "binance"},
        "fields": {"price": 45000.50, "volume": 1.234},
        "time": timestamp1
    },
    {
        "measurement": "ticks",
        "tags": {"symbol": "BTC/USD", "exchange": "binance"},
        "fields": {"price": 45001.20, "volume": 0.567},
        "time": timestamp2
    },
    # ... plus de ticks
]
# Tu envoies tout d'un coup (batch), pas un par un
client.write_points(points)
```

```sql
-- Récupérer les ticks d'aujourd'hui pour BTC/USD
SELECT price, volume 
FROM "ticks" 
WHERE "symbol" = 'BTC/USD' 
AND time > now() - 1d
```

```sql
-- Cette requête s'exécute automatiquement toutes les minutes
-- et crée des bougies OHLCV à partir des ticks
CREATE CONTINUOUS QUERY "candles_1m" 
ON "crypto_db"
BEGIN
  SELECT mean(price) as open,
         max(price) as high,
         min(price) as low,
         last(price) as close,
         sum(volume) as volume
  INTO "candles_1m"
  FROM "ticks"
  GROUP BY time(1m), symbol
END
```

```sql
-- Supprime automatiquement les ticks de plus de 7 jours
CREATE RETENTION POLICY "ticks_7d" 
ON "crypto_db" 
DURATION 7d 
REPLICATION 1 
DEFAULT
```

---

**User**

compatible avec python3 ?

de plus, RedisTimeSeries fait il des bougies ?

---

**Cursor**

Oui, InfluxDB 1.8 est compatible avec Python 3 via le client officiel `influxdb`. Vérification de la compatibilité de RedisTimeSeries avec les bougies et recherche de détails dans le projet.


**1. InfluxDB 1.8 et Python 3**

Oui, c'est compatible avec Python 3. Tu utilises le client officiel `influxdb` (ou `influxdb-python`).

```python
# Installation
pip install influxdb

# Exemple d'utilisation
from influxdb import InfluxDBClient

client = InfluxDBClient(
    host='localhost',
    port=8086,
    database='crypto_db'
)

# Écrire des points
points = [{
    "measurement": "ticks",
    "tags": {"symbol": "BTC/USD"},
    "fields": {"price": 45000.50, "volume": 1.234},
    "time": "2025-01-15T10:30:45Z"
}]
client.write_points(points)

# Lire des données
result = client.query('SELECT * FROM ticks WHERE time > now() - 1h')
```

Le client fonctionne avec Python 3.5+, donc pas de souci.

**2. RedisTimeSeries et les bougies**

Non, RedisTimeSeries ne fait pas de bougies automatiquement. Il stocke des séries temporelles (valeurs + timestamps) mais pas d'agrégations OHLCV automatiques.

Tu peux quand même créer des bougies, mais il faut les calculer toi-même en Python :

```python
import redis
from redis import Redis
from redistimeseries.client import Client

rts = Client(redis.Redis())

# Tu stockes les ticks
rts.add("tick:BTC/USD:price", timestamp_ms, price)

# Pour faire une bougie, tu récupères les données d'une fenêtre
# et tu calcules min/max/mean/first/last toi-même
data = rts.range("tick:BTC/USD:price", start_time, end_time)

# Puis tu calcules OHLCV
open_price = data[0][1] if data else None
close_price = data[-1][1] if data else None
high = max([v[1] for v in data])
low = min([v[1] for v in data])
volume = sum([...])  # si tu stockes le volume séparément
```

**Comparaison rapide :**

- **InfluxDB** : Continuous Queries (CQ) pour générer automatiquement des bougies. Tu définis la requête une fois, elle s'exécute en continu. Plus pratique.
- **RedisTimeSeries** : Pas d'agrégation automatique. Tu dois écrire un script Python qui tourne en arrière-plan (ex. toutes les minutes) pour calculer et stocker les bougies. C'est faisable, mais plus de boulot.

**En résumé :**
- InfluxDB : oui Python 3, et bougies automatiques via CQ.
- RedisTimeSeries : oui Python 3 (via `redistimeseries`), mais pas de bougies automatiques — à faire manuellement.

Si tu veux des bougies automatiques sur ton RPi 3B+, InfluxDB est plus adapté. Si tu préfères juste stocker des ticks et gérer toi-même, RedisTimeSeries est une option.

Tu veux que je te montre comment configurer les Continuous Queries dans InfluxDB pour générer des bougies automatiquement ?

```python
# Installation
pip install influxdb

# Exemple d'utilisation
from influxdb import InfluxDBClient

client = InfluxDBClient(
    host='localhost',
    port=8086,
    database='crypto_db'
)

# Écrire des points
points = [{
    "measurement": "ticks",
    "tags": {"symbol": "BTC/USD"},
    "fields": {"price": 45000.50, "volume": 1.234},
    "time": "2025-01-15T10:30:45Z"
}]
client.write_points(points)

# Lire des données
result = client.query('SELECT * FROM ticks WHERE time > now() - 1h')
```

```python
import redis
from redis import Redis
from redistimeseries.client import Client

rts = Client(redis.Redis())

# Tu stockes les ticks
rts.add("tick:BTC/USD:price", timestamp_ms, price)

# Pour faire une bougie, tu récupères les données d'une fenêtre
# et tu calcules min/max/mean/first/last toi-même
data = rts.range("tick:BTC/USD:price", start_time, end_time)

# Puis tu calcules OHLCV
open_price = data[0][1] if data else None
close_price = data[-1][1] if data else None
high = max([v[1] for v in data])
low = min([v[1] for v in data])
volume = sum([...])  # si tu stockes le volume séparément
```

---

**User**

InfluxDB 1.8 peut il faire du temps reel par messagerie comme pub sub de redis, ou faut il à chaque fois faire un rappel complet ?

---

**Cursor**

Recherche des fonctionnalités de streaming et de pub/sub dans InfluxDB 1.8.


**InfluxDB 1.8 n'a pas de pub/sub natif comme Redis.**

Il faut soit faire du polling (requêtes répétées), soit utiliser d'autres mécanismes.

**Options pour du temps réel avec InfluxDB 1.8 :**

1. **Polling (requêtes répétées)**
   - Ton app interroge InfluxDB toutes les X secondes pour récupérer les nouvelles données.
   - Simple, mais inefficace : tu récupères des données déjà vues, latence liée à l’intervalle.
   ```python
   # Exemple de polling toutes les 1 seconde
   while True:
       result = client.query('SELECT * FROM ticks WHERE time > now() - 1s')
       # Traiter les résultats
       time.sleep(1)
   ```

2. **Subscriptions (disponibles en 1.8, supprimées ensuite)**
   - InfluxDB peut pousser les nouvelles données vers un endpoint HTTP externe à chaque écriture.
   - Limité : ça envoie tout, pas de filtrage fin, et ça nécessite un service externe qui écoute.
   ```bash
   # Créer une subscription
   CREATE SUBSCRIPTION "sub_ticks" 
   ON "crypto_db"."autogen" 
   DESTINATIONS ALL 'http://mon-service:9090/receive'
   ```
   - Il faut un service qui écoute sur ce endpoint.

3. **Kapacitor (stream processing)**
   - Outil séparé d’InfluxData pour le stream processing.
   - Peut écouter InfluxDB et déclencher des actions (alerte, calcul, push vers autre système).
   - Lourd pour un RPi 3B+ (service supplémentaire).

**Comparaison avec Redis :**

**Redis Pub/Sub :**
```python
# Écrire dans RedisTimeSeries ET publier sur un channel
rts.add("tick:BTC/USD", timestamp, price)
r.publish("ticks:BTC/USD", json.dumps({"price": price, "time": timestamp}))

# Dans une autre app, s'abonner
pubsub = r.pubsub()
pubsub.subscribe("ticks:BTC/USD")
for message in pubsub.listen():
    # Reçoit les nouveaux ticks en temps réel
    print(message['data'])
```

**Architecture hybride recommandée pour le RPi :**

Si tu veux du temps réel + du stockage persistant :

```
1. Redis + RedisTimeSeries
   ├── Stockage ticks en temps réel (1-3 jours)
   └── Pub/Sub pour notifications temps réel

2. InfluxDB (en parallèle ou en batch)
   ├── Stockage historique (7-15 jours)
   └── Bougies automatiques via CQs

3. Un script Python qui :
   ├── Reçoit les ticks via Redis pub/sub (temps réel)
   ├── Les stocke aussi dans RedisTimeSeries
   └── Fait des batchs toutes les 5-10s vers InfluxDB
```

Ou plus simple, si tu veux rester léger :

```
- RedisTimeSeries pour le stockage
- Redis Pub/Sub pour le temps réel
- Un script Python qui calcule les bougies périodiquement
  et les stocke dans RedisTimeSeries aussi (ou dans des fichiers)
```

**En résumé :**
- **InfluxDB 1.8** : pas de pub/sub natif, il faut poller ou utiliser des subscriptions (limitées).
- **Redis + RedisTimeSeries** : pub/sub natif, adapté au temps réel.

Pour du temps réel sur un RPi 3B+, Redis + RedisTimeSeries est plus adapté. InfluxDB convient mieux pour le stockage historique et les bougies automatiques.

Tu veux que je te montre comment mettre en place cette architecture hybride ? Ou tu préfères rester sur Redis uniquement ?

```python
   # Exemple de polling toutes les 1 seconde
   while True:
       result = client.query('SELECT * FROM ticks WHERE time > now() - 1s')
       # Traiter les résultats
       time.sleep(1)
```

```shellscript
   # Créer une subscription
   CREATE SUBSCRIPTION "sub_ticks" 
   ON "crypto_db"."autogen" 
   DESTINATIONS ALL 'http://mon-service:9090/receive'
```

```python
# Écrire dans RedisTimeSeries ET publier sur un channel
rts.add("tick:BTC/USD", timestamp, price)
r.publish("ticks:BTC/USD", json.dumps({"price": price, "time": timestamp}))

# Dans une autre app, s'abonner
pubsub = r.pubsub()
pubsub.subscribe("ticks:BTC/USD")
for message in pubsub.listen():
    # Reçoit les nouveaux ticks en temps réel
    print(message['data'])
```

```plaintext
1. Redis + RedisTimeSeries
   ├── Stockage ticks en temps réel (1-3 jours)
   └── Pub/Sub pour notifications temps réel

2. InfluxDB (en parallèle ou en batch)
   ├── Stockage historique (7-15 jours)
   └── Bougies automatiques via CQs

3. Un script Python qui :
   ├── Reçoit les ticks via Redis pub/sub (temps réel)
   ├── Les stocke aussi dans RedisTimeSeries
   └── Fait des batchs toutes les 5-10s vers InfluxDB
```

```plaintext
- RedisTimeSeries pour le stockage
- Redis Pub/Sub pour le temps réel
- Un script Python qui calcule les bougies périodiquement
  et les stocke dans RedisTimeSeries aussi (ou dans des fichiers)
```

---

**User**

ont va mettre RedisTimeSeries  sur rpi3b+

redis 6.0

---

**Cursor**

Création d'un guide d'installation pour Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+.


Rédaction d'un guide d'installation pour Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+.


```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer les dépendances supplémentaires
sudo apt install -y git build-essential python3-dev

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Compiler (peut prendre 5-10 minutes)
make

# Copier le module compilé
sudo cp bin/linux-armv7l/redistimeseries.so /usr/lib/redis/

# Ou directement dans le répertoire Redis si compilation depuis sources
sudo cp bin/linux-armv7l/redistimeseries.so /usr/local/lib/redis/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /usr/lib/redis/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /usr/lib/redis/redistimeseries.so
# ou /usr/local/lib/redis/redistimeseries.so selon où tu l'as mis
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Module RedisTimeSeries non trouvé

```bash
# Vérifier que le fichier existe
ls -la /usr/lib/redis/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /usr/lib/redis/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.

```

Ajout d'un exemple de script Python pour utiliser RedisTimeSeries.


```python
"""
Exemples d'utilisation de RedisTimeSeries pour données financières
Compatible avec Redis 6.0 et RedisTimeSeries sur Raspberry Pi 3B+
"""

import redis
from redis import Redis
from redistimeseries.client import Client
import time
from datetime import datetime, timedelta
import json

# Configuration Redis
REDIS_HOST = '192.168.1.XXX'  # IP de ton RPi, ou 'localhost' si tu testes en local
REDIS_PORT = 6379
REDIS_DB = 0

# Initialiser les clients
r = Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)
rts = Client(redis_client=r)


# ============================================================================
# Exemple 1 : Stocker des ticks de prix
# ============================================================================

def creer_serie_tick(symbol: str, exchange: str, retention_jours: int = 7):
    """
    Crée une série temporelle pour stocker des ticks de prix.
    
    Args:
        symbol: Symbole de trading (ex: 'BTC/USD')
        exchange: Nom de l'exchange (ex: 'binance')
        retention_jours: Nombre de jours de rétention (défaut: 7)
    """
    retention_ms = retention_jours * 24 * 60 * 60 * 1000
    
    # Créer les séries pour prix et volume
    series_price = f"tick:{symbol}:price"
    series_volume = f"tick:{symbol}:volume"
    
    try:
        rts.create(
            series_price,
            retention_msecs=retention_ms,
            labels={
                'symbol': symbol,
                'exchange': exchange,
                'type': 'tick',
                'field': 'price'
            }
        )
        print(f"Série créée : {series_price}")
    except redis.exceptions.ResponseError as e:
        if "key already exists" in str(e):
            print(f"Série existe déjà : {series_price}")
        else:
            raise
    
    try:
        rts.create(
            series_volume,
            retention_msecs=retention_ms,
            labels={
                'symbol': symbol,
                'exchange': exchange,
                'type': 'tick',
                'field': 'volume'
            }
        )
        print(f"Série créée : {series_volume}")
    except redis.exceptions.ResponseError as e:
        if "key already exists" in str(e):
            print(f"Série existe déjà : {series_volume}")
        else:
            raise


def ajouter_tick(symbol: str, price: float, volume: float, timestamp_ms: int = None):
    """
    Ajoute un tick de prix et volume.
    
    Args:
        symbol: Symbole de trading
        price: Prix du tick
        volume: Volume du tick
        timestamp_ms: Timestamp en millisecondes (None = maintenant)
    """
    if timestamp_ms is None:
        timestamp_ms = int(time.time() * 1000)
    
    series_price = f"tick:{symbol}:price"
    series_volume = f"tick:{symbol}:volume"
    
    # Utiliser add pour un point, ou madd pour plusieurs points en batch
    rts.add(series_price, timestamp_ms, price)
    rts.add(series_volume, timestamp_ms, volume)


def ajouter_ticks_batch(symbol: str, ticks: list):
    """
    Ajoute plusieurs ticks en une seule opération (plus efficace).
    
    Args:
        symbol: Symbole de trading
        ticks: Liste de tuples [(timestamp_ms, price, volume), ...]
    """
    series_price = f"tick:{symbol}:price"
    series_volume = f"tick:{symbol}:volume"
    
    # Préparer les données pour madd (multiple add)
    price_points = [(ts, price) for ts, price, _ in ticks]
    volume_points = [(ts, vol) for ts, _, vol in ticks]
    
    if price_points:
        rts.madd([(series_price, price_points), (series_volume, volume_points)])


# ============================================================================
# Exemple 2 : Récupérer des données
# ============================================================================

def recuperer_dernier_tick(symbol: str):
    """Récupère le dernier tick stocké."""
    series_price = f"tick:{symbol}:price"
    series_volume = f"tick:{symbol}:volume"
    
    try:
        price_data = rts.get(series_price)
        volume_data = rts.get(series_volume)
        
        if price_data and volume_data:
            return {
                'timestamp': price_data[0],
                'price': price_data[1],
                'volume': volume_data[1]
            }
    except redis.exceptions.ResponseError:
        return None


def recuperer_range(symbol: str, start_time_ms: int, end_time_ms: int, aggregation: str = None):
    """
    Récupère une plage de données.
    
    Args:
        symbol: Symbole de trading
        start_time_ms: Timestamp de début en ms
        end_time_ms: Timestamp de fin en ms
        aggregation: Optionnel, ex: 'avg', 'min', 'max', 'sum' pour agréger
    """
    series_price = f"tick:{symbol}:price"
    
    try:
        if aggregation:
            # Avec agrégation (ex: moyenne sur 1 minute)
            data = rts.range(
                series_price,
                start_time_ms,
                end_time_ms,
                aggregation_type=aggregation,
                bucket_size_msec=60000  # 1 minute
            )
        else:
            # Données brutes
            data = rts.range(series_price, start_time_ms, end_time_ms)
        
        return [(timestamp, value) for timestamp, value in data]
    except redis.exceptions.ResponseError:
        return []


# ============================================================================
# Exemple 3 : Pub/Sub pour temps réel
# ============================================================================

def publier_tick_redis_pubsub(symbol: str, price: float, volume: float):
    """
    Stocke dans RedisTimeSeries ET publie sur un channel Redis Pub/Sub.
    Permet à d'autres apps de recevoir les ticks en temps réel.
    """
    timestamp_ms = int(time.time() * 1000)
    
    # Stocker dans RedisTimeSeries
    ajouter_tick(symbol, price, volume, timestamp_ms)
    
    # Publier sur un channel Redis
    channel = f"ticks:{symbol}"
    message = json.dumps({
        'symbol': symbol,
        'price': price,
        'volume': volume,
        'timestamp': timestamp_ms
    })
    
    r.publish(channel, message)


def abonner_ticks(symbol: str, callback):
    """
    S'abonne aux ticks d'un symbole via Redis Pub/Sub.
    
    Args:
        symbol: Symbole de trading
        callback: Fonction appelée à chaque nouveau tick: callback(data)
    """
    pubsub = r.pubsub()
    channel = f"ticks:{symbol}"
    pubsub.subscribe(channel)
    
    print(f"Abonné au channel : {channel}")
    
    try:
        for message in pubsub.listen():
            if message['type'] == 'message':
                data = json.loads(message['data'])
                callback(data)
    except KeyboardInterrupt:
        print("\nDésabonnement...")
    finally:
        pubsub.unsubscribe(channel)
        pubsub.close()


# ============================================================================
# Exemple 4 : Créer des bougies (OHLCV)
# ============================================================================

def creer_series_bougies(symbol: str, interval_secondes: int, retention_jours: int = 30):
    """
    Crée les séries pour stocker des bougies OHLCV.
    
    Args:
        symbol: Symbole de trading
        interval_secondes: Intervalle de la bougie (ex: 60 pour 1 minute)
        retention_jours: Rétention des bougies (défaut: 30 jours)
    """
    retention_ms = retention_jours * 24 * 60 * 60 * 1000
    interval_ms = interval_secondes * 1000
    
    fields = ['open', 'high', 'low', 'close', 'volume']
    
    for field in fields:
        series = f"candle:{symbol}:{interval_secondes}s:{field}"
        try:
            rts.create(
                series,
                retention_msecs=retention_ms,
                labels={
                    'symbol': symbol,
                    'type': 'candle',
                    'interval': f'{interval_secondes}s',
                    'field': field
                }
            )
            print(f"Série bougie créée : {series}")
        except redis.exceptions.ResponseError as e:
            if "key already exists" not in str(e):
                raise


def calculer_et_stocker_bougie(symbol: str, interval_secondes: int):
    """
    Calcule une bougie à partir des ticks récents et la stocke.
    À appeler périodiquement (ex: toutes les minutes).
    
    Args:
        symbol: Symbole de trading
        interval_secondes: Intervalle de la bougie
    """
    # Calculer la fenêtre de temps
    end_time = int(time.time() * 1000)
    start_time = end_time - (interval_secondes * 1000)
    
    # Récupérer tous les ticks de cette fenêtre
    ticks = recuperer_range(symbol, start_time, end_time)
    
    if not ticks:
        return None
    
    # Calculer OHLCV
    prices = [price for _, price in ticks]
    volumes = []
    
    # Récupérer aussi les volumes
    series_volume = f"tick:{symbol}:volume"
    volume_data = rts.range(series_volume, start_time, end_time)
    volumes = [vol for _, vol in volume_data]
    
    open_price = prices[0]
    close_price = prices[-1]
    high_price = max(prices)
    low_price = min(prices)
    total_volume = sum(volumes) if volumes else 0.0
    
    # Arrondir le timestamp à l'intervalle (début de la bougie)
    candle_timestamp = (start_time // (interval_secondes * 1000)) * (interval_secondes * 1000)
    
    # Stocker les valeurs
    interval_ms = interval_secondes * 1000
    rts.add(f"candle:{symbol}:{interval_secondes}s:open", candle_timestamp, open_price)
    rts.add(f"candle:{symbol}:{interval_secondes}s:high", candle_timestamp, high_price)
    rts.add(f"candle:{symbol}:{interval_secondes}s:low", candle_timestamp, low_price)
    rts.add(f"candle:{symbol}:{interval_secondes}s:close", candle_timestamp, close_price)
    rts.add(f"candle:{symbol}:{interval_secondes}s:volume", candle_timestamp, total_volume)
    
    return {
        'timestamp': candle_timestamp,
        'open': open_price,
        'high': high_price,
        'low': low_price,
        'close': close_price,
        'volume': total_volume
    }


# ============================================================================
# Exemple 5 : Requêtes avancées
# ============================================================================

def lister_tous_symboles():
    """Liste tous les symboles stockés."""
    # Chercher toutes les séries avec le label 'symbol'
    results = rts.queryindex(['symbol=*'])
    symbols = set()
    
    for series in results:
        # Extraire le symbole du nom de la série
        parts = series.split(':')
        if len(parts) >= 2:
            symbols.add(parts[1])
    
    return list(symbols)


def statistiques_serie(symbol: str):
    """Récupère des statistiques sur une série."""
    series_price = f"tick:{symbol}:price"
    
    try:
        info = rts.info(series_price)
        return {
            'total_points': info.total_samples,
            'memory_usage': info.memory_usage,
            'retention': info.retention_time,
            'labels': info.labels
        }
    except redis.exceptions.ResponseError:
        return None


# ============================================================================
# Exemple d'utilisation
# ============================================================================

if __name__ == "__main__":
    symbol = "BTC/USD"
    
    # Créer les séries
    print("Création des séries...")
    creer_serie_tick(symbol, "binance", retention_jours=7)
    creer_series_bougies(symbol, interval_secondes=60, retention_jours=30)
    
    # Ajouter quelques ticks de test
    print("\nAjout de ticks...")
    now = int(time.time() * 1000)
    ajouter_tick(symbol, 45000.50, 1.234, now)
    ajouter_tick(symbol, 45001.20, 0.567, now + 1000)
    ajouter_tick(symbol, 45002.50, 2.345, now + 2000)
    
    # Récupérer le dernier tick
    print("\nDernier tick:")
    dernier = recuperer_dernier_tick(symbol)
    print(dernier)
    
    # Récupérer une plage
    print("\nPlage de données (dernière heure):")
    end = int(time.time() * 1000)
    start = end - (60 * 60 * 1000)  # 1 heure
    range_data = recuperer_range(symbol, start, end)
    print(f"Nombre de points: {len(range_data)}")
    if range_data:
        print(f"Premier: {range_data[0]}")
        print(f"Dernier: {range_data[-1]}")
    
    # Statistiques
    print("\nStatistiques:")
    stats = statistiques_serie(symbol)
    print(stats)
    
    print("\nDone!")

```

J'ai créé deux fichiers pour toi :

**1. `installation_redis_timeseries_rpi.md`**
Guide d'installation pour Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+. Il couvre :
- Installation de Redis 6.0 depuis les sources ou via apt
- Compilation de RedisTimeSeries pour ARM (armhf)
- Configuration adaptée au RPi 3B+ (limites mémoire, persistance)
- Montage d'un SSD USB pour les données
- Commandes de test et dépannage

**2. `examples_redis_timeseries.py`**
Exemples Python prêts à l'emploi avec :
- Création et stockage de ticks (prix + volume)
- Écriture par batch pour de meilleures performances
- Pub/Sub Redis pour le temps réel
- Calcul et stockage de bougies OHLCV
- Requêtes et statistiques

**Points importants pour ton RPi 3B+ :**

1. **Compilation** : RedisTimeSeries doit être compilé pour ARM. Le guide explique comment faire.
2. **Mémoire** : Limite Redis à 512 Mo max dans la config (sur 1 Go de RAM).
3. **Retention** : 7 jours pour les ticks, plus pour les bougies agrégées.
4. **Pub/Sub** : Utilisable en plus de RedisTimeSeries pour du temps réel.

**Pour tester après installation :**
```bash
redis-cli TS.CREATE test RETENTION 86400000
redis-cli TS.ADD test * 100
redis-cli TS.GET test
```

Tu veux que j'ajoute quelque chose dans ces fichiers ? Ou tu as des questions sur une étape précise de l'installation ?

```shellscript
redis-cli TS.CREATE test RETENTION 86400000
redis-cli TS.ADD test * 100
redis-cli TS.GET test
```

---

**User**

pi@raspberry-10:/tmp/RedisTimeSeries $ make -j2

Building /tmp/RedisTimeSeries/bin/linux-arm32v7-release/hiredis/libhiredis.a ...

Building /tmp/RedisTimeSeries/bin/linux-arm32v7-release/libevent/.libs/libevent.a ...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/alloc.c...

./autogen.sh: 18: aclocal: not found

make[1]: *** [Makefile:45: /tmp/RedisTimeSeries/deps/LibMR/deps/libevent/configure] Error 127

make: *** [Makefile:258: /tmp/RedisTimeSeries/bin/linux-arm32v7-release/libevent/.libs/libevent.a] Error 2

make: *** Waiting for unfinished jobs....

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/async.c...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/dict.c...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/hiredis.c...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/net.c...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/read.c...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/sds.c...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/sockcompat.c...

Compiling /tmp/RedisTimeSeries/deps/LibMR/deps/hiredis/ssl.c...

Creating /tmp/RedisTimeSeries/bin/linux-arm32v7-release/hiredis/libhiredis.a...

pi@raspberry-10:/tmp/RedisTimeSeries $ sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/redistimeseries.so

cp: cannot stat 'bin/linux-arm32v7-release/redistimeseries.so': No such file or directory



---

**Cursor**

Il manque les outils de build `autotools` nécessaires à la compilation de libevent. Installons-les, puis relançons la compilation.


Ajout des dépendances manquantes (autotools). Instructions pour corriger le problème :


```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Nettoyer si tu as déjà tenté une compilation
make clean

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Option 1 : Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /usr/lib/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/lib/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /usr/lib/redis/modules/

# Option 2 : Si Redis est installé dans /usr/local
sudo mkdir -p /usr/local/lib/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/local/lib/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /usr/lib/redis/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /usr/lib/redis/redistimeseries.so
# ou /usr/local/lib/redis/redistimeseries.so selon où tu l'as mis
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Module RedisTimeSeries non trouvé

```bash
# Vérifier que le fichier existe
ls -la /usr/lib/redis/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /usr/lib/redis/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Nettoyer si tu as déjà tenté une compilation
make clean

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Option 1 : Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /usr/lib/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/lib/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /usr/lib/redis/modules/

# Option 2 : Si Redis est installé dans /usr/local
sudo mkdir -p /usr/local/lib/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/local/lib/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /usr/lib/redis/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /usr/lib/redis/modules/redistimeseries.so
# ou /usr/local/lib/redis/modules/redistimeseries.so selon où tu l'as mis
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Module RedisTimeSeries non trouvé

```bash
# Vérifier que le fichier existe
ls -la /usr/lib/redis/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /usr/lib/redis/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

Ajout d'une section de dépannage spécifique pour ce cas :


```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Nettoyer si tu as déjà tenté une compilation
make clean

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Option 1 : Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /usr/lib/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/lib/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /usr/lib/redis/modules/

# Option 2 : Si Redis est installé dans /usr/local
sudo mkdir -p /usr/local/lib/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/local/lib/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /usr/lib/redis/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /usr/lib/redis/modules/redistimeseries.so
# ou /usr/local/lib/redis/modules/redistimeseries.so selon où tu l'as mis
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /usr/lib/redis/modules/redistimeseries.so
# ou
ls -la /usr/local/lib/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /usr/lib/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

Problème corrigé. Le guide a été mis à jour. Voici ce qu'il faut faire maintenant :

**Sur ton RPi, exécute ces commandes :**

```bash
# 1. Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# 2. Aller dans le dossier RedisTimeSeries
cd /tmp/RedisTimeSeries

# 3. Nettoyer la compilation précédente
make clean

# 4. Recompiler (ça va prendre 10-15 minutes)
make -j2
```

Une fois la compilation terminée, cherche où le fichier `.so` a été créé :

```bash
# Trouver le fichier compilé
find bin -name "redistimeseries.so" -type f
```

D'après ton erreur, il devrait être dans `bin/linux-arm32v7-release/redistimeseries.so`. Ensuite, copie-le :

```bash
# Créer le répertoire de modules
sudo mkdir -p /usr/lib/redis/modules

# Copier le fichier (ajuste le chemin si nécessaire)
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/lib/redis/modules/

# Vérifier qu'il est bien là
ls -la /usr/lib/redis/modules/redistimeseries.so
```

**Résumé :**
- Manquait : `automake`, `autoconf`, `libtool`, `pkg-config`
- Solution : installer ces packages, nettoyer, recompiler
- Le fichier compilé sera dans `bin/linux-arm32v7-release/` (pas `linux-armv7l`)

Dis-moi si ça compile correctement maintenant.

```shellscript
# 1. Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# 2. Aller dans le dossier RedisTimeSeries
cd /tmp/RedisTimeSeries

# 3. Nettoyer la compilation précédente
make clean

# 4. Recompiler (ça va prendre 10-15 minutes)
make -j2
```

```shellscript
# Trouver le fichier compilé
find bin -name "redistimeseries.so" -type f
```

```shellscript
# Créer le répertoire de modules
sudo mkdir -p /usr/lib/redis/modules

# Copier le fichier (ajuste le chemin si nécessaire)
sudo cp bin/linux-arm32v7-release/redistimeseries.so /usr/lib/redis/modules/

# Vérifier qu'il est bien là
ls -la /usr/lib/redis/modules/redistimeseries.so
```

---

**User**

pas /usr/lib/redis mais /etc/redis

---

**Cursor**

Mise à jour du guide pour utiliser `/etc/redis/modules` au lieu de `/usr/lib/redis/modules`.


```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Nettoyer si tu as déjà tenté une compilation
make clean

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /usr/lib/redis/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /usr/lib/redis/modules/redistimeseries.so
# ou /usr/local/lib/redis/modules/redistimeseries.so selon où tu l'as mis
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /usr/lib/redis/modules/redistimeseries.so
# ou
ls -la /usr/local/lib/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /usr/lib/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Nettoyer si tu as déjà tenté une compilation
make clean

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /usr/lib/redis/modules/redistimeseries.so
# ou /usr/local/lib/redis/modules/redistimeseries.so selon où tu l'as mis
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /usr/lib/redis/modules/redistimeseries.so
# ou
ls -la /usr/local/lib/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /usr/lib/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Nettoyer si tu as déjà tenté une compilation
make clean

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /etc/redis/modules/redistimeseries.so
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /usr/lib/redis/modules/redistimeseries.so
# ou
ls -la /usr/local/lib/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /usr/lib/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Nettoyer si tu as déjà tenté une compilation
make clean

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /etc/redis/modules/redistimeseries.so
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /etc/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /etc/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

Vérification qu'il n'y a plus d'autres occurrences à corriger :


Tous les chemins ont été mis à jour vers `/etc/redis/modules`. Le guide utilise maintenant ce répertoire pour :
- La copie du module après compilation
- Le téléchargement d'un binaire précompilé
- Le `loadmodule` dans `redis.conf`
- Les vérifications et permissions dans le dépannage

Le chemin utilisé dans tout le guide est `/etc/redis/modules/redistimeseries.so`.

Tu peux maintenant :
```bash
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
```

Et dans `redis.conf` :
```
loadmodule /etc/redis/modules/redistimeseries.so
```

```shellscript
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
```

```plaintext
loadmodule /etc/redis/modules/redistimeseries.so
```

---

**User**

pi@raspberry-10:/tmp/RedisTimeSeries $ make -j2

Makefile:237: /rules: No such file or directory

make: *** No rule to make target '/rules'.  Stop.



---

**Cursor**

Recherche d'informations sur l'erreur `/rules` dans le Makefile de RedisTimeSeries.


Le Makefile référence un fichier `/rules` qui manque. Ajout de solutions dans le guide :


```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Vérifier qu'on est dans la bonne branche/tag (utiliser une version stable)
git checkout v1.8.4
# ou simplement git pull pour être sûr d'avoir la dernière version stable

# Nettoyer si tu as déjà tenté une compilation
make clean

# Si erreur "No such file or directory /rules", vérifier le Makefile
# ligne 237 et corriger si nécessaire (voir section dépannage)

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Si ça ne marche toujours pas, essayer sans -j2 (compilation séquentielle)
# make

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /etc/redis/modules/redistimeseries.so
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /etc/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /etc/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Vérifier qu'on est dans la bonne branche/tag (utiliser une version stable)
git checkout v1.8.4
# ou simplement git pull pour être sûr d'avoir la dernière version stable

# Nettoyer si tu as déjà tenté une compilation
make clean

# Si erreur "No such file or directory /rules", vérifier le Makefile
# ligne 237 et corriger si nécessaire (voir section dépannage)

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Si ça ne marche toujours pas, essayer sans -j2 (compilation séquentielle)
# make

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /etc/redis/modules/redistimeseries.so
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Erreur : "Makefile:237: /rules: No such file or directory"

Cette erreur indique un problème dans le Makefile qui référence un fichier `/rules` introuvable. Solutions :

**Solution 1 : Vérifier et corriger le Makefile**

```bash
cd /tmp/RedisTimeSeries

# Vérifier la ligne 237 du Makefile
sed -n '235,240p' Makefile

# Si tu vois quelque chose comme `include /rules`, corriger en chemin relatif
# Le fichier devrait être dans le répertoire (ex: `rules` ou `src/rules` ou `deps/rules`)
# Chercher où se trouve vraiment le fichier rules
find . -name "rules" -o -name "rules.mk" -type f

# Si trouvé, modifier le Makefile pour utiliser le bon chemin
# Exemple : remplacer `include /rules` par `include ./rules` ou le chemin correct
```

**Solution 2 : Utiliser une version stable spécifique**

```bash
cd /tmp
rm -rf RedisTimeSeries  # Supprimer l'ancien clone

# Cloner à nouveau
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Utiliser une version stable récente (vérifier sur GitHub quelle est la dernière)
git checkout v1.8.4
# ou v1.8.3 si v1.8.4 pose problème

make clean
make -j2
```

**Solution 3 : Compiler sans parallélisation**

```bash
cd /tmp/RedisTimeSeries
make clean
make  # Sans -j2, compilation séquentielle
```

**Solution 4 : Utiliser un binaire précompilé (si disponible)**

Si la compilation pose trop de problèmes, chercher un binaire précompilé ARM :

```bash
# Créer le répertoire
sudo mkdir -p /etc/redis/modules

# Télécharger directement depuis les releases GitHub
# (Vérifier d'abord sur https://github.com/RedisTimeSeries/RedisTimeSeries/releases
#  si un binaire ARM est disponible pour ta version)
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /etc/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /etc/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

Section ajoutée dans le guide. Voici ce qu'il faut essayer maintenant sur ton RPi :

**Solution rapide à tester :**

```bash
# 1. Aller dans le répertoire
cd /tmp/RedisTimeSeries

# 2. Vérifier la ligne 237 du Makefile pour voir ce qui ne va pas
sed -n '235,240p' Makefile

# 3. Chercher où se trouve réellement le fichier "rules"
find . -name "rules*" -type f

# 4. Si tu trouves un fichier rules quelque part, note le chemin
#    et on pourra corriger le Makefile ensemble
```

Ou essaie directement de cloner une version stable :

```bash
cd /tmp
rm -rf RedisTimeSeries

# Cloner à nouveau
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Utiliser une version stable
git checkout v1.8.4

# Nettoyer et compiler
make clean
make  # Sans -j2 d'abord pour voir si ça passe
```

Envoie-moi ce que tu obtiens avec `sed -n '235,240p' Makefile` et `find . -name "rules*"`, je pourrai te donner la correction exacte à appliquer.

```shellscript
# 1. Aller dans le répertoire
cd /tmp/RedisTimeSeries

# 2. Vérifier la ligne 237 du Makefile pour voir ce qui ne va pas
sed -n '235,240p' Makefile

# 3. Chercher où se trouve réellement le fichier "rules"
find . -name "rules*" -type f

# 4. Si tu trouves un fichier rules quelque part, note le chemin
#    et on pourra corriger le Makefile ensemble
```

```shellscript
cd /tmp
rm -rf RedisTimeSeries

# Cloner à nouveau
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Utiliser une version stable
git checkout v1.8.4

# Nettoyer et compiler
make clean
make  # Sans -j2 d'abord pour voir si ça passe
```

---

**User**

git submodule update --init --recursive



tu l'avais oublié

---

**Cursor**

Les submodules Git doivent être initialisés. Ajout de cette étape au guide :


```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Vérifier qu'on est dans la bonne branche/tag (utiliser une version stable)
git checkout v1.8.4
# ou simplement git pull pour être sûr d'avoir la dernière version stable

# IMPORTANT : Initialiser les submodules Git (dépendances)
git submodule update --init --recursive

# Nettoyer si tu as déjà tenté une compilation
make clean

# Si erreur "No such file or directory /rules", vérifier le Makefile
# ligne 237 et corriger si nécessaire (voir section dépannage)

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Si ça ne marche toujours pas, essayer sans -j2 (compilation séquentielle)
# make

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /etc/redis/modules/redistimeseries.so
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Erreur : "Makefile:237: /rules: No such file or directory"

Cette erreur indique un problème dans le Makefile qui référence un fichier `/rules` introuvable. Solutions :

**Solution 1 : Vérifier et corriger le Makefile**

```bash
cd /tmp/RedisTimeSeries

# Vérifier la ligne 237 du Makefile
sed -n '235,240p' Makefile

# Si tu vois quelque chose comme `include /rules`, corriger en chemin relatif
# Le fichier devrait être dans le répertoire (ex: `rules` ou `src/rules` ou `deps/rules`)
# Chercher où se trouve vraiment le fichier rules
find . -name "rules" -o -name "rules.mk" -type f

# Si trouvé, modifier le Makefile pour utiliser le bon chemin
# Exemple : remplacer `include /rules` par `include ./rules` ou le chemin correct
```

**Solution 2 : Utiliser une version stable spécifique**

```bash
cd /tmp
rm -rf RedisTimeSeries  # Supprimer l'ancien clone

# Cloner à nouveau
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Utiliser une version stable récente (vérifier sur GitHub quelle est la dernière)
git checkout v1.8.4
# ou v1.8.3 si v1.8.4 pose problème

make clean
make -j2
```

**Solution 3 : Compiler sans parallélisation**

```bash
cd /tmp/RedisTimeSeries
make clean
make  # Sans -j2, compilation séquentielle
```

**Solution 4 : Utiliser un binaire précompilé (si disponible)**

Si la compilation pose trop de problèmes, chercher un binaire précompilé ARM :

```bash
# Créer le répertoire
sudo mkdir -p /etc/redis/modules

# Télécharger directement depuis les releases GitHub
# (Vérifier d'abord sur https://github.com/RedisTimeSeries/RedisTimeSeries/releases
#  si un binaire ARM est disponible pour ta version)
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /etc/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /etc/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Vérifier qu'on est dans la bonne branche/tag (utiliser une version stable)
git checkout v1.8.4
# ou simplement git pull pour être sûr d'avoir la dernière version stable

# IMPORTANT : Initialiser les submodules Git (dépendances)
git submodule update --init --recursive

# Nettoyer si tu as déjà tenté une compilation
make clean

# Si erreur "No such file or directory /rules", vérifier le Makefile
# ligne 237 et corriger si nécessaire (voir section dépannage)

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Si ça ne marche toujours pas, essayer sans -j2 (compilation séquentielle)
# make

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /etc/redis/modules/redistimeseries.so
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Erreur : "Makefile:237: /rules: No such file or directory"

Cette erreur indique un problème dans le Makefile qui référence un fichier `/rules` introuvable. Solutions :

**Solution 1 : Vérifier et corriger le Makefile**

```bash
cd /tmp/RedisTimeSeries

# Vérifier la ligne 237 du Makefile
sed -n '235,240p' Makefile

# Si tu vois quelque chose comme `include /rules`, corriger en chemin relatif
# Le fichier devrait être dans le répertoire (ex: `rules` ou `src/rules` ou `deps/rules`)
# Chercher où se trouve vraiment le fichier rules
find . -name "rules" -o -name "rules.mk" -type f

# Si trouvé, modifier le Makefile pour utiliser le bon chemin
# Exemple : remplacer `include /rules` par `include ./rules` ou le chemin correct
```

**Solution 2 : Utiliser une version stable spécifique**

```bash
cd /tmp
rm -rf RedisTimeSeries  # Supprimer l'ancien clone

# Cloner à nouveau
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Utiliser une version stable récente (vérifier sur GitHub quelle est la dernière)
git checkout v1.8.4
# ou v1.8.3 si v1.8.4 pose problème

# IMPORTANT : Initialiser les submodules
git submodule update --init --recursive

make clean
make -j2
```

**Solution 3 : Compiler sans parallélisation**

```bash
cd /tmp/RedisTimeSeries
make clean
make  # Sans -j2, compilation séquentielle
```

**Solution 4 : Utiliser un binaire précompilé (si disponible)**

Si la compilation pose trop de problèmes, chercher un binaire précompilé ARM :

```bash
# Créer le répertoire
sudo mkdir -p /etc/redis/modules

# Télécharger directement depuis les releases GitHub
# (Vérifier d'abord sur https://github.com/RedisTimeSeries/RedisTimeSeries/releases
#  si un binaire ARM est disponible pour ta version)
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /etc/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /etc/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

```markdown
# Installation Redis 6.0 + RedisTimeSeries sur Raspberry Pi 3B+

## Prérequis

- Raspberry Pi 3B+ avec Raspberry Pi OS (Debian-based)
- Accès SSH ou terminal
- Au moins 100 Mo d'espace disque libre
- Internet pour télécharger les dépendances

## Étape 1 : Mise à jour du système

```bash
sudo apt update
sudo apt upgrade -y
```

## Étape 2 : Installation des dépendances

```bash
sudo apt install -y build-essential tcl wget curl git
```

## Étape 3 : Installation de Redis 6.0

### Option A : Installation depuis les sources (recommandé pour RPi)

```bash
# Créer un dossier temporaire
cd /tmp

# Télécharger Redis 6.0.20 (dernière version 6.0.x stable)
wget https://download.redis.io/releases/redis-6.0.20.tar.gz

# Extraire l'archive
tar xzf redis-6.0.20.tar.gz
cd redis-6.0.20

# Compiler (ça peut prendre 5-10 minutes sur un RPi 3B+)
make

# Installer
sudo make install

# Créer les répertoires nécessaires
sudo mkdir -p /etc/redis
sudo mkdir -p /var/redis

# Copier les fichiers de configuration
sudo cp redis.conf /etc/redis/redis.conf
```

### Option B : Installation via apt (version plus récente mais peut être 6.x ou 7.x)

```bash
# Ajouter le dépôt Redis officiel
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor -o /usr/share/keyrings/redis-archive-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list

sudo apt update
sudo apt install -y redis
```

## Étape 4 : Configuration de Redis

```bash
# Éditer la configuration
sudo nano /etc/redis/redis.conf
```

Modifications importantes pour un RPi 3B+ :

```
# Écouter sur toutes les interfaces (ou localhost seulement si besoin)
bind 127.0.0.1

# Port par défaut
port 6379

# Persistence - ajuster selon tes besoins
# Pour économiser la SD/SSD, tu peux réduire la fréquence de sauvegarde
save 900 1      # Sauvegarde si au moins 1 clé a changé en 15 minutes
save 300 10     # Sauvegarde si au moins 10 clés ont changé en 5 minutes
save 60 10000   # Sauvegarde si au moins 10000 clés ont changé en 1 minute

# Désactiver la sauvegarde si tu veux juste du temps réel (optionnel)
# save ""

# Limiter la mémoire si nécessaire (1 Go de RAM sur RPi 3B+)
maxmemory 512mb
maxmemory-policy allkeys-lru

# Journalisation (AOF) - utile mais peut être lourd sur SD
appendonly yes
appendfsync everysec

# Logs
loglevel notice
logfile /var/log/redis/redis-server.log

# Daemon
daemonize yes
```

## Étape 5 : Créer le service systemd

```bash
sudo nano /etc/systemd/system/redis.service
```

Contenu du fichier :

```ini
[Unit]
Description=Redis In-Memory Data Store
After=network.target

[Service]
User=redis
Group=redis
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=/usr/local/bin/redis-cli shutdown
Restart=always

[Install]
WantedBy=multi-user.target
```

Créer l'utilisateur Redis si nécessaire :

```bash
sudo adduser --system --group --no-create-home redis
sudo mkdir -p /var/log/redis
sudo chown redis:redis /var/log/redis
sudo chown redis:redis /etc/redis/redis.conf
```

## Étape 6 : Installation de RedisTimeSeries

### Méthode 1 : Compilation depuis les sources (recommandé pour RPi ARM)

```bash
# Installer TOUTES les dépendances nécessaires (important pour autotools)
sudo apt install -y git build-essential python3-dev automake autoconf libtool pkg-config

# Cloner le repo RedisTimeSeries
cd /tmp
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Vérifier qu'on est dans la bonne branche/tag (utiliser une version stable)
git checkout v1.8.4
# ou simplement git pull pour être sûr d'avoir la dernière version stable

# IMPORTANT : Initialiser les submodules Git (dépendances)
git submodule update --init --recursive

# Nettoyer si tu as déjà tenté une compilation
make clean

# Si erreur "No such file or directory /rules", vérifier le Makefile
# ligne 237 et corriger si nécessaire (voir section dépannage)

# Compiler (peut prendre 10-15 minutes sur RPi 3B+)
# Utilise -j2 pour utiliser 2 cores (évite de surcharger avec 4 cores)
make -j2

# Si ça ne marche toujours pas, essayer sans -j2 (compilation séquentielle)
# make

# Le fichier compilé se trouve généralement ici :
# Vérifier d'abord où il a été créé
find bin -name "redistimeseries.so" -type f

# Copier le module compilé (chemin peut varier selon l'architecture détectée)
# Si dans bin/linux-arm32v7-release/ ou bin/linux-armv7l/
sudo mkdir -p /etc/redis/modules
sudo cp bin/linux-arm32v7-release/redistimeseries.so /etc/redis/modules/
# ou
sudo cp bin/linux-armv7l/redistimeseries.so /etc/redis/modules/
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so
```

## Étape 7 : Configurer Redis pour charger RedisTimeSeries

Ajouter cette ligne dans `/etc/redis/redis.conf` :

```bash
sudo nano /etc/redis/redis.conf
```

Ajouter à la fin du fichier :

```
loadmodule /etc/redis/modules/redistimeseries.so
```

## Étape 8 : Démarrer Redis

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer Redis au démarrage
sudo systemctl enable redis

# Démarrer Redis
sudo systemctl start redis

# Vérifier le statut
sudo systemctl status redis

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

Tu devrais voir `timeseries` dans la liste des modules.

## Étape 9 : Test rapide

```bash
# Ouvrir redis-cli
redis-cli

# Créer une série temporelle
TS.CREATE tick:BTC/USD:price RETENTION 86400000 LABELS symbol BTC/USD exchange binance

# Ajouter quelques points
TS.ADD tick:BTC/USD:price * 45000.50
TS.ADD tick:BTC/USD:price * 45001.20
TS.ADD tick:BTC/USD:price * 45002.50

# Récupérer les données
TS.RANGE tick:BTC/USD:price - +

# Récupérer le dernier point
TS.GET tick:BTC/USD:price

# Quitter
exit
```

## Étape 10 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 11 : Configuration pour le stockage sur disque externe (optionnel)

Si tu utilises un SSD USB de 250 Go pour les données Redis :

```bash
# Trouver ton disque USB
lsblk

# Monter le disque (remplace /dev/sda1 par ton disque)
sudo mkdir -p /mnt/redis-data
sudo mount /dev/sda1 /mnt/redis-data

# Modifier redis.conf pour utiliser ce disque
sudo nano /etc/redis/redis.conf
```

Changer les chemins :

```
dir /mnt/redis-data
appendonly yes
appendfilename "appendonly.aof"
dbfilename dump.rdb
```

Créer le répertoire et ajuster les permissions :

```bash
sudo mkdir -p /mnt/redis-data
sudo chown redis:redis /mnt/redis-data
sudo systemctl restart redis
```

Pour monter automatiquement au boot, ajouter dans `/etc/fstab` :

```
/dev/sda1 /mnt/redis-data ext4 defaults 0 2
```

## Configuration recommandée pour données financières

### Exemple de configuration RedisTimeSeries optimale

```bash
redis-cli
```

```redis
# Créer une série avec retention de 7 jours (604800000 ms)
TS.CREATE tick:BTC/USD:price RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type price

# Créer une série pour le volume
TS.CREATE tick:BTC/USD:volume RETENTION 604800000 \
  LABELS symbol BTC/USD exchange binance type volume

# Compression automatique (agrégation) - optionnel
TS.CREATEAGGREGATION tick:BTC/USD:price:1m tick:BTC/USD:price \
  AGGREGATION avg 60000

# Créer des bougies 1 minute (OHLCV)
TS.CREATE tick:BTC/USD:candle:1m:open RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field open

TS.CREATE tick:BTC/USD:candle:1m:high RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field high

TS.CREATE tick:BTC/USD:candle:1m:low RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field low

TS.CREATE tick:BTC/USD:candle:1m:close RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field close

TS.CREATE tick:BTC/USD:candle:1m:volume RETENTION 2592000000 \
  LABELS symbol BTC/USD type candle interval 1m field volume
```

## Commandes utiles

```bash
# Voir les logs Redis
sudo tail -f /var/log/redis/redis-server.log

# Arrêter Redis
sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Vérifier que le port n'est pas déjà utilisé
sudo netstat -tulpn | grep 6379

# Tester la configuration
redis-server /etc/redis/redis.conf --test-memory 1
```

### Erreur de compilation : "aclocal: not found" ou erreurs autotools

Si tu vois des erreurs comme `aclocal: not found` ou des problèmes avec `configure`, il manque des dépendances :

```bash
# Installer les outils autotools manquants
sudo apt install -y automake autoconf libtool pkg-config

# Nettoyer et recommencer
cd /tmp/RedisTimeSeries
make clean

# Recompiler
make -j2
```

### Erreur : "Makefile:237: /rules: No such file or directory"

Cette erreur indique un problème dans le Makefile qui référence un fichier `/rules` introuvable. Solutions :

**Solution 1 : Vérifier et corriger le Makefile**

```bash
cd /tmp/RedisTimeSeries

# Vérifier la ligne 237 du Makefile
sed -n '235,240p' Makefile

# Si tu vois quelque chose comme `include /rules`, corriger en chemin relatif
# Le fichier devrait être dans le répertoire (ex: `rules` ou `src/rules` ou `deps/rules`)
# Chercher où se trouve vraiment le fichier rules
find . -name "rules" -o -name "rules.mk" -type f

# Si trouvé, modifier le Makefile pour utiliser le bon chemin
# Exemple : remplacer `include /rules` par `include ./rules` ou le chemin correct
```

**Solution 2 : Utiliser une version stable spécifique**

```bash
cd /tmp
rm -rf RedisTimeSeries  # Supprimer l'ancien clone

# Cloner à nouveau
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries

# Utiliser une version stable récente (vérifier sur GitHub quelle est la dernière)
git checkout v1.8.4
# ou v1.8.3 si v1.8.4 pose problème

# IMPORTANT : Initialiser les submodules
git submodule update --init --recursive

make clean
make -j2
```

**Solution 3 : Si l'erreur "/rules" persiste, vérifier les submodules**

```bash
cd /tmp/RedisTimeSeries

# S'assurer que les submodules sont bien initialisés
git submodule update --init --recursive

# Vérifier que les dépendances sont présentes
ls -la deps/

make clean
make  # Sans -j2, compilation séquentielle
```

**Solution 4 : Utiliser un binaire précompilé (si disponible)**

Si la compilation pose trop de problèmes, chercher un binaire précompilé ARM :

```bash
# Créer le répertoire
sudo mkdir -p /etc/redis/modules

# Télécharger directement depuis les releases GitHub
# (Vérifier d'abord sur https://github.com/RedisTimeSeries/RedisTimeSeries/releases
#  si un binaire ARM est disponible pour ta version)
```

### Module RedisTimeSeries non trouvé après compilation

```bash
# Chercher où le fichier .so a été créé
find /tmp/RedisTimeSeries/bin -name "redistimeseries.so" -type f

# Le chemin peut être :
# - bin/linux-arm32v7-release/redistimeseries.so
# - bin/linux-armv7l/redistimeseries.so
# - bin/linux-arm32v7/redistimeseries.so

# Vérifier que le fichier existe au bon endroit après copie
ls -la /etc/redis/modules/redistimeseries.so

# Vérifier les permissions
sudo chmod 755 /etc/redis/modules/redistimeseries.so

# Vérifier le chemin dans redis.conf
grep loadmodule /etc/redis/redis.conf
```

### Problème de mémoire

Sur un RPi 3B+ avec 1 Go de RAM, surveille l'utilisation :

```bash
# Vérifier l'utilisation
free -h
redis-cli INFO memory

# Ajuster maxmemory dans redis.conf si nécessaire
# Redémarrer après modification
```

## Notes importantes pour RPi 3B+

- Limite la retention à quelques jours pour éviter de saturer la RAM
- Utilise un SSD USB plutôt que la carte SD pour la persistance
- Surveille la mémoire avec `redis-cli INFO memory`
- Écris en batch plutôt que point par point
- Pour du temps réel, utilise Redis Pub/Sub en plus de RedisTimeSeries
- Archive les vieilles données vers des fichiers Parquet périodiquement

## Prochaines étapes

Une fois installé, tu pourras utiliser RedisTimeSeries avec Python pour stocker tes ticks de crypto en temps réel. Je peux te créer un exemple de script Python qui collecte des données et les stocke dans RedisTimeSeries si tu veux.


```

Ajout de l’étape d’initialisation des submodules dans le guide, c’est indispensable. Le Makefile dépend de fichiers dans les submodules (par ex. `deps/LibMR/rules`), qui doivent être initialisés.

Le guide est maintenant à jour avec cette étape. Sur ton RPi, fais :

```bash
cd /tmp/RedisTimeSeries

# Initialiser les submodules (c'était ça qui manquait!)
git submodule update --init --recursive

# Maintenant tu peux compiler
make clean
make -j2
```

Ça devrait télécharger les dépendances (LibMR, hiredis, libevent, etc.) et la compilation devrait passer. Dis-moi si ça fonctionne maintenant.

```shellscript
cd /tmp/RedisTimeSeries

# Initialiser les submodules (c'était ça qui manquait!)
git submodule update --init --recursive

# Maintenant tu peux compiler
make clean
make -j2
```

