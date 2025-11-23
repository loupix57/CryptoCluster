"""
Workers Dispy pour récupérer des données depuis les exchanges (fetch)
"""

import logging
from .base_worker import _get_ccxt, _prepare_config, _cleanup_exchange

logger = logging.getLogger(__name__)


def fetch_ticker_worker(exchange_id, symbol, config=None):
    """
    Worker pour récupérer un ticker depuis un exchange.
    
    Args:
        exchange_id: Identifiant de l'exchange (ex: 'binance')
        symbol: Symbole à récupérer (ex: 'BTC/USDT')
        config: Configuration optionnelle pour l'exchange
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, data (ticker) ou error
    """
    exchange = None
    try:
        ccxt_module = _get_ccxt()
        exchange_class = getattr(ccxt_module, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        exchange.load_markets()
        
        ticker = exchange.fetch_ticker(symbol)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'data': ticker
        }
        
    except Exception as e:
        logger.error(f"Erreur dans fetch_ticker_worker pour {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        _cleanup_exchange(exchange)


def fetch_ohlcv_worker(exchange_id, symbol, timeframe='1m', limit=100, since=None, config=None):
    """
    Worker pour récupérer des données OHLCV (bougies) historiques.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        timeframe: Période des bougies (ex: '1m', '5m', '1h', '1d')
        limit: Nombre de bougies à récupérer
        since: Timestamp de début en millisecondes (optionnel, pour récupérer un historique)
               Si None, récupère les bougies les plus récentes
        config: Configuration optionnelle
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, timeframe, data (liste de bougies) ou error
    """
    exchange = None
    try:
        ccxt_module = _get_ccxt()
        exchange_class = getattr(ccxt_module, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        exchange.load_markets()
        
        # Si since est fourni, récupère les bougies depuis cette date
        if since is not None:
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since, limit=limit)
        else:
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'data': ohlcv
        }
        
    except Exception as e:
        logger.error(f"Erreur dans fetch_ohlcv_worker pour {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        _cleanup_exchange(exchange)


def fetch_orderbook_worker(exchange_id, symbol, limit=20, config=None):
    """
    Worker pour récupérer le carnet d'ordres (order book).
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        limit: Nombre d'ordres à récupérer de chaque côté
        config: Configuration optionnelle
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, data (orderbook) ou error
    """
    exchange = None
    try:
        ccxt_module = _get_ccxt()
        exchange_class = getattr(ccxt_module, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        exchange.load_markets()
        
        orderbook = exchange.fetch_order_book(symbol, limit)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'data': orderbook
        }
        
    except Exception as e:
        logger.error(f"Erreur dans fetch_orderbook_worker pour {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        _cleanup_exchange(exchange)


def fetch_trades_worker(exchange_id, symbol, limit=50, config=None):
    """
    Worker pour récupérer les trades récents.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        limit: Nombre de trades à récupérer
        config: Configuration optionnelle
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, data (liste de trades) ou error
    """
    exchange = None
    try:
        ccxt_module = _get_ccxt()
        exchange_class = getattr(ccxt_module, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        exchange.load_markets()
        
        trades = exchange.fetch_trades(symbol, limit=limit)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'data': trades
        }
        
    except Exception as e:
        logger.error(f"Erreur dans fetch_trades_worker pour {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        _cleanup_exchange(exchange)

