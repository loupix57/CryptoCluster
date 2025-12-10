"""
Configuration centralisée des exchanges pour DispyCluster

Ce module définit toute la configuration liée aux exchanges :
- Configuration par défaut (timeouts, retries, etc.)
- Configuration spécifique par exchange
- Configuration pour les tâches Dispy
- Symboles et timeframes supportés
"""

import os
from dotenv import load_dotenv

# Charger les variables d'environnement depuis le fichier .env
# Cela permet d'utiliser les clés API sans les mettre en dur dans le code
load_dotenv()

# Génération automatique de paires depuis une liste d'assets
# Exemple: AUTO_PAIR_ASSETS="EUR,BTC,XRP" => EUR/BTC, EUR/XRP, BTC/XRP
# AUTO_PAIR_INCLUDE_REVERSE=true ajoute aussi BTC/EUR, XRP/EUR, XRP/BTC
# Supporte aussi PRIORITY_QUOTES comme alias (pour compatibilité)
AUTO_PAIR_ASSETS = os.getenv('AUTO_PAIR_ASSETS', '') or os.getenv('PRIORITY_QUOTES', '')
# Par défaut, ne pas inclure les inverses (car redondant sur la plupart des exchanges)
# Les exchanges ont généralement une seule direction (ex: BTC/EUR mais pas EUR/BTC)
AUTO_PAIR_INCLUDE_REVERSE = os.getenv('AUTO_PAIR_INCLUDE_REVERSE', 'false').lower() == 'true'


def _generate_pairs_from_assets(assets, include_reverse=False):
    """
    Génère toutes les combinaisons possibles à partir d'une liste d'assets.
    
    Note: Sur la plupart des exchanges, seule une direction est disponible
    (ex: Binance a BTC/EUR mais pas EUR/BTC). Les paires sont générées avec
    les cryptos en base et les fiats en quote pour correspondre au format Binance.
    
    Args:
        assets: Liste d'assets (ex: ['EUR', 'BTC', 'ETH'])
        include_reverse: Si True, génère aussi les paires inverses (déconseillé)
    
    Returns:
        Liste de paires au format BASE/QUOTE (ex: ['BTC/EUR', 'ETH/EUR', 'BTC/ETH'])
    """
    pairs = []
    cleaned_assets = [a.strip().upper() for a in assets if a.strip()]
    
    # Définir l'ordre de priorité : les cryptos avant les fiats
    # Les fiats sont généralement en quote (EUR, USD, USDT, etc.)
    fiats = {'EUR', 'USD', 'USDT', 'USDC', 'BUSD', 'GBP', 'JPY', 'CHF', 'AUD', 'CAD'}
    
    # Trier les assets : cryptos d'abord, puis fiats
    crypto_assets = [a for a in cleaned_assets if a not in fiats]
    fiat_assets = [a for a in cleaned_assets if a in fiats]
    sorted_assets = crypto_assets + fiat_assets
    
    # Générer les paires : crypto/crypto et crypto/fiat
    for i in range(len(sorted_assets)):
        for j in range(i + 1, len(sorted_assets)):
            base = sorted_assets[i]
            quote = sorted_assets[j]
            pairs.append(f"{base}/{quote}")
            
            # Ajouter aussi la paire inverse seulement si explicitement demandé
            # (généralement inutile car les exchanges n'ont qu'une direction)
            if include_reverse:
                pairs.append(f"{quote}/{base}")
    
    return pairs

# Configuration par défaut appliquée à tous les exchanges
# Peut être surchargée par la configuration spécifique de chaque exchange
DEFAULT_CONFIG = {
    'timeout': int(os.getenv('API_TIMEOUT', '30')) * 1000,  # Timeout en millisecondes (convertir depuis secondes)
    'max_retries': int(os.getenv('API_MAX_RETRIES', '3')),  # Nombre de tentatives en cas d'erreur
    'retry_delay': int(os.getenv('API_RETRY_DELAY', '1')),  # Délai entre tentatives (secondes)
    'enable_rate_limit': True,  # Activer le rate limiting automatique
    'rate_limit_per_second': int(os.getenv('RATE_LIMIT_PER_SECOND', '10')),  # Limite de requêtes par seconde
    'sandbox': os.getenv('DEFAULT_SANDBOX', 'false').lower() == 'true'  # Mode sandbox par défaut
}

