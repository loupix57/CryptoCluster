"""
Tests unitaires pour les routers FastAPI

Teste les endpoints avec des mocks des services.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
from api.main import app


class TestHealthRouter:
    """Tests pour le router health"""

    def test_health_check_success(self):
        """
        Test le health check quand tout fonctionne.
        """
        # Mocker les services pour retourner True
        with patch('api.routers.health.get_redis_service') as mock_redis, \
             patch('api.routers.health.get_influx_service') as mock_influx:
            
            # Configurer les mocks
            mock_redis_instance = Mock()
            mock_redis_instance.client.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            mock_influx_instance = Mock()
            mock_influx_instance.client.ping.return_value = True
            mock_influx.return_value = mock_influx_instance

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/health")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert data['status'] == 'healthy'
            assert data['redis_connected'] is True
            assert data['influx_connected'] is True

    def test_health_check_degraded(self):
        """
        Test le health check quand un service est down.
        """
        # Mocker les services pour retourner False pour Redis
        with patch('api.routers.health.get_redis_service') as mock_redis, \
             patch('api.routers.health.get_influx_service') as mock_influx:
            
            # Redis down
            mock_redis_instance = Mock()
            mock_redis_instance.client.ping.side_effect = Exception("Connection failed")
            mock_redis.return_value = mock_redis_instance
            
            # InfluxDB OK
            mock_influx_instance = Mock()
            mock_influx_instance.client.ping.return_value = True
            mock_influx.return_value = mock_influx_instance

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/health")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert data['status'] == 'degraded'
            assert data['redis_connected'] is False
            assert data['influx_connected'] is True


class TestCandlesRouter:
    """Tests pour le router candles"""

    def test_get_candles_success(self):
        """
        Test la récupération réussie de bougies.
        """
        # Mocker le service InfluxDB
        with patch('api.routers.candles.get_influx_service') as mock_influx:
            # Créer des données mock
            mock_service = Mock()
            mock_service.get_candles.return_value = [
                {
                    'timestamp': '2024-01-01T10:00:00Z',
                    'open': 100.0,
                    'high': 105.0,
                    'low': 95.0,
                    'close': 102.0,
                    'volume': 1000.0
                }
            ]
            mock_influx.return_value = mock_service

            # Créer le client de test
            client = TestClient(app)
            # Passer limit comme int (FastAPI attend un int pour la validation ge/le)
            response = client.get("/api/candles", params={
                "exchange": "binance",
                "symbol": "BTC/USDT",
                "timeframe": "1h",
                "limit": 10  # Passer comme int directement
            })

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert data['exchange'] == 'binance'
            assert data['symbol'] == 'BTC/USDT'
            assert data['timeframe'] == '1h'
            assert len(data['candles']) == 1

    def test_get_candles_no_data(self):
        """
        Test quand aucune donnée n'est disponible.
        """
        # Mocker le service pour retourner None
        with patch('api.routers.candles.get_influx_service') as mock_influx:
            mock_service = Mock()
            mock_service.get_candles.return_value = None
            mock_influx.return_value = mock_service

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/candles?exchange=binance&symbol=BTC/USDT")

            # Vérifier que 404 est retourné
            assert response.status_code == 404

    def test_get_latest_candle(self):
        """
        Test la récupération de la dernière bougie.
        """
        # Mocker le service
        with patch('api.routers.candles.get_influx_service') as mock_influx:
            mock_service = Mock()
            mock_service.get_latest_candle.return_value = {
                'timestamp': '2024-01-01T12:00:00Z',
                'open': 100.0,
                'high': 105.0,
                'low': 95.0,
                'close': 102.0,
                'volume': 1000.0
            }
            mock_influx.return_value = mock_service

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/candles/latest?exchange=binance&symbol=BTC/USDT&timeframe=1h")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert data['close'] == 102.0

    def test_get_exchanges(self):
        """
        Test la récupération des exchanges.
        """
        # Mocker le service
        with patch('api.routers.candles.get_influx_service') as mock_influx:
            mock_service = Mock()
            mock_service.get_available_exchanges.return_value = ['binance', 'kraken']
            mock_influx.return_value = mock_service

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/exchanges")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            assert 'binance' in data

    def test_get_symbols(self):
        """
        Test la récupération des symboles.
        """
        # Mocker le service
        with patch('api.routers.candles.get_influx_service') as mock_influx:
            mock_service = Mock()
            mock_service.get_available_symbols.return_value = ['BTC/USDT', 'ETH/USDT']
            mock_influx.return_value = mock_service

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/symbols?exchange=binance")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            assert 'BTC/USDT' in data


class TestStrategiesRouter:
    """Tests pour le router strategies"""

    def test_get_strategies(self):
        """
        Test la récupération des stratégies.
        """
        # Mocker StrategyFactory
        with patch('api.routers.strategies.StrategyFactory') as mock_factory:
            # Configurer les mocks
            mock_factory.is_strategy_available.return_value = True
            mock_strategy = Mock()
            mock_strategy.params = {}
            mock_factory.create.return_value = mock_strategy

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/strategies")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    def test_get_strategy(self):
        """
        Test la récupération d'une stratégie spécifique.
        """
        # Mocker StrategyFactory
        with patch('api.routers.strategies.StrategyFactory') as mock_factory:
            # Configurer les mocks
            mock_factory.is_strategy_available.return_value = True
            mock_strategy = Mock()
            mock_strategy.params = {}
            mock_factory.create.return_value = mock_strategy

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/strategies/engulfing")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert data['name'] == 'engulfing'

    def test_get_strategy_not_found(self):
        """
        Test quand une stratégie n'existe pas.
        """
        # Mocker StrategyFactory pour retourner False
        with patch('api.routers.strategies.StrategyFactory') as mock_factory:
            mock_factory.is_strategy_available.return_value = False

            # Créer le client de test
            client = TestClient(app)
            response = client.get("/api/strategies/unknown")

            # Vérifier que 404 est retourné
            assert response.status_code == 404


class TestSignalsRouter:
    """Tests pour le router signals"""

    def test_get_signals(self):
        """
        Test la récupération des signaux.
        """
        # Créer le client de test
        client = TestClient(app)
        response = client.get("/api/signals")

        # Vérifier la réponse (devrait retourner une liste vide pour l'instant)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_signals_with_filters(self):
        """
        Test la récupération des signaux avec filtres.
        """
        # Créer le client de test
        client = TestClient(app)
        response = client.get("/api/signals?exchange=binance&symbol=BTC/USDT&signal_type=BUY")

        # Vérifier la réponse
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_latest_signal(self):
        """
        Test la récupération du dernier signal.
        """
        # Créer le client de test
        client = TestClient(app)
        response = client.get("/api/signals/latest")

        # Vérifier la réponse (peut être None ou un signal)
        assert response.status_code == 200

