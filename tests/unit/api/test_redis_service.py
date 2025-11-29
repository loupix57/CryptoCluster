"""
Tests unitaires pour le service Redis

Teste les méthodes du service RedisService avec des mocks.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from api.services.redis_service import RedisService


class TestRedisService:
    """Tests pour RedisService"""

    @patch('api.services.redis_service.redis.Redis')
    def test_init(self, mock_redis):
        """
        Test l'initialisation du service Redis.
        """
        # Créer une instance mock du client
        mock_client = Mock()
        mock_redis.return_value = mock_client

        # Créer le service
        service = RedisService()

        # Vérifier que le client a été créé
        assert service.client is not None
        mock_redis.assert_called_once()

    @patch('api.services.redis_service.redis.Redis')
    def test_get_latest_price_success(self, mock_redis):
        """
        Test la récupération réussie du dernier prix.
        """
        # Créer un mock du client Redis
        mock_client = Mock()
        mock_ts = Mock()
        
        # Simuler RedisTimeSeries qui retourne (timestamp, value)
        mock_ts.get.return_value = (1234567890, 50000.0)
        mock_client.ts.return_value = mock_ts
        mock_redis.return_value = mock_client

        # Créer le service
        service = RedisService()
        price = service.get_latest_price('binance', 'BTC/USDT')

        # Vérifier les résultats
        assert price == 50000.0
        mock_ts.get.assert_called_once_with('tick:binance:BTC/USDT:price')

    @patch('api.services.redis_service.redis.Redis')
    def test_get_latest_price_no_data(self, mock_redis):
        """
        Test quand aucune donnée de prix n'est disponible.
        """
        # Créer un mock qui retourne None
        mock_client = Mock()
        mock_ts = Mock()
        mock_ts.get.return_value = None
        mock_client.ts.return_value = mock_ts
        mock_redis.return_value = mock_client

        # Créer le service
        service = RedisService()
        price = service.get_latest_price('binance', 'BTC/USDT')

        # Vérifier que None est retourné
        assert price is None

    @patch('api.services.redis_service.redis.Redis')
    def test_get_latest_volume(self, mock_redis):
        """
        Test la récupération du dernier volume.
        """
        # Créer un mock du client Redis
        mock_client = Mock()
        mock_ts = Mock()
        mock_ts.get.return_value = (1234567890, 1234.56)
        mock_client.ts.return_value = mock_ts
        mock_redis.return_value = mock_client

        # Créer le service
        service = RedisService()
        volume = service.get_latest_volume('binance', 'BTC/USDT')

        # Vérifier les résultats
        assert volume == 1234.56
        mock_ts.get.assert_called_once_with('tick:binance:BTC/USDT:volume')

    @patch('api.services.redis_service.redis.Redis')
    def test_get_ticker(self, mock_redis):
        """
        Test la récupération du ticker complet.
        """
        # Créer un mock du client Redis
        mock_client = Mock()
        mock_ts = Mock()
        
        # Simuler les réponses pour price et volume
        def mock_get(key):
            if 'price' in key:
                return (1234567890, 50000.0)
            elif 'volume' in key:
                return (1234567890, 1234.56)
            return None
        
        mock_ts.get.side_effect = mock_get
        mock_client.ts.return_value = mock_ts
        mock_redis.return_value = mock_client

        # Créer le service
        service = RedisService()
        ticker = service.get_ticker('binance', 'BTC/USDT')

        # Vérifier les résultats
        assert ticker is not None
        assert ticker['exchange'] == 'binance'
        assert ticker['symbol'] == 'BTC/USDT'
        assert ticker['price'] == 50000.0
        assert ticker['volume'] == 1234.56

    @patch('api.services.redis_service.redis.Redis')
    def test_get_ticker_no_price(self, mock_redis):
        """
        Test quand aucun prix n'est disponible.
        """
        # Créer un mock qui retourne None pour le prix
        mock_client = Mock()
        mock_ts = Mock()
        mock_ts.get.return_value = None
        mock_client.ts.return_value = mock_ts
        mock_redis.return_value = mock_client

        # Créer le service
        service = RedisService()
        ticker = service.get_ticker('binance', 'BTC/USDT')

        # Vérifier que None est retourné
        assert ticker is None

    @patch('api.services.redis_service.redis.Redis')
    def test_close(self, mock_redis):
        """
        Test la fermeture de la connexion.
        """
        mock_client = Mock()
        mock_redis.return_value = mock_client

        # Créer le service
        service = RedisService()
        service.close()

        # Vérifier que close a été appelé
        mock_client.close.assert_called_once()

