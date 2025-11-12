# Analyse de Performance des Stratégies

## Table des Matières

1. [Méthodologie de Backtesting](#méthodologie-de-backtesting)
2. [Métriques de Performance](#métriques-de-performance)
3. [Analyse Statistique](#analyse-statistique)
4. [Optimisation de Paramètres](#optimisation-de-paramètres)
5. [Gestion du Risque](#gestion-du-risque)

---

## Méthodologie de Backtesting

### Principe du Backtesting

Le backtesting consiste à tester une stratégie sur des données historiques pour évaluer sa performance potentielle.

### Processus

1. **Collecte des données** : Récupérer les données OHLCV historiques
2. **Application de la stratégie** : Générer des signaux selon les règles
3. **Simulation des trades** : Exécuter virtuellement les ordres
4. **Calcul des métriques** : Analyser les résultats

### Biais à Éviter

#### 1. Look-Ahead Bias

**Définition** : Utiliser des informations futures pour prendre des décisions passées.

**Exemple** : Utiliser le prix de clôture de la période t pour générer un signal à la période t.

**Solution** : Toujours utiliser uniquement les données disponibles jusqu'à la période t-1.

#### 2. Survivorship Bias

**Définition** : Tester uniquement sur des actifs qui existent encore.

**Solution** : Inclure tous les actifs, y compris ceux qui ont disparu.

#### 3. Overfitting

**Définition** : Optimiser les paramètres pour maximiser la performance sur les données d'entraînement, au détriment de la généralisation.

**Solution** :
- Utiliser une validation croisée (train/test split)
- Tester sur des périodes hors échantillon
- Utiliser des paramètres robustes (pas trop spécifiques)

#### 4. Transaction Costs

**Définition** : Ignorer les frais de trading.

**Solution** : Soustraire les frais de chaque trade :
```
PnL_net = PnL_brut - (Frais d'entrée + Frais de sortie)
```

Typiquement :
- Frais spot : 0.1% à 0.2% par trade
- Frais futures : 0.02% à 0.05% par trade

---

## Métriques de Performance

### Métriques de Rendement

#### 1. Rendement Total

```
Total Return = (Capital Final - Capital Initial) / Capital Initial
```

**Exemple** :
- Capital initial : 10,000 €
- Capital final : 12,500 €
- Rendement total : (12,500 - 10,000) / 10,000 = 25%

#### 2. Rendement Annualisé

```
Annualized Return = (1 + Total Return)^(252 / Nombre de jours) - 1
```

**Exemple** :
- Rendement total : 25%
- Période : 6 mois (126 jours)
- Rendement annualisé : (1.25)^(252/126) - 1 = 56.25%

#### 3. Rendement Moyen par Trade

```
Avg Return per Trade = Total Return / Nombre de trades
```

### Métriques de Risque

#### 1. Volatilité (Écart-Type)

```
σ = √(Σ(R[i] - R_mean)²) / (n - 1))
```

où :
- `R[i]` : Rendement du trade i
- `R_mean` : Rendement moyen
- `n` : Nombre de trades

#### 2. Maximum Drawdown (MDD)

Le drawdown mesure la perte depuis un pic :

```
DD[t] = (Peak[t] - Value[t]) / Peak[t]
MDD = max(DD[t])
```

**Exemple** :
- Pic : 12,000 €
- Creux : 9,000 €
- Drawdown : (12,000 - 9,000) / 12,000 = 25%

#### 3. Value at Risk (VaR)

La VaR mesure la perte potentielle avec un niveau de confiance donné.

Pour un niveau de confiance de 95% :
```
VaR_95% = μ - 1.645 × σ
```

où `μ` est le rendement moyen et `σ` l'écart-type.

### Métriques de Ratio

#### 1. Sharpe Ratio

```
Sharpe = (R_p - R_f) / σ_p
```

où :
- `R_p` : Rendement du portefeuille
- `R_f` : Taux sans risque (0 pour le crypto)
- `σ_p` : Écart-type des rendements

**Interprétation** :
- Sharpe < 1 : Performance médiocre
- 1 ≤ Sharpe < 2 : Performance acceptable
- 2 ≤ Sharpe < 3 : Performance bonne
- Sharpe ≥ 3 : Performance excellente

#### 2. Sortino Ratio

```
Sortino = (R_p - R_f) / σ_down
```

où `σ_down` est l'écart-type des rendements négatifs uniquement.

#### 3. Calmar Ratio

```
Calmar = (Rendement annualisé) / (Maximum Drawdown)
```

**Interprétation** :
- Calmar > 3 : Excellent
- 1 < Calmar ≤ 3 : Bon
- Calmar ≤ 1 : Médiocre

#### 4. Profit Factor

```
Profit Factor = (Somme des gains) / (Somme des pertes)
```

**Interprétation** :
- Profit Factor > 1 : Stratégie rentable
- Profit Factor < 1 : Stratégie perdante

### Métriques de Trading

#### 1. Win Rate

```
Win Rate = (Nombre de trades gagnants) / (Nombre total de trades)
```

#### 2. Average Win / Average Loss

```
Avg Win = (Somme des gains) / (Nombre de trades gagnants)
Avg Loss = (Somme des pertes) / (Nombre de trades perdants)
```

#### 3. Risk/Reward Ratio

```
R/R Ratio = Avg Win / Avg Loss
```

#### 4. Expectancy

```
Expectancy = (Win Rate × Avg Win) - (Loss Rate × Avg Loss)
```

**Exemple** :
- Win Rate : 60%
- Avg Win : 100 €
- Avg Loss : 50 €
- Expectancy : (0.6 × 100) - (0.4 × 50) = 40 €

Chaque trade génère en moyenne 40 € de profit.

---

## Analyse Statistique

### Test de Significativité

#### T-Test

Pour tester si le rendement moyen est significativement différent de zéro :

```
t = (R_mean - 0) / (σ / √n)
```

**Hypothèses** :
- H0 : Rendement moyen = 0
- H1 : Rendement moyen ≠ 0

**Règle de décision** :
- |t| > 2 : Rejeter H0 (rendement significatif)
- |t| ≤ 2 : Accepter H0 (rendement non significatif)

#### P-Value

La p-value mesure la probabilité d'observer un résultat aussi extrême sous H0.

- p-value < 0.05 : Significatif à 95%
- p-value < 0.01 : Significatif à 99%

### Distribution des Rendements

#### Normalité

Pour tester si les rendements suivent une distribution normale, on peut utiliser le test de Shapiro-Wilk ou le test de Jarque-Bera.

#### Skewness (Asymétrie)

```
Skewness = E[((R - μ) / σ)³]
```

- Skewness > 0 : Distribution décalée vers la droite (plus de gains extrêmes)
- Skewness < 0 : Distribution décalée vers la gauche (plus de pertes extrêmes)

#### Kurtosis (Aplatissement)

```
Kurtosis = E[((R - μ) / σ)⁴]
```

- Kurtosis > 3 : Distribution avec queues épaisses (plus de valeurs extrêmes)
- Kurtosis < 3 : Distribution avec queues fines

### Corrélation

Pour mesurer la corrélation entre deux stratégies :

```
ρ = Cov(R1, R2) / (σ1 × σ2)
```

où :
- `Cov(R1, R2)` : Covariance entre les rendements
- `σ1, σ2` : Écart-types respectifs

---

## Optimisation de Paramètres

### Grid Search

Recherche exhaustive sur une grille de paramètres :

```python
for param1 in range(min1, max1, step1):
    for param2 in range(min2, max2, step2):
        strategy = create_strategy(param1, param2)
        performance = backtest(strategy)
        results.append((param1, param2, performance))
```

### Walk-Forward Analysis

1. Diviser les données en fenêtres d'entraînement et de test
2. Optimiser sur la fenêtre d'entraînement
3. Tester sur la fenêtre de test
4. Avancer la fenêtre et répéter

**Avantages** :
- Évite l'overfitting
- Teste la robustesse de la stratégie

### Out-of-Sample Testing

1. **In-Sample** (70%) : Données d'entraînement
2. **Out-of-Sample** (30%) : Données de test

Ne jamais optimiser sur les données out-of-sample.

---

## Gestion du Risque

### Position Sizing

#### Fixed Fractional

Risquer un pourcentage fixe du capital sur chaque trade :

```
Position Size = Capital × Risk Percentage
```

**Exemple** : Risquer 2% du capital
- Capital : 10,000 €
- Position size : 10,000 × 0.02 = 200 €

#### Kelly Criterion

```
f* = (p × b - q) / b
```

où :
- `p` : Probabilité de gain
- `q` : Probabilité de perte (1 - p)
- `b` : Ratio gain/perte

**Exemple** :
- Win Rate : 60%
- Avg Win : 200 €
- Avg Loss : 100 €
- b = 200 / 100 = 2
- f* = (0.6 × 2 - 0.4) / 2 = 0.4

On devrait risquer 40% du capital, mais en pratique on utilise souvent une fraction (ex: 0.25 × f* = 10%).

### Stop Loss et Take Profit

#### Stop Loss

Limite la perte maximale :

```
Stop Loss = Entry Price × (1 - Risk Percentage)
```

**Exemple** :
- Entry : 100 €
- Risk : 2%
- Stop Loss : 100 × 0.98 = 98 €

#### Take Profit

Objectif de profit :

```
Take Profit = Entry Price × (1 + Reward Percentage)
```

**Exemple** :
- Entry : 100 €
- Reward : 4%
- Take Profit : 100 × 1.04 = 104 €

#### Risk/Reward Ratio

```
R/R = (Take Profit - Entry) / (Entry - Stop Loss)
```

Dans l'exemple : (104 - 100) / (100 - 98) = 2:1

### Diversification

#### Nombre de Positions

Limiter le nombre de positions simultanées pour réduire le risque de corrélation.

#### Corrélation entre Actifs

Éviter de prendre des positions sur des actifs fortement corrélés.

### Drawdown Management

#### Limite de Drawdown

Arrêter le trading si le drawdown dépasse un seuil :

```
if Current Drawdown > Max Allowed Drawdown:
    Stop Trading
```

**Exemple** : Arrêter si drawdown > 20%

#### Recovery Time

Temps nécessaire pour récupérer après un drawdown :

```
Recovery Time = (Peak Value - Trough Value) / (Average Daily Return)
```

---

## Références

- Prado, M. L. (2018). "Advances in Financial Machine Learning"
- Chan, E. P. (2013). "Algorithmic Trading: Winning Strategies and Their Rationale"
- Kaufman, P. J. (2013). "Trading Systems and Methods"

