# Pipeline ML pour Trading en Temps Réel

## Architecture Complète

```
┌─────────────────────────────────────────────────────────────────┐
│                    PHASE 1 : ENTRAÎNEMENT                        │
│                    (Sur PC, pas sur Raspberry Pi)               │
└─────────────────────────────────────────────────────────────────┘

1. Données historiques (InfluxDB crypto_histo)
   ├── indicators_trend
   ├── indicators_momentum
   ├── indicators_volatility
   ├── indicators_volume
   ├── patterns_candlestick
   ├── features_price_action
   ├── features_temporal
   ├── features_derived
   └── labels (label_ret_1, label_cls3_1, etc.)

2. Script d'entraînement (train_models.py)
   ├── Charge les données depuis InfluxDB
   ├── Prépare les features (fusion des 9 measurements)
   ├── Entraîne plusieurs modèles :
   │   ├── Modèle de prédiction de retour (regression)
   │   ├── Modèle de classification BUY/SELL/FLAT
   │   └── Modèle de prédiction de prix
   └── Exporte les modèles (.pkl) + métadonnées

3. Déploiement des modèles
   └── Copie les modèles vers le cluster (models/)


┌─────────────────────────────────────────────────────────────────┐
│              PHASE 2 : INFERENCE EN TEMPS RÉEL                    │
│                    (Sur Raspberry Pi)                            │
└─────────────────────────────────────────────────────────────────┘

1. Collecte temps réel (RedisTimeSeries)
   ├── tick:binance:BTC/EUR:price
   ├── tick:binance:BTC/EUR:volume
   └── Calcul des indicateurs en temps réel

2. Pipeline d'inference (realtime_inference.py)
   ├── Charge les modèles pré-entraînés
   ├── Récupère les dernières données depuis RedisTimeSeries
   ├── Calcule les features (même format que l'entraînement)
   ├── Fait les prédictions :
   │   ├── Retour futur prédit
   │   ├── Classe BUY/SELL/FLAT
   │   └── Prix futur prédit
   └── Génère un signal avec force (0.0 à 1.0)


┌─────────────────────────────────────────────────────────────────┐
│              PHASE 3 : GÉNÉRATION DE SIGNAUX                     │
│                    (Sur Raspberry Pi)                            │
└─────────────────────────────────────────────────────────────────┘

1. Générateur de signaux (signal_generator.py)
   ├── Reçoit les prédictions ML
   ├── Applique des règles de filtrage :
   │   ├── Seuil de confiance minimum
   │   ├── Filtrage des faux signaux
   │   └── Gestion du risque
   ├── Génère un signal structuré :
   │   ├── Type : BUY / SELL / HOLD
   │   ├── Force : 0.0 à 1.0
   │   ├── Prix actuel
   │   ├── Prix cible (si BUY/SELL)
   │   └── Stop loss / Take profit
   └── Stocke dans RedisTimeSeries + Base SQL


┌─────────────────────────────────────────────────────────────────┐
│              PHASE 4 : EXÉCUTION DES ORDRES                      │
│                    (Sur Raspberry Pi)                            │
└─────────────────────────────────────────────────────────────────┘

1. Exécuteur d'ordres (order_executor.py)
   ├── Écoute les signaux depuis RedisTimeSeries
   ├── Vérifie les conditions :
   │   ├── Balance disponible
   │   ├── Risque maximum
   │   ├── Cooldown entre ordres
   │   └── Conditions de marché
   ├── Exécute l'ordre sur l'exchange :
   │   ├── Ordre MARKET ou LIMIT
   │   ├── Gestion des erreurs
   │   └── Confirmation
   └── Enregistre le trade dans la base SQL


┌─────────────────────────────────────────────────────────────────┐
│              PIPELINE COMPLET AUTOMATISÉ                         │
│                    (start_ml_trading.py)                         │
└─────────────────────────────────────────────────────────────────┘

1. Démarre tous les composants :
   ├── Inference en temps réel (boucle continue)
   ├── Génération de signaux (boucle continue)
   └── Exécution d'ordres (boucle continue)

2. Monitoring et logging
   ├── Performance des modèles
   ├── Signaux générés
   └── Trades exécutés
```

## Types de Modèles

### 1. Modèle de Prédiction de Retour (Regression)

