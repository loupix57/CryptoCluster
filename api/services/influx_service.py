"""
Service pour interagir avec InfluxDB

Ce service permet de récupérer les données de bougies OHLCV
stockées dans InfluxDB. Il gère la connexion et les requêtes.
"""

import logging
from influxdb import InfluxDBClient
from api.config import settings

logger = logging.getLogger(__name__)


class InfluxService:
    """
    Service pour les requêtes InfluxDB
    
    Cette classe encapsule toute la logique de connexion et de requêtes
    vers InfluxDB pour récupérer les bougies OHLCV.
    """
    
    def __init__(self):
        """
        Initialise la connexion à InfluxDB.
        
        Utilise la configuration depuis api.config.settings.
        """
        # Créer le client InfluxDB avec les paramètres de configuration
        # Si username/password sont vides, on passe None
        username = settings.INFLUX_USER if settings.INFLUX_USER else None
        password = settings.INFLUX_PASSWORD if settings.INFLUX_PASSWORD else None
        
        self.client = InfluxDBClient(
            host=settings.INFLUX_HOST,
            port=settings.INFLUX_PORT,
            database=settings.INFLUX_DATABASE,
            username=username,
            password=password
        )
    
    def get_candles(
        self,
        exchange_id,
        symbol,
        timeframe='1m',
        limit=1000,
        start_time=None,
        end_time=None
    ):
        """
        Récupère les bougies depuis InfluxDB.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            symbol: Symbole de trading (ex: 'BTC/USDT')
            timeframe: Timeframe des bougies (ex: '1m', '5m', '1h', '1d')
            limit: Nombre maximum de bougies à récupérer (défaut: 1000)
            start_time: Timestamp de début au format ISO (optionnel)
            end_time: Timestamp de fin au format ISO (optionnel)
        
        Returns:
            Liste de dictionnaires avec les bougies, ou None en cas d'erreur.
            Chaque bougie contient: timestamp, open, high, low, close, volume
        """
        try:
            # Construire la requête
            query = f'''
            SELECT open, high, low, close, volume
            FROM candles
            WHERE exchange = '{exchange_id}' AND symbol = '{symbol}' AND timeframe = '{timeframe}'
            '''
            
            if start_time:
                query += f" AND time >= '{start_time}'"
            if end_time:
                query += f" AND time <= '{end_time}'"
            
            query += f" ORDER BY time DESC LIMIT {limit}"
            
            result = self.client.query(query)
            
            if not result:
                logger.warning(f"Aucune donnée trouvée pour {exchange_id}/{symbol}/{timeframe}")
                return None
            
            points = list(result.get_points())
            if not points:
                return None
            
            # Convertir en format standard
            candles = []
            for point in reversed(points):  # Inverser pour avoir l'ordre chronologique
                candles.append({
                    "timestamp": point['time'],
                    "open": float(point['open']),
                    "high": float(point['high']),
                    "low": float(point['low']),
                    "close": float(point['close']),
                    "volume": float(point['volume'])
                })
            
            return candles
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des bougies: {e}")
            return None
    
    def get_latest_candle(self, exchange_id, symbol, timeframe='1m'):
        """
        Récupère la dernière bougie disponible.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe des bougies
        
        Returns:
            Dictionnaire avec la bougie ou None si aucune donnée
        """
        candles = self.get_candles(exchange_id, symbol, timeframe, limit=1)
        return candles[0] if candles else None
    
    def get_available_symbols(self, exchange_id):
        """
        Récupère la liste des symboles disponibles pour un exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange
        
        Returns:
            Liste des symboles disponibles (ex: ['BTC/USDT', 'ETH/USDT', ...])
        """
        try:
            query = f'''
            SHOW TAG VALUES FROM candles WITH KEY = symbol WHERE exchange = '{exchange_id}'
            '''
            result = self.client.query(query)
            
            if not result:
                return []
            
            symbols = []
            for point in result.get_points():
                if 'value' in point:
                    symbols.append(point['value'])
            
            return sorted(symbols)
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des symboles: {e}")
            return []
    
    def get_available_exchanges(self):
        """
        Récupère la liste des exchanges disponibles dans InfluxDB.
        
        Returns:
            Liste des identifiants d'exchanges (ex: ['binance', 'kraken', ...])
        """
        try:
            query = "SHOW TAG VALUES FROM candles WITH KEY = exchange"
            result = self.client.query(query)
            
            if not result:
                return []
            
            exchanges = []
            for point in result.get_points():
                if 'value' in point:
                    exchanges.append(point['value'])
            
            return sorted(exchanges)
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des exchanges: {e}")
            return []
    
    def close(self):
        """Ferme la connexion InfluxDB"""
        if self.client:
            self.client.close()


# Instance singleton du service InfluxDB
# Permet de réutiliser la même connexion dans toute l'application
_influx_service = None


def get_influx_service():
    """
    Retourne l'instance singleton du service InfluxDB.
    
    Crée la connexion si elle n'existe pas encore.
    Pattern singleton pour éviter de créer plusieurs connexions.
    
    Returns:
        Instance de InfluxService
    """
    global _influx_service
    if _influx_service is None:
        _influx_service = InfluxService()
    return _influx_service

