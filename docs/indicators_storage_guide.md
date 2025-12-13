# Guide : Stockage des Indicateurs et Features dans InfluxDB

## Architecture

Les indicateurs calculés par `compute_indicators.py` sont sauvegardés **directement dans InfluxDB** (base `crypto_histo`), organisés en **9 measurements séparées** par famille.

### Base de données

- **Base** : `crypto_histo`
- **Serveur** : `node8.lan:8086` (configuré dans `inventory/nodes.yaml`)
- **Measurements** : 9 measurements séparées (voir ci-dessous)

## Measurements disponibles

### 1. `indicators_trend` - Indicateurs de tendance

Moyennes mobiles, VWAP, pivots et distances :

- **OHLCV de base** : `open`, `high`, `low`, `close`, `volume`
- **Moyennes mobiles** : `sma_9`, `sma_20`, `sma_50`, `ema_9`, `ema_20`, `ema_50`, `wma_20`, `hma_20`
- **VWAP** : `vwap`
- **Points pivots** : `pivot`, `pivot_r1`, `pivot_r2`, `pivot_s1`, `pivot_s2`
- **Distances normalisées** : `close_to_pivot`, `close_to_r1`, `close_to_s1`
- **Slopes** : `sma20_slope`, `ema20_slope`
- **Distances aux MAs** : `distance_to_sma20`, `distance_to_ema20`
- **Ratios** : `close_over_sma20`, `close_over_sma50`

### 2. `indicators_momentum` - Indicateurs de momentum

RSI, MACD, ADX, etc. :

- **RSI** : `rsi_14`
- **Stoch RSI** : `stoch_rsi`, `stoch_k`, `stoch_d`
- **ROC** : `roc_12`
- **MACD** : `macd`, `macd_signal`, `macd_histogram`
- **ADX** : `adx_14`, `adx_plus_di`, `adx_minus_di`
- **CCI** : `cci_20`
- **Williams %R** : `williams_r_14`
- **Momentum** : `momentum_5`, `momentum_10`, `momentum_20`
- **Divergences** : `divergence_rsi_bullish`, `divergence_rsi_bearish`
- **Croisements** : `macd_cross`

### 3. `indicators_volatility` - Indicateurs de volatilité

Bollinger Bands, ATR, Donchian :

- **Bollinger Bands** : `bb_mid_20`, `bb_up_20`, `bb_low_20`
- **ATR** : `atr_14`
- **Donchian** : `donchian_high_20`, `donchian_low_20`, `donchian_range_20`
- **Volatilité** : `volatility_5`, `volatility_20`, `volatility_ratio`
- **Distances** : `close_over_bb_up`, `close_over_bb_low`, `distance_to_bb_mid`

### 4. `indicators_volume` - Indicateurs de volume

OBV, moyennes de volume :

- **OBV** : `obv`
- **Volume MA** : `vol_ma_20`
- **Ratios** : `volume_ratio`
- **Trend** : `volume_price_trend`

### 5. `patterns_candlestick` - Patterns de chandeliers

Tous les patterns détectés :

- **Patterns simples (1 chandelle)** :
  - `pattern_doji`, `pattern_hammer`, `pattern_hanging_man`
  - `pattern_shooting_star`, `pattern_marubozu_bullish`, `pattern_marubozu_bearish`
  - `pattern_spinning_top`

- **Patterns complexes (2 chandelles)** :
  - `pattern_engulfing_bullish`, `pattern_engulfing_bearish`
  - `pattern_harami_bullish`, `pattern_harami_bearish`
  - `pattern_piercing`, `pattern_dark_cloud`

- **Patterns complexes (3 chandelles)** :
  - `pattern_morning_star`, `pattern_evening_star`
  - `pattern_three_white_soldiers`, `pattern_three_black_crows`

### 6. `features_price_action` - Features de price action

Caractéristiques des bougies :

- **Range** : `range`, `body`, `upper_shadow`, `lower_shadow`
- **Ratios** : `body_ratio`, `shadow_upper_ratio`, `shadow_lower_ratio`

### 7. `features_temporal` - Features temporelles

Encodage temporel pour l'IA :

