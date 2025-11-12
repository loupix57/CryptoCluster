"""
Workers Dispy pour l'exécution d'ordres de trading
Permet de créer, annuler et gérer des ordres d'achat/vente de manière distribuée
"""

import logging
import ccxt
import time

logger = logging.getLogger(__name__)


def _prepare_config(exchange_id, config):
    """
    Prépare la configuration pour CCXT.
    
    Args:
        exchange_id: Identifiant de l'exchange
        config: Configuration avec clés API
    
    Returns:
        Dictionnaire de configuration pour CCXT
    """
    ccxt_config = {
        'apiKey': config.get('api_key') if config else None,
        'secret': config.get('api_secret') if config else None,
        'enableRateLimit': True,
        'timeout': config.get('timeout', 30000) if config else 30000,
        'options': {}
    }
    
    # Gestion du sandbox
    if config and config.get('sandbox', False):
        ccxt_config['sandbox'] = True
    
    # Options spécifiques par exchange
    if exchange_id == 'coinbasepro':
        if config:
            ccxt_config['password'] = config.get('passphrase')
    elif exchange_id in ['okx', 'okex']:
        if config:
            ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'kucoin':
        if config:
            ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bitget':
        if config:
            ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bybit':
        if config and config.get('testnet', False):
            ccxt_config['options']['defaultType'] = 'test'
    
    return ccxt_config


