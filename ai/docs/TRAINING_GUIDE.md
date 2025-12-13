# Guide d'Entraînement des Modèles ML

## Vue d'Ensemble

Ce guide explique comment entraîner des modèles ML légers adaptés aux Raspberry Pi 3B+.

## Prérequis

### Sur PC/Cloud (pour l'entraînement)

```bash
# Installer les dépendances
pip install scikit-learn xgboost pandas numpy joblib
```

### Structure des Dossiers

```
ai/
├── training/
│   ├── train_price_predictor.py
│   ├── train_pattern_classifier.py
│   └── models/              # Modèles entraînés
│       ├── price_predictor_light.pkl
│       └── pattern_classifier_light.pkl
```

## Étape 1 : Collecte de Données

### 1.1 Depuis InfluxDB

```python
from ai.utils.data_loader import DataLoader

# Charger les données historiques
data = DataLoader.load_from_influxdb(
    exchange_id='binance',
    symbol='BTC/USDT',
    timeframe='1m',
    limit=50000  # 50k bougies
)

print(f"Données chargées: {len(data)} bougies")
```

### 1.2 Depuis un Fichier CSV

```python
# Si tu as exporté les données en CSV
# Charger les données depuis InfluxDB (voir scripts/ml/train_models.py)
# data = load_data_from_influxdb(exchange, symbol, timeframe, start_dt, end_dt, influx_cfg)
```

## Étape 2 : Feature Engineering

### 2.1 Créer les Features

```python
import pandas as pd
import numpy as np

def calculate_rsi(prices, period=14):
    """
    Calcule le RSI (Relative Strength Index).
    """
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(prices, fast=12, slow=26, signal=9):
    """
    Calcule le MACD.
    """
    ema_fast = prices.ewm(span=fast).mean()
    ema_slow = prices.ewm(span=slow).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal).mean()
    histogram = macd - signal_line
    return macd, signal_line, histogram

def calculate_bollinger_bands(prices, period=20, std_dev=2):
    """
    Calcule les Bandes de Bollinger.
    """
    sma = prices.rolling(window=period).mean()
    std = prices.rolling(window=period).std()
    upper = sma + (std * std_dev)
    lower = sma - (std * std_dev)
    return upper, lower

def create_features(df):
    """
    Crée toutes les features depuis les données OHLCV.
    """
    features = pd.DataFrame()
    
    # Features de base OHLCV
    features['open'] = df['open']
    features['high'] = df['high']
    features['low'] = df['low']
    features['close'] = df['close']
    features['volume'] = df['volume']
    
    # Features calculées
    features['body_size'] = abs(df['close'] - df['open'])
    features['upper_shadow'] = df['high'] - df[['open', 'close']].max(axis=1)
    features['lower_shadow'] = df[['open', 'close']].min(axis=1) - df['low']
    features['total_range'] = df['high'] - df['low']
    
    # Ratios
    features['body_ratio'] = features['body_size'] / features['total_range'].replace(0, np.nan)
    features['upper_shadow_ratio'] = features['upper_shadow'] / features['total_range'].replace(0, np.nan)
    features['lower_shadow_ratio'] = features['lower_shadow'] / features['total_range'].replace(0, np.nan)
    
    # Indicateurs techniques
    features['rsi'] = calculate_rsi(df['close'], period=14)
    features['sma_20'] = df['close'].rolling(20).mean()
    features['sma_50'] = df['close'].rolling(50).mean()
    
    # MACD
    macd, signal, histogram = calculate_macd(df['close'])
    features['macd'] = macd
    features['macd_signal'] = signal
    features['macd_histogram'] = histogram
    
    # Bollinger Bands
    bb_upper, bb_lower = calculate_bollinger_bands(df['close'])
    features['bb_upper'] = bb_upper
    features['bb_lower'] = bb_lower
    features['bb_middle'] = (bb_upper + bb_lower) / 2
    
    # Features de momentum
    features['price_change'] = df['close'].diff()
    features['price_change_pct'] = df['close'].pct_change()
    features['volume_change'] = df['volume'].diff()
    
    return features

# Créer les features
X = create_features(data)
```

### 2.2 Préparer la Target

