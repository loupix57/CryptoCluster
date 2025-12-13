# Configuration du Nœud ML pour l'Inference

## Vue d'ensemble

Le nœud ML (configuré dans `inventory/nodes.yaml` comme `ml_node`) est dédié pour l'inference ML en temps réel. Ce nœud :
- Reçoit les modèles entraînés depuis le PC
- Fait des prédictions en temps réel depuis RedisTimeSeries
- Stocke les prédictions dans RedisTimeSeries
- Peut générer des signaux de trading

## Prérequis sur le Nœud ML

### Bibliothèques Python optimisées pour l'IA

Tu as déjà installé des bibliothèques optimisées directement dans le système Python (pas de venv/conda).

**Vérifier que les bibliothèques sont disponibles** :
```bash
# Sur le nœud ML
python3 -c "import numpy"
python3 -c "import pandas"
python3 -c "import joblib"
python3 -c "import redis"
python3 -c "import yaml"
python3 -c "import influxdb"
```

**Note importante** : Sur les nouvelles versions de Debian/Ubuntu, l'environnement Python est "externally-managed" (PEP 668). Tu ne peux pas installer avec `pip3` directement. Les bibliothèques doivent être installées via les packages système ou avec `--break-system-packages` (non recommandé).

**Si certaines bibliothèques manquent** :
```bash
# Via packages système (recommandé)
sudo apt install python3-pandas python3-numpy python3-sklearn python3-redis python3-yaml

# Ou avec pip en forçant (non recommandé mais parfois nécessaire)
pip3 install --break-system-packages pandas numpy scikit-learn joblib redis pyyaml influxdb
```

**Note sur les segmentation faults** : Si tu vois des segmentation faults, c'est souvent dû à un problème de compatibilité entre les bibliothèques optimisées et Python. Vérifie que toutes les bibliothèques sont compilées pour la même version de Python. Les bibliothèques optimisées (comme numpy/pandas compilées avec optimisations) peuvent parfois causer des problèmes si elles ne sont pas toutes compilées de la même manière.

### Accès réseau

Le nœud ML doit pouvoir accéder à :
- **RedisTimeSeries** : node6.lan:6379 (pour récupérer les données temps réel)
- **InfluxDB Historique** : node8.lan:8086 (optionnel, pour certaines features)

## Déploiement

### Étape 1 : Déployer le code d'entraînement

```powershell
# Depuis Windows (utilise ml_node depuis nodes.yaml)
.\scripts\ml\deploy_training.ps1
```

Ce script copie le code nécessaire pour l'entraînement sur le nœud ML.

### Étape 2 : Entraîner les modèles sur le nœud ML

L'entraînement se fait directement sur le nœud ML pour profiter des bibliothèques optimisées :

```bash
# Depuis Windows via SSH (remplacer <ml_node> par le nœud configuré dans nodes.yaml)
ssh pi@<ml_node> "cd /opt/cryptocluster && python3 scripts/ml/train_models.py --exchange binance --symbols BTC/EUR ETH/EUR --timeframes 1m 5m --years 2"
```

Ou directement sur le nœud ML :

```bash
# Sur le nœud ML
cd /opt/cryptocluster
python3 scripts/ml/train_models.py \
    --exchange binance \
    --symbols BTC/EUR ETH/EUR \
    --timeframes 1m 5m \
    --years 2
```

Les modèles seront sauvegardés dans `/opt/cryptocluster/models/` sur le nœud ML.

### Étape 3 : Déployer le système d'inference (si pas déjà fait)

```powershell
# Depuis Windows (utilise ml_node depuis nodes.yaml)
.\scripts\ml\deploy_inference.ps1
```

Note: Si tu as déjà déployé le code d'entraînement, cette étape ajoute juste le service systemd pour l'inference.

```powershell
# Depuis Windows
.\scripts\ml\deploy_inference.ps1
```

Ce script va :
1. Créer `/opt/cryptocluster` sur le nœud ML
2. Copier le code nécessaire (config, inventory, scripts/ml, ai)
3. Créer le répertoire `/opt/cryptocluster/models` (les modèles seront entraînés sur le nœud ML)
4. Configurer le service systemd `ml_inference.service`
5. Vérifier les dépendances Python

### Étape 4 : Démarrer le service d'inference

```bash
# Sur le nœud ML ou depuis Windows via SSH (remplacer <ml_node> par le nœud configuré)
ssh pi@<ml_node> "sudo systemctl start ml_inference.service"
ssh pi@<ml_node> "sudo systemctl enable ml_inference.service"  # Démarrage automatique
```

