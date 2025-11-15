# Guide de Déploiement sur le Cluster

## Vue d'Ensemble

Ce guide explique comment déployer CryptoCluster sur un cluster de Raspberry Pi 3B+ avec Dispy.

## Architecture du Cluster

```
┌─────────────────┐
│  PC (Client)    │  ← Lance les jobs Dispy
│  192.168.1.238  │
└────────┬────────┘
         │
         │ Dispy (port 9700)
         │
    ┌────┴────┐
    │         │
┌───▼───┐ ┌──▼────┐
│node8  │ │node9 │  ← Scheduler (optionnel)
│.lan   │ │.lan  │
└───┬───┘ └──┬────┘
    │        │
    │        │
┌───▼───┐ ┌──▼────┐ ┌───▼───┐
│node6  │ │node7 │ │node11 │  ← Workers Dispy
│.lan   │ │.lan  │ │.lan  │
└───────┘ └──────┘ └───────┘
    ... (node12, node13, node14)
```

**Configuration actuelle** :
- **Nœud de stockage** : `node8.lan` (RedisTimeSeries + InfluxDB)
- **Nœud master** : `node9.lan` (scheduler Dispy, optionnel)
- **Workers** : `node6.lan` à `node14.lan` (8 workers)
- **Client** : PC Windows (192.168.1.238)

## Prérequis

### Sur le PC (Client)

```powershell
# Vérifier que PowerShell 7+ est installé
pwsh --version

# Vérifier que SSH est configuré
ssh pi@node6.lan "echo OK"

# Vérifier que rsync est disponible (optionnel, pour déploiement rapide)
rsync --version
```

### Sur les Raspberry Pi

#### 1. Installation de base

```bash
# Sur chaque Raspberry Pi
sudo apt update
sudo apt upgrade -y

# Python 3.9
sudo apt install python3.9 python3-pip python3-venv

# Dépendances système
sudo apt install git rsync
```

#### 2. Installation de Dispy

```bash
# Sur chaque worker
pip3 install dispy
```

#### 3. Installation de RedisTimeSeries (sur node8.lan uniquement)

```bash
# Voir docs/installation_redis_timeseries_rpi.md
```

#### 4. Installation d'InfluxDB (sur node8.lan uniquement)

```bash
# Voir la documentation InfluxDB pour Raspberry Pi
```

#### 5. Configuration SSH

```bash
# Sur chaque Raspberry Pi, autoriser l'accès SSH depuis le PC
# Voir docs/scripts/scripts_ssh_keys.md
```

## Étape 1 : Installation Initiale des Services

### 1.1 Déployer le Service Dispy Worker

```powershell
# Depuis le PC, dans la racine du projet
.\scripts\dispy\deploy_dispy_worker.ps1
```

Ce script va :
- Créer l'utilisateur `dispy` sur chaque worker
- Copier le fichier service `dispy_worker.service`
- Configurer les variables d'environnement
- Activer et démarrer le service

### 1.2 Vérifier les Services

```powershell
# Vérifier que les services sont actifs
.\scripts\dispy\check_dispy_connection.ps1
```

Ou manuellement :

```bash
# Sur chaque worker
ssh pi@node6.lan "sudo systemctl status dispy_worker"
```

## Étape 2 : Déploiement du Code

### 2.1 Déploiement Automatique (Recommandé)

```powershell
# Depuis la racine du projet
.\scripts\dispy\manage_dispy.ps1 -Action All
```

Cette commande fait :
1. **Deploy** : Copie le code sur tous les workers
2. **UpdatePythonPath** : Met à jour le PYTHONPATH dans le service
3. **Restart** : Redémarre les services dispy_worker

### 2.2 Déploiement Manuel

#### Option A : Avec rsync (rapide)

```powershell
# Depuis la racine du projet
.\scripts\dispy\deploy_project_code.ps1 -Force
```

#### Option B : Avec scp (si rsync n'est pas disponible)

Le script utilise automatiquement scp si rsync n'est pas disponible.

### 2.3 Vérifier le Déploiement

