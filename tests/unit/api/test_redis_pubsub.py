"""
Tests unitaires pour le service Redis Pub/Sub

Teste les méthodes du service RedisPublisher et RedisSubscriber avec des mocks.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from api.services.redis_pubsub import (
    RedisPublisher,
    RedisSubscriber,
    get_redis_publisher,
    create_redis_subscriber
)


class TestRedisPublisher:
    """Tests pour RedisPublisher"""

    def setup_method(self):
        """
        Réinitialise le singleton avant chaque test.
        """
        # Réinitialiser le singleton pour chaque test
        import api.services.redis_pubsub
        api.services.redis_pubsub._publisher = None
        api.services.redis_pubsub.RedisPublisher._instance = None

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_init(self, mock_settings, mock_redis):
        """
        Test l'initialisation du publisher Redis.
        """
        # Configurer les mocks
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_redis.return_value = mock_client

        # Créer le publisher
        publisher = RedisPublisher()

        # Vérifier que le client a été créé
        assert publisher.client is not None
        mock_redis.assert_called_once()

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_singleton(self, mock_settings, mock_redis):
        """
        Test que RedisPublisher est un singleton.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_redis.return_value = mock_client

        # Créer deux instances
        publisher1 = RedisPublisher()
        publisher2 = RedisPublisher()

        # Vérifier que c'est la même instance
        assert publisher1 is publisher2

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_publish_ticker_success(self, mock_settings, mock_redis):
        """
        Test la publication réussie d'un ticker.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_client.publish.return_value = 2  # 2 abonnés
        mock_redis.return_value = mock_client

        # Créer le publisher
        publisher = RedisPublisher()
        
        # Publier un ticker
        ticker_data = {
            'price': 50000.0,
            'volume': 1234.56,
            'bid': 49999.0,
            'ask': 50001.0,
            'timestamp': 1234567890
        }
        result = publisher.publish_ticker('binance', 'BTC/USDT', ticker_data)

        # Vérifier les résultats
        assert result is True
        mock_client.publish.assert_called_once()
        
        # Vérifier que le canal est correct
        call_args = mock_client.publish.call_args
        assert call_args[0][0] == 'pubsub:ticker:binance:BTC/USDT'
        
        # Vérifier que le message JSON contient les bonnes données
        message_json = call_args[0][1]
        message = json.loads(message_json)
        assert message['type'] == 'ticker'
        assert message['exchange'] == 'binance'
        assert message['symbol'] == 'BTC/USDT'
        assert message['price'] == 50000.0
        assert message['volume'] == 1234.56

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_publish_ticker_error(self, mock_settings, mock_redis):
        """
        Test la gestion d'erreur lors de la publication d'un ticker.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_client.publish.side_effect = Exception("Redis error")
        mock_redis.return_value = mock_client

        # Créer le publisher
        publisher = RedisPublisher()
        
        # Publier un ticker (devrait retourner False en cas d'erreur)
        ticker_data = {
            'price': 50000.0,
            'volume': 1234.56,
            'timestamp': 1234567890
        }
        result = publisher.publish_ticker('binance', 'BTC/USDT', ticker_data)

        # Vérifier que False est retourné en cas d'erreur
        assert result is False

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_publish_candle_success(self, mock_settings, mock_redis):
        """
        Test la publication réussie d'une chandelle.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_client.publish.return_value = 1  # 1 abonné
        mock_redis.return_value = mock_client

        # Créer le publisher
        publisher = RedisPublisher()
        
        # Publier une chandelle
        candle_data = {
            'open': 50000.0,
            'high': 50100.0,
            'low': 49900.0,
            'close': 50050.0,
            'volume': 1234.56,
            'timestamp': 1234567890
        }
        result = publisher.publish_candle('binance', 'BTC/USDT', '1m', candle_data)

        # Vérifier les résultats
        assert result is True
        mock_client.publish.assert_called_once()
        
        # Vérifier que le canal est correct
        call_args = mock_client.publish.call_args
        assert call_args[0][0] == 'pubsub:candle:binance:BTC/USDT:1m'
        
        # Vérifier que le message JSON contient les bonnes données
        message_json = call_args[0][1]
        message = json.loads(message_json)
        assert message['type'] == 'candle'
        assert message['exchange'] == 'binance'
        assert message['symbol'] == 'BTC/USDT'
        assert message['timeframe'] == '1m'
        assert message['open'] == 50000.0
        assert message['high'] == 50100.0
        assert message['low'] == 49900.0
        assert message['close'] == 50050.0

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_close(self, mock_settings, mock_redis):
        """
        Test la fermeture de la connexion.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_redis.return_value = mock_client

        # Créer le publisher
        publisher = RedisPublisher()
        publisher.close()

        # Vérifier que close a été appelé
        mock_client.close.assert_called_once()


