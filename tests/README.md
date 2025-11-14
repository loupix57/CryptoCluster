# Tests pour CryptoCluster

## Vue d'Ensemble

Suite de tests unitaires et d'intégration pour valider le fonctionnement du projet CryptoCluster.

**Statut actuel** : 69 tests passent sur 75 (92% de réussite)

## Structure

```
tests/
├── unit/              # Tests unitaires
│   ├── strategies/   # Tests des stratégies
│   │   ├── test_base_strategy.py
│   │   ├── test_candlestick_patterns.py
│   │   ├── test_candlestick_strategies.py
│   │   └── test_strategy_factory.py
│   ├── ai/           # Tests du module AI
│   │   ├── test_ml_models.py
│   │   ├── test_ml_inference.py
│   │   ├── test_nlp.py
│   │   └── test_anomaly_detection.py
│   └── core/         # Tests du module core
│       └── test_base_exchange.py
│
└── integration/       # Tests d'intégration
    ├── strategies/   # Tests d'intégration des stratégies
    │   └── test_strategy_integration.py
    └── ai/           # Tests d'intégration du module AI
        └── test_ml_integration.py
```

## Installation

```bash
# Activer l'environnement conda
conda activate cryptocluster

# Installer pytest et dépendances
pip install pytest pytest-mock pytest-cov
```

Les dépendances sont déjà dans `requirements.txt`.

## Exécution des Tests

### Tous les tests

```bash
pytest
```

### Tests unitaires uniquement

```bash
pytest tests/unit/
```

### Tests d'intégration uniquement

```bash
pytest tests/integration/
```

### Tests spécifiques

```bash
# Tests d'une stratégie
pytest tests/unit/strategies/test_candlestick_patterns.py

# Tests du module AI
pytest tests/unit/ai/

# Un test spécifique
pytest tests/unit/strategies/test_base_strategy.py::TestBaseStrategy::test_generate_signal
```

### Avec couverture

```bash
pytest --cov=exchanges --cov=ai --cov-report=html
```

Le rapport HTML sera généré dans `htmlcov/`.

## Marqueurs

Utilise les marqueurs pour filtrer les tests :

```bash
# Tests unitaires uniquement
pytest -m unit

# Tests d'intégration uniquement
pytest -m integration

# Exclure les tests lents
pytest -m "not slow"
```

## Configuration

Voir `pytest.ini` pour la configuration complète.

## Résultats Actuels

### Tests qui passent (69/75)

- **Stratégies** : Tests de base, factory, patterns de chandelles (la plupart)
- **Module AI** : Tests ML (modèles, inference), NLP, détection d'anomalies
- **Module Core** : Tests BaseExchange
- **Intégration** : Tests d'intégration ML et stratégies (partiels)

### Tests à corriger (6/75)

1. **ModelLoader** (3 tests) : Problèmes de mock pour les fichiers de modèles
2. **Patterns de chandelles** (3 tests) : Critères de détection stricts (Doji, Shooting Star, Inverted Hammer)

## Fixtures Partagées

Les fixtures sont définies dans `conftest.py` :

- `sample_ohlcv_data` : Données OHLCV d'exemple
- `sample_indicators` : Indicateurs techniques d'exemple

## Bonnes Pratiques

1. **Nommage** : Les tests doivent commencer par `test_`
2. **Classes de test** : Commencent par `Test`
3. **Mocks** : Utiliser `unittest.mock` pour isoler les dépendances
4. **Assertions** : Utiliser des assertions claires et descriptives
5. **Pas de typage** : Compatible Python 3.9, pas d'annotations de type

## Exemples

### Test unitaire simple

```python
def test_strategy_initialization():
    strategy = EngulfingStrategy()
    assert strategy.name == 'EngulfingStrategy'
```

### Test avec mock

```python
@patch('ccxt.binance')
def test_fetch_ticker(self, mock_binance_class):
    mock_exchange = Mock()
    mock_exchange.fetch_ticker.return_value = {'symbol': 'BTC/USDT', 'last': 50000.0}
    mock_binance_class.return_value = mock_exchange
    
    exchange = CCXTExchange('binance', {})
    exchange.initialize()
    ticker = exchange.fetch_ticker('BTC/USDT')
    
    assert ticker['symbol'] == 'BTC/USDT'
```

## Contribution

Lors de l'ajout de nouveaux tests :

1. Respecter la structure existante
2. Ajouter des docstrings descriptives
3. Utiliser des fixtures partagées quand possible
4. Mocker les dépendances externes
5. Tester les cas limites et les erreurs

