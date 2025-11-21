"""
Tests d'intégration pour le système Redis Pub/Sub

Teste l'intégration complète entre Publisher et Subscriber.
Ces tests nécessitent un serveur Redis en cours d'exécution.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

import pytest
import json
import time
import threading
from api.services.redis_pubsub import (
    get_redis_publisher,
    create_redis_subscriber
)


@pytest.mark.integration
@pytest.mark.requires_redis
class TestRedisPubSubIntegration:
    """Tests d'intégration pour Redis Pub/Sub"""

    def test_publish_and_subscribe_ticker(self):
        """
        Test la publication et l'abonnement à un ticker.
        """
        # Créer le publisher et subscriber
        publisher = get_redis_publisher()
        subscriber = create_redis_subscriber()
        
        # Queue pour recevoir les messages
        received_messages = []
        
        # Callback qui stocke les messages
        def on_message(data):
            received_messages.append(data)
        
        # S'abonner au ticker
        subscriber.subscribe_ticker('binance', 'BTC/USDT', on_message)
        
        # Thread pour écouter (bloquant)
        def listen():
            try:
                subscriber.start_listening()
            except Exception:
                pass
        
        listen_thread = threading.Thread(target=listen, daemon=True)
        listen_thread.start()
        
        # Attendre un peu pour que l'abonnement soit actif
        time.sleep(0.5)
        
        # Publier un ticker
        ticker_data = {
            'price': 50000.0,
            'volume': 1234.56,
            'bid': 49999.0,
            'ask': 50001.0,
            'timestamp': int(time.time() * 1000)
        }
        publisher.publish_ticker('binance', 'BTC/USDT', ticker_data)
        
        # Attendre un peu pour que le message arrive
        time.sleep(0.5)
        
        # Arrêter l'écoute
        subscriber.stop_listening()
        
        # Vérifier qu'un message a été reçu
        assert len(received_messages) > 0
        message = received_messages[0]
        assert message['type'] == 'ticker'
        assert message['exchange'] == 'binance'
        assert message['symbol'] == 'BTC/USDT'
        assert message['price'] == 50000.0
        assert message['volume'] == 1234.56

    def test_publish_and_subscribe_candle(self):
        """
        Test la publication et l'abonnement à une chandelle.
        """
        # Créer le publisher et subscriber
        publisher = get_redis_publisher()
        subscriber = create_redis_subscriber()
        
        # Queue pour recevoir les messages
        received_messages = []
        
        # Callback qui stocke les messages
        def on_message(data):
            received_messages.append(data)
        
        # S'abonner à la chandelle
        subscriber.subscribe_candle('binance', 'BTC/USDT', '1m', on_message)
        
        # Thread pour écouter (bloquant)
        def listen():
            try:
                subscriber.start_listening()
            except Exception:
                pass
        
        listen_thread = threading.Thread(target=listen, daemon=True)
        listen_thread.start()
        
        # Attendre un peu pour que l'abonnement soit actif
        time.sleep(0.5)
        
        # Publier une chandelle
        candle_data = {
            'open': 50000.0,
            'high': 50100.0,
            'low': 49900.0,
            'close': 50050.0,
            'volume': 1234.56,
            'timestamp': int(time.time() * 1000)
        }
        publisher.publish_candle('binance', 'BTC/USDT', '1m', candle_data)
        
        # Attendre un peu pour que le message arrive
        time.sleep(0.5)
        
        # Arrêter l'écoute
        subscriber.stop_listening()
        
        # Vérifier qu'un message a été reçu
        assert len(received_messages) > 0
        message = received_messages[0]
        assert message['type'] == 'candle'
        assert message['exchange'] == 'binance'
        assert message['symbol'] == 'BTC/USDT'
        assert message['timeframe'] == '1m'
        assert message['open'] == 50000.0
        assert message['high'] == 50100.0
        assert message['low'] == 49900.0
        assert message['close'] == 50050.0

    def test_multiple_subscribers(self):
        """
        Test que plusieurs subscribers peuvent recevoir le même message.
        """
        # Créer le publisher
        publisher = get_redis_publisher()
        
        # Créer deux subscribers
        subscriber1 = create_redis_subscriber()
        subscriber2 = create_redis_subscriber()
        
        # Queues pour recevoir les messages
        messages1 = []
        messages2 = []
        
        # Callbacks
        def on_message1(data):
            messages1.append(data)
        
        def on_message2(data):
            messages2.append(data)
        
        # S'abonner avec les deux subscribers
        subscriber1.subscribe_ticker('binance', 'ETH/USDT', on_message1)
        subscriber2.subscribe_ticker('binance', 'ETH/USDT', on_message2)
        
        # Threads pour écouter
        def listen1():
            try:
                subscriber1.start_listening()
            except Exception:
                pass
        
        def listen2():
            try:
                subscriber2.start_listening()
            except Exception:
                pass
        
        thread1 = threading.Thread(target=listen1, daemon=True)
        thread2 = threading.Thread(target=listen2, daemon=True)
        thread1.start()
        thread2.start()
        
        # Attendre un peu
        time.sleep(0.5)
        
        # Publier un ticker
        ticker_data = {
            'price': 3000.0,
            'volume': 5678.90,
            'timestamp': int(time.time() * 1000)
        }
        publisher.publish_ticker('binance', 'ETH/USDT', ticker_data)
        
        # Attendre un peu
        time.sleep(0.5)
        
        # Arrêter les écoutes
        subscriber1.stop_listening()
        subscriber2.stop_listening()
        
        # Vérifier que les deux subscribers ont reçu le message
        assert len(messages1) > 0
        assert len(messages2) > 0
        assert messages1[0]['price'] == 3000.0
        assert messages2[0]['price'] == 3000.0