## Vérification

### Vérifier que le service tourne

```bash
ssh pi@<ml_node> "sudo systemctl status ml_inference.service"
```

### Voir les logs

```bash
ssh pi@<ml_node> "sudo journalctl -u ml_inference.service -f"
```

### Vérifier les prédictions dans Redis

```bash
# Depuis node6 (où est Redis)
redis-cli
> TS.RANGE ml:prediction:binance:BTC/EUR:1m:return - +
```

## Configuration

### Modifier les paramètres du service

Éditer le fichier de service sur le nœud ML :

```bash
ssh pi@<ml_node>
sudo nano /etc/systemd/system/ml_inference.service
```

Modifier la ligne `ExecStart` pour changer :
- Les symboles (`--symbols BTC/EUR ETH/EUR`)
- Les timeframes (`--timeframes 1m 5m`)
- L'intervalle (`--interval 60`)

Le service utilise directement `/usr/bin/python3` (Python système, pas de venv/conda).

Puis recharger :
```bash
sudo systemctl daemon-reload
sudo systemctl restart ml_inference.service
```

### Répertoire des modèles

Les modèles sont stockés dans `/opt/cryptocluster/models/` sur le nœud ML.

Pour mettre à jour les modèles sans redéployer tout :

```powershell
.\scripts\ml\deploy_models.ps1
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    PC (Windows)                          │
│  - Déploiement du code (deploy_training.ps1)           │
└────────────────────┬────────────────────────────────────┘
                     │
                     │ Déploiement (SCP)
                     ↓
┌─────────────────────────────────────────────────────────┐
│              Nœud ML (depuis nodes.yaml)                │
│  - Entraînement des modèles (train_models.py)          │
│  - Modèles pré-entraînés (/opt/cryptocluster/models)  │
│  - Service systemd (ml_inference.service)             │
│  - Inference en temps réel (realtime_inference.py)     │
└────────────────────┬────────────────────────────────────┘
                     │
                     │ Lecture données temps réel
                     ↓
┌─────────────────────────────────────────────────────────┐
│                  node6.lan (RedisTimeSeries)            │
│  - tick:binance:BTC/EUR:price                          │
│  - tick:binance:BTC/EUR:volume                         │
└────────────────────┬────────────────────────────────────┘
                     │
                     │ Stockage prédictions
                     ↓
┌─────────────────────────────────────────────────────────┐
│                  node6.lan (RedisTimeSeries)            │
│  - ml:prediction:binance:BTC/EUR:1m:return             │
│  - ml:prediction:binance:BTC/EUR:1m:class              │
└─────────────────────────────────────────────────────────┘
```

## Données générées

Le service génère des séries RedisTimeSeries :

- `ml:prediction:{exchange}:{symbol}:{timeframe}:return` : Prédiction de retour futur
- `ml:prediction:{exchange}:{symbol}:{timeframe}:class` : Classe prédite (-1=SELL, 0=FLAT, 1=BUY)

Ces données peuvent ensuite être utilisées par :
- Le générateur de signaux
- L'exécuteur d'ordres
- L'API pour afficher les prédictions

## Troubleshooting

### Le service ne démarre pas

```bash
# Vérifier les logs
sudo journalctl -u ml_inference.service -n 50

# Vérifier que les modèles existent (remplacer <ml_node> par le nœud configuré)
ssh pi@<ml_node> "ls -la /opt/cryptocluster/models/"

# Vérifier la connexion Redis
ssh pi@<ml_node> "python3 -c 'import redis; r=redis.Redis(host=\"node6.lan\"); r.ping()'"
```

### Aucune prédiction générée

1. Vérifier que RedisTimeSeries contient des données :
   ```bash
   redis-cli -h node6.lan TS.RANGE tick:binance:BTC/EUR:price - +
   ```

2. Vérifier que les modèles sont chargés (voir les logs)

3. Vérifier que les features sont calculées correctement

### Performance

Si le nœud ML est lent :
- Augmenter l'intervalle (`--interval 120` pour 2 minutes)
- Réduire le nombre de symboles/timeframes
- Vérifier que les bibliothèques optimisées sont bien utilisées

## Prochaines étapes

Une fois l'inference fonctionnelle, on peut :
1. Créer le générateur de signaux (utilise les prédictions ML)
2. Créer l'exécuteur d'ordres (utilise les signaux)
3. Créer un dashboard pour visualiser les prédictions

