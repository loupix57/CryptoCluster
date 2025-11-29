"""
Worker pour stocker les indicateurs techniques dans RedisTimeSeries

Stocke les indicateurs calculés (RSI, SMA, EMA, etc.) dans RedisTimeSeries
pour avoir un historique temps réel et pouvoir les récupérer rapidement.
"""

import sys
import os

# Ajouter le répertoire racine au PYTHONPATH
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')

try:
    _current_file = os.path.abspath(__file__)
    _project_root = os.path.dirname(os.path.dirname(os.path.dirname(_current_file)))
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)
except:
    _project_root = '/opt/cryptocluster'
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)

import logging
import redis
import time

logger = logging.getLogger(__name__)


def store_indicator_worker(
    exchange_id,
    symbol,
    indicator_name,
    indicator_value,
    timestamp_ms=None,
    redis_host=None,
    redis_port=6379,
    retention_days=3
):
    """
    Stocke un indicateur technique dans RedisTimeSeries.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        indicator_name: Nom de l'indicateur (ex: 'RSI', 'SMA_20', 'EMA_50')
        indicator_value: Valeur de l'indicateur
        timestamp_ms: Timestamp en millisecondes (None = maintenant)
        redis_host: Host Redis (None = utilise storage_node depuis nodes.yaml)
        redis_port: Port Redis
        retention_days: Nombre de jours de rétention (défaut: 3)
    
    Returns:
        Dictionnaire avec success et éventuelles erreurs
    """
    try:
        # Si redis_host n'est pas fourni, utiliser le storage_node depuis nodes.yaml
        if redis_host is None:
            try:
                from inventory.nodes import get_storage_node
                redis_host = get_storage_node()
            except Exception:
                # Fallback si nodes.yaml n'est pas disponible
                redis_host = 'node6.lan'
        
        # Connexion Redis
        r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
        
        # Timestamp
        if timestamp_ms is None:
            timestamp_ms = int(time.time() * 1000)
        
        # Nom de la série RedisTimeSeries
        # Format: indicator:{exchange}:{symbol}:{indicator_name}
        series_key = f"indicator:{exchange_id}:{symbol}:{indicator_name}"
        
        # Rétention en millisecondes
        retention_ms = retention_days * 24 * 60 * 60 * 1000
        
        # Créer la série si elle n'existe pas
        try:
            r.execute_command('TS.CREATE', series_key, 'RETENTION', retention_ms)
        except redis.ResponseError as e:
            if "key already exists" not in str(e):
                logger.warning(f"Erreur création série {series_key}: {e}")
        
        # Ajouter la valeur
        r.execute_command('TS.ADD', series_key, timestamp_ms, float(indicator_value))
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'indicator_name': indicator_name,
            'indicator_value': float(indicator_value),
            'timestamp_ms': timestamp_ms
        }
        
    except Exception as e:
        logger.error(f"Erreur store_indicator_worker {exchange_id}/{symbol}/{indicator_name}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'indicator_name': indicator_name,
            'error': str(e)
        }


