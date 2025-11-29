"""
Router WebSocket pour les données en temps réel

Ce router gère les connexions WebSocket pour recevoir les données
en temps réel (tickers, signaux). Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import logging
from datetime import datetime
from api.services.redis_service import get_redis_service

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
    WebSocket pour recevoir les mises à jour de ticker en temps réel.
    
    Format des messages:
    {
        "type": "ticker",
        "exchange": "binance",
        "symbol": "BTC/USDT",
        "price": 50000.0,
        "volume": 1234.56,
        "timestamp": "2024-01-01T12:00:00Z"
    }
    """
    channel = f"ticker:{exchange}:{symbol}"
    await manager.connect(websocket, channel)
    
    redis_service = get_redis_service()
    
    try:
        # Envoyer le dernier prix immédiatement
        ticker = redis_service.get_ticker(exchange, symbol)
        if ticker:
            await manager.send_personal_message({
                "type": "ticker",
                **ticker,
                "timestamp": datetime.utcnow().isoformat()
            }, websocket)
        
        # S'abonner à Redis Pub/Sub pour les mises à jour en temps réel
        import json
        import threading
        pubsub = redis_service.subscribe_to_ticker(exchange, symbol)
        
        # Queue pour communiquer entre le thread Redis et l'async
        message_queue = asyncio.Queue()
        stop_event = threading.Event()
        
        # Thread pour écouter Redis Pub/Sub (bloquant)
        def redis_listener():
            try:
                while not stop_event.is_set():
                    message = pubsub.get_message(timeout=1.0)
                    if message and message['type'] == 'message':
                        try:
                            # Mettre le message dans la queue async
                            asyncio.run_coroutine_threadsafe(
                                message_queue.put(message['data']),
                                asyncio.get_event_loop()
                            )
                        except Exception as e:
                            logger.error(f"Erreur ajout message dans queue: {e}")
            except Exception as e:
                logger.error(f"Erreur écoute Redis Pub/Sub: {e}")
            finally:
                pubsub.unsubscribe()
                pubsub.close()
        
        # Démarrer le thread Redis
        redis_thread = threading.Thread(target=redis_listener, daemon=True)
        redis_thread.start()
        
        try:
            # Écouter les messages depuis la queue
            heartbeat_counter = 0
            while True:
                try:
                    # Attendre un message avec timeout pour heartbeat
                    message_data = await asyncio.wait_for(message_queue.get(), timeout=30.0)
                    data = json.loads(message_data)
                    await manager.send_personal_message({
                        "type": "ticker",
                        "exchange": data.get('exchange'),
                        "symbol": data.get('symbol'),
                        "price": data.get('price'),
                        "volume": data.get('volume'),
                        "bid": data.get('bid'),
                        "ask": data.get('ask'),
                        "timestamp": datetime.utcnow().isoformat()
                    }, websocket)
                    heartbeat_counter = 0  # Reset counter
                except asyncio.TimeoutError:
                    # Heartbeat toutes les 30 secondes
                    heartbeat_counter += 1
                    if heartbeat_counter >= 1:
                        await manager.send_personal_message({
                            "type": "heartbeat",
                            "timestamp": datetime.utcnow().isoformat()
                        }, websocket)
                        heartbeat_counter = 0
                except json.JSONDecodeError as e:
                    logger.error(f"Erreur décodage message Pub/Sub: {e}")
        finally:
            # Arrêter le thread Redis
            stop_event.set()
            redis_thread.join(timeout=2.0)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)
    except Exception as e:
        logger.error(f"Erreur WebSocket: {e}")
        manager.disconnect(websocket, channel)


@router.websocket("/ws/candles/{exchange}/{symbol}/{timeframe}")
async def websocket_candles(websocket, exchange, symbol, timeframe):
    """
    WebSocket pour recevoir les bougies en temps réel.
    
    Format des messages:
    {
        "type": "candle",
        "exchange": "binance",
        "symbol": "BTC/USDT",
        "timeframe": "1m",
        "timestamp": 1234567890,
        "open": 50000.0,
        "high": 50100.0,
        "low": 49900.0,
        "close": 50050.0,
        "volume": 1234.56
    }
    """
    channel = f"candle:{exchange}:{symbol}:{timeframe}"
    await manager.connect(websocket, channel)
    
    redis_service = get_redis_service()
    
    try:
        # S'abonner à Redis Pub/Sub pour les mises à jour en temps réel
        import json
        import threading
        pubsub = redis_service.subscribe_to_candles(exchange, symbol, timeframe)
        
        # Queue pour communiquer entre le thread Redis et l'async
        message_queue = asyncio.Queue()
        stop_event = threading.Event()
        
        # Thread pour écouter Redis Pub/Sub (bloquant)
        def redis_listener():
            try:
                while not stop_event.is_set():
                    message = pubsub.get_message(timeout=1.0)
                    if message and message['type'] == 'message':
                        try:
                            # Mettre le message dans la queue async
                            asyncio.run_coroutine_threadsafe(
                                message_queue.put(message['data']),
                                asyncio.get_event_loop()
                            )
                        except Exception as e:
                            logger.error(f"Erreur ajout message dans queue: {e}")
            except Exception as e:
                logger.error(f"Erreur écoute Redis Pub/Sub: {e}")
            finally:
                pubsub.unsubscribe()
                pubsub.close()
        
        # Démarrer le thread Redis
        redis_thread = threading.Thread(target=redis_listener, daemon=True)
        redis_thread.start()
        
        try:
            # Écouter les messages depuis la queue
            heartbeat_counter = 0
            while True:
                try:
                    # Attendre un message avec timeout pour heartbeat
                    message_data = await asyncio.wait_for(message_queue.get(), timeout=30.0)
                    data = json.loads(message_data)
                    await manager.send_personal_message({
                        "type": "candle",
                        "exchange": data.get('exchange'),
                        "symbol": data.get('symbol'),
                        "timeframe": data.get('timeframe'),
                        "timestamp": data.get('timestamp'),
                        "open": data.get('open'),
                        "high": data.get('high'),
                        "low": data.get('low'),
                        "close": data.get('close'),
                        "volume": data.get('volume')
                    }, websocket)
                    heartbeat_counter = 0  # Reset counter
                except asyncio.TimeoutError:
                    # Heartbeat toutes les 30 secondes
                    heartbeat_counter += 1
                    if heartbeat_counter >= 1:
                        await manager.send_personal_message({
                            "type": "heartbeat",
                            "timestamp": datetime.utcnow().isoformat()
                        }, websocket)
                        heartbeat_counter = 0
                except json.JSONDecodeError as e:
                    logger.error(f"Erreur décodage message Pub/Sub: {e}")
        finally:
            # Arrêter le thread Redis
            stop_event.set()
            redis_thread.join(timeout=2.0)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)
    except Exception as e:
        logger.error(f"Erreur WebSocket candles: {e}")
        manager.disconnect(websocket, channel)


