"""
Système d'inference ML en temps réel sur le nœud ML.

Récupère les données depuis RedisTimeSeries, calcule les features,
fait les prédictions avec les modèles pré-entraînés et stocke les résultats.
"""

import argparse
import logging
import sys
import time
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np
import redis
import joblib
import pickle

# Ajouter le répertoire racine au path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.storage_config import get_redis_config, get_influx_histo_config
from inventory.nodes import get_ml_node

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RealtimeInference:
    """
    Système d'inference ML en temps réel.
    """
    
    def __init__(self, models_dir, exchange, symbol, timeframe):
        self.models_dir = Path(models_dir)
        self.exchange = exchange
        self.symbol = symbol
        self.timeframe = timeframe
        
        # Modèles
        self.return_model = None
        self.classifier_model = None
        self.return_metadata = None
        self.classifier_metadata = None
        
        # Redis
        redis_cfg = get_redis_config()
        self.redis_client = redis.Redis(
            host=redis_cfg['host'],
            port=redis_cfg['port'],
            db=redis_cfg['db'],
            decode_responses=False  # Pour RedisTimeSeries
        )
        
        # Charger les modèles
        self._load_models()
    
    def _load_models(self):
        """Charge les modèles pré-entraînés."""
        model_base = f"{self.exchange}_{self.symbol.replace('/', '_')}_{self.timeframe}"
        
        # Modèle de retour
        return_model_path = self.models_dir / f"return_predictor_{model_base}.pkl"
        if return_model_path.exists():
            try:
                self.return_model = joblib.load(return_model_path)
                metadata_path = self.models_dir / f"return_predictor_{model_base}.metadata.pkl"
                if metadata_path.exists():
                    with open(metadata_path, 'rb') as f:
                        self.return_metadata = pickle.load(f)
                logger.info(f"✓ Modèle de retour chargé: {return_model_path}")
            except Exception as exc:
                logger.error(f"Erreur lors du chargement du modèle de retour: {exc}")
        else:
            logger.warning(f"Modèle de retour non trouvé: {return_model_path}")
        
        # Modèle de classification
        classifier_model_path = self.models_dir / f"classifier_{model_base}.pkl"
        if classifier_model_path.exists():
            try:
                self.classifier_model = joblib.load(classifier_model_path)
                metadata_path = self.models_dir / f"classifier_{model_base}.metadata.pkl"
                if metadata_path.exists():
                    with open(metadata_path, 'rb') as f:
                        self.classifier_metadata = pickle.load(f)
                logger.info(f"✓ Modèle de classification chargé: {classifier_model_path}")
            except Exception as exc:
                logger.error(f"Erreur lors du chargement du modèle de classification: {exc}")
        else:
            logger.warning(f"Modèle de classification non trouvé: {classifier_model_path}")
    
    def _get_latest_data_from_redis(self, lookback_periods=100):
        """
        Récupère les dernières données depuis RedisTimeSeries.
        
        Returns:
            DataFrame avec les données OHLCV et indicateurs
        """
        try:
            # Récupérer les prix
            price_key = f"tick:{self.exchange}:{self.symbol}:price"
            volume_key = f"tick:{self.exchange}:{self.symbol}:volume"
            
            # Utiliser TS.RANGE pour récupérer les dernières valeurs
            # Note: RedisTimeSeries utilise des timestamps en millisecondes
            now_ms = int(time.time() * 1000)
            from_ms = now_ms - (lookback_periods * 60 * 1000)  # Approximatif pour 1m
            
            # Récupérer les séries
            price_data = self.redis_client.execute_command(
                'TS.RANGE', price_key, from_ms, now_ms
            )
            volume_data = self.redis_client.execute_command(
                'TS.RANGE', volume_key, from_ms, now_ms
            )
            
            # Convertir en DataFrame
            if price_data and len(price_data) > 0:
                # Format: [(timestamp, value), ...]
                df = pd.DataFrame(price_data, columns=['timestamp', 'price'])
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                df = df.set_index('timestamp')
                
                if volume_data and len(volume_data) > 0:
                    vol_df = pd.DataFrame(volume_data, columns=['timestamp', 'volume'])
                    vol_df['timestamp'] = pd.to_datetime(vol_df['timestamp'], unit='ms')
                    vol_df = vol_df.set_index('timestamp')
                    df = df.join(vol_df, how='outer')
                
                # Calculer OHLCV approximatif depuis les ticks
                # Pour simplifier, on utilise price comme close
                df['close'] = df['price']
                df['open'] = df['price'].shift(1).fillna(df['price'])
                df['high'] = df['price']
                df['low'] = df['price']
                
                return df
            else:
                logger.warning("Aucune donnée trouvée dans RedisTimeSeries")
                return pd.DataFrame()
                
        except Exception as exc:
            logger.error(f"Erreur lors de la récupération depuis Redis: {exc}")
            return pd.DataFrame()
    
    def _calculate_features(self, df):
        """
        Calcule les features depuis les données OHLCV.
        
        Note: Cette fonction doit calculer les mêmes features que lors de l'entraînement.
        Pour l'instant, version simplifiée. À améliorer avec les vraies features.
        """
        if df.empty:
            return None
        
        # Features de base
        features = {}
        
        # OHLCV
        if 'close' in df.columns:
            close = df['close'].iloc[-1]
            features['close'] = close
            features['open'] = df['open'].iloc[-1] if 'open' in df.columns else close
            features['high'] = df['high'].iloc[-1] if 'high' in df.columns else close
            features['low'] = df['low'].iloc[-1] if 'low' in df.columns else close
            features['volume'] = df['volume'].iloc[-1] if 'volume' in df.columns else 0.0
            
            # Moyennes mobiles simples
            features['sma_9'] = df['close'].tail(9).mean() if len(df) >= 9 else close
            features['sma_20'] = df['close'].tail(20).mean() if len(df) >= 20 else close
            features['sma_50'] = df['close'].tail(50).mean() if len(df) >= 50 else close
            
            # RSI simplifié
            if len(df) >= 14:
                delta = df['close'].diff()
                gain = (delta.where(delta > 0, 0)).tail(14).mean()
                loss = (-delta.where(delta < 0, 0)).tail(14).mean()
                if loss != 0:
                    rs = gain / loss
                    features['rsi_14'] = 100 - (100 / (1 + rs))
                else:
                    features['rsi_14'] = 50.0
            else:
                features['rsi_14'] = 50.0
            
            # Features temporelles
            now = datetime.utcnow()
            features['hour'] = now.hour
            features['day_of_week'] = now.weekday()
            features['month'] = now.month
        
        # Convertir en array dans l'ordre des features du modèle
        if self.return_metadata and 'feature_names' in self.return_metadata:
            feature_names = self.return_metadata['feature_names']
            feature_array = [features.get(name, 0.0) for name in feature_names]
            return np.array(feature_array).reshape(1, -1)
        else:
            # Fallback: utiliser les features de base
            feature_array = [
                features.get('open', 0.0),
                features.get('high', 0.0),
                features.get('low', 0.0),
                features.get('close', 0.0),
                features.get('volume', 0.0),
                features.get('sma_9', 0.0),
                features.get('sma_20', 0.0),
                features.get('rsi_14', 50.0),
            ]
            return np.array(feature_array).reshape(1, -1)
    
    def predict(self):
        """
        Fait une prédiction avec les modèles.
        
        Returns:
            Dictionnaire avec les prédictions
        """
        # Récupérer les données
        df = self._get_latest_data_from_redis()
        if df.empty:
            return None
        
        # Calculer les features
        features = self._calculate_features(df)
        if features is None:
            return None
        
        predictions = {}
        
        # Prédiction de retour
        if self.return_model is not None:
            try:
                pred_return = self.return_model.predict(features)[0]
                predictions['predicted_return'] = float(pred_return)
            except Exception as exc:
                logger.error(f"Erreur lors de la prédiction de retour: {exc}")
        
        # Classification
        if self.classifier_model is not None:
            try:
                pred_class = self.classifier_model.predict(features)[0]
                predictions['predicted_class'] = int(pred_class)
                # Probabilités
                if hasattr(self.classifier_model, 'predict_proba'):
                    proba = self.classifier_model.predict_proba(features)[0]
                    predictions['class_probabilities'] = {
                        'SELL': float(proba[0]) if len(proba) > 0 else 0.0,
                        'FLAT': float(proba[1]) if len(proba) > 1 else 0.0,
                        'BUY': float(proba[2]) if len(proba) > 2 else 0.0,
                    }
            except Exception as exc:
                logger.error(f"Erreur lors de la classification: {exc}")
        
        # Prix actuel
        if 'close' in df.columns:
            predictions['current_price'] = float(df['close'].iloc[-1])
        
        predictions['timestamp'] = datetime.utcnow().isoformat()
        
        return predictions
    
    def store_predictions(self, predictions):
        """
        Stocke les prédictions dans RedisTimeSeries.
        """
        if predictions is None:
            return
        
        try:
            timestamp_ms = int(time.time() * 1000)
            
            # Stocker la prédiction de retour
            if 'predicted_return' in predictions:
                return_key = f"ml:prediction:{self.exchange}:{self.symbol}:{self.timeframe}:return"
                try:
                    self.redis_client.execute_command('TS.CREATE', return_key, 'RETENTION', 259200000)  # 3 jours
                except:
                    pass  # Existe déjà
                self.redis_client.execute_command(
                    'TS.ADD', return_key, timestamp_ms, predictions['predicted_return']
                )
            
            # Stocker la classe prédite
            if 'predicted_class' in predictions:
                class_key = f"ml:prediction:{self.exchange}:{self.symbol}:{self.timeframe}:class"
                try:
                    self.redis_client.execute_command('TS.CREATE', class_key, 'RETENTION', 259200000)
                except:
                    pass
                self.redis_client.execute_command(
                    'TS.ADD', class_key, timestamp_ms, predictions['predicted_class']
                )
            
            logger.debug(f"Prédictions stockées pour {self.exchange}/{self.symbol}/{self.timeframe}")
            
        except Exception as exc:
            logger.error(f"Erreur lors du stockage des prédictions: {exc}")
    
    def run_loop(self, interval_seconds=60):
        """
        Boucle principale d'inference.
        """
        logger.info(f"Démarrage de l'inference pour {self.exchange}/{self.symbol}/{self.timeframe}")
        logger.info(f"Intervalle: {interval_seconds} secondes")
        
        while True:
            try:
                predictions = self.predict()
                if predictions:
                    self.store_predictions(predictions)
                    logger.info(f"Prédiction: retour={predictions.get('predicted_return', 'N/A'):.6f}, "
                              f"classe={predictions.get('predicted_class', 'N/A')}")
                else:
                    logger.warning("Aucune prédiction générée")
                
                time.sleep(interval_seconds)
                
            except KeyboardInterrupt:
                logger.info("Arrêt demandé")
                break
            except Exception as exc:
                logger.error(f"Erreur dans la boucle d'inference: {exc}")
                time.sleep(interval_seconds)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Inference ML en temps réel",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--exchange", default="binance", help="Exchange")
    parser.add_argument("--symbols", nargs="+", required=True, help="Liste de symboles")
    parser.add_argument("--timeframes", nargs="+", required=True, help="Liste de timeframes")
    parser.add_argument("--models-dir", default="/opt/cryptocluster/models", help="Répertoire des modèles")
    parser.add_argument("--interval", type=int, default=60, help="Intervalle entre prédictions (secondes)")
    
    return parser.parse_args()


def main():
    args = parse_args()
    
    logger.info("============================================================")
    logger.info("INFERENCE ML EN TEMPS RÉEL")
    logger.info("============================================================")
    logger.info(f"Exchange: {args.exchange}")
    logger.info(f"Symboles: {args.symbols}")
    logger.info(f"Timeframes: {args.timeframes}")
    logger.info(f"Répertoire modèles: {args.models_dir}")
    logger.info(f"Intervalle: {args.interval} secondes")
    logger.info("============================================================")
    
    # Lancer une instance d'inference par symbole/timeframe
    inference_instances = []
    
    for symbol in args.symbols:
        for timeframe in args.timeframes:
            inference = RealtimeInference(
                models_dir=args.models_dir,
                exchange=args.exchange,
                symbol=symbol,
                timeframe=timeframe
            )
            inference_instances.append(inference)
    
    # Pour l'instant, on lance une seule instance
    # TODO: Gérer plusieurs instances en parallèle
    if inference_instances:
        inference_instances[0].run_loop(interval_seconds=args.interval)


if __name__ == "__main__":
    main()

