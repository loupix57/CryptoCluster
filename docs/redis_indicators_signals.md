# Stockage des Indicateurs et Signaux dans RedisTimeSeries

## État actuel

### Ce qui est stocké dans RedisTimeSeries

- **Ticks** : Prix et volume en temps réel
  - `tick:{exchange}:{symbol}:price`
  - `tick:{exchange}:{symbol}:volume`

- **Trades** : Prix et volume des trades
  - `trade:{exchange}:{symbol}:price`
  - `trade:{exchange}:{symbol}:volume`

### Ce qui n'était PAS stocké (maintenant ajouté)

- **Indicateurs techniques** : RSI, SMA, EMA, etc.
- **Signaux de trading** : BUY/SELL/HOLD générés par les stratégies

## Nouvelle architecture

### Indicateurs techniques

**Format des séries** : `indicator:{exchange}:{symbol}:{indicator_name}`

Exemples :
- `indicator:binance:BTC/USDT:RSI`
- `indicator:binance:BTC/USDT:SMA_20`
- `indicator:binance:BTC/USDT:EMA_50`

**Rétention** : 3 jours par défaut (configurable)

### Signaux de trading

**Format des séries** :
- `signal:{exchange}:{symbol}:{strategy_name}` → Valeur du signal (BUY=1, SELL=-1, HOLD=0)
- `signal:{exchange}:{symbol}:{strategy_name}:strength` → Force du signal (0.0 à 1.0)

Exemples :
- `signal:binance:BTC/USDT:RSI_Strategy`
- `signal:binance:BTC/USDT:RSI_Strategy:strength`

**Rétention** : 3 jours par défaut

## Utilisation

### Stocker un indicateur

```python
from exchanges.workers.indicator_storage_worker import store_indicator_worker

result = store_indicator_worker(
    exchange_id="binance",
    symbol="BTC/USDT",
    indicator_name="RSI",
    indicator_value=65.5
)
```

### Stocker un signal

```python
from exchanges.workers.indicator_storage_worker import store_signal_worker

result = store_signal_worker(
    exchange_id="binance",
    symbol="BTC/USDT",
    strategy_name="RSI_Strategy",
    signal_type="BUY",
    signal_strength=0.85,
    price=50000.0
)
```

### Récupérer via l'API

```bash
# Dernier indicateur
GET /api/indicators/binance/BTC/USDT/RSI

# Historique d'un indicateur
GET /api/indicators/binance/BTC/USDT/RSI/history?from_timestamp_ms=1234567890

# Dernier signal
GET /api/indicators/binance/BTC/USDT/RSI_Strategy/signal

# Historique des signaux
GET /api/indicators/binance/BTC/USDT/RSI_Strategy/signals/history
```

## Intégration avec les stratégies

Les workers Dispy stockent maintenant automatiquement :
1. Les indicateurs calculés dans RedisTimeSeries (via `calculate_indicator_worker`)
2. Les signaux générés dans RedisTimeSeries (via `execute_strategy_worker`)

## Architecture complète

```
Worker Dispy calcule indicateur/signal
    ↓
Stockage RedisTimeSeries (temps réel, 3 jours)
    ↓
API FastAPI expose les données depuis RedisTimeSeries
```

## Avantages

1. **Temps réel** : Accès ultra-rapide aux derniers indicateurs/signaux
2. **Historique court terme** : 3 jours dans RedisTimeSeries
3. **Requêtes rapides** : RedisTimeSeries optimisé pour séries temporelles
4. **API unifiée** : Même interface pour tous les types de données
5. **Stockage distribué** : Les workers Dispy stockent directement dans RedisTimeSeries