```bash
# Sur un worker
ssh pi@node6.lan "ls -la /opt/cryptocluster/"

# Vérifier que les modules essentiels sont présents
ssh pi@node6.lan "test -d /opt/cryptocluster/exchanges && echo OK"
ssh pi@node6.lan "test -d /opt/cryptocluster/config && echo OK"
ssh pi@node6.lan "test -d /opt/cryptocluster/ai && echo OK"
```

## Étape 3 : Installation des Dépendances Python

### 3.1 Sur le PC (Client)

```powershell
# Activer l'environnement conda
conda activate cryptocluster

# Installer les dépendances
pip install -r requirements.txt
```

### 3.2 Sur les Workers

#### Option A : Installation Automatique (Recommandé)

```powershell
# Depuis le PC, dans la racine du projet

# Pour les workers de base (collecte + stratégies)
.\scripts\dispy\install_worker_dependencies.ps1 -Force

# Pour les workers avec AI (inference ML)
.\scripts\dispy\install_worker_dependencies.ps1 -WithAI -Force
```

#### Option B : Installation Manuelle

```bash
# Sur chaque worker

# Pour les workers de base (collecte + stratégies)
cd /opt/cryptocluster
pip3 install -r requirements-workers.txt

# Pour les workers avec AI (inference ML)
pip3 install -r requirements-workers-ai.txt
```

### 3.3 Fichiers Requirements

Le projet contient trois fichiers `requirements.txt` :

1. **`requirements.txt`** : Dépendances complètes (PC/Client)
   - Inclut tout : collecte, stratégies, AI, tests

2. **`requirements-workers.txt`** : Dépendances minimales pour workers
   - Dispy, CCXT, Redis, InfluxDB, NumPy, Pandas
   - Pour workers de collecte et stratégies uniquement

3. **`requirements-workers-ai.txt`** : Dépendances workers + AI
   - Inclut `requirements-workers.txt` + scikit-learn, XGBoost, joblib, vaderSentiment
   - Pour workers qui font de l'inference ML

**Recommandation** : Utilise `requirements-workers.txt` pour la plupart des workers, et `requirements-workers-ai.txt` seulement pour les workers qui font de l'inference ML.

## Étape 4 : Configuration

### 4.1 Configuration des Nœuds

Vérifier `inventory/nodes.yaml` :

```yaml
storage_node: node8.lan
workers:
  - node6.lan
  - node7.lan
  - node8.lan
  - node9.lan
  - node11.lan
  - node12.lan
  - node13.lan
  - node14.lan
master: node9.lan
```

### 4.2 Configuration Redis/InfluxDB

Vérifier `config/storage_config.py` :

```python
REDIS_HOST = 'node8.lan'
REDIS_PORT = 6379
INFLUXDB_HOST = 'node8.lan'
INFLUXDB_PORT = 8086
```

### 4.3 Configuration Dispy

Vérifier `config/dispy_config.py` :

```python
# IP du client (où tourne le scheduler local)
LOCAL_IP = '192.168.1.238'

# Liste des workers
CLUSTER_NODES = [
    'node6.lan', 'node7.lan', 'node8.lan',
    'node9.lan', 'node11.lan', 'node12.lan',
    'node13.lan', 'node14.lan'
]
```

### 4.4 Configuration des Workers Dispy

Le service `dispy_worker.service` doit pointer vers le scheduler :

```ini
# Sur chaque worker, dans /etc/systemd/system/dispy_worker.service
Environment=DISPY_LOCAL_IP=192.168.1.180  # IP locale du worker
Environment=DISPY_SCHEDULER_IP=192.168.1.238  # IP du client (scheduler local)
```

**Important** : Si tu utilises un scheduler dédié (node9.lan), change `DISPY_SCHEDULER_IP` vers l'IP de node9.lan.

## Étape 5 : Déploiement des Modèles AI (Optionnel)

### 5.1 Entraîner les Modèles (sur PC/Cloud)

```bash
# Sur le PC
conda activate cryptocluster
python ai/training/model_trainer.py
```

