"""
Service pour interagir avec Redis

Ce service permet de récupérer les données en temps réel depuis RedisTimeSeries.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

import logging
import redis
from api.config import settings

# Configuration du logger
logger = logging.getLogger(__name__)


class RedisService:
    """Service pour les requêtes Redis"""
    
    def __init__(self):
        self.client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True
        )
    
    def get_latest_price(self, exchange_id, symbol):
        """
        Récupère le dernier prix depuis RedisTimeSeries.
        
        La clé Redis est au format: tick:{exchange_id}:{symbol}:price
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            symbol: Symbole de trading (ex: 'BTC/USDT')
        
        Returns:
            Prix (float) ou None si aucune donnée disponible
        """
        try:
            key = f"tick:{exchange_id}:{symbol}:price"
            # Récupérer la dernière valeur avec TS.GET de RedisTimeSeries
            result = self.client.execute_command('TS.GET', key)
            if result:
                return float(result[1])  # (timestamp, value)
            return None
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du prix: {e}")
            return None
    
    def get_latest_volume(self, exchange_id, symbol):
        """
        Récupère le dernier volume depuis RedisTimeSeries.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
        
        Returns:
            Volume (float) ou None si aucune donnée disponible
        """
        try:
            key = f"tick:{exchange_id}:{symbol}:volume"
            # Récupérer la dernière valeur avec TS.GET de RedisTimeSeries
            result = self.client.execute_command('TS.GET', key)
            if result:
                return float(result[1])
            return None
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du volume: {e}")
            return None
    
    def get_ticker(self, exchange_id, symbol):
        """
        Récupère les informations complètes du ticker (prix + volume).
        
        Combine get_latest_price() et get_latest_volume() pour avoir
        toutes les infos d'un coup.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
        
        Returns:
            Dictionnaire avec les infos du ticker:
            {
                'exchange': 'binance',
                'symbol': 'BTC/USDT',
                'price': 50000.0,
                'volume': 1234.56,
                'timestamp': None  # TODO: récupérer depuis Redis
            }
            Retourne None si aucune donnée disponible
        """
        price = self.get_latest_price(exchange_id, symbol)
        volume = self.get_latest_volume(exchange_id, symbol)
        
        if price is None:
            return None
        
        return {
            "exchange": exchange_id,
            "symbol": symbol,
            "price": price,
            "volume": volume,
            "timestamp": None  # TODO: récupérer le timestamp depuis Redis
        }
    
    def subscribe_to_ticker(self, exchange_id, symbol):
        """
        S'abonne aux mises à jour d'un ticker via Redis Pub/Sub.
        
        Retourne un objet pubsub qui peut être utilisé pour écouter les messages.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
        
        Returns:
            redis.client.PubSub: Objet pubsub pour écouter les messages
            
        Exemple:
            pubsub = redis_service.subscribe_to_ticker('binance', 'BTC/USDT')
            for message in pubsub.listen():
                if message['type'] == 'message':
                    data = json.loads(message['data'])
                    print(f"Nouveau ticker: {data['price']}")
        """
        import json
        channel = f"ticker:{exchange_id}:{symbol}"
        pubsub = self.client.pubsub()
        pubsub.subscribe(channel)
        return pubsub
    
    def subscribe_to_candles(self, exchange_id, symbol, timeframe):
        """
        S'abonne aux mises à jour de bougies via Redis Pub/Sub.
        
        Retourne un objet pubsub qui peut être utilisé pour écouter les messages.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe de la bougie (ex: '1m', '5m', '1h')
        
        Returns:
            redis.client.PubSub: Objet pubsub pour écouter les messages
            
        Exemple:
            pubsub = redis_service.subscribe_to_candles('binance', 'BTC/USDT', '1m')
            for message in pubsub.listen():
                if message['type'] == 'message':
                    data = json.loads(message['data'])
                    print(f"Nouvelle bougie: {data['close']}")
        """
        import json
        channel = f"candle:{exchange_id}:{symbol}:{timeframe}"
        pubsub = self.client.pubsub()
        pubsub.subscribe(channel)
        return pubsub
    
    def subscribe_to_signals(self, exchange_id=None, symbol=None, strategy_name=None):
        """
        S'abonne aux signaux de trading via Redis Pub/Sub.
        
        Si aucun paramètre n'est fourni, s'abonne à tous les signaux (channel global).
        Sinon, s'abonne à un signal spécifique.
        
        Args:
            exchange_id: Identifiant de l'exchange (optionnel)
            symbol: Symbole de trading (optionnel)
            strategy_name: Nom de la stratégie (optionnel)
        
        Returns:
            redis.client.PubSub: Objet pubsub pour écouter les messages
            
        Exemple:
            # Tous les signaux
            pubsub = redis_service.subscribe_to_signals()
            
            # Signaux d'une stratégie spécifique
            pubsub = redis_service.subscribe_to_signals('binance', 'BTC/USDT', 'RSI_Strategy')
        """
        import json
        if exchange_id and symbol and strategy_name:
            # Channel spécifique pour une stratégie
            channel = f"signal:{exchange_id}:{symbol}:{strategy_name}"
        else:
            # Channel global pour tous les signaux
            channel = "signals"
        
        pubsub = self.client.pubsub()
        pubsub.subscribe(channel)
        return pubsub
    
    def close(self):
        """Ferme la connexion Redis"""
        if self.client:
            self.client.close()


# Instance singleton du service Redis
# Permet de réutiliser la même connexion dans toute l'application
_redis_service = None


def get_redis_service():
    """
    Retourne l'instance singleton du service Redis.
    
    Crée la connexion si elle n'existe pas encore.
    Pattern singleton pour éviter de créer plusieurs connexions.
    
    Returns:
        Instance de RedisService
    """
    global _redis_service
    if _redis_service is None:
        _redis_service = RedisService()
    return _redis_service

