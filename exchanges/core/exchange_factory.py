"""
Factory pour créer des instances d'exchanges
Pattern Factory pour centraliser la création des objets exchange

Ce module utilise le pattern Factory pour créer et configurer des instances d'exchanges.
Il charge automatiquement la configuration depuis les variables d'environnement si nécessaire.
Utilise CCXT pour supporter automatiquement TOUS les exchanges disponibles.
"""

import logging
import ccxt
from .base_exchange import BaseExchange, CCXTExchange
import os

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)

# Cache pour stocker la liste des exchanges disponibles (calculée une fois)
_CCXT_EXCHANGES_CACHE = None


class ExchangeFactory:
    """
    Factory pour créer des instances d'exchanges CCXT.
    
    Cette classe centralise la création des exchanges pour éviter de dupliquer
    le code de configuration. Elle peut charger la config depuis .env automatiquement.
    
    Utilise CCXT directement pour supporter TOUS les exchanges disponibles,
    pas seulement une liste fixe. CCXT supporte plus de 100 exchanges.
    """
    
    @staticmethod
    def get_all_ccxt_exchanges():
        """
        Récupère la liste de TOUS les exchanges disponibles dans CCXT.
        
        Cette méthode parcourt le module CCXT pour trouver tous les exchanges
        disponibles (plus de 100 exchanges supportés).
        
        Returns:
            Liste de tous les identifiants d'exchanges disponibles dans CCXT
        """
        global _CCXT_EXCHANGES_CACHE
        
        # Utiliser le cache si déjà calculé
        if _CCXT_EXCHANGES_CACHE is not None:
            return _CCXT_EXCHANGES_CACHE
        
        exchanges = []
        
        try:
            # Parcourir tous les attributs du module CCXT
            for attr_name in dir(ccxt):
                # Ignorer les attributs privés et les classes de base
                if attr_name.startswith('_'):
                    continue
                
                # Récupérer l'attribut
                attr = getattr(ccxt, attr_name)
                
                # Vérifier si c'est une classe d'exchange
                # Les exchanges CCXT héritent de ccxt.Exchange
                if (isinstance(attr, type) and 
                    issubclass(attr, ccxt.Exchange) and 
                    attr != ccxt.Exchange):
                    # Ajouter l'identifiant de l'exchange
                    exchanges.append(attr_name.lower())
            
            # Trier la liste pour faciliter la recherche
            exchanges.sort()
            
            # Mettre en cache
            _CCXT_EXCHANGES_CACHE = exchanges
            
            logger.info(f"Trouvé {len(exchanges)} exchanges disponibles dans CCXT")
            
        except Exception as e:
            logger.error(f"Erreur lors de la détection des exchanges CCXT: {e}")
            # En cas d'erreur, retourner une liste vide
            exchanges = []
        
        return exchanges
    
    @staticmethod
    def is_exchange_available(exchange_id):
        """
        Vérifie si un exchange est disponible dans CCXT.
        
        Args:
            exchange_id: Identifiant de l'exchange à vérifier
        
        Returns:
            True si l'exchange est disponible, False sinon
        """
        exchange_id = exchange_id.lower()
        available_exchanges = ExchangeFactory.get_all_ccxt_exchanges()
        return exchange_id in available_exchanges
    
    @staticmethod
    def create(exchange_id, config=None):
        """
        Crée une instance d'exchange.
        
        Cette méthode est le point d'entrée principal pour créer un exchange.
        Elle peut charger la configuration depuis .env si aucune n'est fournie.
        Supporte TOUS les exchanges disponibles dans CCXT.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance', 'coinbasepro', 'kraken', etc.)
            config: Configuration optionnelle (dictionnaire). Si None, charge depuis .env
        
        Returns:
            Instance de BaseExchange configurée (mais pas encore initialisée)
        
        Raises:
            ValueError: Si l'exchange n'est pas disponible dans CCXT
        """
        # Normaliser l'identifiant en minuscules
        exchange_id = exchange_id.lower()
        
        # Vérifier si l'exchange existe dans CCXT
        try:
            # Essayer d'accéder à la classe d'exchange dans CCXT
            exchange_class = getattr(ccxt, exchange_id)
            # Vérifier que c'est bien une classe d'exchange
            if not (isinstance(exchange_class, type) and issubclass(exchange_class, ccxt.Exchange)):
                raise ValueError(f"'{exchange_id}' n'est pas une classe d'exchange CCXT valide")
        except AttributeError:
            # L'exchange n'existe pas dans CCXT
            available = ExchangeFactory.get_all_ccxt_exchanges()
            logger.error(f"Exchange '{exchange_id}' non trouvé dans CCXT. "
                        f"Exchanges disponibles: {len(available)}")
            raise ValueError(
                f"Exchange '{exchange_id}' non disponible dans CCXT. "
                f"Utilisez get_all_ccxt_exchanges() pour voir la liste complète."
            )
        
        # Charger la config depuis .env si non fournie
        if config is None:
            config = ExchangeFactory._load_config_from_env(exchange_id)
        
        # Créer l'instance avec CCXTExchange (implémentation concrète)
        exchange = CCXTExchange(exchange_id, config)
        
        return exchange
    
    @staticmethod
    def _load_config_from_env(exchange_id):
        """
        Charge la configuration depuis les variables d'environnement.
        
        Cette méthode lit les variables d'environnement définies dans .env
        et les convertit en dictionnaire de configuration.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
        
        Returns:
            Dictionnaire de configuration avec les clés API, timeouts, etc.
        """
        # Convertir en majuscules pour les noms de variables d'env
        exchange_upper = exchange_id.upper()
        
        # Mapping des noms d'exchanges vers les noms de variables d'env
        # Format: (variable_api_key, variable_api_secret, variable_sandbox, variable_testnet)
        env_mapping = {
            'binance': ('BINANCE_API_KEY', 'BINANCE_API_SECRET', 'BINANCE_SANDBOX', 'BINANCE_TESTNET'),
            'coinbasepro': ('COINBASE_API_KEY', 'COINBASE_API_SECRET', None, None),
            'coinbase': ('COINBASE_API_KEY', 'COINBASE_API_SECRET', None, None),
            'kraken': ('KRAKEN_API_KEY', 'KRAKEN_API_SECRET', None, None),
            'bybit': ('BYBIT_API_KEY', 'BYBIT_API_SECRET', None, 'BYBIT_TESTNET'),
            'kucoin': ('KUCOIN_API_KEY', 'KUCOIN_API_SECRET', None, None),
            'okx': ('OKX_API_KEY', 'OKX_API_SECRET', None, None),
            'okex': ('OKX_API_KEY', 'OKX_API_SECRET', None, None),
            'bitget': ('BITGET_API_KEY', 'BITGET_API_SECRET', None, None),
            'gate': ('GATE_API_KEY', 'GATE_API_SECRET', None, None),
            'huobi': ('HUOBI_API_KEY', 'HUOBI_API_SECRET', None, None),
            'bingx': ('BINGX_API_KEY', 'BINGX_API_SECRET', None, None),
            'mexc': ('MEXC_API_KEY', 'MEXC_API_SECRET', None, None),
        }
        
        # Récupérer les variables d'environnement pour cet exchange
        # Si l'exchange n'est pas dans le mapping, utiliser une convention de nommage par défaut
        env_vars = env_mapping.get(exchange_id, 
                                   (f'{exchange_upper}_API_KEY', 
                                    f'{exchange_upper}_API_SECRET', 
                                    None, None))
        
        # Déballer le tuple
        api_key_var, api_secret_var, sandbox_var, testnet_var = env_vars
        
        # Construire le dictionnaire de configuration
        config = {
            'api_key': os.getenv(api_key_var),  # Clé API publique (peut être None)
            'api_secret': os.getenv(api_secret_var),  # Clé API secrète (peut être None)
            # Timeout en millisecondes (convertir depuis secondes dans .env)
            'timeout': int(os.getenv('API_TIMEOUT', '30')) * 1000,
            'max_retries': int(os.getenv('API_MAX_RETRIES', '3')),  # Nombre de tentatives
            'retry_delay': int(os.getenv('API_RETRY_DELAY', '1')),  # Délai entre tentatives (secondes)
        }
        
        # Gestion du sandbox/testnet
        # Le sandbox permet de tester sans utiliser de vraies clés API
        if sandbox_var:
            # Utiliser la variable spécifique à l'exchange
            config['sandbox'] = os.getenv(sandbox_var, 'false').lower() == 'true'
        else:
            # Utiliser la variable globale par défaut
            config['sandbox'] = os.getenv('DEFAULT_SANDBOX', 'false').lower() == 'true'
        
        # Gestion du testnet (pour certains exchanges comme Bybit)
        if testnet_var:
            config['testnet'] = os.getenv(testnet_var, 'false').lower() == 'true'
        
        # Gestion du passphrase pour certains exchanges
        # Certains exchanges (Coinbase, KuCoin, OKX, etc.) nécessitent un passphrase
        if exchange_id in ['coinbasepro', 'kucoin', 'okx', 'okex', 'bitget']:
            # Générer le nom de la variable passphrase
            passphrase_var = f'{exchange_upper}_API_PASSPHRASE'
            # Coinbase utilise un nom de variable différent
            if exchange_id in ['coinbasepro', 'coinbase']:
                passphrase_var = 'COINBASE_PASSPHRASE'
            # Lire le passphrase depuis l'environnement
            config['passphrase'] = os.getenv(passphrase_var)
        
        return config
    
    @staticmethod
    def create_multiple(exchange_ids, configs=None):
        """
        Crée plusieurs instances d'exchanges en une fois.
        
        Utile quand on veut gérer plusieurs exchanges simultanément.
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges (ex: ['binance', 'kraken'])
            configs: Dictionnaire optionnel {exchange_id: config} pour configurer chaque exchange
        
        Returns:
            Dictionnaire {exchange_id: BaseExchange} avec toutes les instances créées
        """
        exchanges = {}
        
        # Créer chaque exchange un par un
        for exchange_id in exchange_ids:
            # Récupérer la config spécifique si fournie, sinon None (chargera depuis .env)
            config = configs.get(exchange_id) if configs else None
            try:
                # Créer l'instance
                exchanges[exchange_id] = ExchangeFactory.create(exchange_id, config)
            except Exception as e:
                # Logger l'erreur mais continuer avec les autres exchanges
                logger.error(f"Impossible de créer l'exchange {exchange_id}: {e}")
        
        return exchanges
    
    @staticmethod
    def get_supported_exchanges():
        """
        Retourne la liste de TOUS les exchanges supportés par CCXT.
        
        Cette méthode retourne tous les exchanges disponibles dans CCXT
        (plus de 100 exchanges). C'est équivalent à get_all_ccxt_exchanges().
        
        Returns:
            Liste de tous les identifiants d'exchanges supportés par CCXT
        """
        # Retourner tous les exchanges disponibles dans CCXT
        return ExchangeFactory.get_all_ccxt_exchanges()
