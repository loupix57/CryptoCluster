# Fondements Mathématiques des Stratégies de Trading

## Table des Matières

1. [Patterns de Chandelles](#patterns-de-chandelles)
2. [Indicateurs Techniques](#indicateurs-techniques)
3. [Probabilités et Statistiques](#probabilités-et-statistiques)
4. [Métriques de Performance](#métriques-de-performance)

---

## Patterns de Chandelles

### Définitions Mathématiques

Une chandelle (candlestick) est définie par 5 valeurs :
- **O** (Open) : Prix d'ouverture
- **H** (High) : Prix maximum
- **L** (Low) : Prix minimum
- **C** (Close) : Prix de clôture
- **V** (Volume) : Volume échangé

### Caractéristiques Calculées

#### Corps (Body)
```
Body = |C - O|
```

Le corps représente la différence entre le prix d'ouverture et de clôture.

#### Ombre Supérieure (Upper Shadow)
```
Upper Shadow = H - max(O, C)
```

L'ombre supérieure représente la distance entre le maximum et le plus haut entre O et C.

#### Ombre Inférieure (Lower Shadow)
```
Lower Shadow = min(O, C) - L
```

L'ombre inférieure représente la distance entre le minimum et le plus bas entre O et C.

#### Range Total
```
Range = H - L
```

Le range total représente l'amplitude totale de la chandelle.

#### Pourcentage du Corps
```
Body % = (Body / Range) × 100
```

Indique la proportion du corps par rapport au range total.

### Patterns Mathématiques

#### 1. Doji

Un Doji indique une indécision du marché. Mathématiquement :

```
Body % < threshold
```

où `threshold` est généralement fixé à 0.1 (10%).

**Interprétation** : Quand le corps est très petit par rapport au range, cela signifie que les acheteurs et vendeurs sont en équilibre.

#### 2. Hammer

Le Hammer est un signal haussier. Conditions mathématiques :

```
Lower Shadow ≥ 2 × Body
Upper Shadow ≤ 0.3 × Body
C > (L + Range × 0.5)
```

**Interprétation** : Une grande ombre inférieure indique que les vendeurs ont tenté de faire baisser le prix, mais les acheteurs ont repris le contrôle.

#### 3. Shooting Star

Le Shooting Star est un signal baissier. Conditions mathématiques :

```
Upper Shadow ≥ 2 × Body
Lower Shadow ≤ 0.3 × Body
C < (H - Range × 0.5)
```

**Interprétation** : Une grande ombre supérieure indique que les acheteurs ont tenté de faire monter le prix, mais les vendeurs ont repris le contrôle.

#### 4. Engulfing Pattern

**Bullish Engulfing** :
```
C_prev < O_prev  (chandelle précédente baissière)
C_curr > O_curr  (chandelle actuelle haussière)
O_curr < C_prev  (ouverture actuelle < clôture précédente)
C_curr > O_prev  (clôture actuelle > ouverture précédente)
```

**Bearish Engulfing** :
```
C_prev > O_prev  (chandelle précédente haussière)
C_curr < O_curr  (chandelle actuelle baissière)
O_curr > C_prev  (ouverture actuelle > clôture précédente)
C_curr < O_prev  (clôture actuelle < ouverture précédente)
```

**Interprétation** : Le pattern Engulfing indique un renversement de tendance. La chandelle actuelle "engloutit" complètement la précédente.

#### 5. Three White Soldiers

Trois chandelles haussières consécutives avec des closes progressifs :

```
C[i] > O[i]  pour i ∈ {0, 1, 2}
C[i] > C[i-1]  pour i ∈ {1, 2}
```

**Interprétation** : Force d'achat croissante sur trois périodes consécutives.

#### 6. Three Black Crows

Trois chandelles baissières consécutives avec des closes progressifs :

```
C[i] < O[i]  pour i ∈ {0, 1, 2}
C[i] < C[i-1]  pour i ∈ {1, 2}
```

**Interprétation** : Force de vente croissante sur trois périodes consécutives.

---

## Indicateurs Techniques

### RSI (Relative Strength Index)

Le RSI mesure la force relative des mouvements de prix.

#### Calcul

1. **Calcul des variations** :
```
Δ[i] = C[i] - C[i-1]
```

2. **Gains et pertes** :
```
Gain[i] = Δ[i] si Δ[i] > 0, sinon 0
Loss[i] = |Δ[i]| si Δ[i] < 0, sinon 0
```

3. **Moyennes mobiles des gains et pertes** (période N = 14) :
```
AvgGain = (1/N) × Σ(Gain[i]) pour i de 1 à N
AvgLoss = (1/N) × Σ(Loss[i]) pour i de 1 à N
```

4. **Ratio RS** :
```
RS = AvgGain / AvgLoss
```

5. **RSI** :
```
RSI = 100 - (100 / (1 + RS))
```

#### Interprétation

- **RSI > 70** : Survente (surachat) - signal de vente
- **RSI < 30** : Surchauffe (survente) - signal d'achat
- **30 ≤ RSI ≤ 70** : Zone neutre

#### Formule Alternative (Wilder's Smoothing)

Pour un calcul plus lisse, on utilise la moyenne de Wilder :

```
AvgGain[t] = ((N-1) × AvgGain[t-1] + Gain[t]) / N
AvgLoss[t] = ((N-1) × AvgLoss[t-1] + Loss[t]) / N
```

### MACD (Moving Average Convergence Divergence)

Le MACD mesure la convergence/divergence de deux moyennes mobiles exponentielles.

#### Calcul

1. **EMA Rapide** (période 12) :
```
EMA_fast[t] = α_fast × C[t] + (1 - α_fast) × EMA_fast[t-1]
```
où `α_fast = 2 / (12 + 1) = 0.1538`

2. **EMA Lente** (période 26) :
```
EMA_slow[t] = α_slow × C[t] + (1 - α_slow) × EMA_slow[t-1]
```
où `α_slow = 2 / (26 + 1) = 0.0741`

3. **Ligne MACD** :
```
MACD_line = EMA_fast - EMA_slow
```

4. **Ligne de Signal** (EMA du MACD, période 9) :
```
Signal_line[t] = α_signal × MACD_line[t] + (1 - α_signal) × Signal_line[t-1]
```
où `α_signal = 2 / (9 + 1) = 0.2`

5. **Histogramme** :
```
Histogram = MACD_line - Signal_line
```

#### Signaux

- **Signal d'achat** : Quand MACD_line croise Signal_line vers le haut
- **Signal de vente** : Quand MACD_line croise Signal_line vers le bas

### Bandes de Bollinger

Les Bandes de Bollinger mesurent la volatilité autour d'une moyenne mobile.

#### Calcul

1. **Moyenne Mobile Simple** (période N = 20) :
```
SMA = (1/N) × Σ(C[i]) pour i de 1 à N
```

2. **Écart-type** :
```
σ = √((1/N) × Σ(C[i] - SMA)²)
```

3. **Bande Supérieure** :
```
Upper Band = SMA + (k × σ)
```
où `k = 2` (facteur d'écart-type)

4. **Bande Inférieure** :
```
Lower Band = SMA - (k × σ)
```

5. **Bande Médiane** :
```
Middle Band = SMA
```

#### Signaux

- **Prix > Upper Band** : Signal de vente (surachat)
- **Prix < Lower Band** : Signal d'achat (survente)
- **Prix entre les bandes** : Zone neutre

#### %B (Pourcentage de Bollinger)

```
%B = (C - Lower Band) / (Upper Band - Lower Band)
```

- **%B > 1** : Prix au-dessus de la bande supérieure
- **%B < 0** : Prix en-dessous de la bande inférieure
- **0 ≤ %B ≤ 1** : Prix entre les bandes

### Moyennes Mobiles

#### Simple Moving Average (SMA)

```
SMA[t] = (1/N) × Σ(C[i]) pour i de t-N+1 à t
```

#### Exponential Moving Average (EMA)

```
EMA[t] = α × C[t] + (1 - α) × EMA[t-1]
```

où `α = 2 / (N + 1)` est le facteur de lissage.

#### Crossover

Un crossover se produit quand :
```
EMA_fast[t] > EMA_slow[t] ET EMA_fast[t-1] ≤ EMA_slow[t-1]  (crossover haussier)
EMA_fast[t] < EMA_slow[t] ET EMA_fast[t-1] ≥ EMA_slow[t-1]  (crossover baissier)
```

---

## Probabilités et Statistiques

### Probabilité Conditionnelle d'un Signal

Pour un pattern donné, on peut calculer la probabilité conditionnelle de succès :

```
P(Succès | Pattern) = (Nombre de trades gagnants avec pattern) / (Nombre total de trades avec pattern)
```

### Taux de Réussite (Win Rate)

```
Win Rate = (Nombre de trades gagnants) / (Nombre total de trades)
```

### Ratio Risque/Récompense

```
Risk/Reward Ratio = (Prix d'entrée - Stop Loss) / (Take Profit - Prix d'entrée)
```

### Espérance Mathématique

L'espérance mathématique d'une stratégie :

```
E[PnL] = (Win Rate × Avg Win) - ((1 - Win Rate) × Avg Loss)
```

Une stratégie est rentable si `E[PnL] > 0`.

### Variance et Écart-Type

La variance des rendements :

```
Var(R) = E[(R - E[R])²]
```

L'écart-type (volatilité) :

```
σ = √Var(R)
```

### Sharpe Ratio

Le ratio de Sharpe mesure le rendement ajusté au risque :

```
Sharpe Ratio = (R_p - R_f) / σ_p
```

où :
- `R_p` : Rendement du portefeuille
- `R_f` : Taux sans risque (généralement 0)
- `σ_p` : Écart-type des rendements

Pour le trading intraday, on annualise souvent :

```
Sharpe Ratio (annualisé) = √252 × (Rendement moyen / Écart-type)
```

### Sortino Ratio

Similaire au Sharpe, mais ne pénalise que la volatilité négative :

```
Sortino Ratio = (R_p - R_f) / σ_down
```

où `σ_down` est l'écart-type des rendements négatifs uniquement.

### Maximum Drawdown (MDD)

Le drawdown maximum mesure la perte maximale depuis un pic :

```
DD[t] = (Peak[t] - Value[t]) / Peak[t]
MDD = max(DD[t]) pour tout t
```

### Calmar Ratio

```
Calmar Ratio = (Rendement annualisé) / (Maximum Drawdown)
```

---

## Métriques de Performance

### Rendement Total

```
Total Return = (Capital Final - Capital Initial) / Capital Initial
```

### Rendement Annualisé

```
Annualized Return = (1 + Total Return)^(252 / Nombre de jours) - 1
```

### Volatilité Annualisée

```
Annualized Volatility = σ × √252
```

### Profit Factor

```
Profit Factor = (Somme des gains) / (Somme des pertes)
```

Un Profit Factor > 1 indique une stratégie rentable.

### Expectancy (Espérance par Trade)

```
Expectancy = (Win Rate × Avg Win) - (Loss Rate × Avg Loss)
```

### Kelly Criterion

Le critère de Kelly détermine la taille optimale de position :

```
f* = (p × b - q) / b
```

où :
- `p` : Probabilité de gain
- `q` : Probabilité de perte (1 - p)
- `b` : Ratio gain/perte

**Exemple** : Si p = 0.6, b = 2 (gain moyen = 2 × perte moyenne)
```
f* = (0.6 × 2 - 0.4) / 2 = 0.4
```

On devrait risquer 40% du capital sur chaque trade (en pratique, on utilise souvent une fraction de Kelly, comme 0.25 × f*).

### T-Statistic

Pour tester la significativité statistique d'une stratégie :

```
t = (Rendement moyen) / (Écart-type / √n)
```

où `n` est le nombre d'observations.

Un |t| > 2 indique généralement une significativité statistique.

### P-Value

La p-value mesure la probabilité d'observer un résultat aussi extrême sous l'hypothèse nulle (rendement = 0).

Une p-value < 0.05 indique généralement une significativité statistique.

---

## Références

- Wilder, J. W. (1978). "New Concepts in Technical Trading Systems"
- Bollinger, J. (2001). "Bollinger on Bollinger Bands"
- Kelly, J. L. (1956). "A New Interpretation of Information Rate"

