"""
Système de cache pour optimiser les calculs d'indicateurs

Évite de recalculer les indicateurs si la bougie n'a pas changé.
Utilise Redis pour stocker le cache de la dernière bougie calculée.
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
import hashlib
import json
import time

logger = logging.getLogger(__name__)


class IndicatorCache:
    """Cache pour les indicateurs calculés"""
    
    def __init__(self, redis_host=None, redis_port=6379):
        # Si redis_host n'est pas fourni, utiliser le storage_node depuis nodes.yaml
        if redis_host is None:
            try:
                from inventory.nodes import get_storage_node
                redis_host = get_storage_node()
            except Exception:
                # Fallback si nodes.yaml n'est pas disponible
                redis_host = 'node6.lan'
        
        self.client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=0,
            decode_responses=True
        )
        # TTL par défaut : 1 heure
        self.default_ttl = 3600
    
    def _get_cache_key(self, exchange_id, symbol, timeframe, indicator_name):
        """Génère la clé de cache pour un indicateur"""
        return f"indicator_cache:{exchange_id}:{symbol}:{timeframe}:{indicator_name}"
    
    def _get_candle_hash_key(self, exchange_id, symbol, timeframe):
        """Génère la clé pour le hash de la dernière bougie"""
        return f"candle_hash:{exchange_id}:{symbol}:{timeframe}"
    
    def get_last_candle_hash(self, exchange_id, symbol, timeframe):
        """
        Récupère le hash de la dernière bougie calculée.
        
        Returns:
            Hash (str) ou None si pas de cache
        """
        try:
            key = self._get_candle_hash_key(exchange_id, symbol, timeframe)
            return self.client.get(key)
        except Exception as e:
            logger.debug(f"Erreur récupération hash bougie: {e}")
            return None
    
    def set_last_candle_hash(self, exchange_id, symbol, timeframe, candle_hash):
        """
        Stocke le hash de la dernière bougie calculée.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe
            candle_hash: Hash de la bougie
        """
        try:
            key = self._get_candle_hash_key(exchange_id, symbol, timeframe)
            # TTL de 1 heure
            self.client.setex(key, self.default_ttl, candle_hash)
        except Exception as e:
            logger.debug(f"Erreur stockage hash bougie: {e}")
    
    def compute_candle_hash(self, last_candle):
        """
        Calcule le hash d'une bougie pour détecter les changements.
        
        Args:
            last_candle: Dictionnaire avec open, high, low, close, volume, time
        
        Returns:
            Hash SHA256 de la bougie
        """
        # Utiliser les valeurs importantes : close, volume, time
        # Le time est important car une nouvelle bougie = nouveau time
        data = {
            'close': float(last_candle.get('close', 0)),
            'volume': float(last_candle.get('volume', 0)),
            'time': str(last_candle.get('time', ''))
        }
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def has_candle_changed(self, exchange_id, symbol, timeframe, last_candle):
        """
        Vérifie si la bougie a changé depuis le dernier calcul.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe
            last_candle: Dernière bougie (dict avec open, high, low, close, volume, time)
        
        Returns:
            True si la bougie a changé, False sinon
        """
        current_hash = self.compute_candle_hash(last_candle)
        cached_hash = self.get_last_candle_hash(exchange_id, symbol, timeframe)
        
        if cached_hash is None:
            # Pas de cache, considérer comme changé
            return True
        
        if cached_hash != current_hash:
            # La bougie a changé
            return True
        
        # La bougie n'a pas changé
        return False
    
    def update_candle_hash(self, exchange_id, symbol, timeframe, last_candle):
        """
        Met à jour le hash de la dernière bougie calculée.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe
            last_candle: Dernière bougie
        """
        current_hash = self.compute_candle_hash(last_candle)
        self.set_last_candle_hash(exchange_id, symbol, timeframe, current_hash)
    
    def get_cached_indicator(self, exchange_id, symbol, timeframe, indicator_name):
        """
        Récupère un indicateur depuis le cache.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe
            indicator_name: Nom de l'indicateur
        
        Returns:
            Dictionnaire avec l'indicateur ou None
        """
        try:
            key = self._get_cache_key(exchange_id, symbol, timeframe, indicator_name)
            cached = self.client.get(key)
            if cached:
                return json.loads(cached)
            return None
        except Exception as e:
            logger.debug(f"Erreur récupération cache indicateur: {e}")
            return None
    
    def set_cached_indicator(self, exchange_id, symbol, timeframe, indicator_name, 
                            indicator_value, signal, price, timestamp_ms=None):
        """
        Stocke un indicateur dans le cache.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe
            indicator_name: Nom de l'indicateur
            indicator_value: Valeur de l'indicateur
            signal: Signal généré (BUY/SELL/HOLD)
            price: Prix au moment du calcul
            timestamp_ms: Timestamp en millisecondes
        """
        try:
            if timestamp_ms is None:
                timestamp_ms = int(time.time() * 1000)
            
            data = {
                'indicator_value': float(indicator_value),
                'signal': signal,
                'price': float(price),
                'timestamp_ms': timestamp_ms
            }
            
            key = self._get_cache_key(exchange_id, symbol, timeframe, indicator_name)
            self.client.setex(key, self.default_ttl, json.dumps(data))
        except Exception as e:
            logger.debug(f"Erreur stockage cache indicateur: {e}")
    
    def invalidate_cache(self, exchange_id, symbol, timeframe):
        """
        Invalide le cache pour un symbole/timeframe.
        
        Utile quand on veut forcer un recalcul.
        """
        try:
            # Supprimer le hash de bougie
            hash_key = self._get_candle_hash_key(exchange_id, symbol, timeframe)
            self.client.delete(hash_key)
            
            # Supprimer tous les indicateurs pour ce symbole/timeframe
            pattern = f"indicator_cache:{exchange_id}:{symbol}:{timeframe}:*"
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
        except Exception as e:
            logger.debug(f"Erreur invalidation cache: {e}")