```python
# Pour prédiction de prix : prix futur
y = data['close'].shift(-1)  # Prix à t+1

# Pour classification de patterns : pattern de la bougie suivante
# (exemple simplifié)
def classify_pattern(row):
    """
    Classifie le pattern d'une bougie.
    """
    body = abs(row['close'] - row['open'])
    total_range = row['high'] - row['low']
    
    if body / total_range > 0.7:  # Corps important
        if row['close'] > row['open']:
            return 'bullish'
        else:
            return 'bearish'
    else:
        return 'neutral'

y_pattern = data.apply(classify_pattern, axis=1)
```

### 2.3 Nettoyer les Données

```python
# Supprimer les NaN
valid_idx = ~(X.isna().any(axis=1) | y.isna())
X = X[valid_idx]
y = y[valid_idx]

print(f"Données valides: {len(X)} échantillons")
print(f"Features: {len(X.columns)}")
```

## Étape 3 : Entraîner un Modèle

### 3.1 Modèle de Prédiction de Prix (Regression)

```python
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import joblib
import pickle

# Diviser les données
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, shuffle=False  # Pas de shuffle pour séries temporelles
)

# Créer un modèle léger (adapté pour Raspberry Pi)
model = RandomForestRegressor(
    n_estimators=30,          # Peu d'arbres pour être léger
    max_depth=5,              # Profondeur limitée
    min_samples_split=10,
    min_samples_leaf=5,
    random_state=42,
    n_jobs=-1
)

# Entraîner
print("Entraînement du modèle...")
model.fit(X_train, y_train)

# Évaluer
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print(f"MSE: {mse:.2f}")
print(f"R²: {r2:.4f}")

# Sauvegarder le modèle
model_path = 'models/price_predictor_light.pkl'
joblib.dump(model, model_path)
print(f"Modèle sauvegardé: {model_path}")

# Sauvegarder les métadonnées
metadata = {
    'feature_names': list(X.columns),
    'model_type': 'sklearn',
    'model_class': 'RandomForestRegressor',
    'mse': float(mse),
    'r2': float(r2),
    'n_features': len(X.columns),
    'n_train_samples': len(X_train),
    'n_test_samples': len(X_test)
}

metadata_path = 'models/price_predictor_light.metadata.pkl'
with open(metadata_path, 'wb') as f:
    pickle.dump(metadata, f)
print(f"Métadonnées sauvegardées: {metadata_path}")
```

### 3.2 Modèle de Classification de Patterns

```python
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score

# Diviser les données
X_train, X_test, y_train, y_test = train_test_split(
    X, y_pattern, test_size=0.2, random_state=42, shuffle=False
)

# Créer un modèle de classification léger
model = RandomForestClassifier(
    n_estimators=30,
    max_depth=5,
    min_samples_split=10,
    random_state=42,
    n_jobs=-1
)

# Entraîner
print("Entraînement du modèle de classification...")
model.fit(X_train, y_train)

# Évaluer
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)

print(f"Accuracy: {accuracy:.4f}")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# Sauvegarder
model_path = 'models/pattern_classifier_light.pkl'
joblib.dump(model, model_path)
print(f"Modèle sauvegardé: {model_path}")
```

### 3.3 Modèle XGBoost (Alternative)

```python
import xgboost as xgb

# Créer un modèle XGBoost léger
model = xgb.XGBRegressor(
    n_estimators=50,         # Peu d'arbres
    max_depth=4,             # Profondeur limitée
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    n_jobs=-1
)

# Entraîner
model.fit(X_train, y_train)

# Évaluer
y_pred = model.predict(X_test)
r2 = r2_score(y_test, y_pred)
print(f"R²: {r2:.4f}")

# Sauvegarder
joblib.dump(model, 'models/price_predictor_xgb_light.pkl')
```

## Étape 4 : Optimisation pour Raspberry Pi

### 4.1 Réduire la Complexité

```python
def optimize_for_raspberry_pi(model, X_train, y_train):
    """
    Optimise un modèle pour être léger sur Raspberry Pi.
    """
    # Réduire le nombre d'arbres
    if hasattr(model, 'n_estimators'):
        original_n = model.n_estimators
        model.n_estimators = min(original_n, 50)
        print(f"Arbres réduits: {original_n} → {model.n_estimators}")
    
    # Réduire la profondeur
    if hasattr(model, 'max_depth'):
        original_depth = model.max_depth
        model.max_depth = min(original_depth, 5)
        print(f"Profondeur réduite: {original_depth} → {model.max_depth}")
    
    # Réentraîner
    model.fit(X_train, y_train)
    
    return model

# Optimiser
optimized_model = optimize_for_raspberry_pi(model, X_train, y_train)
```

