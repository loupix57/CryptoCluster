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

## Étape 5 : Configurer le service systemd

Si Redis est installé via apt (Option B), le service `redis-server.service` existe déjà. Il faut le modifier pour utiliser le binaire compilé depuis sources.

**Si tu as installé Redis via apt (Option B - recommandé) :**

```bash
# Arrêter le service existant
sudo systemctl stop redis-server

# Créer un override pour le service redis-server
# Cela va créer /etc/systemd/system/redis-server.service.d/override.conf
sudo systemctl edit redis-server
```

Dans l'éditeur qui s'ouvre, ajouter ce contenu :

```ini
[Service]
ExecStart=
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=
ExecStop=/usr/local/bin/redis-cli shutdown
```

Sauvegarder et fermer (Ctrl+X, puis Y, puis Entrée).

**Si tu as installé Redis depuis sources (Option A) et que redis-server.service n'existe pas :**

```bash
# Créer le service manuellement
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

**Créer l'utilisateur Redis si nécessaire :**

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

# Donner les bonnes permissions au répertoire et à tous les modules
sudo chown -R redis:redis /etc/redis/modules
sudo chmod -R 755 /etc/redis/modules
```

### Méthode 2 : Télécharger un binaire précompilé (si disponible)

```bash
# Créer le répertoire si nécessaire
sudo mkdir -p /etc/redis/modules

# Vérifier si un binaire ARM est disponible
# Sinon, utiliser la méthode 1
wget https://github.com/RedisTimeSeries/RedisTimeSeries/releases/download/v1.8.4/redistimeseries.Linux-armv7l.so -O /etc/redis/modules/redistimeseries.so

# Donner les bonnes permissions au répertoire et à tous les modules
sudo chown -R redis:redis /etc/redis/modules
sudo chmod -R 755 /etc/redis/modules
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

**Si tu as utilisé redis-server.service (Option B - recommandé) :**

```bash
# Recharger systemd pour prendre en compte l'override
sudo systemctl daemon-reload

# Activer redis-server au démarrage
sudo systemctl enable redis-server

# Démarrer Redis
sudo systemctl start redis-server

# Vérifier le statut
sudo systemctl status redis-server

# Vérifier que RedisTimeSeries est chargé
redis-cli MODULE LIST
```

**Si tu as créé ton propre service redis.service (Option A) :**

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

## Étape 10 : Configuration de l'accès externe et firewall

### Configurer Redis pour accepter les connexions externes

Par défaut, Redis écoute uniquement sur `127.0.0.1` (localhost). Pour permettre l'accès depuis d'autres machines (multi-Pi ou PC distant) :

```bash
# Éditer la configuration Redis
sudo nano /etc/redis/redis.conf
```

Modifier la ligne `bind` :

```
# Pour écouter sur toutes les interfaces (réseau local) :
bind 0.0.0.0

# OU pour écouter sur une IP spécifique :
# bind 192.168.1.10

# OU pour écouter sur plusieurs interfaces :
# bind 127.0.0.1 192.168.1.10
```

**Attention sécurité :** Si tu exposes Redis sur le réseau, configure un mot de passe (recommandé pour la production) :

```
# Dans redis.conf, trouver et décommenter :
requirepass ton_mot_de_passe_securise
```

Redémarrer Redis :

```bash
sudo systemctl restart redis-server
# ou sudo systemctl restart redis
```

### Configurer ufw (firewall) pour Redis

```bash
# Vérifier si ufw est installé et activé
sudo ufw status

# Si ufw n'est pas installé :
sudo apt install ufw

# Activer ufw si pas déjà fait
sudo ufw enable

# Autoriser le port Redis (6379) depuis le réseau local uniquement
# Remplacer 192.168.1.0/24 par ton réseau local
sudo ufw allow from 192.168.1.0/24 to any port 6379 proto tcp

# OU autoriser depuis une IP spécifique uniquement (plus sécurisé)
# sudo ufw allow from 192.168.1.10 to any port 6379 proto tcp

