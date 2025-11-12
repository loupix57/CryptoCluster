"""
Interface de base pour les exchanges CCXT
Pattern Strategy pour abstraire les opérations communes

Ce module définit l'interface commune que tous les exchanges doivent implémenter.
Utilise le pattern Strategy pour permettre d'interchanger facilement différents types d'exchanges.
"""

from abc import ABC, abstractmethod
import ccxt
import logging

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)


class BaseExchange(ABC):
    """
    Classe abstraite définissant l'interface commune pour tous les exchanges.
    
    Cette classe sert de contrat que tous les exchanges doivent respecter.
    Elle définit les méthodes que chaque exchange doit implémenter pour être compatible.
    """
    
    def __init__(self, exchange_id, config):
        """
        Initialise un exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance', 'coinbase')
            config: Configuration avec clés API, sandbox, etc. (dictionnaire)
        """
        # Stocker l'identifiant de l'exchange
        self.exchange_id = exchange_id
        # Stocker la configuration (clés API, timeouts, etc.)
        self.config = config
        # Instance CCXT (sera créée lors de l'initialisation)
        self.exchange = None
        # Flag pour savoir si l'exchange est initialisé
        self._initialized = False
        
    def initialize(self):
        """
        Initialise la connexion à l'exchange.
        
        Cette méthode charge les marchés disponibles et prépare l'exchange pour être utilisé.
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        try:
            # Préparer la config pour CCXT (convertir notre format vers le format CCXT)
            ccxt_config = self._prepare_config()
            
            # Récupérer la classe d'exchange depuis CCXT (ex: ccxt.binance)
            exchange_class = getattr(ccxt, self.exchange_id)
            # Créer une instance de l'exchange avec la config
            self.exchange = exchange_class(ccxt_config)
            
            # Charger les marchés disponibles (nécessaire avant toute opération)
            # Cela télécharge la liste des paires de trading disponibles
            self.exchange.load_markets()
            
            # Marquer comme initialisé si tout s'est bien passé
            self._initialized = True
            logger.info(f"Exchange {self.exchange_id} initialisé avec succès")
            return True
            
        except Exception as e:
            # En cas d'erreur, logger et retourner False
            logger.error(f"Erreur lors de l'initialisation de {self.exchange_id}: {e}")
            self._initialized = False
            return False
    
    def _prepare_config(self):
        """
        Prépare la configuration pour CCXT.
        
        Convertit notre format de configuration vers le format attendu par CCXT.
        Gère aussi les options spécifiques à certains exchanges (passphrase, testnet, etc.)
        
        Returns:
            Dictionnaire de configuration pour CCXT
        """
        # Configuration de base pour CCXT
        config = {
            'apiKey': self.config.get('api_key'),  # Clé API publique
            'secret': self.config.get('api_secret'),  # Clé API secrète
            'enableRateLimit': True,  # Activer le rate limiting automatique
            'timeout': self.config.get('timeout', 30000),  # Timeout en millisecondes
            'options': {}  # Options supplémentaires spécifiques à l'exchange
        }
        
        # Gestion du sandbox/testnet selon l'exchange
        # Le sandbox permet de tester sans utiliser de vraies clés API
        if self.config.get('sandbox', False):
            config['sandbox'] = True
        
        # Options spécifiques par exchange
        # Certains exchanges nécessitent un passphrase en plus de la clé API
        if self.exchange_id == 'coinbasepro':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id in ['okx', 'okex']:
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'kucoin':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bitget':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bybit':
            # Bybit utilise une option spéciale pour le testnet
            if self.config.get('testnet', False):
                config['options']['defaultType'] = 'test'
        
        return config
    
    @property
    def is_initialized(self):
        """
        Vérifie si l'exchange est initialisé.
        
        Returns:
            True si l'exchange est prêt à être utilisé, False sinon
        """
        return self._initialized and self.exchange is not None
    
    @abstractmethod
    def fetch_ticker(self, symbol):
        """
        Récupère le ticker d'un symbole (prix actuel, volume, etc.).
        
        Args:
            symbol: Symbole de trading (ex: 'BTC/USDT')
        
        Returns:
            Dictionnaire avec les informations du ticker
        """
        pass
    
    @abstractmethod
    def fetch_ohlcv(self, symbol, timeframe='1m', limit=100):
        """
        Récupère les données OHLCV (bougies/candles).
        
        OHLCV = Open, High, Low, Close, Volume
        
        Args:
            symbol: Symbole de trading (ex: 'BTC/USDT')
            timeframe: Période (ex: '1m', '5m', '1h', '1d')
            limit: Nombre de bougies à récupérer
        
        Returns:
            Liste de listes [timestamp, open, high, low, close, volume]
        """
        pass
    
    @abstractmethod
    def fetch_orderbook(self, symbol, limit=20):
        """
        Récupère le carnet d'ordres (order book).
        
        Le carnet d'ordres contient les ordres d'achat (bids) et de vente (asks).
        
        Args:
            symbol: Symbole de trading (ex: 'BTC/USDT')
            limit: Nombre d'ordres à récupérer de chaque côté
        
        Returns:
            Dictionnaire avec 'bids' (achats) et 'asks' (ventes)
        """
        pass
    
    @abstractmethod
    def fetch_trades(self, symbol, limit=50):
        """
        Récupère les trades récents.
        
        Args:
            symbol: Symbole de trading (ex: 'BTC/USDT')
            limit: Nombre de trades à récupérer
        
        Returns:
            Liste de dictionnaires avec les informations des trades
        """
        pass
    
    def fetch_balance(self):
        """
        Récupère le solde du compte.
        
        ATTENTION: Nécessite une authentification avec des clés API valides.
        Cette méthode nécessite des permissions de lecture sur le compte.
        
        Returns:
            Dictionnaire avec les soldes de chaque crypto-monnaie
        """
        # Vérifier que l'exchange est initialisé avant d'utiliser
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            # Appeler l'API pour récupérer le solde
            return self.exchange.fetch_balance()
        except Exception as e:
            # Logger l'erreur et la propager
            logger.error(f"Erreur lors de la récupération du solde pour {self.exchange_id}: {e}")
            raise
    
    def get_markets(self):
        """
        Récupère tous les marchés disponibles.
        
        Un marché = une paire de trading (ex: BTC/USDT).
        Retourne toutes les informations sur les marchés (frais, limites, etc.)
        
        Returns:
            Dictionnaire avec tous les marchés disponibles
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        # Retourner les marchés chargés lors de l'initialisation
        return self.exchange.markets
    
    def get_symbols(self):
        """
        Récupère la liste des symboles disponibles.
        
        Returns:
            Liste des symboles (ex: ['BTC/USDT', 'ETH/USDT', ...])
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        # Retourner la liste des symboles chargés
        return self.exchange.symbols
    
    def close(self):
        """
        Ferme la connexion à l'exchange.
        
        Nettoie les ressources et ferme les connexions réseau si nécessaire.
        À appeler quand on n'a plus besoin de l'exchange.
        """
        # Si l'exchange a une méthode close(), l'appeler
        if self.exchange and hasattr(self.exchange, 'close'):
            try:
                self.exchange.close()
            except:
                # Ignorer les erreurs lors de la fermeture
                pass
        # Marquer comme non initialisé
        self._initialized = False


class CCXTExchange(BaseExchange):
    """
    Implémentation concrète utilisant directement CCXT.
    
    Cette classe implémente toutes les méthodes abstraites de BaseExchange
    en utilisant directement les méthodes de CCXT.
    """
    
    def fetch_ticker(self, symbol):
        """
        Récupère le ticker d'un symbole via CCXT.
        
        Le ticker contient: prix actuel, volume, variation 24h, etc.
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            # Utiliser directement la méthode CCXT
            return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            # Logger l'erreur et la propager
            logger.error(f"Erreur fetch_ticker pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_ohlcv(self, symbol, timeframe='1m', limit=100):
        """
        Récupère les données OHLCV (bougies) via CCXT.
        
        Chaque bougie contient: [timestamp, open, high, low, close, volume]
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            # Appeler CCXT pour récupérer les bougies
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_ohlcv pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_orderbook(self, symbol, limit=20):
        """
        Récupère le carnet d'ordres via CCXT.
        
        Le carnet d'ordres montre les ordres d'achat et de vente en attente.
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            # Utiliser fetch_order_book de CCXT (note: underscore dans le nom)
            return self.exchange.fetch_order_book(symbol, limit)
        except Exception as e:
            logger.error(f"Erreur fetch_orderbook pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_trades(self, symbol, limit=50):
        """
        Récupère les trades récents via CCXT.
        
        Les trades sont les transactions qui viennent de se réaliser.
        Utile pour analyser l'activité récente du marché.
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            # Récupérer les derniers trades
            return self.exchange.fetch_trades(symbol, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_trades pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def create_order(self, symbol, side, order_type, amount, price=None, params=None):
        """
        Crée un ordre d'achat ou de vente.
        
        ATTENTION: Cette méthode nécessite des clés API avec permissions de trading.
        Utilisez le mode sandbox pour tester sans risquer de l'argent réel.
        
        Args:
            symbol: Symbole de trading (ex: 'BTC/USDT')
            side: 'buy' pour acheter, 'sell' pour vendre
            order_type: Type d'ordre ('market', 'limit', 'stop', etc.)
            amount: Quantité à acheter/vendre
            price: Prix pour les ordres limit (optionnel pour market orders)
            params: Paramètres supplémentaires spécifiques à l'exchange
        
        Returns:
            Dictionnaire avec les informations de l'ordre créé
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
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
            
            # Créer l'ordre via CCXT
            order = self.exchange.create_order(**order_params)
            
            logger.info(f"Ordre créé sur {self.exchange_id}: {side} {amount} {symbol} @ {price if price else 'market'}")
            return order
            
        except Exception as e:
            logger.error(f"Erreur create_order pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def cancel_order(self, order_id, symbol):
        """
        Annule un ordre existant.
        
        Args:
            order_id: Identifiant de l'ordre à annuler
            symbol: Symbole de trading (ex: 'BTC/USDT')
        
        Returns:
            Dictionnaire avec les informations de l'ordre annulé
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            # Annuler l'ordre via CCXT
            result = self.exchange.cancel_order(order_id, symbol)
            logger.info(f"Ordre {order_id} annulé sur {self.exchange_id}/{symbol}")
            return result
            
        except Exception as e:
            logger.error(f"Erreur cancel_order pour {self.exchange_id}/{symbol}/{order_id}: {e}")
            raise
    
    def fetch_order(self, order_id, symbol):
        """
        Récupère les informations d'un ordre spécifique.
        
        Args:
            order_id: Identifiant de l'ordre
            symbol: Symbole de trading (ex: 'BTC/USDT')
        
        Returns:
            Dictionnaire avec les informations de l'ordre
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_order(order_id, symbol)
        except Exception as e:
            logger.error(f"Erreur fetch_order pour {self.exchange_id}/{symbol}/{order_id}: {e}")
            raise
    
    def fetch_open_orders(self, symbol=None):
        """
        Récupère tous les ordres ouverts.
        
        Args:
            symbol: Symbole de trading (optionnel, si None récupère tous les ordres)
        
        Returns:
            Liste de dictionnaires avec les informations des ordres ouverts
        """
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            if symbol:
                return self.exchange.fetch_open_orders(symbol)
            else:
                return self.exchange.fetch_open_orders()
        except Exception as e:
            logger.error(f"Erreur fetch_open_orders pour {self.exchange_id}: {e}")
            raise