def store_signal_worker(
    exchange_id,
    symbol,
    strategy_name,
    signal_type,
    signal_strength,
    price,
    timestamp_ms=None,
    redis_host=None,
    redis_port=6379,
    retention_days=3
):
    """
    Stocke un signal de trading dans RedisTimeSeries.
    
    Les signaux sont stockés comme des séries numériques :
    - BUY = 1.0
    - SELL = -1.0
    - HOLD = 0.0
    
    La force du signal peut être stockée dans une série séparée.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        strategy_name: Nom de la stratégie
        signal_type: Type de signal ('BUY', 'SELL', 'HOLD')
        signal_strength: Force du signal (0.0 à 1.0)
        price: Prix au moment du signal
        timestamp_ms: Timestamp en millisecondes (None = maintenant)
        redis_host: Host Redis (None = utilise storage_node depuis nodes.yaml)
        redis_port: Port Redis
        retention_days: Nombre de jours de rétention (défaut: 3)
    
    Returns:
        Dictionnaire avec success et éventuelles erreurs
    """
    try:
        # Si redis_host n'est pas fourni, utiliser le storage_node depuis nodes.yaml
        if redis_host is None:
            try:
                from inventory.nodes import get_storage_node
                redis_host = get_storage_node()
            except Exception:
                # Fallback si nodes.yaml n'est pas disponible
                redis_host = 'node6.lan'
        
        # Connexion Redis
        r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
        
        # Timestamp
        if timestamp_ms is None:
            timestamp_ms = int(time.time() * 1000)
        
        # Rétention en millisecondes
        retention_ms = retention_days * 24 * 60 * 60 * 1000
        
        # Convertir le signal en valeur numérique
        signal_value = 0.0
        if signal_type == 'BUY':
            signal_value = 1.0
        elif signal_type == 'SELL':
            signal_value = -1.0
        
        # Séries RedisTimeSeries
        # Signal (BUY=1, SELL=-1, HOLD=0)
        signal_key = f"signal:{exchange_id}:{symbol}:{strategy_name}"
        # Force du signal (0.0 à 1.0)
        strength_key = f"signal:{exchange_id}:{symbol}:{strategy_name}:strength"
        
        # Créer les séries si elles n'existent pas
        for key in [signal_key, strength_key]:
            try:
                r.execute_command('TS.CREATE', key, 'RETENTION', retention_ms)
            except redis.ResponseError as e:
                if "key already exists" not in str(e):
                    logger.warning(f"Erreur création série {key}: {e}")
        
        # Stocker le signal et la force
        r.execute_command('TS.ADD', signal_key, timestamp_ms, signal_value)
        r.execute_command('TS.ADD', strength_key, timestamp_ms, float(signal_strength))
        
        # Publier sur Redis Pub/Sub pour les WebSockets et autres subscribers
        # Format du channel: signal:{exchange_id}:{symbol}:{strategy_name}
        # Format du message: JSON avec les données du signal
        try:
            import json
            channel = f"signal:{exchange_id}:{symbol}:{strategy_name}"
            message = json.dumps({
                'type': 'signal',
                'exchange': exchange_id,
                'symbol': symbol,
                'strategy_name': strategy_name,
                'signal_type': signal_type,
                'strength': float(signal_strength),
                'price': float(price),
                'timestamp': timestamp_ms
            })
            r.publish(channel, message)
            
            # Publier aussi sur un channel global pour tous les signaux
            global_channel = "signals"
            r.publish(global_channel, message)
        except Exception as pub_error:
            # Ne pas faire échouer le stockage si la publication échoue
            logger.debug(f"[store_signal_worker] Erreur publication Pub/Sub: {pub_error}")
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'strategy_name': strategy_name,
            'signal_type': signal_type,
            'signal_strength': float(signal_strength),
            'price': float(price),
            'timestamp_ms': timestamp_ms
        }
        
    except Exception as e:
        logger.error(f"Erreur store_signal_worker {exchange_id}/{symbol}/{strategy_name}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'strategy_name': strategy_name,
            'error': str(e)
        }


def get_indicator_history_worker(
    exchange_id,
    symbol,
    indicator_name,
    from_timestamp_ms=None,
    to_timestamp_ms=None,
    redis_host=None,
    redis_port=6379
):
    """
    Récupère l'historique d'un indicateur depuis RedisTimeSeries.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        indicator_name: Nom de l'indicateur
        from_timestamp_ms: Timestamp de début (None = depuis le début)
        to_timestamp_ms: Timestamp de fin (None = jusqu'à maintenant)
        redis_host: Host Redis (None = utilise storage_node depuis nodes.yaml)
        redis_port: Port Redis
    
    Returns:
        Liste de tuples (timestamp_ms, value) ou None si erreur
    """
    try:
        # Si redis_host n'est pas fourni, utiliser le storage_node depuis nodes.yaml
        if redis_host is None:
            try:
                from inventory.nodes import get_storage_node
                redis_host = get_storage_node()
            except Exception:
                # Fallback si nodes.yaml n'est pas disponible
                redis_host = 'node6.lan'
        
        # Connexion Redis
        r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
        
        # Nom de la série
        series_key = f"indicator:{exchange_id}:{symbol}:{indicator_name}"
        
        # Construire la commande TS.RANGE
        if from_timestamp_ms is None:
            from_timestamp_ms = 0
        if to_timestamp_ms is None:
            to_timestamp_ms = int(time.time() * 1000)
        
        # Récupérer les valeurs
        result = r.execute_command('TS.RANGE', series_key, from_timestamp_ms, to_timestamp_ms)
        
        # Convertir en liste de tuples
        history = [(int(ts), float(val)) for ts, val in result]
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'indicator_name': indicator_name,
            'history': history,
            'count': len(history)
        }
        
    except Exception as e:
        logger.error(f"Erreur get_indicator_history_worker {exchange_id}/{symbol}/{indicator_name}: {e}")
        return {
            'success': False,
            'error': str(e)
        }