# OU autoriser depuis toutes les IP (moins sécurisé, à éviter)
# sudo ufw allow 6379/tcp

# Vérifier les règles ajoutées
sudo ufw status numbered

# Tester depuis une autre machine (remplacer par l'IP du Pi)
# redis-cli -h 192.168.1.10 -p 6379 ping
```

**Sécurité recommandée :**
- Limiter l'accès au réseau local uniquement (`192.168.1.0/24`)
- Configurer un mot de passe Redis si exposé sur le réseau
- N'exposer Redis sur Internet que si vraiment nécessaire (et avec authentification forte)

## Étape 11 : Installation du client Python

Sur ton PC Windows (ou directement sur le RPi si tu codes dessus) :

```bash
pip install redis redis-timeseries
```

Ou avec conda dans ton environnement :

```bash
conda activate dispycluster
pip install redis redis-timeseries
```

## Étape 12 : Configuration pour le stockage sur disque externe (optionnel)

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
sudo systemctl stop redis-server
# ou (si l'alias fonctionne) : sudo systemctl stop redis

# Redémarrer Redis
sudo systemctl restart redis-server
# ou : sudo systemctl restart redis

# Vérifier le statut
sudo systemctl status redis-server
# ou : sudo systemctl status redis

# Vérifier l'utilisation mémoire
redis-cli INFO memory

# Voir toutes les clés RedisTimeSeries
redis-cli --scan --pattern "tick:*"

# Statistiques
redis-cli INFO stats
```

## Dépannage

### Erreur : "Unit redis.service is masked"

Cette erreur se produit parce que le service `redis-server.service` (installé via apt) a un alias `redis.service` dans sa section `[Install]`. Quand tu essaies de créer un nouveau service `redis.service`, il entre en conflit avec cet alias.

**Solution recommandée : Utiliser redis-server.service avec un override**

La meilleure solution est d'utiliser le service existant `redis-server.service` et de le modifier avec un override systemd :

```bash
# Vérifier quels services Redis existent
systemctl list-unit-files | grep redis

# Tu verras redis-server.service avec l'alias redis.service

# Arrêter redis-server s'il tourne
sudo systemctl stop redis-server

# Démasquer le service s'il est masqué (peut arriver dans certains cas)
sudo systemctl unmask redis-server

# Créer un override pour redis-server
# Cela crée /etc/systemd/system/redis-server.service.d/override.conf
sudo systemctl edit redis-server
```

Dans l'éditeur qui s'ouvre, ajouter :

```ini
[Service]
ExecStart=
ExecStart=/usr/local/bin/redis-server /etc/redis/redis.conf
ExecStop=
ExecStop=/usr/local/bin/redis-cli shutdown
```

Les lignes `ExecStart=` et `ExecStop=` vides servent à "vider" les valeurs existantes avant d'en définir de nouvelles.

Puis :

```bash
sudo systemctl daemon-reload
sudo systemctl enable redis-server
sudo systemctl start redis-server
sudo systemctl status redis-server
```

**Note :** Tu peux maintenant utiliser `redis-server` ou `redis` (via l'alias) pour contrôler le service :
- `sudo systemctl status redis-server` ou `sudo systemctl status redis`
- `sudo systemctl restart redis-server` ou `sudo systemctl restart redis`

**Alternative : Supprimer complètement l'installation apt**

Si tu préfères utiliser uniquement ta compilation depuis sources :

```bash
# Arrêter redis-server
sudo systemctl stop redis-server
sudo systemctl disable redis-server

# Supprimer redis installé via apt
sudo apt remove redis redis-server redis-tools

# Supprimer les fichiers de config apt (optionnel)
sudo rm -rf /etc/redis/redis.conf.dpkg-old

# Maintenant utiliser uniquement ton service redis personnalisé
sudo systemctl enable redis
sudo systemctl start redis
sudo systemctl status redis
```

### Redis ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u redis -n 50

# Ou si tu utilises redis-server :
sudo journalctl -u redis-server -n 50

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

