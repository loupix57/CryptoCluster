"""
Utilitaire Redis Publisher pour les workers Dispy

Ce module fournit une fonction helper pour publier des données sur Redis Pub/Sub
depuis les workers Dispy. Utilisé dans collect_ticker_worker et calculate_candles_worker.

Note: Les workers Dispy s'exécutent sur des nœuds distants, donc on ne peut pas
utiliser directement le service api/services/redis_pubsub.py. On doit recréer
la logique de publication ici.
"""

import json
import redis
import logging
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


def publish_ticker_worker(redis_host: str, redis_port: int, exchange_id: str, 
                         symbol: str, data: Dict[str, Any]) -> bool:
    """
    Publie un ticker sur Redis Pub/Sub depuis un worker Dispy.
    
    Cette fonction est utilisée dans collect_ticker_worker pour publier
    les données de ticker en temps réel.
    
    Args:
        redis_host: Host Redis
        redis_port: Port Redis
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        data: Dictionnaire avec price, volume, bid, ask, timestamp
    
    Returns:
        True si publié avec succès, False sinon
    """
    try:
        # Connexion Redis pour la publication
        r = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=0,
            decode_responses=False  # On encode nous-mêmes en JSON
        )
        
        channel = f"pubsub:ticker:{exchange_id}:{symbol}"
        
        # Préparer le message JSON
        message = {
            'type': 'ticker',
            'exchange': exchange_id,
            'symbol': symbol,
            'price': data.get('price'),
            'volume': data.get('volume', 0),
            'bid': data.get('bid'),
            'ask': data.get('ask'),
            'timestamp': data.get('timestamp', int(datetime.utcnow().timestamp() * 1000)),
            'datetime': datetime.utcnow().isoformat()
        }
        
        # Publier sur le canal
        message_json = json.dumps(message)
        subscribers = r.publish(channel, message_json)
        
        logger.debug(f"[publish_ticker_worker] Ticker publié sur {channel}: {subscribers} abonnés")
        return True
        
    except Exception as e:
        logger.error(f"[publish_ticker_worker] Erreur publication {exchange_id}/{symbol}: {e}")
        return False


def publish_candle_worker(redis_host: str, redis_port: int, exchange_id: str,
                         symbol: str, timeframe: str, data: Dict[str, Any]) -> bool:
    """
    Publie une chandelle sur Redis Pub/Sub depuis un worker Dispy.
    
    Cette fonction est utilisée dans calculate_candles_worker pour publier
    les données de chandelle en temps réel.
    
    Args:
        redis_host: Host Redis
        redis_port: Port Redis
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        timeframe: Timeframe de la chandelle (ex: '1m', '5m')
        data: Dictionnaire avec open, high, low, close, volume, timestamp
    
    Returns:
        True si publié avec succès, False sinon
    """
    try:
        # Connexion Redis pour la publication
        r = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=0,
            decode_responses=False  # On encode nous-mêmes en JSON
        )
        
        channel = f"pubsub:candle:{exchange_id}:{symbol}:{timeframe}"
        
        # Préparer le message JSON
        message = {
            'type': 'candle',
            'exchange': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'open': data.get('open'),
            'high': data.get('high'),
            'low': data.get('low'),
            'close': data.get('close'),
            'volume': data.get('volume', 0),
            'timestamp': data.get('timestamp', int(datetime.utcnow().timestamp() * 1000)),
            'datetime': datetime.utcnow().isoformat()
        }
        
        # Publier sur le canal
        message_json = json.dumps(message)
        subscribers = r.publish(channel, message_json)
        
        logger.debug(f"[publish_candle_worker] Chandelle publiée sur {channel}: {subscribers} abonnés")
        return True
        
    except Exception as e:
        logger.error(f"[publish_candle_worker] Erreur publication {exchange_id}/{symbol}/{timeframe}: {e}")
        return False