### 5.2 Transférer les Modèles vers les Workers

```bash
# Depuis le PC
scp ai/models/*.pkl pi@node6.lan:/opt/cryptocluster/ai/models/
scp ai/models/*.pkl pi@node7.lan:/opt/cryptocluster/ai/models/
# ... répéter pour tous les workers
```

Ou avec un script :

```powershell
# Script à créer : scripts/ai/deploy_models.ps1
$workers = @('node6.lan', 'node7.lan', ...)
foreach ($node in $workers) {
    scp ai/models/*.pkl pi@${node}:/opt/cryptocluster/ai/models/
}
```

### 5.3 Vérifier les Modèles

```bash
# Sur un worker
ssh pi@node6.lan "ls -lh /opt/cryptocluster/ai/models/"
```

Les modèles doivent faire < 10 MB chacun pour Raspberry Pi 3B+.

## Étape 6 : Vérification du Déploiement

### 6.1 Tester la Connexion Dispy

```powershell
# Depuis le PC
.\scripts\dispy\check_dispy_connection.ps1
```

Ou manuellement :

```python
# Depuis le PC
conda activate cryptocluster
python scripts/checks/check_dispy_connection.py
```

### 6.2 Tester un Job Simple

```python
# test_worker.py
import dispy
import socket

def test_worker():
    return f"Hello from {socket.gethostname()}"

# Créer le cluster
cluster = dispy.JobCluster(
    test_worker,
    nodes=['node6.lan', 'node7.lan'],
    host=socket.gethostbyname(socket.gethostname())
)

# Attendre la connexion
import time
time.sleep(5)

# Vérifier les workers
status = cluster.status()
print(f"Workers connectés: {len(status.nodes)}")

# Tester un job
job = cluster.submit_job()
result = job()
print(f"Résultat: {result}")

cluster.close()
```

### 6.3 Vérifier Redis/InfluxDB

```bash
# Depuis le PC
conda activate cryptocluster
python scripts/monitoring/check_redis.py
python scripts/monitoring/check_influxdb.py
```

## Étape 7 : Lancer la Collecte

### 7.1 Démarrer le Collector

```powershell
# Depuis le PC
conda activate cryptocluster
python start_collector.py
```

### 7.2 Vérifier le Monitoring

```bash
# Depuis le PC
conda activate cryptocluster
python scripts/monitoring/monitor_system.py
```

## Gestion Continue

### Redéployer après Modifications

```powershell
# Redéployer le code
.\scripts\dispy\manage_dispy.ps1 -Action Deploy

# Redémarrer les workers
.\scripts\dispy\manage_dispy.ps1 -Action Restart
```

### Mettre à Jour les Dépendances

```bash
# Sur chaque worker
ssh pi@node6.lan "cd /opt/cryptocluster && pip3 install -r requirements.txt --upgrade"
```

### Vérifier les Logs des Workers

```powershell
# Voir les logs d'un worker
.\scripts\dispy\check_worker_logs.ps1 -Node node6.lan
```

Ou manuellement :

```bash
# Sur un worker
ssh pi@node6.lan "sudo journalctl -u dispy_worker -f"
```

## Optimisation pour Raspberry Pi 3B+

### Dépendances Légères