def create_order_worker(exchange_id, symbol, side, order_type, amount, price=None, config=None, params=None):
    """
    Worker pour créer un ordre d'achat ou de vente.
    
    ATTENTION: Nécessite des clés API avec permissions de trading.
    Utilisez le mode sandbox pour tester sans risquer de l'argent réel.
    
    Args:
        exchange_id: Identifiant de l'exchange (ex: 'binance')
        symbol: Symbole de trading (ex: 'BTC/USDT')
        side: 'buy' pour acheter, 'sell' pour vendre
        order_type: Type d'ordre ('market', 'limit', 'stop', etc.)
        amount: Quantité à acheter/vendre
        price: Prix pour les ordres limit (optionnel pour market orders)
        config: Configuration avec clés API
        params: Paramètres supplémentaires spécifiques à l'exchange
    
    Returns:
        Dictionnaire avec success, order_id, symbol, side, amount, price, status
        ou error en cas d'échec
    """
    exchange = None
    try:
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés
        exchange.load_markets()
        
        # Préparer les paramètres de l'ordre
        order_params = {
            'symbol': symbol,
            'type': order_type,
            'side': side,
            'amount': amount
        }
        
        # Ajouter le prix pour les ordres limit
        if price is not None:
            order_params['price'] = price
        
        # Fusionner avec les paramètres supplémentaires
        if params:
            order_params.update(params)
        
        # Créer l'ordre
        order = exchange.create_order(**order_params)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'order_id': order.get('id'),
            'side': side,
            'type': order_type,
            'amount': float(order.get('amount', amount)),
            'price': float(order.get('price', price)) if price else None,
            'status': order.get('status', 'unknown'),
            'filled': float(order.get('filled', 0)),
            'remaining': float(order.get('remaining', amount)),
            'timestamp': order.get('timestamp', int(time.time() * 1000)),
            'order': order  # Ordre complet pour référence
        }
        
    except Exception as e:
        logger.error(f"Erreur create_order_worker pour {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'side': side,
            'error': str(e)
        }
    finally:
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def cancel_order_worker(exchange_id, order_id, symbol, config=None):
    """
    Worker pour annuler un ordre existant.
    
    Args:
        exchange_id: Identifiant de l'exchange
        order_id: Identifiant de l'ordre à annuler
        symbol: Symbole de trading (ex: 'BTC/USDT')
        config: Configuration avec clés API
    
    Returns:
        Dictionnaire avec success, order_id, symbol, status
        ou error en cas d'échec
    """
    exchange = None
    try:
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés
        exchange.load_markets()
        
        # Annuler l'ordre
        result = exchange.cancel_order(order_id, symbol)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'order_id': order_id,
            'symbol': symbol,
            'status': result.get('status', 'canceled'),
            'order': result
        }
        
    except Exception as e:
        logger.error(f"Erreur cancel_order_worker pour {exchange_id}/{symbol}/{order_id}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'order_id': order_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_order_worker(exchange_id, order_id, symbol, config=None):
    """
    Worker pour récupérer les informations d'un ordre spécifique.
    
    Args:
        exchange_id: Identifiant de l'exchange
        order_id: Identifiant de l'ordre
        symbol: Symbole de trading (ex: 'BTC/USDT')
        config: Configuration avec clés API
    
    Returns:
        Dictionnaire avec success, order_id, symbol, order data
        ou error en cas d'échec
    """
    exchange = None
    try:
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés
        exchange.load_markets()
        
        # Récupérer l'ordre
        order = exchange.fetch_order(order_id, symbol)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'order_id': order_id,
            'symbol': symbol,
            'order': order
        }
        
    except Exception as e:
        logger.error(f"Erreur fetch_order_worker pour {exchange_id}/{symbol}/{order_id}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'order_id': order_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_open_orders_worker(exchange_id, symbol=None, config=None):
    """
    Worker pour récupérer tous les ordres ouverts.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading (optionnel, si None récupère tous les ordres)
        config: Configuration avec clés API
    
    Returns:
        Dictionnaire avec success, exchange_id, orders (liste d'ordres)
        ou error en cas d'échec
    """
    exchange = None
    try:
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés
        exchange.load_markets()
        
        # Récupérer les ordres ouverts
        if symbol:
            orders = exchange.fetch_open_orders(symbol)
        else:
            orders = exchange.fetch_open_orders()
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'orders_count': len(orders),
            'orders': orders
        }
        
    except Exception as e:
        logger.error(f"Erreur fetch_open_orders_worker pour {exchange_id}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def execute_signal_worker(exchange_id, symbol, signal, amount, order_type='market', 
                          price=None, amount_percent=0.1, config=None):
    """
    Worker pour exécuter un signal de trading (BUY/SELL) basé sur les indicateurs.
    
    Ce worker convertit un signal de stratégie (BUY/SELL/HOLD) en ordre réel.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading (ex: 'BTC/USDT')
        signal: Signal de trading ('BUY' ou 'SELL')
        amount: Quantité fixe à trader (si None, utilise amount_percent)
        order_type: Type d'ordre ('market', 'limit')
        price: Prix pour les ordres limit (optionnel)
        amount_percent: Pourcentage du solde à utiliser si amount n'est pas fourni (0.1 = 10%)
        config: Configuration avec clés API
    
    Returns:
        Dictionnaire avec success, order_id, signal, amount, etc.
        ou error en cas d'échec
    """
    exchange = None
    try:
        # Vérifier que le signal est valide
        if signal not in ['BUY', 'SELL']:
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'signal': signal,
                'error': f"Signal invalide: {signal}. Doit être 'BUY' ou 'SELL'"
            }
        
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés
        exchange.load_markets()
        
        # Si amount n'est pas fourni, calculer depuis le solde
        if amount is None:
            # Récupérer le solde
            balance = exchange.fetch_balance()
            
            # Déterminer la devise de base et de quote
            market = exchange.market(symbol)
            base_currency = market['base']
            quote_currency = market['quote']
            
            if signal == 'BUY':
                # Pour un achat, on utilise la quote currency (ex: USDT)
                available = balance.get(quote_currency, {}).get('free', 0)
                if available <= 0:
                    return {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'signal': signal,
                        'error': f'Solde insuffisant en {quote_currency}'
                    }
                # Calculer la quantité en quote currency
                amount_quote = available * amount_percent
                # Pour un market order, on passe directement la quantité en quote
                # Pour un limit order, on doit convertir en base currency
                if order_type == 'market':
                    amount = amount_quote
                else:
                    # Pour limit, on doit convertir en base currency
                    ticker = exchange.fetch_ticker(symbol)
                    current_price = ticker['last']
                    amount = amount_quote / current_price if current_price > 0 else 0
            else:  # SELL
                # Pour une vente, on utilise la base currency (ex: BTC)
                available = balance.get(base_currency, {}).get('free', 0)
                if available <= 0:
                    return {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'signal': signal,
                        'error': f'Solde insuffisant en {base_currency}'
                    }
                amount = available * amount_percent
        
        # Convertir le signal en side pour CCXT
        side = 'buy' if signal == 'BUY' else 'sell'
        
        # Créer l'ordre
        order_params = {
            'symbol': symbol,
            'type': order_type,
            'side': side,
            'amount': amount
        }
        
        if price is not None:
            order_params['price'] = price
        
        order = exchange.create_order(**order_params)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'signal': signal,
            'order_id': order.get('id'),
            'side': side,
            'type': order_type,
            'amount': float(order.get('amount', amount)),
            'price': float(order.get('price', price)) if price else None,
            'status': order.get('status', 'unknown'),
            'timestamp': order.get('timestamp', int(time.time() * 1000))
        }
        
    except Exception as e:
        logger.error(f"Erreur execute_signal_worker pour {exchange_id}/{symbol}/{signal}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'signal': signal,
            'error': str(e)
        }
    finally:
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass

