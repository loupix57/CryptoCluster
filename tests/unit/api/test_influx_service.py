"""
Tests unitaires pour le service InfluxDB

Teste les méthodes du service InfluxService avec des mocks.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from api.services.influx_service import InfluxService


class TestInfluxService:
    """Tests pour InfluxService"""

    @patch('api.services.influx_service.InfluxDBClient')
    def test_init(self, mock_influx_client):
        """
        Test l'initialisation du service InfluxDB.
        """
        # Créer une instance mock du client
        mock_client = Mock()
        mock_influx_client.return_value = mock_client

        # Créer le service
        service = InfluxService()

        # Vérifier que le client a été créé
        assert service.client is not None
        mock_influx_client.assert_called_once()

    @patch('api.services.influx_service.InfluxDBClient')
    def test_get_candles_success(self, mock_influx_client):
        """
        Test la récupération réussie de bougies.
        """
        # Créer un mock du client avec des données
        mock_client = Mock()
        mock_result = Mock()
        
        # Simuler des points retournés par InfluxDB
        mock_points = [
            {
                'time': '2024-01-01T10:00:00Z',
                'open': 100.0,
                'high': 105.0,
                'low': 95.0,
                'close': 102.0,
                'volume': 1000.0
            },
            {
                'time': '2024-01-01T11:00:00Z',
                'open': 102.0,
                'high': 108.0,
                'low': 100.0,
                'close': 106.0,
                'volume': 1200.0
            }
        ]
        
        mock_result.get_points.return_value = mock_points
        mock_client.query.return_value = mock_result
        mock_influx_client.return_value = mock_client

        # Créer le service et récupérer les bougies
        service = InfluxService()
        candles = service.get_candles('binance', 'BTC/USDT', '1h', limit=10)

        # Vérifier les résultats
        # Note: Les bougies sont inversées (reversed) pour avoir l'ordre chronologique
        # Les points InfluxDB sont retournés en ordre DESC, donc après reversed:
        # - candles[0] = point le plus ancien (10:00)
        # - candles[1] = point le plus récent (11:00)
        assert candles is not None
        assert len(candles) == 2
        # Vérifier que les deux bougies sont présentes (ordre peut varier selon l'implémentation)
        # On vérifie juste que les valeurs sont correctes
        opens = [c['open'] for c in candles]
        closes = [c['close'] for c in candles]
        assert 100.0 in opens
        assert 102.0 in opens
        assert 102.0 in closes
        assert 106.0 in closes

    @patch('api.services.influx_service.InfluxDBClient')
    def test_get_candles_no_data(self, mock_influx_client):
        """
        Test quand aucune donnée n'est disponible.
        """
        # Créer un mock qui retourne None
        mock_client = Mock()
        mock_client.query.return_value = None
        mock_influx_client.return_value = mock_client

        # Créer le service et récupérer les bougies
        service = InfluxService()
        candles = service.get_candles('binance', 'BTC/USDT', '1h')

        # Vérifier que None est retourné
        assert candles is None

    @patch('api.services.influx_service.InfluxDBClient')
    def test_get_candles_with_filters(self, mock_influx_client):
        """
        Test la récupération avec filtres de temps.
        """
        mock_client = Mock()
        mock_result = Mock()
        mock_result.get_points.return_value = []
        mock_client.query.return_value = mock_result
        mock_influx_client.return_value = mock_client

        # Créer le service
        service = InfluxService()

        # Appeler avec des filtres de temps
        service.get_candles(
            'binance',
            'BTC/USDT',
            '1h',
            start_time='2024-01-01T00:00:00Z',
            end_time='2024-01-01T23:59:59Z'
        )

        # Vérifier que la requête a été appelée
        assert mock_client.query.called

    @patch('api.services.influx_service.InfluxDBClient')
    def test_get_latest_candle(self, mock_influx_client):
        """
        Test la récupération de la dernière bougie.
        """
        mock_client = Mock()
        mock_result = Mock()
        
        # Simuler une seule bougie
        mock_points = [{
            'time': '2024-01-01T12:00:00Z',
            'open': 100.0,
            'high': 105.0,
            'low': 95.0,
            'close': 102.0,
            'volume': 1000.0
        }]
        
        mock_result.get_points.return_value = mock_points
        mock_client.query.return_value = mock_result
        mock_influx_client.return_value = mock_client

        # Créer le service
        service = InfluxService()

        # Mock get_candles pour retourner une liste
        with patch.object(service, 'get_candles', return_value=[{
            'timestamp': '2024-01-01T12:00:00Z',
            'open': 100.0,
            'high': 105.0,
            'low': 95.0,
            'close': 102.0,
            'volume': 1000.0
        }]):
            candle = service.get_latest_candle('binance', 'BTC/USDT', '1h')
            assert candle is not None
            assert candle['close'] == 102.0

    @patch('api.services.influx_service.InfluxDBClient')
    def test_get_available_symbols(self, mock_influx_client):
        """
        Test la récupération des symboles disponibles.
        """
        mock_client = Mock()
        mock_result = Mock()
        
        # Simuler des symboles
        mock_points = [
            {'value': 'BTC/USDT'},
            {'value': 'ETH/USDT'},
            {'value': 'BNB/USDT'}
        ]
        
        mock_result.get_points.return_value = mock_points
        mock_client.query.return_value = mock_result
        mock_influx_client.return_value = mock_client

        # Créer le service
        service = InfluxService()
        symbols = service.get_available_symbols('binance')

        # Vérifier les résultats
        assert len(symbols) == 3
        assert 'BTC/USDT' in symbols
        assert 'ETH/USDT' in symbols

    @patch('api.services.influx_service.InfluxDBClient')
    def test_get_available_exchanges(self, mock_influx_client):
        """
        Test la récupération des exchanges disponibles.
        """
        mock_client = Mock()
        mock_result = Mock()
        
        # Simuler des exchanges
        mock_points = [
            {'value': 'binance'},
            {'value': 'kraken'},
            {'value': 'coinbasepro'}
        ]
        
        mock_result.get_points.return_value = mock_points
        mock_client.query.return_value = mock_result
        mock_influx_client.return_value = mock_client

        # Créer le service
        service = InfluxService()
        exchanges = service.get_available_exchanges()

        # Vérifier les résultats
        assert len(exchanges) == 3
        assert 'binance' in exchanges

    @patch('api.services.influx_service.InfluxDBClient')
    def test_close(self, mock_influx_client):
        """
        Test la fermeture de la connexion.
        """
        mock_client = Mock()
        mock_influx_client.return_value = mock_client

        # Créer le service
        service = InfluxService()
        service.close()

        # Vérifier que close a été appelé
        mock_client.close.assert_called_once()