**Objectif** : Prédire le retour futur (label_ret_1, label_ret_3, etc.)

**Features** :
- Toutes les features des 9 measurements (sauf les labels)
- OHLCV actuel
- Indicateurs techniques
- Patterns de chandeliers
- Features temporelles

**Target** : `label_ret_1` (retour sur 1 période)

**Utilisation** : Si retour prédit > seuil → signal BUY, si < -seuil → signal SELL

### 2. Modèle de Classification BUY/SELL/FLAT

**Objectif** : Classifier directement en BUY/SELL/FLAT

**Features** : Même que modèle 1

**Target** : `label_cls3_1` (-1 = SELL, 0 = FLAT, 1 = BUY)

**Utilisation** : Prédiction directe de la classe

### 3. Modèle de Prédiction de Prix

**Objectif** : Prédire le prix futur

**Features** : Même que modèle 1

**Target** : Prix futur (close.shift(-1))

**Utilisation** : Calculer le retour prédit = (prix_prédit - prix_actuel) / prix_actuel

## Workflow Complet

### Étape 1 : Déployer le code d'entraînement

```powershell
# Depuis Windows (utilise ml_node depuis nodes.yaml)
.\scripts\ml\deploy_training.ps1
```

### Étape 2 : Entraîner les Modèles sur le nœud ML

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

### Étape 3 : Lancer le Pipeline Temps Réel

```bash
conda activate cryptocluster
python scripts/ml/start_ml_trading.py \
    --exchange binance \
    --symbols BTC/EUR ETH/EUR \
    --timeframes 1m 5m \
    --models-dir models/ \
    --enable-trading  # Activer l'exécution automatique des ordres
```

## Configuration

### Fichier de configuration ML

Créer `config/ml_config.py` :

```python
# Seuils pour les signaux
SIGNAL_THRESHOLDS = {
    'min_confidence': 0.7,  # Confiance minimum pour exécuter un ordre
    'buy_threshold': 0.001,  # Retour minimum pour BUY (0.1%)
    'sell_threshold': -0.001,  # Retour minimum pour SELL (-0.1%)
}

# Gestion du risque
RISK_MANAGEMENT = {
    'max_position_size': 0.1,  # 10% du capital par trade
    'stop_loss_pct': 0.02,  # Stop loss à 2%
    'take_profit_pct': 0.05,  # Take profit à 5%
    'max_trades_per_hour': 5,  # Maximum 5 trades par heure
}

# Modèles à utiliser
MODELS = {
    'return_predictor': 'models/return_predictor_binance_BTC_EUR_1m.pkl',
    'classifier': 'models/classifier_binance_BTC_EUR_1m.pkl',
    'price_predictor': 'models/price_predictor_binance_BTC_EUR_1m.pkl',
}
```

## Stockage des Résultats

### RedisTimeSeries

- `ml:prediction:{exchange}:{symbol}:{timeframe}:return` : Prédiction de retour
- `ml:prediction:{exchange}:{symbol}:{timeframe}:class` : Classe prédite
- `ml:prediction:{exchange}:{symbol}:{timeframe}:price` : Prix prédit
- `ml:signal:{exchange}:{symbol}:{timeframe}` : Signal généré (BUY=1, SELL=-1, HOLD=0)
- `ml:signal:{exchange}:{symbol}:{timeframe}:strength` : Force du signal

### Base SQL

- Table `ml_predictions` : Historique des prédictions
- Table `ml_signals` : Historique des signaux générés
- Table `ml_trades` : Trades exécutés par ML

## Monitoring

### Métriques à suivre

1. **Performance des modèles** :
   - Précision des prédictions
   - Taux de succès des signaux
   - Sharpe ratio

2. **Performance trading** :
   - Nombre de trades
   - Win rate
   - Profit/Perte total
   - Drawdown maximum

3. **Système** :
   - Latence d'inference
   - Erreurs de connexion
   - Modèles obsolètes

## Prochaines Étapes

1. ✅ Créer le script d'entraînement
2. ✅ Créer le système d'inference temps réel
3. ✅ Créer le générateur de signaux
4. ✅ Créer l'exécuteur d'ordres
5. ✅ Créer le pipeline complet
6. ⏳ Tests et validation
7. ⏳ Optimisation des modèles
8. ⏳ Backtesting

