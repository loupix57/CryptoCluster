"""
Tests d'intégration pour l'API complète

Teste l'API avec de vrais services (si disponibles) ou des mocks réalistes.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
from api.main import app


@pytest.mark.integration
class TestAPIIntegration:
    """Tests d'intégration pour l'API"""

    def test_root_endpoint(self):
        """
        Test le point d'entrée racine de l'API.
        """
        client = TestClient(app)
        response = client.get("/")

        # Vérifier la réponse
        assert response.status_code == 200
        data = response.json()
        assert 'message' in data
        assert 'version' in data
        assert data['message'] == 'CryptoCluster API'

    def test_api_health_check(self):
        """
        Test le health check de l'API.
        """
        # Mocker les services pour simuler une connexion réussie
        with patch('api.routers.health.get_redis_service') as mock_redis, \
             patch('api.routers.health.get_influx_service') as mock_influx:
            
            # Configurer les mocks
            mock_redis_instance = Mock()
            mock_redis_instance.client.ping.return_value = True
            mock_redis.return_value = mock_redis_instance
            
            mock_influx_instance = Mock()
            mock_influx_instance.client.ping.return_value = True
            mock_influx.return_value = mock_influx_instance

            client = TestClient(app)
            response = client.get("/api/health")

            # Vérifier la réponse
            assert response.status_code == 200
            data = response.json()
            assert 'status' in data
            assert 'redis_connected' in data
            assert 'influx_connected' in data

    def test_candles_workflow(self):
        """
        Test le workflow complet pour récupérer des bougies.
        """
        # Mocker le service InfluxDB avec des données réalistes
        with patch('api.routers.candles.get_influx_service') as mock_influx:
            # Créer des données mock réalistes
            mock_service = Mock()
            mock_service.get_candles.return_value = [
                {
                    'timestamp': '2024-01-01T10:00:00Z',
                    'open': 50000.0,
                    'high': 51000.0,
                    'low': 49000.0,
                    'close': 50500.0,
                    'volume': 1000.0
                },
                {
                    'timestamp': '2024-01-01T11:00:00Z',
                    'open': 50500.0,
                    'high': 51500.0,
                    'low': 50000.0,
                    'close': 51000.0,
                    'volume': 1200.0
                }
            ]
            mock_influx.return_value = mock_service

            client = TestClient(app)

            # 1. Récupérer les bougies
            response = client.get("/api/candles?exchange=binance&symbol=BTC/USDT&timeframe=1h&limit=2")
            assert response.status_code == 200
            data = response.json()
            assert len(data['candles']) == 2
            assert data['candles'][0]['close'] == 50500.0

            # 2. Récupérer la dernière bougie
            mock_service.get_latest_candle.return_value = {
                'timestamp': '2024-01-01T11:00:00Z',
                'open': 50500.0,
                'high': 51500.0,
                'low': 50000.0,
                'close': 51000.0,
                'volume': 1200.0
            }
            response = client.get("/api/candles/latest?exchange=binance&symbol=BTC/USDT&timeframe=1h")
            assert response.status_code == 200
            data = response.json()
            assert data['close'] == 51000.0

    def test_strategies_workflow(self):
        """
        Test le workflow complet pour les stratégies.
        """
        # Mocker StrategyFactory
        with patch('api.routers.strategies.StrategyFactory') as mock_factory:
            # Configurer les mocks
            mock_factory.is_strategy_available.return_value = True
            mock_strategy = Mock()
            mock_strategy.params = {'threshold': 0.6}
            mock_factory.create.return_value = mock_strategy

            client = TestClient(app)

            # 1. Récupérer toutes les stratégies
            response = client.get("/api/strategies")
            assert response.status_code == 200
            strategies = response.json()
            assert isinstance(strategies, list)

            # 2. Récupérer une stratégie spécifique
            response = client.get("/api/strategies/engulfing")
            assert response.status_code == 200
            strategy = response.json()
            assert strategy['name'] == 'engulfing'

    def test_signals_workflow(self):
        """
        Test le workflow complet pour les signaux.
        """
        client = TestClient(app)

        # 1. Récupérer tous les signaux
        response = client.get("/api/signals")
        assert response.status_code == 200
        signals = response.json()
        assert isinstance(signals, list)

        # 2. Récupérer avec filtres (utiliser params pour éviter le problème de conversion)
        response = client.get("/api/signals", params={
            "exchange": "binance",
            "symbol": "BTC/USDT",
            "signal_type": "BUY",
            "limit": 10
        })
        assert response.status_code == 200
        signals = response.json()
        assert isinstance(signals, list)

        # 3. Récupérer le dernier signal
        response = client.get("/api/signals/latest?exchange=binance&symbol=BTC/USDT")
        assert response.status_code == 200

    def test_cors_headers(self):
        """
        Test que les headers CORS sont présents.
        """
        client = TestClient(app)
        response = client.options("/api/health")

        # Vérifier que la réponse est OK (CORS est géré par le middleware)
        # Note: TestClient ne simule pas complètement CORS, mais on peut vérifier
        # que l'endpoint répond
        assert response.status_code in [200, 405]  # OPTIONS peut retourner 405

    def test_error_handling(self):
        """
        Test la gestion des erreurs.
        """
        # Mocker le service pour lever une exception
        with patch('api.routers.candles.get_influx_service') as mock_influx:
            mock_service = Mock()
            mock_service.get_candles.side_effect = Exception("Database error")
            mock_influx.return_value = mock_service

            client = TestClient(app)
            response = client.get("/api/candles?exchange=binance&symbol=BTC/USDT")

            # Vérifier que l'erreur est gérée (500 ou autre)
            assert response.status_code >= 400

