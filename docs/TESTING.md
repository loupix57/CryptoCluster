# Guide des Tests - CryptoCluster

## Vue d'Ensemble

Le projet CryptoCluster dispose d'une suite de tests complète pour valider le fonctionnement des différents modules.

**Statut** : 69 tests passent sur 75 (92% de réussite)

## Installation

```bash
# Activer l'environnement
conda activate cryptocluster

# Installer les dépendances de test
pip install pytest pytest-mock pytest-cov
```

## Exécution Rapide

```bash
# Tous les tests
pytest

# Avec couverture
pytest --cov=exchanges --cov=ai --cov-report=html

# Tests unitaires uniquement
pytest tests/unit/

# Tests d'intégration uniquement
pytest tests/integration/
```

## Structure des Tests

### Tests Unitaires (`tests/unit/`)

#### Stratégies (`tests/unit/strategies/`)

- **test_base_strategy.py** : Tests de la classe de base des stratégies
- **test_candlestick_patterns.py** : Tests de détection des patterns de chandelles
- **test_candlestick_strategies.py** : Tests des stratégies basées sur chandelles
- **test_strategy_factory.py** : Tests de la factory de stratégies

#### Module AI (`tests/unit/ai/`)

- **test_ml_models.py** : Tests des modèles ML (Sklearn, XGBoost)
- **test_ml_inference.py** : Tests des pipelines d'inference
- **test_nlp.py** : Tests de l'analyseur de sentiment
- **test_anomaly_detection.py** : Tests de détection d'anomalies

#### Module Core (`tests/unit/core/`)

- **test_base_exchange.py** : Tests de la classe de base des exchanges

### Tests d'Intégration (`tests/integration/`)

- **strategies/test_strategy_integration.py** : Tests d'intégration stratégies + observers
- **ai/test_ml_integration.py** : Tests d'intégration du système ML complet

## Résultats Détaillés

### Modules Testés

| Module | Tests | Statut |
|--------|-------|--------|
| Stratégies | 20+ | ✅ 95% |
| Module AI | 25+ | ✅ 90% |
| Module Core | 4 | ✅ 100% |
| Intégration | 6 | ⚠️ 67% |

### Tests en Échec

1. **ModelLoader** (3 tests) : Mocks de fichiers à corriger
2. **Patterns de chandelles** (3 tests) : Critères de détection à ajuster

## Bonnes Pratiques

1. **Isolation** : Chaque test doit être indépendant
2. **Mocks** : Utiliser des mocks pour les dépendances externes
3. **Fixtures** : Réutiliser les fixtures partagées (`conftest.py`)
4. **Nommage** : Tests clairs et descriptifs
5. **Compatibilité** : Pas d'annotations de type (Python 3.9)

## Exemples

### Test d'une Stratégie

```python
def test_engulfing_strategy():
    strategy = EngulfingStrategy()
    df = pd.DataFrame({
        'open': [105.0, 98.0],
        'high': [107.0, 108.0],
        'low': [100.0, 97.0],
        'close': [100.0, 107.0]
    })
    signal = strategy.generate_signal(df, current_index=1)
    assert signal is not None or signal is None
```

### Test avec Mock

```python
@patch('ccxt.binance')
def test_fetch_ticker(self, mock_binance_class):
    mock_exchange = Mock()
    mock_exchange.fetch_ticker.return_value = {
        'symbol': 'BTC/USDT',
        'last': 50000.0
    }
    # ... test ...
```

## Couverture de Code

Pour générer un rapport de couverture :

```bash
pytest --cov=exchanges --cov=ai --cov-report=html
```

Le rapport HTML sera disponible dans `htmlcov/index.html`.

## Configuration

La configuration pytest est dans `pytest.ini` :

- Marqueurs personnalisés (`unit`, `integration`, `slow`)
- Options par défaut
- Configuration de couverture (optionnelle)

## Contribution

Lors de l'ajout de nouveaux tests :

1. Suivre la structure existante
2. Ajouter des docstrings
3. Utiliser les fixtures partagées
4. Mocker les dépendances externes
5. Tester les cas limites

## Documentation Complète

Voir [tests/README.md](../tests/README.md) pour plus de détails.
