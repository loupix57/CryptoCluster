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
        
        # Polling pour les mises à jour (à remplacer par Redis Pub/Sub plus tard)
        last_price = None
        while True:
            await asyncio.sleep(1)  # Poll toutes les secondes
            
            ticker = redis_service.get_ticker(exchange, symbol)
            if ticker and ticker['price'] != last_price:
                await manager.send_personal_message({
                    "type": "ticker",
                    **ticker,
                    "timestamp": datetime.utcnow().isoformat()
                }, websocket)
                last_price = ticker['price']
            
            # Heartbeat
            await manager.send_personal_message({
                "type": "heartbeat",
                "timestamp": datetime.utcnow().isoformat()
            }, websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)
    except Exception as e:
        logger.error(f"Erreur WebSocket: {e}")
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

