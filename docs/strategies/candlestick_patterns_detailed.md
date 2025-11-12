# Patterns de Chandelles : Guide Complet

## Table des Matières

1. [Introduction](#introduction)
2. [Patterns de Renversement](#patterns-de-renversement)
3. [Patterns de Continuation](#patterns-de-continuation)
4. [Patterns d'Indécision](#patterns-dindécision)
5. [Probabilités de Succès](#probabilités-de-succès)
6. [Combinaisons de Patterns](#combinaisons-de-patterns)

---

## Introduction

### Qu'est-ce qu'un Pattern de Chandelle ?

Un pattern de chandelle est une formation graphique qui apparaît sur un graphique de prix et qui peut indiquer un changement potentiel de direction ou une continuation de tendance.

### Structure d'une Chandelle

```
    High (H)
     |
     | Upper Shadow
     |
Open/Close ──── Body ──── Open/Close
     |
     | Lower Shadow
     |
    Low (L)
```

### Notations

- **O** : Prix d'ouverture
- **H** : Prix maximum
- **L** : Prix minimum
- **C** : Prix de clôture
- **Body** : |C - O|
- **Range** : H - L

---

## Patterns de Renversement

### 1. Hammer (Marteau)

#### Description

Le Hammer est un pattern de renversement haussier qui apparaît généralement après une baisse.

#### Caractéristiques Mathématiques

```
Conditions :
1. Lower Shadow ≥ 2 × Body
2. Upper Shadow ≤ 0.3 × Body
3. C > (L + Range × 0.5)
4. Body % < 30%
```

#### Interprétation

- Les vendeurs ont tenté de faire baisser le prix (longue ombre inférieure)
- Les acheteurs ont repris le contrôle (corps dans la moitié supérieure)
- Signal haussier avec probabilité de succès : **~60-65%**

#### Exemple

```
Prix : 100 €
O = 99.5 €
H = 100.2 €
L = 98.0 €
C = 99.8 €

Body = |99.8 - 99.5| = 0.3 €
Lower Shadow = 99.5 - 98.0 = 1.5 €
Upper Shadow = 100.2 - 99.8 = 0.4 €
Range = 100.2 - 98.0 = 2.2 €

Vérification :
1. 1.5 ≥ 2 × 0.3 = 0.6 ✓
2. 0.4 ≤ 0.3 × 0.3 = 0.09 ✗ (mais proche)
3. 99.8 > (98.0 + 2.2 × 0.5) = 99.1 ✓
```

### 2. Shooting Star (Étoile Filante)

#### Description

Le Shooting Star est un pattern de renversement baissier qui apparaît généralement après une hausse.

#### Caractéristiques Mathématiques

```
Conditions :
1. Upper Shadow ≥ 2 × Body
2. Lower Shadow ≤ 0.3 × Body
3. C < (H - Range × 0.5)
4. Body % < 30%
```

#### Interprétation

- Les acheteurs ont tenté de faire monter le prix (longue ombre supérieure)
- Les vendeurs ont repris le contrôle (corps dans la moitié inférieure)
- Signal baissier avec probabilité de succès : **~60-65%**

### 3. Engulfing Patterns

#### Bullish Engulfing

**Description** : Une chandelle haussière qui engloutit complètement la chandelle baissière précédente.

**Conditions Mathématiques** :
```
1. C_prev < O_prev  (chandelle précédente baissière)
2. C_curr > O_curr  (chandelle actuelle haussière)
3. O_curr < C_prev  (ouverture actuelle < clôture précédente)
4. C_curr > O_prev  (clôture actuelle > ouverture précédente)
```

**Probabilité de succès** : **~65-70%**

#### Bearish Engulfing

**Description** : Une chandelle baissière qui engloutit complètement la chandelle haussière précédente.

**Conditions Mathématiques** :
```
1. C_prev > O_prev  (chandelle précédente haussière)
2. C_curr < O_curr  (chandelle actuelle baissière)
3. O_curr > C_prev  (ouverture actuelle > clôture précédente)
4. C_curr < O_prev  (clôture actuelle < ouverture précédente)
```

**Probabilité de succès** : **~65-70%**

### 4. Hanging Man (Pendu)

#### Description

Le Hanging Man ressemble au Hammer mais apparaît après une tendance haussière, indiquant un renversement potentiel.

#### Caractéristiques Mathématiques

```
Conditions :
1. Apparaît après une tendance haussière
2. Lower Shadow ≥ 2 × Body
3. Upper Shadow ≤ 0.3 × Body
4. Body % < 30%
5. C_prev > O_prev  (chandelle précédente haussière)
```

#### Probabilité de succès : **~55-60%**

### 5. Inverted Hammer (Marteau Inversé)

#### Description

L'Inverted Hammer est similaire au Shooting Star mais apparaît après une baisse, indiquant un renversement potentiel haussier.

#### Caractéristiques Mathématiques

```
Conditions :
1. Apparaît après une tendance baissière
2. Upper Shadow ≥ 2 × Body
3. Lower Shadow ≤ 0.3 × Body
4. Body % < 30%
```

#### Probabilité de succès : **~55-60%**

---

## Patterns de Continuation

### 1. Three White Soldiers (Trois Soldats Blancs)

#### Description

Trois chandelles haussières consécutives avec des closes progressifs, indiquant une forte continuation haussière.

#### Caractéristiques Mathématiques

```
Pour i ∈ {0, 1, 2} :
1. C[i] > O[i]  (chandelle haussière)
2. C[i] > C[i-1]  (close progressif, pour i > 0)
3. O[i] > O[i-1]  (ouverture progressif, pour i > 0)
4. Body[i] > Body[i-1]  (corps croissant, pour i > 0)
```

#### Probabilité de succès : **~70-75%**

#### Exemple

```
Jour 1: O=100, H=102, L=99.5, C=101.5
Jour 2: O=101, H=103, L=100.5, C=102.5
Jour 3: O=102, H=104.5, L=101.5, C=104

Vérification :
- Toutes haussières ✓
- Closes progressifs : 101.5 < 102.5 < 104 ✓
- Ouvertures progressives : 100 < 101 < 102 ✓
```

### 2. Three Black Crows (Trois Corbeaux Noirs)

#### Description

Trois chandelles baissières consécutives avec des closes progressifs, indiquant une forte continuation baissière.

#### Caractéristiques Mathématiques

```
Pour i ∈ {0, 1, 2} :
1. C[i] < O[i]  (chandelle baissière)
2. C[i] < C[i-1]  (close décroissant, pour i > 0)
3. O[i] < O[i-1]  (ouverture décroissante, pour i > 0)
4. Body[i] > Body[i-1]  (corps croissant, pour i > 0)
```

#### Probabilité de succès : **~70-75%**

---

## Patterns d'Indécision

### 1. Doji

#### Description

Le Doji indique une indécision entre acheteurs et vendeurs.

#### Caractéristiques Mathématiques

```
Body % < threshold
```

où `threshold` est généralement 0.1 (10%).

#### Types de Doji

**Standard Doji** :
```
|C - O| / Range < 0.1
```

**Long-Legged Doji** :
```
|C - O| / Range < 0.1
Upper Shadow > Range × 0.4
Lower Shadow > Range × 0.4
```

**Dragonfly Doji** :
```
|C - O| / Range < 0.1
Upper Shadow < Range × 0.1
Lower Shadow > Range × 0.4
```

**Gravestone Doji** :
```
|C - O| / Range < 0.1
Upper Shadow > Range × 0.4
Lower Shadow < Range × 0.1
```

#### Interprétation

Le Doji seul n'est pas un signal de trading, mais peut indiquer :
- Un renversement potentiel si apparaît après une tendance
- Une consolidation si apparaît dans une range

### 2. Spinning Top (Toupie)

#### Description

Le Spinning Top indique également une indécision, mais avec des ombres importantes des deux côtés.

#### Caractéristiques Mathématiques

```
1. Body % < 30%
2. Upper Shadow % > 30%
3. Lower Shadow % > 30%
```

où :
```
Upper Shadow % = (Upper Shadow / Range) × 100
Lower Shadow % = (Lower Shadow / Range) × 100
```

#### Probabilité de renversement : **~50%** (indécision)

---

## Probabilités de Succès

### Méthodologie

Les probabilités sont calculées sur un échantillon historique de trades :

```
P(Succès | Pattern) = (Trades gagnants avec pattern) / (Total trades avec pattern)
```

### Tableau de Référence

| Pattern | Probabilité de Succès | Confiance |
|---------|----------------------|-----------|
| Three White Soldiers | 70-75% | Très élevée |
| Three Black Crows | 70-75% | Très élevée |
| Bullish Engulfing | 65-70% | Élevée |
| Bearish Engulfing | 65-70% | Élevée |
| Hammer | 60-65% | Modérée-Élevée |
| Shooting Star | 60-65% | Modérée-Élevée |
| Hanging Man | 55-60% | Modérée |
| Inverted Hammer | 55-60% | Modérée |
| Doji | 50% | Indécision |
| Spinning Top | 50% | Indécision |

### Facteurs Influençant la Probabilité

1. **Contexte de marché** :
   - Tendance haussière : Patterns haussiers plus fiables
   - Tendance baissière : Patterns baissiers plus fiables
   - Range : Patterns moins fiables

2. **Volume** :
   - Volume élevé : Patterns plus fiables
   - Volume faible : Patterns moins fiables

3. **Timeframe** :
   - Timeframes plus longs (1h, 4h, 1d) : Patterns plus fiables
   - Timeframes plus courts (1m, 5m) : Patterns moins fiables

4. **Confirmation** :
   - Patterns confirmés par d'autres indicateurs : Plus fiables
   - Patterns isolés : Moins fiables

---

## Combinaisons de Patterns

### Stratégie Multi-Pattern

Combiner plusieurs patterns pour augmenter la probabilité de succès :

```
P(Succès | Pattern1 ET Pattern2) = P(Succès | Pattern1) × P(Succès | Pattern2) / P(Pattern2 | Pattern1)
```

En pratique, si les patterns sont indépendants :

```
P(Succès | Pattern1 ET Pattern2) ≈ P(Succès | Pattern1) × P(Succès | Pattern2)
```

**Exemple** :
- Hammer : 60%
- Bullish Engulfing : 65%
- Probabilité combinée : 0.6 × 0.65 = 39% (mais en réalité plus élevée car les patterns se renforcent)

### Pondération par Force

Attribuer un poids à chaque pattern selon sa force :

```
Signal Strength = Σ(w[i] × Pattern[i])
```

où `w[i]` est le poids du pattern i.

**Exemple de poids** :
- Three White Soldiers : 0.8
- Bullish Engulfing : 0.7
- Hammer : 0.6
- Inverted Hammer : 0.5

### Seuil de Décision

Définir un seuil minimum pour générer un signal :

```
if Signal Strength ≥ Threshold:
    Generate Signal
```

**Exemple** : Threshold = 0.6

Si on détecte :
- Hammer (0.6) + Bullish Engulfing (0.7) = 1.3 > 0.6 → Signal BUY

---

## Références

- Nison, S. (2001). "Japanese Candlestick Charting Techniques"
- Bulkowski, T. N. (2008). "Encyclopedia of Candlestick Charts"
- Morris, G. L. (2006). "Candlestick Charting Explained"

