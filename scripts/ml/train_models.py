"""
Script d'entraînement des modèles ML depuis InfluxDB.

Charge les données historiques depuis les 9 measurements d'InfluxDB,
prépare les features, entraîne plusieurs modèles et les exporte.
"""

import argparse
import logging
import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from influxdb import InfluxDBClient
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score, classification_report
import joblib
import pickle

# Ajouter le répertoire racine au path
# Support pour exécution locale et sur le nœud ML
if os.path.exists('/opt/cryptocluster'):
    # Sur le nœud ML
    sys.path.insert(0, '/opt/cryptocluster')
else:
    # Local
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.storage_config import get_influx_histo_config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_data_from_influxdb(exchange, symbol, timeframe, start_dt, end_dt, influx_cfg):
    """
    Charge toutes les données depuis les 9 measurements d'InfluxDB.
    
    Returns:
        DataFrame fusionné avec toutes les features
    """
    client = None
    try:
        client = InfluxDBClient(
            host=influx_cfg['host'],
            port=influx_cfg['port'],
            database=influx_cfg['database'],
            timeout=60
        )
        
        # Liste des measurements à charger
        measurements = [
            'indicators_trend',
            'indicators_momentum',
            'indicators_volatility',
            'indicators_volume',
            'patterns_candlestick',
            'features_price_action',
            'features_temporal',
            'features_derived',
            'labels'
        ]
        
        start_iso = start_dt.isoformat() + "Z"
        end_iso = end_dt.isoformat() + "Z"
        
        dfs = {}
        
        for measurement in measurements:
            query = (
                f"SELECT * FROM {measurement} "
                f"WHERE exchange = '{exchange}' AND symbol = '{symbol}' "
                f"AND timeframe = '{timeframe}' "
                f"AND time >= '{start_iso}' AND time <= '{end_iso}' "
                "ORDER BY time ASC"
            )
            
            try:
                result = client.query(query)
                points = list(result.get_points())
                
                if points:
                    df = pd.DataFrame(points)
                    df['time'] = pd.to_datetime(df['time'])
                    df = df.set_index('time')
                    # Supprimer les colonnes de tags
                    df = df.drop(columns=['exchange', 'symbol', 'timeframe'], errors='ignore')
                    dfs[measurement] = df
                    logger.info(f"Chargé {len(df)} points depuis {measurement}")
                else:
                    logger.warning(f"Aucune donnée trouvée dans {measurement}")
                    
            except Exception as exc:
                logger.error(f"Erreur lors du chargement de {measurement}: {exc}")
                continue
        
        if not dfs:
            logger.error("Aucune donnée chargée depuis InfluxDB")
            return pd.DataFrame()
        
        # Fusionner tous les DataFrames sur l'index (time)
        logger.info("Fusion des measurements...")
        full_df = dfs[list(dfs.keys())[0]]
        for measurement, df in list(dfs.items())[1:]:
            full_df = full_df.join(df, how='outer', rsuffix=f'_{measurement}')
        
        # Trier par index
        full_df = full_df.sort_index()
        
        logger.info(f"DataFrame final : {len(full_df)} lignes, {len(full_df.columns)} colonnes")
        
        return full_df
        
    except Exception as exc:
        logger.error(f"Erreur lors du chargement depuis InfluxDB: {exc}")
        return pd.DataFrame()
    finally:
        if client:
            try:
                client.close()
            except Exception:
                pass