- **Valeurs brutes** : `hour`, `day_of_week`, `day_of_month`, `month`
- **Encodage cyclique** : `hour_sin`, `hour_cos`, `day_sin`, `day_cos`, `month_sin`, `month_cos`

### 8. `features_derived` - Features dérivées

Croisements et ratios calculés :

- **Croisements** : `sma_cross`, `ema_cross`

### 9. `labels` - Labels pour l'entraînement ML

Labels futurs calculés :

- **Retours futurs** : `label_ret_1`, `label_ret_3`, `label_ret_12`, `label_ret_24`
- **Classes (buy/sell/flat)** : `label_cls3_1`, `label_cls3_3`, `label_cls3_12`, `label_cls3_24`

## Tags InfluxDB

Toutes les measurements partagent les mêmes tags :

- `exchange` : Identifiant de l'exchange (ex: `binance`)
- `symbol` : Paire de trading (ex: `BTC/EUR`, `ETH/EUR`)
- `timeframe` : Intervalle de temps (ex: `1m`, `5m`, `15m`, `1h`, `1d`)

## Utilisation du script

### Calculer les indicateurs

```bash
conda activate cryptocluster

# Calculer pour 2 mois de données
python scripts/tools/compute_indicators.py --exchange binance --months 2

# Calculer pour 2 ans
python scripts/tools/compute_indicators.py --exchange binance --years 2

# Calculer pour des paires spécifiques
python scripts/tools/compute_indicators.py --exchange binance --symbols BTC/EUR ETH/EUR --months 1

# Calculer pour des timeframes spécifiques
python scripts/tools/compute_indicators.py --exchange binance --timeframes 1m 5m 1h --days 30

# Voir toutes les options
python scripts/tools/compute_indicators.py --help
```

### Supprimer les indicateurs

```bash
# Supprimer toutes les measurements d'indicateurs (mais pas les bougies)
python scripts/tools/compute_indicators.py --exchange binance --clear-db
```

## Requêtes InfluxDB

### Lister toutes les measurements

```bash
# Via SSH sur node8
ssh pi@node8.lan
influx -database crypto_histo -execute "SHOW MEASUREMENTS"
```

### Compter les points par measurement

```bash
# Compter les points dans indicators_trend
influx -database crypto_histo -execute "SELECT COUNT(*) FROM indicators_trend"

# Compter par exchange
influx -database crypto_histo -execute "SELECT COUNT(*) FROM indicators_trend GROUP BY exchange"
```

### Requêter des indicateurs spécifiques

```bash
# Récupérer les indicateurs de tendance pour BTC/EUR sur 1h
influx -database crypto_histo -execute "SELECT * FROM indicators_trend WHERE exchange='binance' AND symbol='BTC/EUR' AND timeframe='1h' LIMIT 10"

# Récupérer RSI et MACD pour une période
influx -database crypto_histo -execute "SELECT time, rsi_14, macd, macd_signal FROM indicators_momentum WHERE exchange='binance' AND symbol='BTC/EUR' AND timeframe='1h' AND time >= '2024-01-01T00:00:00Z' AND time <= '2024-12-31T23:59:59Z'"
```

### Requêter les patterns

```bash
# Trouver les patterns de chandeliers détectés
influx -database crypto_histo -execute "SELECT time, pattern_hammer, pattern_engulfing_bullish, pattern_morning_star FROM patterns_candlestick WHERE exchange='binance' AND symbol='BTC/EUR' AND timeframe='1h' AND (pattern_hammer=1 OR pattern_engulfing_bullish=1 OR pattern_morning_star=1)"
```

### Requêter les labels

```bash
# Récupérer les labels pour l'entraînement
influx -database crypto_histo -execute "SELECT time, label_ret_1, label_ret_3, label_cls3_1, label_cls3_3 FROM labels WHERE exchange='binance' AND symbol='BTC/EUR' AND timeframe='1h' LIMIT 100"
```

## Utilisation pour l'entraînement ML

### Charger les données depuis InfluxDB