### 4.2 Sélection de Features

```python
from sklearn.feature_selection import SelectKBest, f_regression

# Sélectionner les meilleures features
selector = SelectKBest(score_func=f_regression, k=15)  # Garder 15 features
X_selected = selector.fit_transform(X_train, y_train)

# Obtenir les noms des features sélectionnées
selected_features = X.columns[selector.get_support()].tolist()
print(f"Features sélectionnées: {selected_features}")

# Réentraîner avec les features sélectionnées
model.fit(X_selected, y_train)
```

## Étape 5 : Validation et Tests

### 5.1 Validation Croisée

```python
from sklearn.model_selection import cross_val_score

# Validation croisée
scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')
print(f"Scores CV: {scores}")
print(f"Moyenne: {scores.mean():.4f} (+/- {scores.std() * 2:.4f})")
```

### 5.2 Test sur Données Récentes

```python
# Tester sur les données les plus récentes
recent_data = data.tail(1000)
X_recent = create_features(recent_data)
y_recent = recent_data['close'].shift(-1)

# Nettoyer
valid_idx = ~(X_recent.isna().any(axis=1) | y_recent.isna())
X_recent = X_recent[valid_idx]
y_recent = y_recent[valid_idx]

# Prédire
y_pred_recent = model.predict(X_recent)
mse_recent = mean_squared_error(y_recent, y_pred_recent)
print(f"MSE sur données récentes: {mse_recent:.2f}")
```

## Étape 6 : Export et Déploiement

### 6.1 Vérifier la Taille du Modèle

```python
import os

model_path = 'models/price_predictor_light.pkl'
size_mb = os.path.getsize(model_path) / (1024 * 1024)
print(f"Taille du modèle: {size_mb:.2f} MB")

# Si > 10 MB, le modèle est peut-être trop lourd pour Raspberry Pi
if size_mb > 10:
    print("⚠️  Attention: Le modèle est peut-être trop lourd pour Raspberry Pi 3B+")
```

### 6.2 Créer un Script d'Entraînement Complet

```python
# training/train_price_predictor.py
"""
Script complet pour entraîner un modèle de prédiction de prix.
"""

from ai.utils.data_loader import DataLoader
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import joblib
import pickle
import sys

def main():
    # 1. Charger les données
    print("Chargement des données...")
    data = DataLoader.load_from_influxdb(
        exchange_id='binance',
        symbol='BTC/USDT',
        timeframe='1m',
        limit=50000
    )
    
    if data is None:
        print("Erreur: Impossible de charger les données")
        sys.exit(1)
    
    # 2. Créer les features
    print("Création des features...")
    X = create_features(data)
    y = data['close'].shift(-1)
    
    # 3. Nettoyer
    valid_idx = ~(X.isna().any(axis=1) | y.isna())
    X = X[valid_idx]
    y = y[valid_idx]
    
    # 4. Diviser
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, shuffle=False
    )
    
    # 5. Entraîner
    print("Entraînement du modèle...")
    model = RandomForestRegressor(
        n_estimators=30,
        max_depth=5,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)
    
    # 6. Évaluer
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    print(f"MSE: {mse:.2f}")
    print(f"R²: {r2:.4f}")
    
    # 7. Sauvegarder
    model_path = 'models/price_predictor_light.pkl'
    joblib.dump(model, model_path)
    print(f"Modèle sauvegardé: {model_path}")
    
    metadata = {
        'feature_names': list(X.columns),
        'model_type': 'sklearn',
        'r2': float(r2),
        'mse': float(mse)
    }
    
    with open('models/price_predictor_light.metadata.pkl', 'wb') as f:
        pickle.dump(metadata, f)
    
    print("✅ Entraînement terminé!")

if __name__ == '__main__':
    main()
```

## Résumé

1. **Collecter** les données depuis InfluxDB ou CSV
2. **Créer** les features (OHLCV + indicateurs techniques)
3. **Nettoyer** les données (supprimer NaN)
4. **Diviser** en train/test
5. **Entraîner** un modèle léger (peu d'arbres, profondeur limitée)
6. **Évaluer** les performances
7. **Sauvegarder** le modèle et les métadonnées
8. **Optimiser** si nécessaire pour Raspberry Pi

## Prochaines Étapes

- Voir `ML_MODELS_GUIDE.md` pour l'utilisation des modèles
- Voir `DEPLOYMENT_GUIDE.md` pour le déploiement sur Raspberry Pi