def prepare_features_and_labels(df):
    """
    Prépare les features (X) et les labels (y) depuis le DataFrame.
    
    Returns:
        X (DataFrame), y_return (Series), y_class (Series)
    """
    # Séparer les labels
    label_cols = [col for col in df.columns if col.startswith('label_')]
    
    # Features : tout sauf les labels
    X = df.drop(columns=label_cols)
    
    # Labels de retour (pour regression)
    y_return = None
    if 'label_ret_1' in df.columns:
        y_return = df['label_ret_1']
    
    # Labels de classe (pour classification)
    y_class = None
    if 'label_cls3_1' in df.columns:
        y_class = df['label_cls3_1']
    
    # Supprimer les NaN
    valid_idx = ~(X.isna().any(axis=1))
    if y_return is not None:
        valid_idx = valid_idx & ~y_return.isna()
    if y_class is not None:
        valid_idx = valid_idx & ~y_class.isna()
    
    X = X[valid_idx]
    if y_return is not None:
        y_return = y_return[valid_idx]
    if y_class is not None:
        y_class = y_class[valid_idx]
    
    logger.info(f"Features préparées : {len(X)} échantillons, {len(X.columns)} features")
    
    return X, y_return, y_class


def train_return_predictor(X, y_return, output_dir, model_name):
    """
    Entraîne un modèle de prédiction de retour (regression).
    """
    if y_return is None:
        logger.warning("Pas de labels de retour disponibles")
        return None
    
    try:
        # Diviser en train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y_return, test_size=0.2, random_state=42, shuffle=False
        )
        
        # Créer le modèle
        model = RandomForestRegressor(
            n_estimators=50,
            max_depth=10,
            min_samples_split=20,
            min_samples_leaf=10,
            random_state=42,
            n_jobs=-1
        )
        
        logger.info("Entraînement du modèle de prédiction de retour...")
        model.fit(X_train, y_train)
        
        # Évaluer
        y_pred = model.predict(X_test)
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        logger.info(f"MSE: {mse:.6f}")
        logger.info(f"R²: {r2:.4f}")
        
        # Sauvegarder
        model_path = Path(output_dir) / f"{model_name}.pkl"
        joblib.dump(model, model_path)
        
        # Métadonnées
        metadata = {
            'feature_names': list(X.columns),
            'model_type': 'sklearn',
            'model_class': 'RandomForestRegressor',
            'mse': float(mse),
            'r2': float(r2),
            'n_features': len(X.columns),
            'n_train_samples': len(X_train),
            'n_test_samples': len(X_test),
        }
        
        metadata_path = Path(output_dir) / f"{model_name}.metadata.pkl"
        with open(metadata_path, 'wb') as f:
            pickle.dump(metadata, f)
        
        logger.info(f"Modèle sauvegardé: {model_path}")
        
        return {
            'success': True,
            'model_path': str(model_path),
            'metadata_path': str(metadata_path),
            'mse': float(mse),
            'r2': float(r2)
        }
        
    except Exception as exc:
        logger.error(f"Erreur lors de l'entraînement: {exc}")
        return None


def train_classifier(X, y_class, output_dir, model_name):
    """
    Entraîne un modèle de classification BUY/SELL/FLAT.
    """
    if y_class is None:
        logger.warning("Pas de labels de classe disponibles")
        return None
    
    try:
        # Diviser en train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y_class, test_size=0.2, random_state=42, shuffle=False
        )
        
        # Créer le modèle
        model = RandomForestClassifier(
            n_estimators=50,
            max_depth=10,
            min_samples_split=20,
            random_state=42,
            n_jobs=-1
        )
        
        logger.info("Entraînement du modèle de classification...")
        model.fit(X_train, y_train)
        
        # Évaluer
        y_pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        logger.info(f"Accuracy: {accuracy:.4f}")
        logger.info("\nClassification Report:")
        logger.info(classification_report(y_test, y_pred))
        
        # Sauvegarder
        model_path = Path(output_dir) / f"{model_name}.pkl"
        joblib.dump(model, model_path)
        
        # Métadonnées
        metadata = {
            'feature_names': list(X.columns),
            'model_type': 'sklearn',
            'model_class': 'RandomForestClassifier',
            'accuracy': float(accuracy),
            'n_features': len(X.columns),
            'n_train_samples': len(X_train),
            'n_test_samples': len(X_test),
        }
        
        metadata_path = Path(output_dir) / f"{model_name}.metadata.pkl"
        with open(metadata_path, 'wb') as f:
            pickle.dump(metadata, f)
        
        logger.info(f"Modèle sauvegardé: {model_path}")
        
        return {
            'success': True,
            'model_path': str(model_path),
            'metadata_path': str(metadata_path),
            'accuracy': float(accuracy)
        }
        
    except Exception as exc:
        logger.error(f"Erreur lors de l'entraînement: {exc}")
        return None


