"""
Service Redis Pub/Sub pour la publication et l'abonnement aux données en temps réel

Ce module implémente le pattern Publisher-Subscriber avec Redis pour diffuser
les mises à jour de tickers et chandelles en temps réel.

Design patterns utilisés:
- Publisher-Subscriber: Séparation entre producteurs et consommateurs
- Singleton: Une seule connexion Redis par type (pub/sub)
- Factory: Création de publishers/subscribers selon le type de données
"""

import json
import logging
import redis
from typing import Optional, Dict, Any, Callable
from datetime import datetime
from api.config import settings

logger = logging.getLogger(__name__)


class RedisPublisher:
    """
    Publisher Redis pour publier des données sur des canaux Pub/Sub.
    
    Pattern Singleton: Une seule instance par type de connexion.
    Utilise une connexion Redis dédiée pour la publication.
    """
    
    _instance = None
    _lock = None
    
    def __new__(cls):
        """Singleton: retourne la même instance si elle existe déjà."""
        if cls._instance is None:
            cls._instance = super(RedisPublisher, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialise la connexion Redis pour la publication."""
        if not hasattr(self, '_initialized'):
            self.client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=False  # On encode nous-mêmes en JSON
            )
            self._initialized = True
            logger.info(f"RedisPublisher initialisé: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
    
    def publish_ticker(self, exchange_id: str, symbol: str, data: Dict[str, Any]) -> bool:
        """
        Publie un ticker sur le canal Redis Pub/Sub.
        
        Canal: pubsub:ticker:{exchange_id}:{symbol}
        Format: JSON avec exchange, symbol, price, volume, timestamp, etc.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            symbol: Symbole de trading (ex: 'BTC/USDT')
            data: Dictionnaire avec les données du ticker (price, volume, bid, ask, etc.)
        
        Returns:
            True si publié avec succès, False sinon
        """
        try:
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
            subscribers = self.client.publish(channel, message_json)
            
            logger.debug(f"Ticker publié sur {channel}: {subscribers} abonnés")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la publication du ticker {exchange_id}/{symbol}: {e}")
            return False
    
    def publish_candle(self, exchange_id: str, symbol: str, timeframe: str, data: Dict[str, Any]) -> bool:
        """
        Publie une chandelle sur le canal Redis Pub/Sub.
        
        Canal: pubsub:candle:{exchange_id}:{symbol}:{timeframe}
        Format: JSON avec exchange, symbol, timeframe, OHLCV, timestamp
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe de la chandelle (ex: '1m', '5m', '1h')
            data: Dictionnaire avec les données OHLCV (open, high, low, close, volume)
        
        Returns:
            True si publié avec succès, False sinon
        """
        try:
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
            subscribers = self.client.publish(channel, message_json)
            
            logger.debug(f"Chandelle publiée sur {channel}: {subscribers} abonnés")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la publication de la chandelle {exchange_id}/{symbol}/{timeframe}: {e}")
            return False
    
    def close(self):
        """Ferme la connexion Redis."""
        if self.client:
            self.client.close()


class RedisSubscriber:
    """
    Subscriber Redis pour s'abonner aux canaux Pub/Sub.
    
    Pattern Observer: Notifie les callbacks enregistrés quand un message arrive.
    Utilise une connexion Redis dédiée pour l'abonnement (nécessaire pour pub/sub).
    """
    
    def __init__(self):
        """Initialise la connexion Redis pour l'abonnement."""
        self.client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True  # On veut du texte pour parser le JSON
        )
        self.pubsub = self.client.pubsub()
        self._callbacks = {}  # {channel: [callbacks]}
        self._running = False
        logger.info(f"RedisSubscriber initialisé: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
    
    def subscribe_ticker(self, exchange_id: str, symbol: str, callback: Callable[[Dict[str, Any]], None]):
        """
        S'abonne aux mises à jour d'un ticker.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            callback: Fonction appelée quand un message arrive (reçoit le dict du message)
        """
        channel = f"pubsub:ticker:{exchange_id}:{symbol}"
        self.pubsub.subscribe(channel)
        
        if channel not in self._callbacks:
            self._callbacks[channel] = []
        self._callbacks[channel].append(callback)
        
        logger.info(f"Abonné au canal ticker: {channel}")
    
    def subscribe_candle(self, exchange_id: str, symbol: str, timeframe: str, 
                        callback: Callable[[Dict[str, Any]], None]):
        """
        S'abonne aux mises à jour d'une chandelle.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe de la chandelle
            callback: Fonction appelée quand un message arrive
        """
        channel = f"pubsub:candle:{exchange_id}:{symbol}:{timeframe}"
        self.pubsub.subscribe(channel)
        
        if channel not in self._callbacks:
            self._callbacks[channel] = []
        self._callbacks[channel].append(callback)
        
        logger.info(f"Abonné au canal candle: {channel}")
    
    def unsubscribe(self, channel: str):
        """Se désabonne d'un canal."""
        self.pubsub.unsubscribe(channel)
        if channel in self._callbacks:
            del self._callbacks[channel]
        logger.info(f"Désabonné du canal: {channel}")
    
    def start_listening(self):
        """
        Démarre l'écoute des messages Pub/Sub.
        
        Cette méthode doit être appelée dans un thread séparé ou avec asyncio
        car elle bloque en attendant les messages.
        """
        self._running = True
        logger.info("Démarrage de l'écoute Redis Pub/Sub...")
        
        try:
            for message in self.pubsub.listen():
                if not self._running:
                    break
                
                if message['type'] == 'message':
                    channel = message['channel']
                    data_str = message['data']
                    
                    try:
                        # Parser le JSON
                        data = json.loads(data_str)
                        
                        # Appeler tous les callbacks enregistrés pour ce canal
                        if channel in self._callbacks:
                            for callback in self._callbacks[channel]:
                                try:
                                    callback(data)
                                except Exception as e:
                                    logger.error(f"Erreur dans le callback pour {channel}: {e}")
                    except json.JSONDecodeError as e:
                        logger.error(f"Erreur de parsing JSON pour {channel}: {e}")
                    except Exception as e:
                        logger.error(f"Erreur lors du traitement du message {channel}: {e}")
        
        except Exception as e:
            logger.error(f"Erreur lors de l'écoute Pub/Sub: {e}")
        finally:
            logger.info("Arrêt de l'écoute Redis Pub/Sub")
    
    def stop_listening(self):
        """Arrête l'écoute des messages."""
        self._running = False
        self.pubsub.close()
    
    def close(self):
        """Ferme la connexion Redis."""
        self.stop_listening()
        if self.client:
            self.client.close()


# Instances globales (singleton pour publisher)
_publisher = None
_subscribers = {}  # Plusieurs subscribers possibles (un par contexte)


def get_redis_publisher() -> RedisPublisher:
    """
    Retourne l'instance singleton du publisher Redis.
    
    Pattern Factory: Crée ou retourne l'instance existante.
    
    Returns:
        Instance de RedisPublisher
    """
    global _publisher
    if _publisher is None:
        _publisher = RedisPublisher()
    return _publisher


def create_redis_subscriber() -> RedisSubscriber:
    """
    Crée une nouvelle instance de subscriber Redis.
    
    Pattern Factory: Crée une nouvelle instance à chaque appel.
    Utile pour avoir plusieurs subscribers dans différents contextes.
    
    Returns:
        Nouvelle instance de RedisSubscriber
    """
    return RedisSubscriber()

