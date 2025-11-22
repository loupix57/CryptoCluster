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
        
        Cette méthode sera utilisée pour recevoir les mises à jour
        en temps réel via Redis Pub/Sub au lieu de faire du polling.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
        
        Note:
            À implémenter avec Redis Pub/Sub ou Streams pour le temps réel
        """
        # TODO: Implémenter avec Redis Pub/Sub
        pass
    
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

