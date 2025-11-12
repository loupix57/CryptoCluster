"""
Utilitaires de base pour tous les workers Dispy
"""

import logging

logger = logging.getLogger(__name__)

# Import paresseux de ccxt pour éviter les erreurs lors de l'import du module
ccxt = None

def _get_ccxt():
    """Import paresseux de ccxt"""
    global ccxt
    if ccxt is None:
        import ccxt as _ccxt
        ccxt = _ccxt
    return ccxt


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
        'apiKey': config.get('api_key'),
        'secret': config.get('api_secret'),
        'enableRateLimit': True,
        'timeout': config.get('timeout', 30000),
        'options': {}
    }
    
    # Gestion du sandbox/testnet
    if config.get('sandbox', False):
        ccxt_config['sandbox'] = True
    
    # Options spécifiques par exchange
    if exchange_id == 'coinbasepro':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id in ['okx', 'okex']:
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'kucoin':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bitget':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bybit':
        if config.get('testnet', False):
            ccxt_config['options']['defaultType'] = 'test'
    
    return ccxt_config


def _cleanup_exchange(exchange):
    """Nettoie les ressources d'un exchange."""
    if exchange and hasattr(exchange, 'close'):
        try:
            exchange.close()
        except:
            pass