```python
from influxdb import InfluxDBClient
import pandas as pd

# Connexion
client = InfluxDBClient(
    host='node8.lan',
    port=8086,
    database='crypto_histo'
)

# Requête pour récupérer toutes les features
query = """
SELECT * FROM indicators_trend
WHERE exchange='binance' AND symbol='BTC/EUR' AND timeframe='1h'
AND time >= '2024-01-01T00:00:00Z' AND time <= '2024-12-31T23:59:59Z'
ORDER BY time ASC
"""

result = client.query(query)
df_trend = pd.DataFrame(list(result.get_points()))
df_trend['time'] = pd.to_datetime(df_trend['time'])
df_trend = df_trend.set_index('time')

# Faire de même pour les autres measurements
# indicators_momentum, indicators_volatility, etc.

# Fusionner toutes les features
df_features = pd.concat([df_trend, df_momentum, df_volatility, ...], axis=1)

# Charger les labels
query_labels = """
SELECT * FROM labels
WHERE exchange='binance' AND symbol='BTC/EUR' AND timeframe='1h'
AND time >= '2024-01-01T00:00:00Z' AND time <= '2024-12-31T23:59:59Z'
ORDER BY time ASC
"""
result_labels = client.query(query_labels)
df_labels = pd.DataFrame(list(result_labels.get_points()))
df_labels['time'] = pd.to_datetime(df_labels['time'])
df_labels = df_labels.set_index('time')

# Séparer features et labels
X = df_features.drop(columns=['exchange', 'symbol', 'timeframe'])
y = df_labels[['label_ret_1', 'label_cls3_1']]
```

### Avantages de cette architecture

1. **Requêtes ciblées** : Tu peux charger uniquement les familles d'indicateurs nécessaires
2. **Performance** : Chaque measurement est plus légère, les requêtes sont plus rapides
3. **Flexibilité** : Tu peux supprimer/recréer une seule famille sans toucher aux autres
4. **Organisation** : Séparation logique par type d'indicateur
5. **Scalabilité** : Facile d'ajouter de nouvelles measurements sans impacter les existantes

## Vérification

### Vérifier que les données sont bien enregistrées

```bash
# Compter le total de points écrits
influx -database crypto_histo -execute "SELECT COUNT(*) FROM indicators_trend"
influx -database crypto_histo -execute "SELECT COUNT(*) FROM indicators_momentum"
influx -database crypto_histo -execute "SELECT COUNT(*) FROM labels"

# Vérifier les séries disponibles
influx -database crypto_histo -execute "SHOW SERIES FROM indicators_trend"
```

### Vérifier les tags

```bash
# Lister toutes les combinaisons exchange/symbol/timeframe
influx -database crypto_histo -execute "SHOW TAG VALUES FROM indicators_trend WITH KEY = exchange"
influx -database crypto_histo -execute "SHOW TAG VALUES FROM indicators_trend WITH KEY = symbol"
influx -database crypto_histo -execute "SHOW TAG VALUES FROM indicators_trend WITH KEY = timeframe"
```

## Notes importantes

1. **Base de données** : Les indicateurs sont stockés dans `crypto_histo` (même base que les bougies)
2. **Séparation** : Les bougies restent dans la measurement `candles`, les indicateurs dans 9 measurements séparées
3. **Tags communs** : Toutes les measurements partagent les mêmes tags (`exchange`, `symbol`, `timeframe`)
4. **Temps** : Le timestamp est en millisecondes Unix (format InfluxDB standard)
5. **Performance** : Les données sont écrites par batch de 5000 points pour optimiser les performances

## Troubleshooting

### Aucune donnée n'est écrite

1. Vérifie que InfluxDB est accessible depuis ta machine :
   ```bash
   # Depuis Windows, tu peux tester via SSH
   ssh pi@node8.lan "influx -database crypto_histo -execute 'SHOW MEASUREMENTS'"
   ```

2. Vérifie que les bougies existent pour la période demandée :
   ```bash
   influx -database crypto_histo -execute "SELECT COUNT(*) FROM candles WHERE exchange='binance' AND symbol='BTC/EUR' AND timeframe='1h'"
   ```

3. Vérifie les logs du script pour voir les erreurs éventuelles

### Erreurs de connexion

Si tu es sur Windows et que InfluxDB n'est pas accessible directement, le script gère les erreurs de connexion gracieusement. Tu peux aussi exécuter le script depuis un worker Linux via SSH.