# Exchanges activés par défaut
# Peut être surchargé via la variable d'environnement ENABLED_EXCHANGES
# Format dans .env: ENABLED_EXCHANGES=binance,kraken,coinbasepro
ENABLED_EXCHANGES = os.getenv(
    'ENABLED_EXCHANGES', 
    'binance,coinbasepro,kraken,bybit,kucoin'  # Valeur par défaut
).split(',')

# Nettoyer les espaces et enlever les valeurs vides
ENABLED_EXCHANGES = [e.strip() for e in ENABLED_EXCHANGES if e.strip()]

# Configuration spécifique par exchange
# Chaque exchange peut avoir sa propre configuration qui surcharge DEFAULT_CONFIG
# Format: {exchange_id: {config_dict}}
EXCHANGE_CONFIGS = {
    'binance': {
        'api_key': os.getenv('BINANCE_API_KEY'),  # Clé API publique
        'api_secret': os.getenv('BINANCE_API_SECRET'),  # Clé API secrète
        'sandbox': os.getenv('BINANCE_SANDBOX', 'false').lower() == 'true',  # Mode sandbox
        'testnet': os.getenv('BINANCE_TESTNET', 'false').lower() == 'true',  # Mode testnet
        **DEFAULT_CONFIG  # Fusionner avec la config par défaut
    },
    'coinbasepro': {
        'api_key': os.getenv('COINBASE_API_KEY'),
        'api_secret': os.getenv('COINBASE_API_SECRET'),
        'passphrase': os.getenv('COINBASE_PASSPHRASE'),  # Coinbase nécessite un passphrase
        **DEFAULT_CONFIG
    },
    'kraken': {
        'api_key': os.getenv('KRAKEN_API_KEY'),
        'api_secret': os.getenv('KRAKEN_API_SECRET'),
        **DEFAULT_CONFIG
    },
    'bybit': {
        'api_key': os.getenv('BYBIT_API_KEY'),
        'api_secret': os.getenv('BYBIT_API_SECRET'),
        'testnet': os.getenv('BYBIT_TESTNET', 'false').lower() == 'true',
        **DEFAULT_CONFIG
    },
    'kucoin': {
        'api_key': os.getenv('KUCOIN_API_KEY'),
        'api_secret': os.getenv('KUCOIN_API_SECRET'),
        'passphrase': os.getenv('KUCOIN_API_PASSPHRASE'),  # KuCoin nécessite un passphrase
        **DEFAULT_CONFIG
    },
    'okx': {
        'api_key': os.getenv('OKX_API_KEY'),
        'api_secret': os.getenv('OKX_API_SECRET'),
        'passphrase': os.getenv('OKX_API_PASSPHRASE'),  # OKX nécessite un passphrase
        **DEFAULT_CONFIG
    },
    'bitget': {
        'api_key': os.getenv('BITGET_API_KEY'),
        'api_secret': os.getenv('BITGET_API_SECRET'),
        'passphrase': os.getenv('BITGET_API_PASSPHRASE'),  # Bitget nécessite un passphrase
        **DEFAULT_CONFIG
    },
    'gate': {
        'api_key': os.getenv('GATE_API_KEY'),
        'api_secret': os.getenv('GATE_API_SECRET'),
        **DEFAULT_CONFIG
    },
    'huobi': {
        'api_key': os.getenv('HUOBI_API_KEY'),
        'api_secret': os.getenv('HUOBI_API_SECRET'),
        **DEFAULT_CONFIG
    },
    'bingx': {
        'api_key': os.getenv('BINGX_API_KEY'),
        'api_secret': os.getenv('BINGX_API_SECRET'),
        **DEFAULT_CONFIG
    },
    'mexc': {
        'api_key': os.getenv('MEXC_API_KEY'),
        'api_secret': os.getenv('MEXC_API_SECRET'),
        **DEFAULT_CONFIG
    }
}

