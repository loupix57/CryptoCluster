# Documentation des Stratégies de Trading

## Vue d'Ensemble

Cette documentation couvre les aspects mathématiques, probabilistes et statistiques des stratégies de trading implémentées dans le projet CryptoCluster.

## Documents Disponibles

### 1. [Fondements Mathématiques](./mathematical_foundations.md)

Ce document explique les bases mathématiques de tous les indicateurs et patterns :

- **Patterns de Chandelles** : Formules mathématiques pour chaque pattern (Doji, Hammer, Engulfing, etc.)
- **Indicateurs Techniques** : 
  - RSI (Relative Strength Index) avec formules complètes
  - MACD (Moving Average Convergence Divergence)
  - Bandes de Bollinger
  - Moyennes mobiles (SMA, EMA)
- **Probabilités et Statistiques** : Probabilités conditionnelles, espérance mathématique
- **Métriques de Performance** : Sharpe Ratio, Sortino Ratio, Maximum Drawdown, etc.

**Public cible** : Développeurs, traders quantitatifs, chercheurs

### 2. [Analyse de Performance des Stratégies](./strategy_performance_analysis.md)

Ce document détaille comment analyser et optimiser les stratégies :

- **Méthodologie de Backtesting** : Processus complet, biais à éviter
- **Métriques de Performance** : Rendement, risque, ratios
- **Analyse Statistique** : Tests de significativité, distribution des rendements
- **Optimisation de Paramètres** : Grid search, walk-forward analysis
- **Gestion du Risque** : Position sizing, stop loss, take profit

**Public cible** : Traders, analystes quantitatifs

### 3. [Patterns de Chandelles : Guide Complet](./candlestick_patterns_detailed.md)

Ce document est un guide détaillé sur tous les patterns de chandelles :

- **Patterns de Renversement** : Hammer, Shooting Star, Engulfing, Hanging Man, Inverted Hammer
- **Patterns de Continuation** : Three White Soldiers, Three Black Crows
- **Patterns d'Indécision** : Doji, Spinning Top
- **Probabilités de Succès** : Tableau de référence avec probabilités historiques
- **Combinaisons de Patterns** : Comment combiner plusieurs patterns

**Public cible** : Traders techniques, analystes chartistes

## Structure des Documents

```
docs/strategies/
├── README.md                           # Ce fichier (index)
├── mathematical_foundations.md         # Fondements mathématiques
├── strategy_performance_analysis.md    # Analyse de performance
└── candlestick_patterns_detailed.md    # Guide des patterns de chandelles
```

## Concepts Clés

### Indicateurs Techniques

#### RSI (Relative Strength Index)
- Mesure la force relative des mouvements de prix
- Formule : `RSI = 100 - (100 / (1 + RS))`
- Signaux : RSI > 70 (vente), RSI < 30 (achat)

#### MACD (Moving Average Convergence Divergence)
- Mesure la convergence/divergence de deux EMA
- Composants : MACD line, Signal line, Histogram
- Signaux : Crossover MACD/Signal

#### Bandes de Bollinger
- Mesure la volatilité autour d'une moyenne mobile
- Formule : `Upper/Lower = SMA ± (k × σ)`
- Signaux : Prix hors des bandes

### Patterns de Chandelles

#### Patterns Haussiers
- **Hammer** : Probabilité ~60-65%
- **Bullish Engulfing** : Probabilité ~65-70%
- **Three White Soldiers** : Probabilité ~70-75%

#### Patterns Baissiers
- **Shooting Star** : Probabilité ~60-65%
- **Bearish Engulfing** : Probabilité ~65-70%
- **Three Black Crows** : Probabilité ~70-75%

### Métriques de Performance

#### Rendement
- **Total Return** : `(Capital Final - Capital Initial) / Capital Initial`
- **Annualized Return** : `(1 + Total Return)^(252 / jours) - 1`

#### Risque
- **Volatilité** : Écart-type des rendements
- **Maximum Drawdown** : Perte maximale depuis un pic
- **VaR** : Value at Risk

#### Ratios
- **Sharpe Ratio** : `(R_p - R_f) / σ_p`
- **Sortino Ratio** : `(R_p - R_f) / σ_down`
- **Profit Factor** : `(Somme gains) / (Somme pertes)`

## Utilisation Pratique

### Exemple : Calculer le RSI

```python
# 1. Calculer les variations
delta = prices.diff()

# 2. Séparer gains et pertes
gains = delta.where(delta > 0, 0)
losses = -delta.where(delta < 0, 0)

# 3. Moyennes mobiles (période 14)
avg_gain = gains.rolling(14).mean()
avg_loss = losses.rolling(14).mean()

# 4. Ratio RS
rs = avg_gain / avg_loss

# 5. RSI
rsi = 100 - (100 / (1 + rs))
```

### Exemple : Détecter un Hammer

```python
# Conditions
body = abs(close - open)
lower_shadow = min(open, close) - low
upper_shadow = high - max(open, close)
range_total = high - low

# Vérification
is_hammer = (
    lower_shadow >= 2 * body and
    upper_shadow <= 0.3 * body and
    close > (low + range_total * 0.5)
)
```

### Exemple : Calculer le Sharpe Ratio

```python
import numpy as np

# Rendements
returns = equity_curve.pct_change().dropna()

# Sharpe Ratio annualisé
sharpe = np.sqrt(252) * returns.mean() / returns.std()
```

## Références Bibliographiques

### Livres
- Wilder, J. W. (1978). "New Concepts in Technical Trading Systems"
- Bollinger, J. (2001). "Bollinger on Bollinger Bands"
- Nison, S. (2001). "Japanese Candlestick Charting Techniques"
- Prado, M. L. (2018). "Advances in Financial Machine Learning"

### Articles
- Kelly, J. L. (1956). "A New Interpretation of Information Rate"
- Sharpe, W. F. (1966). "Mutual Fund Performance"

## Glossaire

- **OHLCV** : Open, High, Low, Close, Volume
- **EMA** : Exponential Moving Average
- **SMA** : Simple Moving Average
- **RSI** : Relative Strength Index
- **MACD** : Moving Average Convergence Divergence
- **MDD** : Maximum Drawdown
- **VaR** : Value at Risk
- **PnL** : Profit and Loss
- **Win Rate** : Taux de réussite
- **R/R Ratio** : Risk/Reward Ratio

## Contribution

Pour améliorer cette documentation :
1. Vérifier les formules mathématiques
2. Ajouter des exemples concrets
3. Mettre à jour les probabilités avec de nouvelles données
4. Corriger les erreurs éventuelles

## Licence

Cette documentation fait partie du projet CryptoCluster.