Pour les workers qui font seulement de la collecte (pas d'inference ML) :

```bash
# Utiliser requirements-workers.txt (déjà optimisé)
pip3 install -r requirements-workers.txt
```

### Installation via apt (Plus Rapide)

Sur Raspberry Pi, certaines dépendances peuvent être installées via `apt` pour éviter les builds lents :

```bash
# Sur chaque worker
sudo apt update
sudo apt install python3-numpy python3-pandas python3-scipy python3-joblib

# Puis installer le reste via pip
pip3 install -r requirements-workers.txt
```

**Note** : Les versions via `apt` peuvent être plus anciennes, mais c'est souvent plus rapide et plus stable sur RPi.

### Modèles ML Légers

- Utiliser des modèles < 10 MB
- Préférer scikit-learn (plus léger que XGBoost)
- Éviter les modèles trop complexes

### Limiter la Mémoire

```python
# Dans les workers Dispy, limiter la taille des données
MAX_DATA_SIZE = 100 * 1024 * 1024  # 100 MB
```

## Dépannage

### Problème : Aucun Worker Connecté

**Symptôme** : `Workers connectés: 0/8`

**Solutions** :

1. Vérifier que les services sont démarrés :
```bash
ssh pi@node6.lan "sudo systemctl status dispy_worker"
```

2. Vérifier l'IP du scheduler :
```bash
ssh pi@node6.lan "grep DISPY_SCHEDULER_IP /etc/systemd/system/dispy_worker.service"
```

3. Vérifier les logs :
```bash
ssh pi@node6.lan "sudo journalctl -u dispy_worker -n 50"
```

4. Vérifier le firewall :
```bash
# Sur le client (PC)
# Les ports 9700-9701 doivent être ouverts
```

### Problème : Erreur d'Import dans les Workers

**Symptôme** : `ModuleNotFoundError: No module named 'exchanges'`

**Solutions** :

1. Vérifier le PYTHONPATH :
```bash
ssh pi@node6.lan "grep PYTHONPATH /etc/systemd/system/dispy_worker.service"
```

2. Mettre à jour le PYTHONPATH :
```powershell
.\scripts\dispy\manage_dispy.ps1 -Action UpdatePythonPath
```

3. Redémarrer le service :
```powershell
.\scripts\dispy\manage_dispy.ps1 -Action Restart
```

### Problème : Erreur de Connexion Redis/InfluxDB

**Symptôme** : `ConnectionError: Unable to connect to node8.lan`

**Solutions** :

1. Vérifier que Redis est démarré :
```bash
ssh pi@node8.lan "sudo systemctl status redis-server"
```

2. Vérifier que InfluxDB est démarré :
```bash
ssh pi@node8.lan "sudo systemctl status influxdb"
```

3. Vérifier la connectivité réseau :
```bash
ping node8.lan
```

### Problème : Mémoire Insuffisante sur RPi

**Symptôme** : `MemoryError` ou workers qui crashent

**Solutions** :

1. Limiter le nombre de workers simultanés
2. Réduire la taille des données transférées
3. Utiliser des modèles ML plus légers
4. Augmenter le swap (temporaire) :
```bash
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile  # Augmenter CONF_SWAPSIZE
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

## Checklist de Déploiement

- [ ] Services Dispy installés et démarrés sur tous les workers
- [ ] Code déployé sur `/opt/cryptocluster` sur tous les workers
- [ ] Dépendances Python installées sur le PC et les workers
- [ ] Configuration `inventory/nodes.yaml` à jour
- [ ] Configuration `config/storage_config.py` à jour
- [ ] Configuration `config/dispy_config.py` à jour
- [ ] Services Redis/InfluxDB démarrés sur node8.lan
- [ ] Modèles AI déployés (si nécessaire)
- [ ] Test de connexion Dispy réussi
- [ ] Test de collecte réussi
- [ ] Monitoring fonctionnel

## Scripts Utiles

| Script | Description |
|--------|-------------|
| `manage_dispy.ps1` | Gestion complète (deploy + restart) |
| `deploy_project_code.ps1` | Déploiement du code uniquement |
| `check_dispy_connection.ps1` | Vérifier la connexion Dispy |
| `check_worker_logs.ps1` | Voir les logs d'un worker |
| `fix_scheduler_ip.ps1` | Corriger l'IP du scheduler |

## Documentation Complémentaire

- **Architecture Dispy** : `docs/architecture_dispy_stockage_distribue.md`
- **Déploiement AI** : `ai/docs/DEPLOYMENT_GUIDE.md`
- **Configuration SSH** : `docs/scripts/scripts_ssh_keys.md`
- **Service Dispy Worker** : `docs/scripts/scripts_dispy_worker.md`

## Prochaines Étapes

1. Configurer un scheduler dédié (optionnel)
2. Mettre en place un monitoring avancé
3. Automatiser les mises à jour
4. Configurer des backups