# Configuration pour les tâches Dispy
# Définit les timeouts et retries pour chaque type de tâche exécutée sur le cluster
DISPY_EXCHANGE_JOBS = {
    'fetch_ticker': {
        'timeout': 30,  # Timeout en secondes pour récupérer un ticker
        'retry': 3  # Nombre de tentatives en cas d'échec
    },
    'fetch_ohlcv': {
        'timeout': 60,  # Timeout plus long car récupère plusieurs bougies
        'retry': 2
    },
    'fetch_orderbook': {
        'timeout': 30,
        'retry': 3
    },
    'fetch_trades': {
        'timeout': 45,
        'retry': 2
    },
    'fetch_balance': {
        'timeout': 30,
        'retry': 3,
        'requires_auth': True  # Nécessite une authentification valide
    }
}

# Symboles prioritaires pour le trading
# Inclut des paires EUR et des paires croisées pour l'arbitrage
DEFAULT_PRIORITY_SYMBOLS = [
    # Paires principales USDT
    'BTC/USDT',   # Bitcoin
    'ETH/USDT',   # Ethereum
    'BNB/USDT',   # Binance Coin
    'SOL/USDT',   # Solana
    'XRP/USDT',   # Ripple
    'ADA/USDT',   # Cardano
    'DOGE/USDT',  # Dogecoin
    'DOT/USDT',   # Polkadot
    'MATIC/USDT', # Polygon
    'LINK/USDT',  # Chainlink
    'AVAX/USDT',  # Avalanche
    'UNI/USDT',   # Uniswap
    'LTC/USDT',   # Litecoin
    'ATOM/USDT',  # Cosmos
    
    # Paires EUR (pour arbitrage EUR)
    'BTC/EUR',    # Bitcoin/Euro
    'ETH/EUR',    # Ethereum/Euro
    'XRP/EUR',    # Ripple/Euro
    'BNB/EUR',    # Binance Coin/Euro
    'SOL/EUR',    # Solana/Euro
    'ADA/EUR',    # Cardano/Euro
    'DOT/EUR',    # Polkadot/Euro
    'MATIC/EUR',  # Polygon/Euro
    'LINK/EUR',   # Chainlink/Euro
    'AVAX/EUR',   # Avalanche/Euro
    
    # Paires croisées (pour arbitrage triangulaire)
    # Note: Les paires croisées directes (BTC/ETH, ETH/XRP, etc.) ne sont pas disponibles
    # sur tous les exchanges (notamment Binance), donc on les retire pour éviter les erreurs
    # L'arbitrage peut se faire via les paires USDT/EUR communes
    'BNB/BTC',    # Binance Coin/Bitcoin (si disponible)
    'BNB/ETH',    # Binance Coin/Ethereum (si disponible)
    'SOL/BTC',    # Solana/Bitcoin (si disponible)
    'SOL/ETH',    # Solana/Ethereum (si disponible)
    'ADA/BTC',    # Cardano/Bitcoin (si disponible)
    'ADA/ETH',    # Cardano/Ethereum (si disponible)
    'DOT/BTC',    # Polkadot/Bitcoin (si disponible)
    'DOT/ETH',    # Polkadot/Ethereum (si disponible)
    'MATIC/ETH',  # Polygon/Ethereum (si disponible)
    'LINK/ETH',   # Chainlink/Ethereum (si disponible)
    'AVAX/ETH',   # Avalanche/Ethereum (si disponible)
    
    # Paires de référence pour arbitrage
    'EUR/USDT',   # Euro/Tether (si disponible)
    'EUR/USDC',   # Euro/USD Coin (si disponible)
]

