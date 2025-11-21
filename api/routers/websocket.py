"""
Router WebSocket pour les données en temps réel

Ce router gère les connexions WebSocket pour recevoir les données
en temps réel (tickers, signaux). Compatible Python 3.9 pour Raspberry Pi 2B+.

Utilise Redis Pub/Sub pour recevoir les mises à jour en temps réel depuis
les workers qui collectent les données.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import logging
import threading
from datetime import datetime
from api.services.redis_service import get_redis_service
from api.services.redis_pubsub import create_redis_subscriber

# Créer le router FastAPI
router = APIRouter()

# Configuration du logger
logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Gère les connexions WebSocket.
    
    Permet de gérer plusieurs clients connectés à différents canaux
    (ticker, signals, etc.) et de leur envoyer des messages.
    """
    
    def __init__(self):
        # Dictionnaire: {channel: set(websockets)}
        # Stocke les connexions actives par canal
        self.active_connections = {}
    
    async def connect(self, websocket, channel):
        """
        Connecte un client à un canal WebSocket.
        
        Args:
            websocket: Connexion WebSocket du client
            channel: Nom du canal (ex: 'ticker:binance:BTC/USDT')
        """
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = set()
        self.active_connections[channel].add(websocket)
        logger.info(f"Client connecté au canal {channel}")
    
    def disconnect(self, websocket, channel):
        """
        Déconnecte un client d'un canal.
        
        Args:
            websocket: Connexion WebSocket du client
            channel: Nom du canal
        """
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)
            if not self.active_connections[channel]:
                del self.active_connections[channel]
        logger.info(f"Client déconnecté du canal {channel}")
    
    async def send_personal_message(self, message, websocket):
        """
        Envoie un message à un client spécifique.
        
        Args:
            message: Dictionnaire avec les données à envoyer
            websocket: Connexion WebSocket du client
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Erreur lors de l'envoi du message: {e}")
    
    async def broadcast(self, message, channel):
        """
        Diffuse un message à tous les clients connectés à un canal.
        
        Args:
            message: Dictionnaire avec les données à envoyer
            channel: Nom du canal
        """
        if channel in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[channel]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Erreur lors de la diffusion: {e}")
                    disconnected.add(connection)
            
            # Nettoyer les connexions déconnectées
            for conn in disconnected:
                self.disconnect(conn, channel)


manager = ConnectionManager()


@router.websocket("/ws/ticker/{exchange}/{symbol}")
async def websocket_ticker(websocket, exchange, symbol):
    """
    WebSocket pour recevoir les mises à jour de ticker en temps réel via Redis Pub/Sub.
    
    Format des messages:
    {
        "type": "ticker",
        "exchange": "binance",
        "symbol": "BTC/USDT",
        "price": 50000.0,
        "volume": 1234.56,
        "timestamp": 1234567890,
        "datetime": "2024-01-01T12:00:00Z"
    }
    """
    channel = f"ticker:{exchange}:{symbol}"
    await manager.connect(websocket, channel)
    
    redis_service = get_redis_service()
    
    # Envoyer le dernier prix immédiatement (depuis RedisTimeSeries)
    try:
        ticker = redis_service.get_ticker(exchange, symbol)
        if ticker:
            await manager.send_personal_message({
                "type": "ticker",
                **ticker,
                "timestamp": datetime.utcnow().isoformat()
            }, websocket)
    except Exception as e:
        logger.warning(f"Erreur récupération ticker initial: {e}")
    
    # Créer un subscriber Redis pour ce WebSocket
    subscriber = create_redis_subscriber()
    message_queue = asyncio.Queue()
    loop = asyncio.get_event_loop()
    
    # Callback appelé quand un message arrive sur Redis Pub/Sub
    def on_ticker_message(data):
        """Callback appelé quand un ticker arrive sur Redis Pub/Sub."""
        try:
            # Mettre le message dans la queue pour l'envoyer via WebSocket
            # Utiliser run_coroutine_threadsafe pour appeler depuis un thread différent
            asyncio.run_coroutine_threadsafe(message_queue.put(data), loop)
        except Exception as e:
            logger.error(f"Erreur dans callback ticker: {e}")
    
    # S'abonner au canal Redis Pub/Sub
    subscriber.subscribe_ticker(exchange, symbol, on_ticker_message)
    
    # Thread pour écouter Redis Pub/Sub (bloquant)
    def listen_redis():
        """Thread qui écoute Redis Pub/Sub."""
        try:
            subscriber.start_listening()
        except Exception as e:
            logger.error(f"Erreur écoute Redis Pub/Sub: {e}")
    
    redis_thread = threading.Thread(target=listen_redis, daemon=True)
    redis_thread.start()
    
    try:
        # Boucle principale: envoyer les messages depuis la queue
        while True:
            try:
                # Attendre un message avec timeout pour heartbeat
                message = await asyncio.wait_for(message_queue.get(), timeout=30.0)
                
                # Envoyer le message au client WebSocket
                await manager.send_personal_message(message, websocket)
                
            except asyncio.TimeoutError:
                # Timeout: envoyer un heartbeat pour maintenir la connexion
                await manager.send_personal_message({
                    "type": "heartbeat",
                    "timestamp": datetime.utcnow().isoformat()
                }, websocket)
            
    except WebSocketDisconnect:
        logger.info(f"Client déconnecté du WebSocket ticker {exchange}/{symbol}")
    except Exception as e:
        logger.error(f"Erreur WebSocket ticker: {e}")
    finally:
        # Nettoyer: arrêter l'écoute Redis et se désabonner
        subscriber.stop_listening()
        manager.disconnect(websocket, channel)


@router.websocket("/ws/candle/{exchange}/{symbol}/{timeframe}")
async def websocket_candle(websocket, exchange, symbol, timeframe):
    """
    WebSocket pour recevoir les mises à jour de chandelle en temps réel via Redis Pub/Sub.
    
    Format des messages:
    {
        "type": "candle",
        "exchange": "binance",
        "symbol": "BTC/USDT",
        "timeframe": "1m",
        "open": 50000.0,
        "high": 50100.0,
        "low": 49900.0,
        "close": 50050.0,
        "volume": 1234.56,
        "timestamp": 1234567890,
        "datetime": "2024-01-01T12:00:00Z"
    }
    """
    channel = f"candle:{exchange}:{symbol}:{timeframe}"
    await manager.connect(websocket, channel)
    
    # Créer un subscriber Redis pour ce WebSocket
    subscriber = create_redis_subscriber()
    message_queue = asyncio.Queue()
    loop = asyncio.get_event_loop()
    
    # Callback appelé quand un message arrive sur Redis Pub/Sub
    def on_candle_message(data):
        """Callback appelé quand une chandelle arrive sur Redis Pub/Sub."""
        try:
            # Mettre le message dans la queue pour l'envoyer via WebSocket
            asyncio.run_coroutine_threadsafe(message_queue.put(data), loop)
        except Exception as e:
            logger.error(f"Erreur dans callback candle: {e}")
    
    # S'abonner au canal Redis Pub/Sub
    subscriber.subscribe_candle(exchange, symbol, timeframe, on_candle_message)
    
    # Thread pour écouter Redis Pub/Sub (bloquant)
    def listen_redis():
        """Thread qui écoute Redis Pub/Sub."""
        try:
            subscriber.start_listening()
        except Exception as e:
            logger.error(f"Erreur écoute Redis Pub/Sub: {e}")
    
    redis_thread = threading.Thread(target=listen_redis, daemon=True)
    redis_thread.start()
    
    try:
        # Boucle principale: envoyer les messages depuis la queue
        while True:
            try:
                # Attendre un message avec timeout pour heartbeat
                message = await asyncio.wait_for(message_queue.get(), timeout=30.0)
                
                # Envoyer le message au client WebSocket
                await manager.send_personal_message(message, websocket)
                
            except asyncio.TimeoutError:
                # Timeout: envoyer un heartbeat pour maintenir la connexion
                await manager.send_personal_message({
                    "type": "heartbeat",
                    "timestamp": datetime.utcnow().isoformat()
                }, websocket)
            
    except WebSocketDisconnect:
        logger.info(f"Client déconnecté du WebSocket candle {exchange}/{symbol}/{timeframe}")
    except Exception as e:
        logger.error(f"Erreur WebSocket candle: {e}")
    finally:
        # Nettoyer: arrêter l'écoute Redis et se désabonner
        subscriber.stop_listening()
        manager.disconnect(websocket, channel)


@router.websocket("/ws/signals")
async def websocket_signals(websocket):
    """
    WebSocket pour recevoir les signaux de trading en temps réel.
    
    Format des messages:
    {
        "type": "signal",
        "signal": {
            "symbol": "BTC/USDT",
            "exchange_id": "binance",
            "signal_type": "BUY",
            "strength": 0.85,
            "price": 50000.0,
            "timestamp": "2024-01-01T12:00:00Z",
            "reason": "Bullish Engulfing pattern detected",
            "strategy": "engulfing"
        }
    }
    """
    channel = "signals"
    await manager.connect(websocket, channel)
    
    try:
        # TODO: S'abonner à Redis Pub/Sub pour les signaux
        # Pour l'instant, on attend les messages du client
        while True:
            data = await websocket.receive_text()
            # Écho pour tester
            await manager.send_personal_message({
                "type": "echo",
                "message": data
            }, websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)
    except Exception as e:
        logger.error(f"Erreur WebSocket signals: {e}")
        manager.disconnect(websocket, channel)

