"""
Workers Dispy pour distribuer les tâches d'exchanges
Fonctions exécutables sur les nœuds du cluster Raspberry Pi

Ces fonctions sont exécutées sur les nœuds workers du cluster Dispy.
Chaque fonction est autonome : elle crée sa propre connexion à l'exchange,
exécute la tâche, et nettoie les ressources. Cela permet de distribuer
les requêtes API sur plusieurs Raspberry Pi en parallèle.
"""

import logging

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)

# Import paresseux de ccxt pour éviter les erreurs lors de l'import du module
# si ccxt n'est pas installé (il sera importé dans les fonctions qui en ont besoin)
ccxt = None

def _get_ccxt():
    """Import paresseux de ccxt"""
    global ccxt
    if ccxt is None:
        import ccxt as _ccxt
        ccxt = _ccxt
    return ccxt


def fetch_ticker_worker(exchange_id, symbol, config=None):
    """
    Worker pour récupérer un ticker depuis un exchange.
    
    Cette fonction est exécutée sur un nœud du cluster. Elle crée une connexion
    à l'exchange, récupère le ticker (prix actuel, volume, etc.), et retourne
    le résultat avec un format standardisé.
    
    Args:
        exchange_id: Identifiant de l'exchange (ex: 'binance')
        symbol: Symbole à récupérer (ex: 'BTC/USDT')
        config: Configuration optionnelle pour l'exchange (dictionnaire)
    
    Returns:
        Dictionnaire avec:
        - success: True si succès, False si erreur
        - exchange_id: Identifiant de l'exchange
        - symbol: Symbole demandé
        - data: Données du ticker (si success=True)
        - error: Message d'erreur (si success=False)
    """
    exchange = None
    try:
        # Récupérer la classe d'exchange depuis CCXT (ex: ccxt.binance)
        ccxt_module = _get_ccxt()
        exchange_class = getattr(ccxt_module, exchange_id.lower())
        # Préparer la configuration pour CCXT
        exchange_config = _prepare_config(exchange_id, config)
        # Créer une instance de l'exchange
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés disponibles (nécessaire avant toute opération)
        exchange.load_markets()
        
        # Récupérer le ticker pour le symbole demandé
        ticker = exchange.fetch_ticker(symbol)
        
        # Retourner le résultat avec un format standardisé
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'data': ticker  # Contient: last, bid, ask, volume, etc.
        }
        
    except Exception as e:
        # En cas d'erreur, logger et retourner un résultat d'erreur
        logger.error(f"Erreur dans fetch_ticker_worker pour {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }
    finally:
        # Toujours fermer la connexion, même en cas d'erreur
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                # Ignorer les erreurs de fermeture
                pass


def fetch_ohlcv_worker(exchange_id, symbol, timeframe='1m', limit=100, since=None, config=None):
    """
    Worker pour récupérer des données OHLCV (bougies) historiques.
    
    OHLCV = Open (ouverture), High (haut), Low (bas), Close (fermeture), Volume
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer (ex: 'BTC/USDT')
        timeframe: Période des bougies (ex: '1m', '5m', '1h', '1d')
        limit: Nombre de bougies à récupérer
        since: Timestamp de début en millisecondes (optionnel, pour récupérer un historique)
               Si None, récupère les bougies les plus récentes
        config: Configuration optionnelle
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, timeframe, data (liste de bougies)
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
        
        # Récupérer les bougies OHLCV
        # Chaque bougie = [timestamp, open, high, low, close, volume]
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
            'data': ohlcv  # Liste de listes [timestamp, open, high, low, close, volume]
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
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_orderbook_worker(exchange_id, symbol, limit=20, config=None):
    """
    Worker pour récupérer le carnet d'ordres (order book).
    
    Le carnet d'ordres contient les ordres d'achat (bids) et de vente (asks)
    en attente. Utile pour analyser la liquidité et la profondeur du marché.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        limit: Nombre d'ordres à récupérer de chaque côté (bid et ask)
        config: Configuration optionnelle
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, data (orderbook avec bids/asks)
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
        
        # Récupérer le carnet d'ordres
        # Résultat: {'bids': [[price, amount], ...], 'asks': [[price, amount], ...]}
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
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_trades_worker(exchange_id, symbol, limit=50, config=None):
    """
    Worker pour récupérer les trades récents.
    
    Les trades sont les transactions qui viennent de se réaliser.
    Utile pour analyser l'activité récente et la liquidité du marché.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        limit: Nombre de trades à récupérer
        config: Configuration optionnelle
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, data (liste de trades)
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
        
        # Récupérer les trades récents
        # Chaque trade = {id, timestamp, price, amount, side, etc.}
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
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_multiple_tickers_worker(exchange_id, symbols, config=None):
    """
    Worker pour récupérer plusieurs tickers en une fois.
    
    Cette fonction récupère plusieurs tickers depuis le même exchange.
    Plus efficace que d'appeler fetch_ticker_worker plusieurs fois car
    on crée une seule connexion pour tous les tickers.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbols: Liste des symboles à récupérer (ex: ['BTC/USDT', 'ETH/USDT'])
        config: Configuration optionnelle
    
    Returns:
        Dictionnaire avec:
        - success: True si succès global, False si erreur de connexion
        - exchange_id: Identifiant de l'exchange
        - results: Dictionnaire {symbol: {success, data ou error}}
    """
    exchange = None
    results = {}
    
    try:
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés
        exchange.load_markets()
        
        # Récupérer chaque ticker un par un
        # On continue même si un ticker échoue (résultat individuel)
        for symbol in symbols:
            try:
                ticker = exchange.fetch_ticker(symbol)
                results[symbol] = {
                    'success': True,
                    'data': ticker
                }
            except Exception as e:
                # Erreur pour ce symbole seulement, continuer avec les autres
                results[symbol] = {
                    'success': False,
                    'error': str(e)
                }
        
        # Retourner tous les résultats
        return {
            'success': True,
            'exchange_id': exchange_id,
            'results': results
        }
        
    except Exception as e:
        # Erreur globale (connexion, etc.)
        logger.error(f"Erreur dans fetch_multiple_tickers_worker pour {exchange_id}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'error': str(e)
        }
    finally:
        # Nettoyer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def _prepare_config(exchange_id, config=None):
    """
    Prépare la configuration pour CCXT.
    
    Convertit notre format de configuration vers le format attendu par CCXT.
    Gère aussi les options spécifiques à certains exchanges (passphrase, testnet, etc.)
    
    Args:
        exchange_id: Identifiant de l'exchange
        config: Configuration au format de notre système (dictionnaire)
    
    Returns:
        Dictionnaire de configuration pour CCXT
    """
    # Si pas de config fournie, utiliser un dict vide
    if config is None:
        config = {}
    
    # Configuration de base pour CCXT
    ccxt_config = {
        'apiKey': config.get('api_key'),  # Clé API publique
        'secret': config.get('api_secret'),  # Clé API secrète
        'enableRateLimit': True,  # Activer le rate limiting automatique
        'timeout': config.get('timeout', 30000),  # Timeout en millisecondes
        'options': {}  # Options supplémentaires
    }
    
    # Gestion du sandbox/testnet
    # Le sandbox permet de tester sans utiliser de vraies clés API
    if config.get('sandbox', False):
        ccxt_config['sandbox'] = True
    
    # Options spécifiques par exchange
    # Certains exchanges nécessitent un passphrase en plus de la clé API
    if exchange_id == 'coinbasepro':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id in ['okx', 'okex']:
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'kucoin':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bitget':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bybit':
        # Bybit utilise une option spéciale pour le testnet
        if config.get('testnet', False):
            ccxt_config['options']['defaultType'] = 'test'
    
    return ccxt_config