# Générer automatiquement les paires si demandé via .env
AUTO_GENERATED_SYMBOLS = []
if AUTO_PAIR_ASSETS:
    try:
        # Nettoyer et parser la liste d'assets
        # Supporte les virgules et les points-virgules comme séparateurs
        ASSET_LIST = [asset.strip().upper() for asset in AUTO_PAIR_ASSETS.replace(';', ',').split(',') if asset.strip()]
        if len(ASSET_LIST) >= 2:  # Il faut au moins 2 assets pour créer des paires
            AUTO_GENERATED_SYMBOLS = _generate_pairs_from_assets(ASSET_LIST, include_reverse=AUTO_PAIR_INCLUDE_REVERSE)
            # Log pour debug
            import logging
            logging.debug(f"Génération automatique: {len(AUTO_GENERATED_SYMBOLS)} paires créées depuis AUTO_PAIR_ASSETS={AUTO_PAIR_ASSETS}")
        else:
            import logging
            logging.warning(f"AUTO_PAIR_ASSETS={AUTO_PAIR_ASSETS} contient moins de 2 assets, utilisation de la liste par défaut")
    except Exception as e:
        # En cas d'erreur, on garde la liste par défaut
        import logging
        logging.warning(f"Erreur lors de la génération automatique des paires: {e}. Utilisation de la liste par défaut.")
        AUTO_GENERATED_SYMBOLS = []

# Si génération auto active et qu'on a des paires générées, on l'utilise, sinon on garde la liste par défaut
PRIORITY_SYMBOLS = AUTO_GENERATED_SYMBOLS if AUTO_GENERATED_SYMBOLS else DEFAULT_PRIORITY_SYMBOLS

# Log pour debug (seulement si AUTO_PAIR_ASSETS est défini mais qu'on utilise quand même la liste par défaut)
if AUTO_PAIR_ASSETS and not AUTO_GENERATED_SYMBOLS:
    import logging
    logging.warning(f"AUTO_PAIR_ASSETS={AUTO_PAIR_ASSETS} est défini mais aucune paire n'a été générée. Vérifie le format (ex: 'EUR,BTC,ETH')")

# Timeframes supportés
# Format standard CCXT pour les périodes de bougies
SUPPORTED_TIMEFRAMES = [
    '1m',   # 1 minute
    '3m',   # 3 minutes
    '5m',   # 5 minutes
    '15m',  # 15 minutes
    '30m',  # 30 minutes
    '1h',   # 1 heure
    '2h',   # 2 heures
    '4h',   # 4 heures
    '6h',   # 6 heures
    '8h',   # 8 heures
    '12h',  # 12 heures
    '1d',   # 1 jour
    '3d',   # 3 jours
    '1w'    # 1 semaine
]


def get_exchange_config(exchange_id):
    """
    Récupère la configuration d'un exchange.
    
    Args:
        exchange_id: Identifiant de l'exchange (ex: 'binance')
    
    Returns:
        Dictionnaire de configuration ou None si l'exchange n'existe pas
    """
    # Convertir en minuscules pour la recherche
    return EXCHANGE_CONFIGS.get(exchange_id.lower())


def get_enabled_exchanges():
    """
    Retourne la liste des exchanges activés.
    
    Returns:
        Liste des identifiants d'exchanges activés
    """
    # Retourner une copie pour éviter que la liste originale soit modifiée
    return ENABLED_EXCHANGES.copy()


def is_exchange_enabled(exchange_id):
    """
    Vérifie si un exchange est activé.
    
    Args:
        exchange_id: Identifiant de l'exchange à vérifier
    
    Returns:
        True si l'exchange est activé, False sinon
    """
    # Comparer en minuscules pour éviter les problèmes de casse
    return exchange_id.lower() in [e.lower() for e in ENABLED_EXCHANGES]
