"""
Tests unitaires pour BaseExchange
"""

import pytest
from unittest.mock import Mock, patch
from exchanges.core.base_exchange import BaseExchange, CCXTExchange


class TestBaseExchange:
    """
    Tests pour BaseExchange.
    """
    
    def test_initialization(self):
        """
        Test l'initialisation d'un exchange.
        """
        exchange = CCXTExchange('binance', {
            'api_key': 'test_key',
            'api_secret': 'test_secret'
        })
        
        assert exchange.exchange_id == 'binance'
        assert exchange.config['api_key'] == 'test_key'
        assert exchange.is_initialized is False
    
    @patch('ccxt.binance')
    def test_initialize(self, mock_binance_class):
        """
        Test l'initialisation d'un exchange.
        """
        mock_exchange = Mock()
        mock_exchange.load_markets.return_value = None
        mock_binance_class.return_value = mock_exchange
        
        exchange = CCXTExchange('binance', {
            'api_key': 'test_key',
            'api_secret': 'test_secret'
        })
        
        result = exchange.initialize()
        
        assert result is True
        assert exchange.is_initialized is True
        mock_exchange.load_markets.assert_called_once()
    
    @patch('ccxt.binance')
    def test_fetch_ticker(self, mock_binance_class):
        """
        Test la récupération d'un ticker.
        """
        mock_exchange = Mock()
        mock_exchange.load_markets.return_value = None
        mock_exchange.fetch_ticker.return_value = {
            'symbol': 'BTC/USDT',
            'last': 50000.0
        }
        mock_binance_class.return_value = mock_exchange
        
        exchange = CCXTExchange('binance', {})
        exchange.initialize()
        
        ticker = exchange.fetch_ticker('BTC/USDT')
        
        assert ticker['symbol'] == 'BTC/USDT'
        assert ticker['last'] == 50000.0
    
    @patch('ccxt.binance')
    def test_fetch_ohlcv(self, mock_binance_class):
        """
        Test la récupération de données OHLCV.
        """
        mock_exchange = Mock()
        mock_exchange.load_markets.return_value = None
        mock_exchange.fetch_ohlcv.return_value = [
            [1000, 100.0, 105.0, 95.0, 102.0, 1000.0]
        ]
        mock_binance_class.return_value = mock_exchange
        
        exchange = CCXTExchange('binance', {})
        exchange.initialize()
        
        ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1m', limit=1)
        
        assert len(ohlcv) == 1
        assert ohlcv[0][1] == 100.0  # open