def parse_args():
    parser = argparse.ArgumentParser(
        description="Entraîne des modèles ML depuis InfluxDB",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--exchange", default="binance", help="Exchange")
    parser.add_argument("--symbols", nargs="+", required=True, help="Liste de symboles")
    parser.add_argument("--timeframes", nargs="+", required=True, help="Liste de timeframes")
    parser.add_argument("--years", type=int, help="Nombre d'années de données")
    parser.add_argument("--months", type=int, help="Nombre de mois de données")
    parser.add_argument("--days", type=int, help="Nombre de jours de données")
    parser.add_argument("--output-dir", default=None, help="Répertoire de sortie (défaut: models/ local, /opt/cryptocluster/models sur le nœud ML)")
    
    return parser.parse_args()


def main():
    args = parse_args()
    
    # Calculer la période
    end_dt = datetime.utcnow()
    if args.years:
        start_dt = end_dt - timedelta(days=args.years * 365)
    elif args.months:
        start_dt = end_dt - timedelta(days=args.months * 30)
    elif args.days:
        start_dt = end_dt - timedelta(days=args.days)
    else:
        logger.error("Il faut spécifier --years, --months ou --days")
        sys.exit(1)
    
    # Déterminer le répertoire de sortie
    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        # Défaut selon l'environnement
        if os.path.exists('/opt/cryptocluster'):
            # Sur le nœud ML
            output_dir = Path('/opt/cryptocluster/models')
        else:
            # Local
            output_dir = Path('models')
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    influx_cfg = get_influx_histo_config()
    
    logger.info("============================================================")
    logger.info("ENTRAÎNEMENT MODÈLES ML")
    logger.info("============================================================")
    logger.info(f"Exchange: {args.exchange}")
    logger.info(f"Symboles: {args.symbols}")
    logger.info(f"Timeframes: {args.timeframes}")
    logger.info(f"Période: {start_dt.date()} -> {end_dt.date()}")
    logger.info(f"InfluxDB: {influx_cfg['host']}:{influx_cfg['port']}/{influx_cfg['database']}")
    logger.info(f"Répertoire de sortie: {output_dir}")
    logger.info("============================================================")
    
    for symbol in args.symbols:
        for timeframe in args.timeframes:
            logger.info(f"\nTraitement {args.exchange}/{symbol}/{timeframe}...")
            
            # Charger les données
            df = load_data_from_influxdb(
                args.exchange, symbol, timeframe, start_dt, end_dt, influx_cfg
            )
            
            if df.empty:
                logger.warning(f"Aucune donnée pour {symbol} {timeframe}")
                continue
            
            # Préparer features et labels
            X, y_return, y_class = prepare_features_and_labels(df)
            
            if X.empty:
                logger.warning(f"Aucune feature valide pour {symbol} {timeframe}")
                continue
            
            # Nom de base pour les modèles
            model_base = f"{args.exchange}_{symbol.replace('/', '_')}_{timeframe}"
            
            # Entraîner le modèle de retour
            if y_return is not None:
                model_name = f"return_predictor_{model_base}"
                result = train_return_predictor(X, y_return, output_dir, model_name)
                if result:
                    logger.info(f"✓ Modèle de retour entraîné: R² = {result['r2']:.4f}")
            
            # Entraîner le modèle de classification
            if y_class is not None:
                model_name = f"classifier_{model_base}"
                result = train_classifier(X, y_class, output_dir, model_name)
                if result:
                    logger.info(f"✓ Modèle de classification entraîné: Accuracy = {result['accuracy']:.4f}")
    
    logger.info("\n============================================================")
    logger.info("ENTRAÎNEMENT TERMINÉ")
    logger.info("============================================================")


if __name__ == "__main__":
    main()

