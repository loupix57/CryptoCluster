"""
Service pour récupérer les indicateurs depuis RedisTimeSeries
"""

import logging
import redis
from api.config import settings

logger = logging.getLogger(__name__)


class IndicatorService:
    """Service pour les indicateurs techniques stockés dans RedisTimeSeries"""
    
    def __init__(self):
        self.client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True
        )
    
    def get_latest_indicator(self, exchange_id, symbol, indicator_name):
        """
        Récupère la dernière valeur d'un indicateur.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            indicator_name: Nom de l'indicateur (ex: 'RSI', 'SMA_20')
        
        Returns:
            Dictionnaire avec timestamp_ms et value ou None
        """
        try:
            key = f"indicator:{exchange_id}:{symbol}:{indicator_name}"
            # Utiliser TS.GET de RedisTimeSeries
            result = self.client.execute_command('TS.GET', key)
            if result:
                return {
                    "timestamp_ms": int(result[0]),
                    "value": float(result[1])
                }
            return None
        except Exception as e:
            logger.error(f"Erreur récupération indicateur {indicator_name}: {e}")
            return None
    
    def get_indicator_history(
        self,
        exchange_id,
        symbol,
        indicator_name,
        from_timestamp_ms=None,
        to_timestamp_ms=None,
        aggregation=None
    ):
        """
        Récupère l'historique d'un indicateur.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            indicator_name: Nom de l'indicateur
            from_timestamp_ms: Timestamp de début
            to_timestamp_ms: Timestamp de fin
            aggregation: Agrégation optionnelle (ex: 'avg', 'max', 'min')
        
        Returns:
            Liste de tuples (timestamp_ms, value)
        """
        try:
            key = f"indicator:{exchange_id}:{symbol}:{indicator_name}"
            
            if from_timestamp_ms is None:
                from_timestamp_ms = 0
            if to_timestamp_ms is None:
                import time
                to_timestamp_ms = int(time.time() * 1000)
            
            # Récupérer l'historique
            result = self.client.execute_command(
                'TS.RANGE', key, from_timestamp_ms, to_timestamp_ms
            )
            
            history = [
                {"timestamp_ms": int(ts), "value": float(val)}
                for ts, val in result
            ]
            
            return history
            
        except Exception as e:
            logger.error(f"Erreur récupération historique indicateur {indicator_name}: {e}")
            return []
    
    def get_latest_signal(self, exchange_id, symbol, strategy_name):
        """
        Récupère le dernier signal d'une stratégie.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            strategy_name: Nom de la stratégie
        
        Returns:
            Dictionnaire avec signal_type, strength, timestamp ou None
        """
        try:
            signal_key = f"signal:{exchange_id}:{symbol}:{strategy_name}"
            strength_key = f"signal:{exchange_id}:{symbol}:{strategy_name}:strength"
            
            # Utiliser TS.GET de RedisTimeSeries
            signal_result = self.client.execute_command('TS.GET', signal_key)
            strength_result = self.client.execute_command('TS.GET', strength_key)
            
            if not signal_result:
                return None
            
            # Convertir la valeur numérique en type de signal
            signal_value = float(signal_result[1])
            if signal_value > 0:
                signal_type = "BUY"
            elif signal_value < 0:
                signal_type = "SELL"
            else:
                signal_type = "HOLD"
            
            strength = float(strength_result[1]) if strength_result else 0.0
            
            return {
                "signal_type": signal_type,
                "strength": strength,
                "timestamp_ms": int(signal_result[0])
            }
            
        except Exception as e:
            logger.error(f"Erreur récupération signal {strategy_name}: {e}")
            return None
    
    def get_signal_history(
        self,
        exchange_id,
        symbol,
        strategy_name,
        from_timestamp_ms=None,
        to_timestamp_ms=None
    ):
        """
        Récupère l'historique des signaux d'une stratégie.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            strategy_name: Nom de la stratégie
            from_timestamp_ms: Timestamp de début
            to_timestamp_ms: Timestamp de fin
        
        Returns:
            Liste de signaux avec timestamp et type
        """
        try:
            signal_key = f"signal:{exchange_id}:{symbol}:{strategy_name}"
            strength_key = f"signal:{exchange_id}:{symbol}:{strategy_name}:strength"
            
            if from_timestamp_ms is None:
                from_timestamp_ms = 0
            if to_timestamp_ms is None:
                import time
                to_timestamp_ms = int(time.time() * 1000)
            
            # Récupérer les signaux et les forces
            signals = self.client.execute_command(
                'TS.RANGE', signal_key, from_timestamp_ms, to_timestamp_ms
            )
            strengths = self.client.execute_command(
                'TS.RANGE', strength_key, from_timestamp_ms, to_timestamp_ms
            )
            
            # Créer un dictionnaire de forces par timestamp
            strength_dict = {int(ts): float(val) for ts, val in strengths}
            
            # Combiner les données
            history = []
            for ts, val in signals:
                signal_value = float(val)
                if signal_value > 0:
                    signal_type = "BUY"
                elif signal_value < 0:
                    signal_type = "SELL"
                else:
                    signal_type = "HOLD"
                
                history.append({
                    "timestamp_ms": int(ts),
                    "signal_type": signal_type,
                    "strength": strength_dict.get(int(ts), 0.0)
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Erreur récupération historique signaux {strategy_name}: {e}")
            return []