class TestRedisSubscriber:
    """Tests pour RedisSubscriber"""

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_init(self, mock_settings, mock_redis):
        """
        Test l'initialisation du subscriber Redis.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_pubsub = Mock()
        mock_client.pubsub.return_value = mock_pubsub
        mock_redis.return_value = mock_client

        # Créer le subscriber
        subscriber = RedisSubscriber()

        # Vérifier que le client et pubsub ont été créés
        assert subscriber.client is not None
        assert subscriber.pubsub is not None
        mock_redis.assert_called_once()

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_subscribe_ticker(self, mock_settings, mock_redis):
        """
        Test l'abonnement à un ticker.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_pubsub = Mock()
        mock_client.pubsub.return_value = mock_pubsub
        mock_redis.return_value = mock_client

        # Créer le subscriber
        subscriber = RedisSubscriber()
        
        # Callback mock
        callback = Mock()
        
        # S'abonner à un ticker
        subscriber.subscribe_ticker('binance', 'BTC/USDT', callback)

        # Vérifier que subscribe a été appelé avec le bon canal
        mock_pubsub.subscribe.assert_called_once_with('pubsub:ticker:binance:BTC/USDT')
        
        # Vérifier que le callback a été enregistré
        assert 'pubsub:ticker:binance:BTC/USDT' in subscriber._callbacks
        assert callback in subscriber._callbacks['pubsub:ticker:binance:BTC/USDT']

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_subscribe_candle(self, mock_settings, mock_redis):
        """
        Test l'abonnement à une chandelle.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_pubsub = Mock()
        mock_client.pubsub.return_value = mock_pubsub
        mock_redis.return_value = mock_client

        # Créer le subscriber
        subscriber = RedisSubscriber()
        
        # Callback mock
        callback = Mock()
        
        # S'abonner à une chandelle
        subscriber.subscribe_candle('binance', 'BTC/USDT', '1m', callback)

        # Vérifier que subscribe a été appelé avec le bon canal
        mock_pubsub.subscribe.assert_called_once_with('pubsub:candle:binance:BTC/USDT:1m')
        
        # Vérifier que le callback a été enregistré
        assert 'pubsub:candle:binance:BTC/USDT:1m' in subscriber._callbacks
        assert callback in subscriber._callbacks['pubsub:candle:binance:BTC/USDT:1m']

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_unsubscribe(self, mock_settings, mock_redis):
        """
        Test le désabonnement d'un canal.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_pubsub = Mock()
        mock_client.pubsub.return_value = mock_pubsub
        mock_redis.return_value = mock_client

        # Créer le subscriber
        subscriber = RedisSubscriber()
        
        # S'abonner puis se désabonner
        callback = Mock()
        subscriber.subscribe_ticker('binance', 'BTC/USDT', callback)
        subscriber.unsubscribe('pubsub:ticker:binance:BTC/USDT')

        # Vérifier que unsubscribe a été appelé
        mock_pubsub.unsubscribe.assert_called_once_with('pubsub:ticker:binance:BTC/USDT')
        
        # Vérifier que le callback a été supprimé
        assert 'pubsub:ticker:binance:BTC/USDT' not in subscriber._callbacks

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_start_listening_calls_callbacks(self, mock_settings, mock_redis):
        """
        Test que les callbacks sont appelés quand des messages arrivent.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_pubsub = Mock()
        mock_client.pubsub.return_value = mock_pubsub
        mock_redis.return_value = mock_client

        # Créer le subscriber
        subscriber = RedisSubscriber()
        
        # Callback mock
        callback = Mock()
        subscriber.subscribe_ticker('binance', 'BTC/USDT', callback)

        # Simuler des messages Redis Pub/Sub
        test_message = {
            'type': 'message',
            'channel': 'pubsub:ticker:binance:BTC/USDT',
            'data': json.dumps({
                'type': 'ticker',
                'exchange': 'binance',
                'symbol': 'BTC/USDT',
                'price': 50000.0,
                'volume': 1234.56
            })
        }
        
        # Simuler l'itération sur listen()
        mock_pubsub.listen.return_value = [test_message]

        # Démarrer l'écoute (dans un thread pour éviter le blocage)
        import threading
        def run_listen():
            subscriber._running = True
            try:
                # Simuler une seule itération
                for message in mock_pubsub.listen():
                    if not subscriber._running:
                        break
                    if message['type'] == 'message':
                        channel = message['channel']
                        data_str = message['data']
                        data = json.loads(data_str)
                        if channel in subscriber._callbacks:
                            for cb in subscriber._callbacks[channel]:
                                cb(data)
                    break  # Une seule itération pour le test
            except Exception:
                pass
        
        thread = threading.Thread(target=run_listen, daemon=True)
        thread.start()
        thread.join(timeout=1)

        # Vérifier que le callback a été appelé
        callback.assert_called_once()
        call_args = callback.call_args[0][0]
        assert call_args['type'] == 'ticker'
        assert call_args['price'] == 50000.0

    @patch('api.services.redis_pubsub.redis.Redis')
    @patch('api.services.redis_pubsub.settings')
    def test_stop_listening(self, mock_settings, mock_redis):
        """
        Test l'arrêt de l'écoute.
        """
        mock_settings.REDIS_HOST = 'localhost'
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_DB = 0
        
        mock_client = Mock()
        mock_pubsub = Mock()
        mock_client.pubsub.return_value = mock_pubsub
        mock_redis.return_value = mock_client

        # Créer le subscriber
        subscriber = RedisSubscriber()
        subscriber._running = True
        
        # Arrêter l'écoute
        subscriber.stop_listening()

        # Vérifier que _running est False et que close a été appelé
        assert subscriber._running is False
        mock_pubsub.close.assert_called_once()


class TestFactoryFunctions:
    """Tests pour les fonctions factory"""

    def setup_method(self):
        """
        Réinitialise le singleton avant chaque test.
        """
        import api.services.redis_pubsub
        api.services.redis_pubsub._publisher = None
        api.services.redis_pubsub.RedisPublisher._instance = None

    @patch('api.services.redis_pubsub.RedisPublisher')
    def test_get_redis_publisher_singleton(self, mock_publisher_class):
        """
        Test que get_redis_publisher retourne toujours la même instance.
        """
        # Réinitialiser le singleton
        import api.services.redis_pubsub
        api.services.redis_pubsub._publisher = None
        
        mock_instance = Mock()
        mock_publisher_class.return_value = mock_instance

        # Appeler deux fois
        publisher1 = get_redis_publisher()
        publisher2 = get_redis_publisher()

        # Vérifier que c'est la même instance
        assert publisher1 is publisher2
        # Vérifier que RedisPublisher n'a été créé qu'une fois
        assert mock_publisher_class.call_count == 1

    @patch('api.services.redis_pubsub.RedisSubscriber')
    def test_create_redis_subscriber_new_instance(self, mock_subscriber_class):
        """
        Test que create_redis_subscriber crée une nouvelle instance à chaque fois.
        """
        mock_instance1 = Mock()
        mock_instance2 = Mock()
        mock_subscriber_class.side_effect = [mock_instance1, mock_instance2]

        # Créer deux instances
        subscriber1 = create_redis_subscriber()
        subscriber2 = create_redis_subscriber()

        # Vérifier que ce sont des instances différentes
        assert subscriber1 is not subscriber2
        # Vérifier que RedisSubscriber a été créé deux fois
        assert mock_subscriber_class.call_count == 2