@router.websocket("/ws/signals")
async def websocket_signals(websocket):
    """
    WebSocket pour recevoir les signaux de trading en temps réel.
    
    Le client peut envoyer un message initial pour filtrer :
    {
        "action": "subscribe",
        "exchange": "binance",  // optionnel
        "symbol": "BTC/USDT",   // optionnel
        "strategy": "RSI_Strategy"  // optionnel
    }
    
    Si aucun filtre n'est fourni, reçoit tous les signaux (channel global).
    
    Format des messages reçus:
    {
        "type": "signal",
        "exchange": "binance",
        "symbol": "BTC/USDT",
        "strategy_name": "RSI_Strategy",
        "signal_type": "BUY",
        "strength": 0.85,
        "price": 50000.0,
        "timestamp": 1234567890
    }
    """
    channel = "signals"  # Channel global par défaut
    await manager.connect(websocket, channel)
    
    redis_service = get_redis_service()
    
    try:
        # Attendre un message initial pour les filtres (optionnel)
        exchange = None
        symbol = None
        strategy = None
        
        try:
            # Attendre un message initial avec timeout (1 seconde)
            initial_message = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
            try:
                import json
                config = json.loads(initial_message)
                if config.get('action') == 'subscribe':
                    exchange = config.get('exchange')
                    symbol = config.get('symbol')
                    strategy = config.get('strategy')
                    # Construire le channel spécifique si tous les paramètres sont fournis
                    if exchange and symbol and strategy:
                        channel = f"signal:{exchange}:{symbol}:{strategy}"
            except json.JSONDecodeError:
                # Message invalide, utiliser le channel global
                pass
        except asyncio.TimeoutError:
            # Pas de message initial, utiliser le channel global
            pass
        
        # S'abonner à Redis Pub/Sub pour les mises à jour en temps réel
        import json
        import threading
        pubsub = redis_service.subscribe_to_signals(exchange, symbol, strategy)
        
        # Queue pour communiquer entre le thread Redis et l'async
        message_queue = asyncio.Queue()
        stop_event = threading.Event()
        
        # Thread pour écouter Redis Pub/Sub (bloquant)
        def redis_listener():
            try:
                while not stop_event.is_set():
                    message = pubsub.get_message(timeout=1.0)
                    if message and message['type'] == 'message':
                        try:
                            # Mettre le message dans la queue async
                            asyncio.run_coroutine_threadsafe(
                                message_queue.put(message['data']),
                                asyncio.get_event_loop()
                            )
                        except Exception as e:
                            logger.error(f"Erreur ajout message dans queue: {e}")
            except Exception as e:
                logger.error(f"Erreur écoute Redis Pub/Sub: {e}")
            finally:
                pubsub.unsubscribe()
                pubsub.close()
        
        # Démarrer le thread Redis
        redis_thread = threading.Thread(target=redis_listener, daemon=True)
        redis_thread.start()
        
        try:
            # Écouter les messages depuis la queue
            heartbeat_counter = 0
            while True:
                try:
                    # Attendre un message avec timeout pour heartbeat
                    message_data = await asyncio.wait_for(message_queue.get(), timeout=30.0)
                    data = json.loads(message_data)
                    await manager.send_personal_message({
                        "type": "signal",
                        "exchange": data.get('exchange'),
                        "symbol": data.get('symbol'),
                        "strategy_name": data.get('strategy_name'),
                        "signal_type": data.get('signal_type'),
                        "strength": data.get('strength'),
                        "price": data.get('price'),
                        "timestamp": data.get('timestamp')
                    }, websocket)
                    heartbeat_counter = 0  # Reset counter
                except asyncio.TimeoutError:
                    # Heartbeat toutes les 30 secondes
                    heartbeat_counter += 1
                    if heartbeat_counter >= 1:
                        await manager.send_personal_message({
                            "type": "heartbeat",
                            "timestamp": datetime.utcnow().isoformat()
                        }, websocket)
                        heartbeat_counter = 0
                except json.JSONDecodeError as e:
                    logger.error(f"Erreur décodage message Pub/Sub: {e}")
        finally:
            # Arrêter le thread Redis
            stop_event.set()
            redis_thread.join(timeout=2.0)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)
    except Exception as e:
        logger.error(f"Erreur WebSocket signals: {e}")
        manager.disconnect(websocket, channel)

