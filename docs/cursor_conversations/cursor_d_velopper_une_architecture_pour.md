# Développer une architecture pour CCXT
_Exported on 11/3/2025 at 01:07:32 GMT+1 from Cursor (2.0.43)_

---

**User**

copie touts les exchanges, api, connections,onfig de https://github.com/ccxt/ccxt .

développe tout une architecture, peut-être un design pattern.

pour les clefs api, fait un doc type env.

Le but de ce projet étant d'utiliser dispy cluster de raspberry.

Beaucoup de config sont déjà présentes.



---

**Cursor**

Exploration de la structure existante pour comprendre l'état du projet, puis intégration de CCXT avec une architecture adaptée à dispy cluster.


Création d'une architecture CCXT pour le cluster dispy. Planification des tâches, puis implémentation.


Création de l'architecture CCXT intégrée au cluster dispy.


```python
"""
Module d'intégration CCXT pour DispyCluster
Gestion centralisée des exchanges de cryptomonnaies
"""

from .exchange_manager import ExchangeManager
from .exchange_factory import ExchangeFactory
from .base_exchange import BaseExchange

__all__ = ['ExchangeManager', 'ExchangeFactory', 'BaseExchange']

```

```python
"""
Interface de base pour les exchanges CCXT
Pattern Strategy pour abstraire les opérations communes
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import ccxt
import logging

logger = logging.getLogger(__name__)


class BaseExchange(ABC):
    """Classe abstraite définissant l'interface commune pour tous les exchanges."""
    
    def __init__(self, exchange_id: str, config: Dict[str, Any]):
        """
        Initialise un exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance', 'coinbase')
            config: Configuration avec clés API, sandbox, etc.
        """
        self.exchange_id = exchange_id
        self.config = config
        self.exchange: Optional[ccxt.Exchange] = None
        self._initialized = False
        
    def initialize(self) -> bool:
        """
        Initialise la connexion à l'exchange.
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        try:
            # Préparer la config pour CCXT
            ccxt_config = self._prepare_config()
            
            # Instancier l'exchange
            exchange_class = getattr(ccxt, self.exchange_id)
            self.exchange = exchange_class(ccxt_config)
            
            # Charger les marchés
            self.exchange.load_markets()
            
            self._initialized = True
            logger.info(f"Exchange {self.exchange_id} initialisé avec succès")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation de {self.exchange_id}: {e}")
            self._initialized = False
            return False
    
    def _prepare_config(self) -> Dict[str, Any]:
        """Prépare la configuration pour CCXT."""
        config = {
            'apiKey': self.config.get('api_key'),
            'secret': self.config.get('api_secret'),
            'enableRateLimit': True,
            'timeout': self.config.get('timeout', 30000),
            'options': {}
        }
        
        # Gestion du sandbox/testnet selon l'exchange
        if self.config.get('sandbox', False):
            config['sandbox'] = True
        
        # Options spécifiques par exchange
        if self.exchange_id == 'coinbasepro':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id in ['okx', 'okex']:
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'kucoin':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bitget':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bybit':
            if self.config.get('testnet', False):
                config['options']['defaultType'] = 'test'
        
        return config
    
    @property
    def is_initialized(self) -> bool:
        """Vérifie si l'exchange est initialisé."""
        return self._initialized and self.exchange is not None
    
    @abstractmethod
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        pass
    
    @abstractmethod
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV (bougies)."""
        pass
    
    @abstractmethod
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        pass
    
    @abstractmethod
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        pass
    
    def fetch_balance(self) -> Dict[str, Any]:
        """Récupère le solde du compte (nécessite authentification)."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_balance()
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du solde pour {self.exchange_id}: {e}")
            raise
    
    def get_markets(self) -> Dict[str, Any]:
        """Récupère tous les marchés disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.markets
    
    def get_symbols(self) -> List[str]:
        """Récupère la liste des symboles disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.symbols
    
    def close(self):
        """Ferme la connexion à l'exchange."""
        if self.exchange and hasattr(self.exchange, 'close'):
            try:
                self.exchange.close()
            except:
                pass
        self._initialized = False


class CCXTExchange(BaseExchange):
    """Implémentation concrète utilisant directement CCXT."""
    
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            logger.error(f"Erreur fetch_ticker pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_ohlcv pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_order_book(symbol, limit)
        except Exception as e:
            logger.error(f"Erreur fetch_orderbook pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_trades(symbol, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_trades pour {self.exchange_id}/{symbol}: {e}")
            raise

```

```python
"""
Factory pour créer des instances d'exchanges
Pattern Factory pour centraliser la création des objets exchange
"""

from typing import Dict, Optional, Any
import logging
from .base_exchange import BaseExchange, CCXTExchange
import os

logger = logging.getLogger(__name__)


class ExchangeFactory:
    """Factory pour créer des instances d'exchanges CCXT."""
    
    # Liste des exchanges supportés (les plus populaires)
    SUPPORTED_EXCHANGES = [
        'binance', 'coinbasepro', 'kraken', 'bybit', 'kucoin',
        'okx', 'okex', 'bitget', 'gate', 'huobi', 'bingx', 'mexc',
        'bitfinex', 'bitstamp', 'gemini', 'ftx', 'crypto.com'
    ]
    
    @staticmethod
    def create(exchange_id: str, config: Optional[Dict[str, Any]] = None) -> BaseExchange:
        """
        Crée une instance d'exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            config: Configuration optionnelle. Si None, charge depuis .env
            
        Returns:
            Instance de BaseExchange configurée
        """
        exchange_id = exchange_id.lower()
        
        if exchange_id not in ExchangeFactory.SUPPORTED_EXCHANGES:
            logger.warning(f"Exchange {exchange_id} non supporté officiellement, tentative quand même...")
        
        # Charger la config depuis .env si non fournie
        if config is None:
            config = ExchangeFactory._load_config_from_env(exchange_id)
        
        # Créer l'instance
        exchange = CCXTExchange(exchange_id, config)
        
        return exchange
    
    @staticmethod
    def _load_config_from_env(exchange_id: str) -> Dict[str, Any]:
        """
        Charge la configuration depuis les variables d'environnement.
        
        Args:
            exchange_id: Identifiant de l'exchange
            
        Returns:
            Dictionnaire de configuration
        """
        exchange_upper = exchange_id.upper()
        
        # Mapping des noms d'exchanges vers les noms de variables d'env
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
        
        # Récupérer les variables d'environnement
        env_vars = env_mapping.get(exchange_id, 
                                   (f'{exchange_upper}_API_KEY', 
                                    f'{exchange_upper}_API_SECRET', 
                                    None, None))
        
        api_key_var, api_secret_var, sandbox_var, testnet_var = env_vars
        
        config = {
            'api_key': os.getenv(api_key_var),
            'api_secret': os.getenv(api_secret_var),
            'timeout': int(os.getenv('API_TIMEOUT', '30')) * 1000,  # Convertir en ms
            'max_retries': int(os.getenv('API_MAX_RETRIES', '3')),
            'retry_delay': int(os.getenv('API_RETRY_DELAY', '1')),
        }
        
        # Gestion du sandbox/testnet
        if sandbox_var:
            config['sandbox'] = os.getenv(sandbox_var, 'false').lower() == 'true'
        else:
            config['sandbox'] = os.getenv('DEFAULT_SANDBOX', 'false').lower() == 'true'
        
        if testnet_var:
            config['testnet'] = os.getenv(testnet_var, 'false').lower() == 'true'
        
        # Gestion du passphrase pour certains exchanges
        if exchange_id in ['coinbasepro', 'kucoin', 'okx', 'okex', 'bitget']:
            passphrase_var = f'{exchange_upper}_API_PASSPHRASE'
            if exchange_id in ['coinbasepro', 'coinbase']:
                passphrase_var = 'COINBASE_PASSPHRASE'
            config['passphrase'] = os.getenv(passphrase_var)
        
        return config
    
    @staticmethod
    def create_multiple(exchange_ids: list[str], configs: Optional[Dict[str, Dict]] = None) -> Dict[str, BaseExchange]:
        """
        Crée plusieurs instances d'exchanges.
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges
            configs: Dictionnaire {exchange_id: config} optionnel
            
        Returns:
            Dictionnaire {exchange_id: BaseExchange}
        """
        exchanges = {}
        
        for exchange_id in exchange_ids:
            config = configs.get(exchange_id) if configs else None
            try:
                exchanges[exchange_id] = ExchangeFactory.create(exchange_id, config)
            except Exception as e:
                logger.error(f"Impossible de créer l'exchange {exchange_id}: {e}")
        
        return exchanges
    
    @staticmethod
    def get_supported_exchanges() -> list[str]:
        """Retourne la liste des exchanges supportés."""
        return ExchangeFactory.SUPPORTED_EXCHANGES.copy()

```

```python
"""
Gestionnaire centralisé des exchanges
Pattern Singleton pour une instance unique partagée
"""

from typing import Dict, Optional, List, Any
import logging
from .exchange_factory import ExchangeFactory
from .base_exchange import BaseExchange

logger = logging.getLogger(__name__)


class ExchangeManager:
    """Gestionnaire centralisé pour les exchanges CCXT."""
    
    _instance: Optional['ExchangeManager'] = None
    _initialized = False
    
    def __new__(cls):
        """Pattern Singleton."""
        if cls._instance is None:
            cls._instance = super(ExchangeManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialise le gestionnaire."""
        if not ExchangeManager._initialized:
            self.exchanges: Dict[str, BaseExchange] = {}
            self._active_exchanges: List[str] = []
            ExchangeManager._initialized = True
            logger.info("ExchangeManager initialisé")
    
    def register_exchange(self, exchange_id: str, config: Optional[Dict[str, Any]] = None, 
                         auto_init: bool = True) -> BaseExchange:
        """
        Enregistre un nouvel exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange
            config: Configuration optionnelle
            auto_init: Si True, initialise automatiquement l'exchange
            
        Returns:
            Instance de l'exchange
        """
        if exchange_id in self.exchanges:
            logger.warning(f"Exchange {exchange_id} déjà enregistré, réutilisation de l'instance")
            return self.exchanges[exchange_id]
        
        exchange = ExchangeFactory.create(exchange_id, config)
        self.exchanges[exchange_id] = exchange
        
        if auto_init:
            if exchange.initialize():
                self._active_exchanges.append(exchange_id)
                logger.info(f"Exchange {exchange_id} enregistré et initialisé")
            else:
                logger.warning(f"Exchange {exchange_id} enregistré mais échec de l'initialisation")
        
        return exchange
    
    def register_multiple(self, exchange_ids: List[str], 
                         configs: Optional[Dict[str, Dict]] = None,
                         auto_init: bool = True) -> Dict[str, BaseExchange]:
        """
        Enregistre plusieurs exchanges.
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges
            configs: Dictionnaire {exchange_id: config} optionnel
            auto_init: Si True, initialise automatiquement les exchanges
            
        Returns:
            Dictionnaire des exchanges enregistrés
        """
        registered = {}
        
        for exchange_id in exchange_ids:
            try:
                config = configs.get(exchange_id) if configs else None
                exchange = self.register_exchange(exchange_id, config, auto_init)
                registered[exchange_id] = exchange
            except Exception as e:
                logger.error(f"Erreur lors de l'enregistrement de {exchange_id}: {e}")
        
        return registered
    
    def get_exchange(self, exchange_id: str) -> Optional[BaseExchange]:
        """
        Récupère un exchange enregistré.
        
        Args:
            exchange_id: Identifiant de l'exchange
            
        Returns:
            Instance de l'exchange ou None si non trouvé
        """
        return self.exchanges.get(exchange_id)
    
    def get_active_exchanges(self) -> List[str]:
        """Retourne la liste des exchanges actifs (initialisés avec succès)."""
        return self._active_exchanges.copy()
    
    def initialize_exchange(self, exchange_id: str) -> bool:
        """
        Initialise un exchange enregistré.
        
        Args:
            exchange_id: Identifiant de l'exchange
            
        Returns:
            True si l'initialisation réussit
        """
        exchange = self.get_exchange(exchange_id)
        if exchange is None:
            logger.error(f"Exchange {exchange_id} non trouvé")
            return False
        
        if exchange.is_initialized:
            logger.info(f"Exchange {exchange_id} déjà initialisé")
            return True
        
        if exchange.initialize():
            if exchange_id not in self._active_exchanges:
                self._active_exchanges.append(exchange_id)
            logger.info(f"Exchange {exchange_id} initialisé avec succès")
            return True
        else:
            logger.error(f"Échec de l'initialisation de {exchange_id}")
            return False
    
    def close_exchange(self, exchange_id: str):
        """Ferme la connexion d'un exchange."""
        exchange = self.get_exchange(exchange_id)
        if exchange:
            exchange.close()
            if exchange_id in self._active_exchanges:
                self._active_exchanges.remove(exchange_id)
            logger.info(f"Exchange {exchange_id} fermé")
    
    def close_all(self):
        """Ferme toutes les connexions."""
        for exchange_id in list(self.exchanges.keys()):
            self.close_exchange(exchange_id)
        logger.info("Tous les exchanges fermés")
    
    def list_exchanges(self) -> List[str]:
        """Retourne la liste de tous les exchanges enregistrés."""
        return list(self.exchanges.keys())
    
    def is_available(self, exchange_id: str) -> bool:
        """Vérifie si un exchange est disponible et initialisé."""
        exchange = self.get_exchange(exchange_id)
        return exchange is not None and exchange.is_initialized

```

```python
"""
Configuration centralisée des exchanges pour DispyCluster
"""

from typing import Dict, List, Optional
import os
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Configuration par défaut
DEFAULT_CONFIG = {
    'timeout': int(os.getenv('API_TIMEOUT', '30')) * 1000,  # ms
    'max_retries': int(os.getenv('API_MAX_RETRIES', '3')),
    'retry_delay': int(os.getenv('API_RETRY_DELAY', '1')),
    'enable_rate_limit': True,
    'rate_limit_per_second': int(os.getenv('RATE_LIMIT_PER_SECOND', '10')),
    'sandbox': os.getenv('DEFAULT_SANDBOX', 'false').lower() == 'true'
}

# Exchanges activés par défaut (peut être surchargé)
ENABLED_EXCHANGES = os.getenv(
    'ENABLED_EXCHANGES', 
    'binance,coinbasepro,kraken,bybit,kucoin'
).split(',')

ENABLED_EXCHANGES = [e.strip() for e in ENABLED_EXCHANGES if e.strip()]

# Configuration spécifique par exchange
EXCHANGE_CONFIGS: Dict[str, Dict] = {
    'binance': {
        'api_key': os.getenv('BINANCE_API_KEY'),
        'api_secret': os.getenv('BINANCE_API_SECRET'),
        'sandbox': os.getenv('BINANCE_SANDBOX', 'false').lower() == 'true',
        'testnet': os.getenv('BINANCE_TESTNET', 'false').lower() == 'true',
        **DEFAULT_CONFIG
    },
    'coinbasepro': {
        'api_key': os.getenv('COINBASE_API_KEY'),
        'api_secret': os.getenv('COINBASE_API_SECRET'),
        'passphrase': os.getenv('COINBASE_PASSPHRASE'),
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
        'passphrase': os.getenv('KUCOIN_API_PASSPHRASE'),
        **DEFAULT_CONFIG
    },
    'okx': {
        'api_key': os.getenv('OKX_API_KEY'),
        'api_secret': os.getenv('OKX_API_SECRET'),
        'passphrase': os.getenv('OKX_API_PASSPHRASE'),
        **DEFAULT_CONFIG
    },
    'bitget': {
        'api_key': os.getenv('BITGET_API_KEY'),
        'api_secret': os.getenv('BITGET_API_SECRET'),
        'passphrase': os.getenv('BITGET_API_PASSPHRASE'),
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

# Configuration pour les tâches dispy
DISPY_EXCHANGE_JOBS = {
    'fetch_ticker': {
        'timeout': 30,
        'retry': 3
    },
    'fetch_ohlcv': {
        'timeout': 60,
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
        'requires_auth': True
    }
}

# Symboles prioritaires pour le trading
PRIORITY_SYMBOLS = [
    'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT',
    'XRP/USDT', 'ADA/USDT', 'DOGE/USDT', 'DOT/USDT'
]

# Timeframes supportés
SUPPORTED_TIMEFRAMES = ['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '8h', '12h', '1d', '3d', '1w']

def get_exchange_config(exchange_id: str) -> Optional[Dict]:
    """Récupère la configuration d'un exchange."""
    return EXCHANGE_CONFIGS.get(exchange_id.lower())

def get_enabled_exchanges() -> List[str]:
    """Retourne la liste des exchanges activés."""
    return ENABLED_EXCHANGES.copy()

def is_exchange_enabled(exchange_id: str) -> bool:
    """Vérifie si un exchange est activé."""
    return exchange_id.lower() in [e.lower() for e in ENABLED_EXCHANGES]

```

Création des workers dispy et du client :


```python
"""
Workers Dispy pour distribuer les tâches d'exchanges
Fonctions exécutables sur les nœuds du cluster Raspberry Pi
"""

from typing import Dict, List, Any, Optional
import logging
import ccxt

logger = logging.getLogger(__name__)


def fetch_ticker_worker(exchange_id: str, symbol: str, config: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Worker pour récupérer un ticker depuis un exchange.
    
    Args:
        exchange_id: Identifiant de l'exchange (ex: 'binance')
        symbol: Symbole à récupérer (ex: 'BTC/USDT')
        config: Configuration optionnelle pour l'exchange
        
    Returns:
        Dictionnaire avec les données du ticker ou erreur
    """
    exchange = None
    try:
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        # Charger les marchés
        exchange.load_markets()
        
        # Récupérer le ticker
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
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_ohlcv_worker(exchange_id: str, symbol: str, timeframe: str = '1m', 
                      limit: int = 100, config: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Worker pour récupérer des données OHLCV (bougies).
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        timeframe: Période (ex: '1m', '5m', '1h', '1d')
        limit: Nombre de bougies à récupérer
        config: Configuration optionnelle
        
    Returns:
        Dictionnaire avec les données OHLCV ou erreur
    """
    exchange = None
    try:
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        exchange.load_markets()
        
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
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_orderbook_worker(exchange_id: str, symbol: str, limit: int = 20,
                          config: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Worker pour récupérer le carnet d'ordres.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        limit: Nombre d'ordres (côté ask et bid)
        config: Configuration optionnelle
        
    Returns:
        Dictionnaire avec le carnet d'ordres ou erreur
    """
    exchange = None
    try:
        exchange_class = getattr(ccxt, exchange_id.lower())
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
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_trades_worker(exchange_id: str, symbol: str, limit: int = 50,
                       config: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Worker pour récupérer les trades récents.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer
        limit: Nombre de trades à récupérer
        config: Configuration optionnelle
        
    Returns:
        Dictionnaire avec les trades ou erreur
    """
    exchange = None
    try:
        exchange_class = getattr(ccxt, exchange_id.lower())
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
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def fetch_multiple_tickers_worker(exchange_id: str, symbols: List[str],
                                  config: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Worker pour récupérer plusieurs tickers en une fois.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbols: Liste des symboles à récupérer
        config: Configuration optionnelle
        
    Returns:
        Dictionnaire avec tous les tickers ou erreurs
    """
    exchange = None
    results = {}
    
    try:
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config(exchange_id, config)
        exchange = exchange_class(exchange_config)
        
        exchange.load_markets()
        
        for symbol in symbols:
            try:
                ticker = exchange.fetch_ticker(symbol)
                results[symbol] = {
                    'success': True,
                    'data': ticker
                }
            except Exception as e:
                results[symbol] = {
                    'success': False,
                    'error': str(e)
                }
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'results': results
        }
        
    except Exception as e:
        logger.error(f"Erreur dans fetch_multiple_tickers_worker pour {exchange_id}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'error': str(e)
        }
    finally:
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def _prepare_config(exchange_id: str, config: Optional[Dict] = None) -> Dict[str, Any]:
    """Prépare la configuration pour CCXT."""
    if config is None:
        config = {}
    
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

```

```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi
"""

import dispy
import logging
from typing import Dict, List, Optional, Any, Callable
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """Client pour distribuer les tâches d'exchanges sur le cluster Dispy."""
    
    def __init__(self, cluster_nodes: Optional[List[str]] = None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (None = utiliser la config par défaut)
        """
        self.cluster_nodes = cluster_nodes
        self.cluster: Optional[dispy.JobCluster] = None
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes: Optional[List[str]] = None):
        """
        Démarre le cluster Dispy.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster avec plusieurs workers
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),
                nodes=nodes,
                ip_addr=LOCAL_IP,
                reentrant=True,
                loglevel=logging.WARNING
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """Arrête le cluster Dispy."""
        if self.cluster:
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func: Callable, *args, timeout: int = 30) -> dispy.DispyJob:
        """
        Soumet un job au cluster.
        
        Args:
            worker_func: Fonction worker à exécuter
            *args: Arguments pour la fonction worker
            timeout: Timeout en secondes
            
        Returns:
            Job Dispy
        """
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        job = self.cluster.submit(*args, dep=[worker_func])
        job.timeout = timeout
        return job
    
    def fetch_ticker(self, exchange_id: str, symbol: str, 
                    config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère un ticker via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du ticker
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id: str, symbol: str, timeframe: str = '1m',
                   limit: int = 100, config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère des données OHLCV via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h')
            limit: Nombre de bougies
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat OHLCV
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id: str, symbol: str, limit: int = 20,
                       config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du carnet d'ordres
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id: str, symbol: str, limit: int = 50,
                    config: Optional[Dict] = None, timeout: int = 45) -> Dict[str, Any]:
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat des trades
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id: str, symbols: List[str],
                              config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat avec tous les tickers
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Retourne le statut du cluster."""
        if self.cluster is None:
            return {'status': 'not_started'}
        
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()

```

```pip-requirements
# Dépendances pour CryptoCluster avec CCXT et Dispy

# CCXT - Bibliothèque pour les exchanges de cryptomonnaies
ccxt>=4.0.0

# Dispy - Distribution de calcul sur cluster
dispy>=4.15.0

# Variables d'environnement
python-dotenv>=1.0.0

# Redis et RedisTimeSeries (déjà utilisé dans le projet)
redis>=5.0.0
redistimeseries>=1.4.0

# Utilitaires
requests>=2.31.0
pyyaml>=6.0

# Logging et monitoring
colorlog>=6.7.0

# Types (pour développement)
typing-extensions>=4.5.0

```

```python
"""
Exemples d'utilisation des exchanges avec DispyCluster
"""

import logging
from exchanges.exchange_manager import ExchangeManager
from exchanges.dispy_client import DispyExchangeClient
from config.exchanges_config import get_enabled_exchanges, PRIORITY_SYMBOLS
from config.config_templates import DEFAULT_WORKERS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_local_manager():
    """Exemple d'utilisation du manager d'exchanges en local."""
    print("\n=== Exemple: Manager local ===\n")
    
    manager = ExchangeManager()
    
    # Enregistrer un exchange
    exchange = manager.register_exchange('binance')
    
    if exchange.is_initialized:
        # Récupérer un ticker
        ticker = exchange.fetch_ticker('BTC/USDT')
        print(f"BTC/USDT sur Binance: {ticker['last']}")
        
        # Récupérer des bougies
        ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=24)
        print(f"Récupéré {len(ohlcv)} bougies 1h")
        
        # Liste des symboles
        symbols = exchange.get_symbols()
        print(f"Symboles disponibles: {len(symbols)}")
    
    # Fermer
    manager.close_all()


def example_dispy_client():
    """Exemple d'utilisation du client Dispy."""
    print("\n=== Exemple: Client Dispy ===\n")
    
    # Utiliser les workers par défaut
    nodes = DEFAULT_WORKERS
    
    with DispyExchangeClient(cluster_nodes=nodes) as client:
        # Récupérer un ticker via le cluster
        result = client.fetch_ticker('binance', 'BTC/USDT')
        
        if result.get('success'):
            ticker = result['data']
            print(f"BTC/USDT: {ticker.get('last')}")
        else:
            print(f"Erreur: {result.get('error')}")
        
        # Récupérer des bougies
        result = client.fetch_ohlcv('binance', 'BTC/USDT', '1h', limit=24)
        
        if result.get('success'):
            ohlcv = result['data']
            print(f"Récupéré {len(ohlcv)} bougies 1h via le cluster")
        
        # Récupérer plusieurs tickers en parallèle
        symbols = PRIORITY_SYMBOLS[:5]
        result = client.fetch_multiple_tickers('binance', symbols)
        
        if result.get('success'):
            for symbol, ticker_result in result['results'].items():
                if ticker_result.get('success'):
                    print(f"{symbol}: {ticker_result['data'].get('last')}")


def example_multiple_exchanges():
    """Exemple avec plusieurs exchanges."""
    print("\n=== Exemple: Plusieurs exchanges ===\n")
    
    manager = ExchangeManager()
    
    # Enregistrer plusieurs exchanges
    exchanges = ['binance', 'coinbasepro', 'kraken']
    manager.register_multiple(exchanges, auto_init=True)
    
    symbol = 'BTC/USDT'
    
    # Comparer les prix entre exchanges
    for exchange_id in manager.get_active_exchanges():
        exchange = manager.get_exchange(exchange_id)
        try:
            ticker = exchange.fetch_ticker(symbol)
            print(f"{exchange_id}: {ticker['last']}")
        except Exception as e:
            print(f"{exchange_id}: Erreur - {e}")
    
    manager.close_all()


def example_batch_ohlcv():
    """Exemple de récupération en batch via Dispy."""
    print("\n=== Exemple: Batch OHLCV ===\n")
    
    nodes = DEFAULT_WORKERS
    client = DispyExchangeClient(cluster_nodes=nodes)
    
    try:
        client.start()
        
        # Récupérer des données de plusieurs exchanges en parallèle
        exchanges = ['binance', 'coinbasepro']
        symbol = 'BTC/USDT'
        timeframe = '1h'
        
        jobs = []
        for exchange_id in exchanges:
            job = client.cluster.submit(exchange_id, symbol, timeframe, 24)
            jobs.append((exchange_id, job))
        
        # Collecter les résultats
        for exchange_id, job in jobs:
            try:
                result = job(timeout=60)
                if result.get('success'):
                    print(f"{exchange_id}: {len(result['data'])} bougies récupérées")
                else:
                    print(f"{exchange_id}: Erreur - {result.get('error')}")
            except Exception as e:
                print(f"{exchange_id}: Exception - {e}")
    
    finally:
        client.stop()


if __name__ == "__main__":
    try:
        # Exemple 1: Manager local
        example_local_manager()
        
        # Exemple 2: Client Dispy (nécessite le cluster démarré)
        # example_dispy_client()
        
        # Exemple 3: Plusieurs exchanges
        example_multiple_exchanges()
        
        # Exemple 4: Batch OHLCV (nécessite le cluster démarré)
        # example_batch_ohlcv()
        
    except KeyboardInterrupt:
        print("\nInterrompu par l'utilisateur")
    except Exception as e:
        logger.error(f"Erreur: {e}", exc_info=True)

```

Vérification des erreurs et création d'un README d'architecture :


Correction de l'utilisation de dispy et création de la documentation :


```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi
"""

import dispy
import logging
from typing import Dict, List, Optional, Any, Callable
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """Client pour distribuer les tâches d'exchanges sur le cluster Dispy."""
    
    def __init__(self, cluster_nodes: Optional[List[str]] = None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (None = utiliser la config par défaut)
        """
        self.cluster_nodes = cluster_nodes
        self.cluster: Optional[dispy.JobCluster] = None
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes: Optional[List[str]] = None):
        """
        Démarre le cluster Dispy.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster avec plusieurs workers
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),
                nodes=nodes,
                ip_addr=LOCAL_IP,
                reentrant=True,
                loglevel=logging.WARNING
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """Arrête le cluster Dispy."""
        if self.cluster:
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func: Callable, *args, timeout: int = 30) -> dispy.DispyJob:
        """
        Soumet un job au cluster.
        
        Args:
            worker_func: Fonction worker à exécuter
            *args: Arguments pour la fonction worker
            timeout: Timeout en secondes
            
        Returns:
            Job Dispy
        """
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        job = self.cluster.submit(*args, dep=[worker_func])
        return job
    
    def fetch_ticker(self, exchange_id: str, symbol: str, 
                    config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère un ticker via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du ticker
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id: str, symbol: str, timeframe: str = '1m',
                   limit: int = 100, config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère des données OHLCV via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h')
            limit: Nombre de bougies
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat OHLCV
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id: str, symbol: str, limit: int = 20,
                       config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du carnet d'ordres
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id: str, symbol: str, limit: int = 50,
                    config: Optional[Dict] = None, timeout: int = 45) -> Dict[str, Any]:
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat des trades
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id: str, symbols: List[str],
                              config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat avec tous les tickers
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Retourne le statut du cluster."""
        if self.cluster is None:
            return {'status': 'not_started'}
        
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


```

```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi
"""

import dispy
import logging
from typing import Dict, List, Optional, Any, Callable
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """Client pour distribuer les tâches d'exchanges sur le cluster Dispy."""
    
    def __init__(self, cluster_nodes: Optional[List[str]] = None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (None = utiliser la config par défaut)
        """
        self.cluster_nodes = cluster_nodes
        self.cluster: Optional[dispy.JobCluster] = None
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes: Optional[List[str]] = None):
        """
        Démarre le cluster Dispy.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster avec plusieurs workers
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),
                nodes=nodes,
                ip_addr=LOCAL_IP,
                reentrant=True,
                loglevel=logging.WARNING
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """Arrête le cluster Dispy."""
        if self.cluster:
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func: Callable, *args, timeout: int = 30) -> dispy.DispyJob:
        """
        Soumet un job au cluster.
        
        Args:
            worker_func: Fonction worker à exécuter
            *args: Arguments pour la fonction worker
            timeout: Timeout en secondes
            
        Returns:
            Job Dispy
        """
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        job = self.cluster.submit(*args, dep=[worker_func])
        return job
    
    def fetch_ticker(self, exchange_id: str, symbol: str, 
                    config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère un ticker via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du ticker
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id: str, symbol: str, timeframe: str = '1m',
                   limit: int = 100, config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère des données OHLCV via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h')
            limit: Nombre de bougies
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat OHLCV
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id: str, symbol: str, limit: int = 20,
                       config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du carnet d'ordres
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id: str, symbol: str, limit: int = 50,
                    config: Optional[Dict] = None, timeout: int = 45) -> Dict[str, Any]:
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat des trades
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id: str, symbols: List[str],
                              config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat avec tous les tickers
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Retourne le statut du cluster."""
        if self.cluster is None:
            return {'status': 'not_started'}
        
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


```

```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi
"""

import dispy
import logging
from typing import Dict, List, Optional, Any, Callable
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """Client pour distribuer les tâches d'exchanges sur le cluster Dispy."""
    
    def __init__(self, cluster_nodes: Optional[List[str]] = None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (None = utiliser la config par défaut)
        """
        self.cluster_nodes = cluster_nodes
        self.cluster: Optional[dispy.JobCluster] = None
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes: Optional[List[str]] = None):
        """
        Démarre le cluster Dispy.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster avec plusieurs workers
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),
                nodes=nodes,
                ip_addr=LOCAL_IP,
                reentrant=True,
                loglevel=logging.WARNING
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """Arrête le cluster Dispy."""
        if self.cluster:
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func: Callable, *args, timeout: int = 30) -> dispy.DispyJob:
        """
        Soumet un job au cluster.
        
        Args:
            worker_func: Fonction worker à exécuter
            *args: Arguments pour la fonction worker
            timeout: Timeout en secondes
            
        Returns:
            Job Dispy
        """
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        job = self.cluster.submit(*args, dep=[worker_func])
        return job
    
    def fetch_ticker(self, exchange_id: str, symbol: str, 
                    config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère un ticker via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du ticker
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id: str, symbol: str, timeframe: str = '1m',
                   limit: int = 100, config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère des données OHLCV via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h')
            limit: Nombre de bougies
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat OHLCV
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id: str, symbol: str, limit: int = 20,
                       config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du carnet d'ordres
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id: str, symbol: str, limit: int = 50,
                    config: Optional[Dict] = None, timeout: int = 45) -> Dict[str, Any]:
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat des trades
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id: str, symbols: List[str],
                              config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat avec tous les tickers
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Retourne le statut du cluster."""
        if self.cluster is None:
            return {'status': 'not_started'}
        
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


```

```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi
"""

import dispy
import logging
from typing import Dict, List, Optional, Any, Callable
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """Client pour distribuer les tâches d'exchanges sur le cluster Dispy."""
    
    def __init__(self, cluster_nodes: Optional[List[str]] = None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (None = utiliser la config par défaut)
        """
        self.cluster_nodes = cluster_nodes
        self.cluster: Optional[dispy.JobCluster] = None
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes: Optional[List[str]] = None):
        """
        Démarre le cluster Dispy.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster avec plusieurs workers
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),
                nodes=nodes,
                ip_addr=LOCAL_IP,
                reentrant=True,
                loglevel=logging.WARNING
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """Arrête le cluster Dispy."""
        if self.cluster:
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func: Callable, *args, timeout: int = 30) -> dispy.DispyJob:
        """
        Soumet un job au cluster.
        
        Args:
            worker_func: Fonction worker à exécuter
            *args: Arguments pour la fonction worker
            timeout: Timeout en secondes
            
        Returns:
            Job Dispy
        """
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        job = self.cluster.submit(*args, dep=[worker_func])
        return job
    
    def fetch_ticker(self, exchange_id: str, symbol: str, 
                    config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère un ticker via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du ticker
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id: str, symbol: str, timeframe: str = '1m',
                   limit: int = 100, config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère des données OHLCV via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h')
            limit: Nombre de bougies
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat OHLCV
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id: str, symbol: str, limit: int = 20,
                       config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du carnet d'ordres
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id: str, symbol: str, limit: int = 50,
                    config: Optional[Dict] = None, timeout: int = 45) -> Dict[str, Any]:
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat des trades
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id: str, symbols: List[str],
                              config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat avec tous les tickers
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Retourne le statut du cluster."""
        if self.cluster is None:
            return {'status': 'not_started'}
        
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


```

```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi
"""

import dispy
import logging
from typing import Dict, List, Optional, Any, Callable
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """Client pour distribuer les tâches d'exchanges sur le cluster Dispy."""
    
    def __init__(self, cluster_nodes: Optional[List[str]] = None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (None = utiliser la config par défaut)
        """
        self.cluster_nodes = cluster_nodes
        self.cluster: Optional[dispy.JobCluster] = None
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes: Optional[List[str]] = None):
        """
        Démarre le cluster Dispy.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster avec plusieurs workers
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),
                nodes=nodes,
                ip_addr=LOCAL_IP,
                reentrant=True,
                loglevel=logging.WARNING
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """Arrête le cluster Dispy."""
        if self.cluster:
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func: Callable, *args, timeout: int = 30) -> dispy.DispyJob:
        """
        Soumet un job au cluster.
        
        Args:
            worker_func: Fonction worker à exécuter
            *args: Arguments pour la fonction worker
            timeout: Timeout en secondes
            
        Returns:
            Job Dispy
        """
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        job = self.cluster.submit(*args, dep=[worker_func])
        return job
    
    def fetch_ticker(self, exchange_id: str, symbol: str, 
                    config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère un ticker via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du ticker
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id: str, symbol: str, timeframe: str = '1m',
                   limit: int = 100, config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère des données OHLCV via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h')
            limit: Nombre de bougies
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat OHLCV
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id: str, symbol: str, limit: int = 20,
                       config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du carnet d'ordres
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id: str, symbol: str, limit: int = 50,
                    config: Optional[Dict] = None, timeout: int = 45) -> Dict[str, Any]:
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat des trades
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id: str, symbols: List[str],
                              config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat avec tous les tickers
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            result = job()
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Retourne le statut du cluster."""
        if self.cluster is None:
            return {'status': 'not_started'}
        
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


```

```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi
"""

import dispy
import logging
from typing import Dict, List, Optional, Any, Callable
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """Client pour distribuer les tâches d'exchanges sur le cluster Dispy."""
    
    def __init__(self, cluster_nodes: Optional[List[str]] = None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (None = utiliser la config par défaut)
        """
        self.cluster_nodes = cluster_nodes
        self.cluster: Optional[dispy.JobCluster] = None
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes: Optional[List[str]] = None):
        """
        Démarre le cluster Dispy.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster avec plusieurs workers
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),
                nodes=nodes,
                ip_addr=LOCAL_IP,
                reentrant=True,
                loglevel=logging.WARNING
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """Arrête le cluster Dispy."""
        if self.cluster:
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func: Callable, *args, timeout: int = 30) -> dispy.DispyJob:
        """
        Soumet un job au cluster.
        
        Args:
            worker_func: Fonction worker à exécuter
            *args: Arguments pour la fonction worker
            timeout: Timeout en secondes
            
        Returns:
            Job Dispy
        """
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        job = self.cluster.submit(*args, dep=[worker_func])
        return job
    
    def fetch_ticker(self, exchange_id: str, symbol: str, 
                    config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère un ticker via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du ticker
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id: str, symbol: str, timeframe: str = '1m',
                   limit: int = 100, config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère des données OHLCV via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h')
            limit: Nombre de bougies
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat OHLCV
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id: str, symbol: str, limit: int = 20,
                       config: Optional[Dict] = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat du carnet d'ordres
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id: str, symbol: str, limit: int = 50,
                    config: Optional[Dict] = None, timeout: int = 45) -> Dict[str, Any]:
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat des trades
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id: str, symbols: List[str],
                              config: Optional[Dict] = None, timeout: int = 60) -> Dict[str, Any]:
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles
            config: Configuration optionnelle
            timeout: Timeout en secondes
            
        Returns:
            Résultat avec tous les tickers
        """
        if config is None:
            config = get_exchange_config(exchange_id)
        
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Retourne le statut du cluster."""
        if self.cluster is None:
            return {'status': 'not_started'}
        
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


```

```markdown
# Architecture CCXT pour DispyCluster

## Vue d'ensemble

Cette architecture intègre CCXT (bibliothèque universelle pour les exchanges de cryptomonnaies) avec DispyCluster, permettant de distribuer les requêtes API sur un cluster de Raspberry Pi.

## Structure du projet

```
CryptoCluster/
├── exchanges/                    # Module d'exchanges CCXT
│   ├── __init__.py
│   ├── base_exchange.py         # Interface abstraite (Pattern Strategy)
│   ├── exchange_factory.py      # Factory pour créer des exchanges (Pattern Factory)
│   ├── exchange_manager.py      # Gestionnaire centralisé (Pattern Singleton)
│   ├── dispy_workers.py         # Workers exécutables sur les nœuds Dispy
│   ├── dispy_client.py          # Client pour orchestrer les tâches
│   └── example_usage.py         # Exemples d'utilisation
├── config/
│   ├── exchanges_config.py      # Configuration centralisée des exchanges
│   ├── dispy_config.py          # Configuration Dispy existante
│   └── ...
├── .env.example                 # Template pour les clés API
└── requirements.txt             # Dépendances Python
```

## Design Patterns utilisés

### 1. Factory Pattern (`exchange_factory.py`)

Le pattern Factory centralise la création des instances d'exchanges. Cela permet de:
- Unifier la création d'objets
- Charger automatiquement la configuration depuis les variables d'environnement
- Gérer les différences entre exchanges (passphrase, sandbox, etc.)

```python
from exchanges.exchange_factory import ExchangeFactory

exchange = ExchangeFactory.create('binance')
```

### 2. Singleton Pattern (`exchange_manager.py`)

Le gestionnaire d'exchanges est un singleton pour:
- Maintenir une instance unique partagée
- Centraliser la gestion des connexions
- Optimiser l'utilisation mémoire

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
exchange = manager.register_exchange('binance')
```

### 3. Strategy Pattern (`base_exchange.py`)

L'interface `BaseExchange` définit un contrat commun pour tous les exchanges:
- Abstraction des opérations (fetch_ticker, fetch_ohlcv, etc.)
- Implémentation concrète via `CCXTExchange`
- Facilite l'ajout de nouveaux types d'exchanges

## Architecture Dispy

### Workers (`dispy_workers.py`)

Les workers sont des fonctions autonomes exécutables sur les nœuds du cluster:

- `fetch_ticker_worker`: Récupère un ticker
- `fetch_ohlcv_worker`: Récupère des bougies OHLCV
- `fetch_orderbook_worker`: Récupère le carnet d'ordres
- `fetch_trades_worker`: Récupère les trades récents
- `fetch_multiple_tickers_worker`: Récupère plusieurs tickers en batch

Chaque worker:
1. Crée une instance d'exchange CCXT
2. Charge les marchés
3. Exécute l'opération
4. Retourne le résultat ou une erreur
5. Nettoie les ressources

### Client Dispy (`dispy_client.py`)

Le client orchestre la distribution des tâches:

```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

with DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS) as client:
    result = client.fetch_ticker('binance', 'BTC/USDT')
```

## Configuration

### Variables d'environnement (`.env`)

Copier `.env.example` vers `.env` et remplir les clés API:

```bash
BINANCE_API_KEY=ta_cle_api
BINANCE_API_SECRET=ton_secret
COINBASE_API_KEY=...
```

### Configuration des exchanges (`config/exchanges_config.py`)

- Configuration par défaut (timeouts, retries, rate limiting)
- Configuration spécifique par exchange
- Liste des exchanges activés
- Symboles prioritaires
- Timeframes supportés

## Utilisation

### Mode local (sans cluster)

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
exchange = manager.register_exchange('binance')

ticker = exchange.fetch_ticker('BTC/USDT')
ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=24)

manager.close_all()
```

### Mode cluster (avec Dispy)

```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

client = DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS)
client.start()

# Distribuer les tâches sur le cluster
result = client.fetch_ticker('binance', 'BTC/USDT')
ohlcv_result = client.fetch_ohlcv('binance', 'BTC/USDT', '1h', limit=24)

client.stop()
```

### Multi-exchanges

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
manager.register_multiple(['binance', 'coinbasepro', 'kraken'])

# Comparer les prix entre exchanges
for exchange_id in manager.get_active_exchanges():
    exchange = manager.get_exchange(exchange_id)
    ticker = exchange.fetch_ticker('BTC/USDT')
    print(f"{exchange_id}: {ticker['last']}")
```

## Exchanges supportés

- Binance
- Coinbase Pro
- Kraken
- Bybit
- KuCoin
- OKX (OKEx)
- Bitget
- Gate.io
- Huobi
- BingX
- MEXC
- Et tous les autres exchanges supportés par CCXT

## Intégration avec RedisTimeSeries

Les données récupérées peuvent être stockées dans RedisTimeSeries:

```python
from exchanges.exchange_manager import ExchangeManager
from examples_redis_timeseries import ajouter_tick

manager = ExchangeManager()
exchange = manager.register_exchange('binance')

ticker = exchange.fetch_ticker('BTC/USDT')
ajouter_tick('BTC/USDT', ticker['last'], ticker['baseVolume'])
```

## Gestion des erreurs

- Tous les workers retournent un dictionnaire avec `success: bool`
- Les erreurs sont loggées et retournées dans le champ `error`
- Retry automatique configurable
- Timeouts configurables par type d'opération

## Performance

- Distribution des requêtes sur plusieurs nœuds Raspberry Pi
- Parallélisation des requêtes multiples
- Rate limiting automatique via CCXT
- Pool de connexions réutilisables

## Sécurité

- Clés API stockées dans `.env` (non committé dans Git)
- Support du sandbox/testnet pour les tests
- Pas de stockage des clés en clair dans le code
- Timeouts pour éviter les blocages

## Limitations et considérations

1. **Ressources Raspberry Pi**: Limiter le nombre de workers simultanés
2. **Rate limiting**: Respecter les limites des exchanges
3. **Mémoire**: Fermer les connexions après usage
4. **Réseau**: Vérifier la connectivité avant d'utiliser le cluster

## Prochaines étapes

- [ ] Intégration avec la base de données (RedisTimeSeries, InfluxDB)
- [ ] Système de cache pour réduire les appels API
- [ ] Monitoring et métriques (Prometheus/Grafana)
- [ ] Webhooks pour les événements en temps réel
- [ ] Trading automatique (nécessite des clés API avec permissions)

```

```plaintext
# Configuration des clés API pour les exchanges crypto
# Copie ce fichier vers .env et remplis tes clés API réelles
# NE COMMITTE JAMAIS le fichier .env avec tes vraies clés

# ============================================================================
# BINANCE
# ============================================================================
BINANCE_API_KEY=
BINANCE_API_SECRET=
BINANCE_SANDBOX=false
BINANCE_TESTNET=false

# ============================================================================
# COINBASE PRO / ADVANCED TRADE
# ============================================================================
COINBASE_API_KEY=
COINBASE_API_SECRET=
COINBASE_PASSPHRASE=

# ============================================================================
# KRAKEN
# ============================================================================
KRAKEN_API_KEY=
KRAKEN_API_SECRET=

# ============================================================================
# BYBIT
# ============================================================================
BYBIT_API_KEY=
BYBIT_API_SECRET=
BYBIT_TESTNET=false

# ============================================================================
# KUCOIN
# ============================================================================
KUCOIN_API_KEY=
KUCOIN_API_SECRET=
KUCOIN_API_PASSPHRASE=

# ============================================================================
# OKX (OKEX)
# ============================================================================
OKX_API_KEY=
OKX_API_SECRET=
OKX_API_PASSPHRASE=

# ============================================================================
# BITGET
# ============================================================================
BITGET_API_KEY=
BITGET_API_SECRET=
BITGET_API_PASSPHRASE=

# ============================================================================
# GATE.IO
# ============================================================================
GATE_API_KEY=
GATE_API_SECRET=

# ============================================================================
# HUOBI
# ============================================================================
HUOBI_API_KEY=
HUOBI_API_SECRET=

# ============================================================================
# BINGX
# ============================================================================
BINGX_API_KEY=
BINGX_API_SECRET=

# ============================================================================
# MEXC
# ============================================================================
MEXC_API_KEY=
MEXC_API_SECRET=

# ============================================================================
# Configuration globale
# ============================================================================
# Timeout par défaut pour les requêtes API (en secondes)
API_TIMEOUT=30

# Nombre de tentatives en cas d'erreur
API_MAX_RETRIES=3

# Délai entre les tentatives (en secondes)
API_RETRY_DELAY=1

# Mode sandbox/testnet par défaut (true/false)
DEFAULT_SANDBOX=false

# Rate limiting : requêtes par seconde (0 = pas de limite)
RATE_LIMIT_PER_SECOND=10

# Exchanges activés par défaut (séparés par des virgules)
ENABLED_EXCHANGES=binance,coinbasepro,kraken,bybit,kucoin

```

Vérifiant la syntaxe Python et corrigeant les problèmes de compatibilité :


Correction de la compatibilité Python :


```python
from typing import Dict, Optional, List, Any
import logging
from .base_exchange import BaseExchange, CCXTExchange
import os
```

```python
"""
Factory pour créer des instances d'exchanges
Pattern Factory pour centraliser la création des objets exchange
"""

from typing import Dict, Optional, Any
import logging
from .base_exchange import BaseExchange, CCXTExchange
import os

logger = logging.getLogger(__name__)


class ExchangeFactory:
    """Factory pour créer des instances d'exchanges CCXT."""
    
    # Liste des exchanges supportés (les plus populaires)
    SUPPORTED_EXCHANGES = [
        'binance', 'coinbasepro', 'kraken', 'bybit', 'kucoin',
        'okx', 'okex', 'bitget', 'gate', 'huobi', 'bingx', 'mexc',
        'bitfinex', 'bitstamp', 'gemini', 'ftx', 'crypto.com'
    ]
    
    @staticmethod
    def create(exchange_id: str, config: Optional[Dict[str, Any]] = None) -> BaseExchange:
        """
        Crée une instance d'exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            config: Configuration optionnelle. Si None, charge depuis .env
            
        Returns:
            Instance de BaseExchange configurée
        """
        exchange_id = exchange_id.lower()
        
        if exchange_id not in ExchangeFactory.SUPPORTED_EXCHANGES:
            logger.warning(f"Exchange {exchange_id} non supporté officiellement, tentative quand même...")
        
        # Charger la config depuis .env si non fournie
        if config is None:
            config = ExchangeFactory._load_config_from_env(exchange_id)
        
        # Créer l'instance
        exchange = CCXTExchange(exchange_id, config)
        
        return exchange
    
    @staticmethod
    def _load_config_from_env(exchange_id: str) -> Dict[str, Any]:
        """
        Charge la configuration depuis les variables d'environnement.
        
        Args:
            exchange_id: Identifiant de l'exchange
            
        Returns:
            Dictionnaire de configuration
        """
        exchange_upper = exchange_id.upper()
        
        # Mapping des noms d'exchanges vers les noms de variables d'env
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
        
        # Récupérer les variables d'environnement
        env_vars = env_mapping.get(exchange_id, 
                                   (f'{exchange_upper}_API_KEY', 
                                    f'{exchange_upper}_API_SECRET', 
                                    None, None))
        
        api_key_var, api_secret_var, sandbox_var, testnet_var = env_vars
        
        config = {
            'api_key': os.getenv(api_key_var),
            'api_secret': os.getenv(api_secret_var),
            'timeout': int(os.getenv('API_TIMEOUT', '30')) * 1000,  # Convertir en ms
            'max_retries': int(os.getenv('API_MAX_RETRIES', '3')),
            'retry_delay': int(os.getenv('API_RETRY_DELAY', '1')),
        }
        
        # Gestion du sandbox/testnet
        if sandbox_var:
            config['sandbox'] = os.getenv(sandbox_var, 'false').lower() == 'true'
        else:
            config['sandbox'] = os.getenv('DEFAULT_SANDBOX', 'false').lower() == 'true'
        
        if testnet_var:
            config['testnet'] = os.getenv(testnet_var, 'false').lower() == 'true'
        
        # Gestion du passphrase pour certains exchanges
        if exchange_id in ['coinbasepro', 'kucoin', 'okx', 'okex', 'bitget']:
            passphrase_var = f'{exchange_upper}_API_PASSPHRASE'
            if exchange_id in ['coinbasepro', 'coinbase']:
                passphrase_var = 'COINBASE_PASSPHRASE'
            config['passphrase'] = os.getenv(passphrase_var)
        
        return config
    
    @staticmethod
    def create_multiple(exchange_ids: List[str], configs: Optional[Dict[str, Dict]] = None) -> Dict[str, BaseExchange]:
        """
        Crée plusieurs instances d'exchanges.
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges
            configs: Dictionnaire {exchange_id: config} optionnel
            
        Returns:
            Dictionnaire {exchange_id: BaseExchange}
        """
        exchanges = {}
        
        for exchange_id in exchange_ids:
            config = configs.get(exchange_id) if configs else None
            try:
                exchanges[exchange_id] = ExchangeFactory.create(exchange_id, config)
            except Exception as e:
                logger.error(f"Impossible de créer l'exchange {exchange_id}: {e}")
        
        return exchanges
    
    @staticmethod
    def get_supported_exchanges() -> list[str]:
        """Retourne la liste des exchanges supportés."""
        return ExchangeFactory.SUPPORTED_EXCHANGES.copy()


```

```python
"""
Factory pour créer des instances d'exchanges
Pattern Factory pour centraliser la création des objets exchange
"""

from typing import Dict, Optional, Any
import logging
from .base_exchange import BaseExchange, CCXTExchange
import os

logger = logging.getLogger(__name__)


class ExchangeFactory:
    """Factory pour créer des instances d'exchanges CCXT."""
    
    # Liste des exchanges supportés (les plus populaires)
    SUPPORTED_EXCHANGES = [
        'binance', 'coinbasepro', 'kraken', 'bybit', 'kucoin',
        'okx', 'okex', 'bitget', 'gate', 'huobi', 'bingx', 'mexc',
        'bitfinex', 'bitstamp', 'gemini', 'ftx', 'crypto.com'
    ]
    
    @staticmethod
    def create(exchange_id: str, config: Optional[Dict[str, Any]] = None) -> BaseExchange:
        """
        Crée une instance d'exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            config: Configuration optionnelle. Si None, charge depuis .env
            
        Returns:
            Instance de BaseExchange configurée
        """
        exchange_id = exchange_id.lower()
        
        if exchange_id not in ExchangeFactory.SUPPORTED_EXCHANGES:
            logger.warning(f"Exchange {exchange_id} non supporté officiellement, tentative quand même...")
        
        # Charger la config depuis .env si non fournie
        if config is None:
            config = ExchangeFactory._load_config_from_env(exchange_id)
        
        # Créer l'instance
        exchange = CCXTExchange(exchange_id, config)
        
        return exchange
    
    @staticmethod
    def _load_config_from_env(exchange_id: str) -> Dict[str, Any]:
        """
        Charge la configuration depuis les variables d'environnement.
        
        Args:
            exchange_id: Identifiant de l'exchange
            
        Returns:
            Dictionnaire de configuration
        """
        exchange_upper = exchange_id.upper()
        
        # Mapping des noms d'exchanges vers les noms de variables d'env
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
        
        # Récupérer les variables d'environnement
        env_vars = env_mapping.get(exchange_id, 
                                   (f'{exchange_upper}_API_KEY', 
                                    f'{exchange_upper}_API_SECRET', 
                                    None, None))
        
        api_key_var, api_secret_var, sandbox_var, testnet_var = env_vars
        
        config = {
            'api_key': os.getenv(api_key_var),
            'api_secret': os.getenv(api_secret_var),
            'timeout': int(os.getenv('API_TIMEOUT', '30')) * 1000,  # Convertir en ms
            'max_retries': int(os.getenv('API_MAX_RETRIES', '3')),
            'retry_delay': int(os.getenv('API_RETRY_DELAY', '1')),
        }
        
        # Gestion du sandbox/testnet
        if sandbox_var:
            config['sandbox'] = os.getenv(sandbox_var, 'false').lower() == 'true'
        else:
            config['sandbox'] = os.getenv('DEFAULT_SANDBOX', 'false').lower() == 'true'
        
        if testnet_var:
            config['testnet'] = os.getenv(testnet_var, 'false').lower() == 'true'
        
        # Gestion du passphrase pour certains exchanges
        if exchange_id in ['coinbasepro', 'kucoin', 'okx', 'okex', 'bitget']:
            passphrase_var = f'{exchange_upper}_API_PASSPHRASE'
            if exchange_id in ['coinbasepro', 'coinbase']:
                passphrase_var = 'COINBASE_PASSPHRASE'
            config['passphrase'] = os.getenv(passphrase_var)
        
        return config
    
    @staticmethod
    def create_multiple(exchange_ids: List[str], configs: Optional[Dict[str, Dict]] = None) -> Dict[str, BaseExchange]:
        """
        Crée plusieurs instances d'exchanges.
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges
            configs: Dictionnaire {exchange_id: config} optionnel
            
        Returns:
            Dictionnaire {exchange_id: BaseExchange}
        """
        exchanges = {}
        
        for exchange_id in exchange_ids:
            config = configs.get(exchange_id) if configs else None
            try:
                exchanges[exchange_id] = ExchangeFactory.create(exchange_id, config)
            except Exception as e:
                logger.error(f"Impossible de créer l'exchange {exchange_id}: {e}")
        
        return exchanges
    
    @staticmethod
    def get_supported_exchanges() -> List[str]:
        """Retourne la liste des exchanges supportés."""
        return ExchangeFactory.SUPPORTED_EXCHANGES.copy()


```

```python
"""
Factory pour créer des instances d'exchanges
Pattern Factory pour centraliser la création des objets exchange
"""

from typing import Dict, Optional, List, Any
import logging
from .base_exchange import BaseExchange, CCXTExchange
import os

logger = logging.getLogger(__name__)


class ExchangeFactory:
    """Factory pour créer des instances d'exchanges CCXT."""
    
    # Liste des exchanges supportés (les plus populaires)
    SUPPORTED_EXCHANGES = [
        'binance', 'coinbasepro', 'kraken', 'bybit', 'kucoin',
        'okx', 'okex', 'bitget', 'gate', 'huobi', 'bingx', 'mexc',
        'bitfinex', 'bitstamp', 'gemini', 'ftx', 'crypto.com'
    ]
    
    @staticmethod
    def create(exchange_id: str, config: Optional[Dict[str, Any]] = None) -> BaseExchange:
        """
        Crée une instance d'exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            config: Configuration optionnelle. Si None, charge depuis .env
            
        Returns:
            Instance de BaseExchange configurée
        """
        exchange_id = exchange_id.lower()
        
        if exchange_id not in ExchangeFactory.SUPPORTED_EXCHANGES:
            logger.warning(f"Exchange {exchange_id} non supporté officiellement, tentative quand même...")
        
        # Charger la config depuis .env si non fournie
        if config is None:
            config = ExchangeFactory._load_config_from_env(exchange_id)
        
        # Créer l'instance
        exchange = CCXTExchange(exchange_id, config)
        
        return exchange
    
    @staticmethod
    def _load_config_from_env(exchange_id: str) -> Dict[str, Any]:
        """
        Charge la configuration depuis les variables d'environnement.
        
        Args:
            exchange_id: Identifiant de l'exchange
            
        Returns:
            Dictionnaire de configuration
        """
        exchange_upper = exchange_id.upper()
        
        # Mapping des noms d'exchanges vers les noms de variables d'env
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
        
        # Récupérer les variables d'environnement
        env_vars = env_mapping.get(exchange_id, 
                                   (f'{exchange_upper}_API_KEY', 
                                    f'{exchange_upper}_API_SECRET', 
                                    None, None))
        
        api_key_var, api_secret_var, sandbox_var, testnet_var = env_vars
        
        config = {
            'api_key': os.getenv(api_key_var),
            'api_secret': os.getenv(api_secret_var),
            'timeout': int(os.getenv('API_TIMEOUT', '30')) * 1000,  # Convertir en ms
            'max_retries': int(os.getenv('API_MAX_RETRIES', '3')),
            'retry_delay': int(os.getenv('API_RETRY_DELAY', '1')),
        }
        
        # Gestion du sandbox/testnet
        if sandbox_var:
            config['sandbox'] = os.getenv(sandbox_var, 'false').lower() == 'true'
        else:
            config['sandbox'] = os.getenv('DEFAULT_SANDBOX', 'false').lower() == 'true'
        
        if testnet_var:
            config['testnet'] = os.getenv(testnet_var, 'false').lower() == 'true'
        
        # Gestion du passphrase pour certains exchanges
        if exchange_id in ['coinbasepro', 'kucoin', 'okx', 'okex', 'bitget']:
            passphrase_var = f'{exchange_upper}_API_PASSPHRASE'
            if exchange_id in ['coinbasepro', 'coinbase']:
                passphrase_var = 'COINBASE_PASSPHRASE'
            config['passphrase'] = os.getenv(passphrase_var)
        
        return config
    
    @staticmethod
    def create_multiple(exchange_ids: List[str], configs: Optional[Dict[str, Dict]] = None) -> Dict[str, BaseExchange]:
        """
        Crée plusieurs instances d'exchanges.
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges
            configs: Dictionnaire {exchange_id: config} optionnel
            
        Returns:
            Dictionnaire {exchange_id: BaseExchange}
        """
        exchanges = {}
        
        for exchange_id in exchange_ids:
            config = configs.get(exchange_id) if configs else None
            try:
                exchanges[exchange_id] = ExchangeFactory.create(exchange_id, config)
            except Exception as e:
                logger.error(f"Impossible de créer l'exchange {exchange_id}: {e}")
        
        return exchanges
    
    @staticmethod
    def get_supported_exchanges() -> List[str]:
        """Retourne la liste des exchanges supportés."""
        return ExchangeFactory.SUPPORTED_EXCHANGES.copy()


```

Création d'un README principal pour le projet :


```markdown
# Intégration CCXT pour CryptoCluster

Architecture complète pour intégrer CCXT (bibliothèque universelle pour exchanges crypto) avec DispyCluster sur Raspberry Pi.

## Installation

### 1. Activer l'environnement conda

```powershell
conda activate dispycluster
```

### 2. Installer les dépendances

```powershell
pip install -r requirements.txt
```

### 3. Configuration des clés API

Copier le fichier `env_example.txt` vers `.env`:

```powershell
copy env_example.txt .env
```

Puis éditer `.env` et remplir tes clés API pour les exchanges que tu veux utiliser.

**Important**: Ne jamais committer le fichier `.env` avec tes vraies clés !

## Structure du projet

```
exchanges/
├── base_exchange.py         # Interface abstraite (Strategy Pattern)
├── exchange_factory.py      # Factory pour créer des exchanges
├── exchange_manager.py      # Gestionnaire centralisé (Singleton)
├── dispy_workers.py         # Workers pour le cluster Dispy
├── dispy_client.py          # Client pour orchestrer les tâches
└── example_usage.py         # Exemples d'utilisation

config/
└── exchanges_config.py      # Configuration centralisée

docs/
└── architecture_ccxt.md     # Documentation détaillée de l'architecture
```

## Utilisation rapide

### Mode local (sans cluster)

```python
from exchanges.exchange_manager import ExchangeManager

# Créer le manager
manager = ExchangeManager()

# Enregistrer un exchange
exchange = manager.register_exchange('binance')

# Récupérer un ticker
ticker = exchange.fetch_ticker('BTC/USDT')
print(f"Prix BTC/USDT: {ticker['last']}")

# Récupérer des bougies
ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=24)
print(f"Récupéré {len(ohlcv)} bougies")

# Fermer les connexions
manager.close_all()
```

### Mode cluster (avec Dispy)

```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

# Créer le client avec les nœuds du cluster
client = DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS)

# Démarrer le cluster
client.start()

# Distribuer les tâches
result = client.fetch_ticker('binance', 'BTC/USDT')
if result.get('success'):
    print(f"Prix: {result['data']['last']}")

# Arrêter le cluster
client.stop()
```

### Utilisation avec context manager

```python
with DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS) as client:
    result = client.fetch_ticker('binance', 'BTC/USDT')
    ohlcv = client.fetch_ohlcv('binance', 'BTC/USDT', '1h', limit=100)
```

## Exchanges supportés

Tous les exchanges supportés par CCXT, notamment:

- Binance
- Coinbase Pro
- Kraken
- Bybit
- KuCoin
- OKX (OKEx)
- Bitget
- Gate.io
- Huobi
- BingX
- MEXC
- Et bien d'autres...

## Exemples

Voir `exchanges/example_usage.py` pour des exemples complets:

- Manager local
- Client Dispy
- Multi-exchanges
- Batch OHLCV

Pour exécuter les exemples:

```powershell
python exchanges/example_usage.py
```

## Architecture

L'architecture utilise plusieurs design patterns:

1. **Factory Pattern**: Pour créer des instances d'exchanges
2. **Singleton Pattern**: Pour le gestionnaire centralisé
3. **Strategy Pattern**: Pour abstraire les opérations communes

Voir `docs/architecture_ccxt.md` pour plus de détails.

## Intégration avec RedisTimeSeries

Les données récupérées peuvent être stockées dans RedisTimeSeries:

```python
from exchanges.exchange_manager import ExchangeManager
from examples_redis_timeseries import ajouter_tick

manager = ExchangeManager()
exchange = manager.register_exchange('binance')

ticker = exchange.fetch_ticker('BTC/USDT')
ajouter_tick('BTC/USDT', ticker['last'], ticker['baseVolume'])
```

## Configuration

### Variables d'environnement

Voir `env_example.txt` pour la liste complète des variables.

Principales variables:
- `BINANCE_API_KEY`, `BINANCE_API_SECRET`
- `COINBASE_API_KEY`, `COINBASE_API_SECRET`, `COINBASE_PASSPHRASE`
- `API_TIMEOUT`: Timeout par défaut (secondes)
- `API_MAX_RETRIES`: Nombre de tentatives
- `ENABLED_EXCHANGES`: Liste des exchanges activés

### Configuration des exchanges

Éditer `config/exchanges_config.py` pour:
- Modifier les timeouts
- Ajouter des exchanges
- Configurer les symboles prioritaires
- Définir les timeframes supportés

## Sécurité

- Clés API stockées dans `.env` (non committé)
- Support sandbox/testnet pour les tests
- Rate limiting automatique
- Timeouts configurables

## Performance

- Distribution sur plusieurs nœuds Raspberry Pi
- Parallélisation des requêtes
- Pool de connexions réutilisables
- Rate limiting intelligent

## Troubleshooting

### Erreur d'import

Vérifier que l'environnement conda est activé et que les dépendances sont installées.

### Erreur de connexion Dispy

Vérifier que:
- Les nœuds sont accessibles sur le réseau
- Les nœuds ont dispy installé
- Les nœuds ont les workers démarrés

### Rate limiting

Si tu reçois des erreurs de rate limiting:
- Augmenter `RATE_LIMIT_PER_SECOND` dans `.env`
- Réduire la fréquence des requêtes
- Utiliser plusieurs exchanges en parallèle

## Documentation

- `docs/architecture_ccxt.md`: Documentation détaillée de l'architecture
- [CCXT Documentation](https://docs.ccxt.com): Documentation officielle de CCXT
- [Dispy Documentation](http://dispy.sourceforge.net): Documentation de Dispy

## Support

Pour les problèmes ou questions:
1. Vérifier la documentation
2. Vérifier les logs
3. Consulter les exemples dans `exchanges/example_usage.py`

```

Création d'un script d'installation et vérification finale :


```shellscript
#!/bin/bash
# Script d'installation pour CCXT et dépendances
# À exécuter sur chaque nœud du cluster Raspberry Pi

echo "Installation de CCXT et dépendances pour DispyCluster..."

# Activer l'environnement conda si disponible
if command -v conda &> /dev/null; then
    echo "Activation de l'environnement conda dispycluster..."
    conda activate dispycluster
fi

# Installer les dépendances
echo "Installation des dépendances Python..."
pip install ccxt>=4.0.0
pip install python-dotenv>=1.0.0
pip install requests>=2.31.0

# Vérifier l'installation
echo "Vérification de l'installation..."
python -c "import ccxt; print(f'CCXT version: {ccxt.__version__}')"

echo "Installation terminée!"

```

Vérification des imports et création d'un résumé final :


Architecture CCXT intégrée avec DispyCluster. Résumé :

## Architecture créée

### Structure des fichiers

**Module `exchanges/`** :
- `base_exchange.py` : Interface abstraite (Strategy Pattern)
- `exchange_factory.py` : Factory pour créer des exchanges
- `exchange_manager.py` : Gestionnaire centralisé (Singleton)
- `dispy_workers.py` : Workers pour le cluster Dispy
- `dispy_client.py` : Client pour orchestrer les tâches
- `example_usage.py` : Exemples d'utilisation

**Configuration** :
- `config/exchanges_config.py` : Configuration centralisée
- `env_example.txt` : Template pour les clés API (copie vers `.env`)
- `requirements.txt` : Dépendances Python

**Documentation** :
- `docs/architecture_ccxt.md` : Documentation détaillée
- `README_CCXT.md` : Guide rapide d'utilisation

### Design Patterns utilisés

1. Factory Pattern : création unifiée des exchanges
2. Singleton Pattern : gestionnaire unique des connexions
3. Strategy Pattern : abstraction des opérations communes

### Fonctionnalités

- Support de nombreux exchanges (Binance, Coinbase, Kraken, etc.)
- Mode local : utilisation sans cluster
- Mode cluster : distribution sur Raspberry Pi via Dispy
- Configuration via variables d'environnement
- Gestion d'erreurs et retry automatique
- Rate limiting intégré

### Prochaines étapes

1. Installer les dépendances :
```powershell
conda activate dispycluster
pip install -r requirements.txt
```

2. Configurer les clés API :
```powershell
copy env_example.txt .env
# Puis éditer .env avec tes clés
```

3. Tester en local :
```powershell
python exchanges/example_usage.py
```

4. Installer sur les nœuds du cluster :
Exécuter `install_ccxt.sh` sur chaque Raspberry Pi du cluster.

### Utilisation rapide

**Mode local** :
```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
exchange = manager.register_exchange('binance')
ticker = exchange.fetch_ticker('BTC/USDT')
```

**Mode cluster** :
```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

with DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS) as client:
    result = client.fetch_ticker('binance', 'BTC/USDT')
```

L'architecture est prête et adaptée au cluster Dispy de Raspberry Pi. Consulte `README_CCXT.md` et `docs/architecture_ccxt.md` pour plus de détails.

```powershell
conda activate dispycluster
pip install -r requirements.txt
```

```powershell
copy env_example.txt .env
# Puis éditer .env avec tes clés
```

```powershell
python exchanges/example_usage.py
```

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
exchange = manager.register_exchange('binance')
ticker = exchange.fetch_ticker('BTC/USDT')
```

```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

with DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS) as client:
    result = client.fetch_ticker('binance', 'BTC/USDT')
```

---

**User**

creer l'env conda cryptocluster python 3.9

puis enleve le typage des scripts, et ajoute des commentaires.

---

**Cursor**

Création de l'environnement conda, puis suppression des annotations de type et ajout de commentaires dans les scripts.


Supprimant les annotations de type et ajoutant des commentaires dans tous les scripts :


```python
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
            # Préparer la config pour CCXT
            ccxt_config = self._prepare_config()
            
            # Instancier l'exchange
            exchange_class = getattr(ccxt, self.exchange_id)
            self.exchange = exchange_class(ccxt_config)
            
            # Charger les marchés
            self.exchange.load_markets()
            
            self._initialized = True
            logger.info(f"Exchange {self.exchange_id} initialisé avec succès")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation de {self.exchange_id}: {e}")
            self._initialized = False
            return False
    
    def _prepare_config(self) -> Dict[str, Any]:
        """Prépare la configuration pour CCXT."""
        config = {
            'apiKey': self.config.get('api_key'),
            'secret': self.config.get('api_secret'),
            'enableRateLimit': True,
            'timeout': self.config.get('timeout', 30000),
            'options': {}
        }
        
        # Gestion du sandbox/testnet selon l'exchange
        if self.config.get('sandbox', False):
            config['sandbox'] = True
        
        # Options spécifiques par exchange
        if self.exchange_id == 'coinbasepro':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id in ['okx', 'okex']:
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'kucoin':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bitget':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bybit':
            if self.config.get('testnet', False):
                config['options']['defaultType'] = 'test'
        
        return config
    
    @property
    def is_initialized(self) -> bool:
        """Vérifie si l'exchange est initialisé."""
        return self._initialized and self.exchange is not None
    
    @abstractmethod
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        pass
    
    @abstractmethod
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV (bougies)."""
        pass
    
    @abstractmethod
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        pass
    
    @abstractmethod
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        pass
    
    def fetch_balance(self) -> Dict[str, Any]:
        """Récupère le solde du compte (nécessite authentification)."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_balance()
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du solde pour {self.exchange_id}: {e}")
            raise
    
    def get_markets(self) -> Dict[str, Any]:
        """Récupère tous les marchés disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.markets
    
    def get_symbols(self) -> List[str]:
        """Récupère la liste des symboles disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.symbols
    
    def close(self):
        """Ferme la connexion à l'exchange."""
        if self.exchange and hasattr(self.exchange, 'close'):
            try:
                self.exchange.close()
            except:
                pass
        self._initialized = False


class CCXTExchange(BaseExchange):
    """Implémentation concrète utilisant directement CCXT."""
    
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            logger.error(f"Erreur fetch_ticker pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_ohlcv pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_order_book(symbol, limit)
        except Exception as e:
            logger.error(f"Erreur fetch_orderbook pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_trades(symbol, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_trades pour {self.exchange_id}/{symbol}: {e}")
            raise


```

```python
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
        config = {
            'apiKey': self.config.get('api_key'),
            'secret': self.config.get('api_secret'),
            'enableRateLimit': True,
            'timeout': self.config.get('timeout', 30000),
            'options': {}
        }
        
        # Gestion du sandbox/testnet selon l'exchange
        if self.config.get('sandbox', False):
            config['sandbox'] = True
        
        # Options spécifiques par exchange
        if self.exchange_id == 'coinbasepro':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id in ['okx', 'okex']:
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'kucoin':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bitget':
            config['password'] = self.config.get('passphrase')
        elif self.exchange_id == 'bybit':
            if self.config.get('testnet', False):
                config['options']['defaultType'] = 'test'
        
        return config
    
    @property
    def is_initialized(self) -> bool:
        """Vérifie si l'exchange est initialisé."""
        return self._initialized and self.exchange is not None
    
    @abstractmethod
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        pass
    
    @abstractmethod
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV (bougies)."""
        pass
    
    @abstractmethod
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        pass
    
    @abstractmethod
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        pass
    
    def fetch_balance(self) -> Dict[str, Any]:
        """Récupère le solde du compte (nécessite authentification)."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_balance()
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du solde pour {self.exchange_id}: {e}")
            raise
    
    def get_markets(self) -> Dict[str, Any]:
        """Récupère tous les marchés disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.markets
    
    def get_symbols(self) -> List[str]:
        """Récupère la liste des symboles disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.symbols
    
    def close(self):
        """Ferme la connexion à l'exchange."""
        if self.exchange and hasattr(self.exchange, 'close'):
            try:
                self.exchange.close()
            except:
                pass
        self._initialized = False


class CCXTExchange(BaseExchange):
    """Implémentation concrète utilisant directement CCXT."""
    
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            logger.error(f"Erreur fetch_ticker pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_ohlcv pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_order_book(symbol, limit)
        except Exception as e:
            logger.error(f"Erreur fetch_orderbook pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_trades(symbol, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_trades pour {self.exchange_id}/{symbol}: {e}")
            raise


```

```python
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
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_balance()
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du solde pour {self.exchange_id}: {e}")
            raise
    
    def get_markets(self) -> Dict[str, Any]:
        """Récupère tous les marchés disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.markets
    
    def get_symbols(self) -> List[str]:
        """Récupère la liste des symboles disponibles."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        return self.exchange.symbols
    
    def close(self):
        """Ferme la connexion à l'exchange."""
        if self.exchange and hasattr(self.exchange, 'close'):
            try:
                self.exchange.close()
            except:
                pass
        self._initialized = False


class CCXTExchange(BaseExchange):
    """Implémentation concrète utilisant directement CCXT."""
    
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            logger.error(f"Erreur fetch_ticker pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_ohlcv pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_order_book(symbol, limit)
        except Exception as e:
            logger.error(f"Erreur fetch_orderbook pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_trades(symbol, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_trades pour {self.exchange_id}/{symbol}: {e}")
            raise


```

```python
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
        if self.exchange and hasattr(self.exchange, 'close'):
            try:
                self.exchange.close()
            except:
                pass
        self._initialized = False


class CCXTExchange(BaseExchange):
    """Implémentation concrète utilisant directement CCXT."""
    
    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Récupère le ticker d'un symbole."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            logger.error(f"Erreur fetch_ticker pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_ohlcv(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> List[List]:
        """Récupère les données OHLCV."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_ohlcv pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_orderbook(self, symbol: str, limit: int = 20) -> Dict[str, Any]:
        """Récupère le carnet d'ordres."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_order_book(symbol, limit)
        except Exception as e:
            logger.error(f"Erreur fetch_orderbook pour {self.exchange_id}/{symbol}: {e}")
            raise
    
    def fetch_trades(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Récupère les trades récents."""
        if not self.is_initialized:
            raise RuntimeError(f"Exchange {self.exchange_id} n'est pas initialisé")
        
        try:
            return self.exchange.fetch_trades(symbol, limit=limit)
        except Exception as e:
            logger.error(f"Erreur fetch_trades pour {self.exchange_id}/{symbol}: {e}")
            raise


```

```python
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


```

Modifiant `exchange_factory.py` et les autres fichiers :


```python
"""
Factory pour créer des instances d'exchanges
Pattern Factory pour centraliser la création des objets exchange

Ce module utilise le pattern Factory pour créer et configurer des instances d'exchanges.
Il charge automatiquement la configuration depuis les variables d'environnement si nécessaire.
"""

import logging
from .base_exchange import BaseExchange, CCXTExchange
import os

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)


class ExchangeFactory:
    """
    Factory pour créer des instances d'exchanges CCXT.
    
    Cette classe centralise la création des exchanges pour éviter de dupliquer
    le code de configuration. Elle peut charger la config depuis .env automatiquement.
    """
    
    # Liste des exchanges supportés (les plus populaires)
    # Cette liste sert à valider si un exchange est connu, mais CCXT supporte bien plus
    SUPPORTED_EXCHANGES = [
        'binance', 'coinbasepro', 'kraken', 'bybit', 'kucoin',
        'okx', 'okex', 'bitget', 'gate', 'huobi', 'bingx', 'mexc',
        'bitfinex', 'bitstamp', 'gemini', 'ftx', 'crypto.com'
    ]
    
    @staticmethod
    def create(exchange_id, config=None):
        """
        Crée une instance d'exchange.
        
        Cette méthode est le point d'entrée principal pour créer un exchange.
        Elle peut charger la configuration depuis .env si aucune n'est fournie.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance', 'coinbasepro')
            config: Configuration optionnelle (dictionnaire). Si None, charge depuis .env
        
        Returns:
            Instance de BaseExchange configurée (mais pas encore initialisée)
        """
        # Normaliser l'identifiant en minuscules
        exchange_id = exchange_id.lower()
        
        # Vérifier si l'exchange est dans notre liste (avertissement seulement)
        if exchange_id not in ExchangeFactory.SUPPORTED_EXCHANGES:
            logger.warning(f"Exchange {exchange_id} non supporté officiellement, tentative quand même...")
        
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
        Retourne la liste des exchanges supportés.
        
        Cette liste n'est pas exhaustive - CCXT supporte bien plus d'exchanges.
        C'est juste une liste des plus populaires pour référence.
        
        Returns:
            Liste des identifiants d'exchanges supportés
        """
        # Retourner une copie pour éviter que la liste originale soit modifiée
        return ExchangeFactory.SUPPORTED_EXCHANGES.copy()

```

Modifiant les autres fichiers. D'abord `exchange_manager.py` :


Lecture complète du fichier et réécriture sans annotations de type :


Réécriture des fichiers restants sans annotations de type, avec des commentaires :


```python
"""
Gestionnaire centralisé des exchanges
Pattern Singleton pour une instance unique partagée

Ce module implémente un gestionnaire centralisé qui maintient une seule instance
de tous les exchanges utilisés dans l'application. Cela permet d'éviter de créer
plusieurs connexions au même exchange.
"""

import logging
from .exchange_factory import ExchangeFactory
from .base_exchange import BaseExchange

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)


class ExchangeManager:
    """
    Gestionnaire centralisé pour les exchanges CCXT.
    
    Cette classe utilise le pattern Singleton pour garantir qu'il n'y a qu'une
    seule instance du gestionnaire dans toute l'application. Elle maintient
    un registre de tous les exchanges créés.
    """
    
    # Variable de classe pour stocker l'instance unique (pattern Singleton)
    _instance = None
    # Flag pour savoir si l'instance a été initialisée
    _initialized = False
    
    def __new__(cls):
        """
        Pattern Singleton - garantit une seule instance.
        
        Cette méthode est appelée avant __init__ et permet de retourner
        toujours la même instance si elle existe déjà.
        """
        if cls._instance is None:
            # Créer une nouvelle instance si elle n'existe pas
            cls._instance = super(ExchangeManager, cls).__new__(cls)
        # Retourner toujours la même instance
        return cls._instance
    
    def __init__(self):
        """
        Initialise le gestionnaire.
        
        Ne s'exécute qu'une seule fois grâce au flag _initialized.
        Initialise les structures de données pour stocker les exchanges.
        """
        if not ExchangeManager._initialized:
            # Dictionnaire pour stocker les exchanges: {exchange_id: exchange_instance}
            self.exchanges = {}
            # Liste des exchanges qui sont initialisés avec succès
            self._active_exchanges = []
            # Marquer comme initialisé
            ExchangeManager._initialized = True
            logger.info("ExchangeManager initialisé")
    
    def register_exchange(self, exchange_id, config=None, auto_init=True):
        """
        Enregistre un nouvel exchange.
        
        Cette méthode crée et enregistre un exchange. Si l'exchange existe déjà,
        retourne l'instance existante. Peut initialiser automatiquement l'exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            config: Configuration optionnelle (dictionnaire). Si None, charge depuis .env
            auto_init: Si True, initialise automatiquement l'exchange après création
        
        Returns:
            Instance de BaseExchange (l'exchange créé ou existant)
        """
        # Vérifier si l'exchange est déjà enregistré
        if exchange_id in self.exchanges:
            logger.warning(f"Exchange {exchange_id} déjà enregistré, réutilisation de l'instance")
            # Retourner l'instance existante
            return self.exchanges[exchange_id]
        
        # Créer une nouvelle instance via la factory
        exchange = ExchangeFactory.create(exchange_id, config)
        # L'enregistrer dans le dictionnaire
        self.exchanges[exchange_id] = exchange
        
        # Initialiser automatiquement si demandé
        if auto_init:
            # Tenter l'initialisation
            if exchange.initialize():
                # Ajouter à la liste des exchanges actifs si succès
                self._active_exchanges.append(exchange_id)
                logger.info(f"Exchange {exchange_id} enregistré et initialisé")
            else:
                # Logger un avertissement si échec
                logger.warning(f"Exchange {exchange_id} enregistré mais échec de l'initialisation")
        
        return exchange
    
    def register_multiple(self, exchange_ids, configs=None, auto_init=True):
        """
        Enregistre plusieurs exchanges en une fois.
        
        Utile quand on veut gérer plusieurs exchanges simultanément.
        Continue même si un exchange échoue (logger l'erreur).
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges (ex: ['binance', 'kraken'])
            configs: Dictionnaire optionnel {exchange_id: config} pour configurer chaque exchange
            auto_init: Si True, initialise automatiquement les exchanges
        
        Returns:
            Dictionnaire {exchange_id: BaseExchange} avec les exchanges enregistrés
        """
        registered = {}
        
        # Enregistrer chaque exchange un par un
        for exchange_id in exchange_ids:
            try:
                # Récupérer la config spécifique si fournie
                config = configs.get(exchange_id) if configs else None
                # Enregistrer l'exchange
                exchange = self.register_exchange(exchange_id, config, auto_init)
                # L'ajouter au résultat
                registered[exchange_id] = exchange
            except Exception as e:
                # Logger l'erreur mais continuer avec les autres
                logger.error(f"Erreur lors de l'enregistrement de {exchange_id}: {e}")
        
        return registered
    
    def get_exchange(self, exchange_id):
        """
        Récupère un exchange enregistré.
        
        Args:
            exchange_id: Identifiant de l'exchange
        
        Returns:
            Instance de BaseExchange ou None si non trouvé
        """
        # Utiliser .get() pour retourner None si l'exchange n'existe pas
        return self.exchanges.get(exchange_id)
    
    def get_active_exchanges(self):
        """
        Retourne la liste des exchanges actifs (initialisés avec succès).
        
        Returns:
            Liste des identifiants d'exchanges actifs
        """
        # Retourner une copie pour éviter que la liste originale soit modifiée
        return self._active_exchanges.copy()
    
    def initialize_exchange(self, exchange_id):
        """
        Initialise un exchange enregistré qui ne l'était pas encore.
        
        Utile pour initialiser un exchange qui a été créé avec auto_init=False.
        
        Args:
            exchange_id: Identifiant de l'exchange
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        # Récupérer l'exchange
        exchange = self.get_exchange(exchange_id)
        if exchange is None:
            logger.error(f"Exchange {exchange_id} non trouvé")
            return False
        
        # Vérifier si déjà initialisé
        if exchange.is_initialized:
            logger.info(f"Exchange {exchange_id} déjà initialisé")
            return True
        
        # Tenter l'initialisation
        if exchange.initialize():
            # Ajouter à la liste des actifs si pas déjà dedans
            if exchange_id not in self._active_exchanges:
                self._active_exchanges.append(exchange_id)
            logger.info(f"Exchange {exchange_id} initialisé avec succès")
            return True
        else:
            logger.error(f"Échec de l'initialisation de {exchange_id}")
            return False
    
    def close_exchange(self, exchange_id):
        """
        Ferme la connexion d'un exchange.
        
        Nettoie les ressources et retire l'exchange de la liste des actifs.
        
        Args:
            exchange_id: Identifiant de l'exchange à fermer
        """
        # Récupérer l'exchange
        exchange = self.get_exchange(exchange_id)
        if exchange:
            # Fermer la connexion
            exchange.close()
            # Retirer de la liste des actifs
            if exchange_id in self._active_exchanges:
                self._active_exchanges.remove(exchange_id)
            logger.info(f"Exchange {exchange_id} fermé")
    
    def close_all(self):
        """
        Ferme toutes les connexions de tous les exchanges.
        
        Utile pour nettoyer proprement à la fin de l'application.
        """
        # Parcourir tous les exchanges enregistrés
        # Utiliser list() pour créer une copie de la liste des clés
        # (car on ne peut pas modifier un dict pendant qu'on itère dessus)
        for exchange_id in list(self.exchanges.keys()):
            self.close_exchange(exchange_id)
        logger.info("Tous les exchanges fermés")
    
    def list_exchanges(self):
        """
        Retourne la liste de tous les exchanges enregistrés.
        
        Returns:
            Liste des identifiants d'exchanges enregistrés (même non initialisés)
        """
        return list(self.exchanges.keys())
    
    def is_available(self, exchange_id):
        """
        Vérifie si un exchange est disponible et initialisé.
        
        Un exchange est disponible s'il est enregistré ET initialisé avec succès.
        
        Args:
            exchange_id: Identifiant de l'exchange à vérifier
        
        Returns:
            True si l'exchange est disponible, False sinon
        """
        # Récupérer l'exchange
        exchange = self.get_exchange(exchange_id)
        # Vérifier qu'il existe et qu'il est initialisé
        return exchange is not None and exchange.is_initialized

```

```python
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
# Ces symboles sont souvent utilisés et chargés en premier
PRIORITY_SYMBOLS = [
    'BTC/USDT',  # Bitcoin
    'ETH/USDT',  # Ethereum
    'BNB/USDT',  # Binance Coin
    'SOL/USDT',  # Solana
    'XRP/USDT',  # Ripple
    'ADA/USDT',  # Cardano
    'DOGE/USDT',  # Dogecoin
    'DOT/USDT'   # Polkadot
]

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

```

Poursuivant avec les workers et le client Dispy. Compte tenu de leur taille, je vais les modifier par sections :


Réécrivant `exchanges/dispy_workers.py` et `exchanges/dispy_client.py` sans annotations de type, avec des commentaires :


Réécriture de `exchanges/dispy_workers.py` et `exchanges/dispy_client.py` :


```python
"""
Workers Dispy pour distribuer les tâches d'exchanges
Fonctions exécutables sur les nœuds du cluster Raspberry Pi

Ces fonctions sont exécutées sur les nœuds workers du cluster Dispy.
Chaque fonction est autonome : elle crée sa propre connexion à l'exchange,
exécute la tâche, et nettoie les ressources. Cela permet de distribuer
les requêtes API sur plusieurs Raspberry Pi en parallèle.
"""

import logging
import ccxt

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)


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
        exchange_class = getattr(ccxt, exchange_id.lower())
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


def fetch_ohlcv_worker(exchange_id, symbol, timeframe='1m', limit=100, config=None):
    """
    Worker pour récupérer des données OHLCV (bougies).
    
    OHLCV = Open (ouverture), High (haut), Low (bas), Close (fermeture), Volume
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole à récupérer (ex: 'BTC/USDT')
        timeframe: Période des bougies (ex: '1m', '5m', '1h', '1d')
        limit: Nombre de bougies à récupérer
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

```

Rédaction d'un résumé des modifications. `exchanges/dispy_client.py` sera mis à jour ensuite en raison de sa taille :


Rédaction de `exchanges/dispy_client.py` sans annotations de type, avec des commentaires :


```python
"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi

Ce module fournit un client haut niveau pour distribuer les tâches d'exchanges
sur un cluster Dispy. Il gère la création du cluster, la soumission des jobs,
et la récupération des résultats.
"""

import dispy
import logging
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """
    Client pour distribuer les tâches d'exchanges sur le cluster Dispy.
    
    Cette classe encapsule la logique de distribution des tâches sur le cluster.
    Elle permet de répartir les requêtes API sur plusieurs nœuds Raspberry Pi
    pour améliorer les performances et la tolérance aux pannes.
    """
    
    def __init__(self, cluster_nodes=None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (ex: ['node6.lan', 'node7.lan'])
                          Si None, utilisera la configuration par défaut
        """
        # Stocker la liste des nœuds du cluster
        self.cluster_nodes = cluster_nodes
        # Instance du cluster Dispy (sera créée lors du start())
        self.cluster = None
        # Dictionnaire des workers disponibles
        # Format: {'nom_worker': fonction_worker}
        self._workers = {
            'fetch_ticker': fetch_ticker_worker,
            'fetch_ohlcv': fetch_ohlcv_worker,
            'fetch_orderbook': fetch_orderbook_worker,
            'fetch_trades': fetch_trades_worker,
            'fetch_multiple_tickers': fetch_multiple_tickers_worker
        }
        
    def start(self, nodes=None):
        """
        Démarre le cluster Dispy.
        
        Crée le cluster Dispy avec tous les workers disponibles.
        Le cluster se connecte aux nœuds spécifiés et distribue les tâches.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
        """
        # Vérifier si le cluster est déjà démarré
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        # Utiliser les nœuds fournis ou ceux de l'initialisation
        nodes = nodes or self.cluster_nodes
        
        try:
            # Créer le cluster Dispy avec tous les workers
            # reentrant=True permet à plusieurs jobs d'utiliser la même fonction worker
            self.cluster = dispy.JobCluster(
                list(self._workers.values()),  # Liste des fonctions workers
                nodes=nodes,  # Nœuds du cluster
                ip_addr=LOCAL_IP,  # IP locale du scheduler
                reentrant=True,  # Permettre plusieurs jobs simultanés
                loglevel=logging.WARNING  # Niveau de log pour Dispy
            )
            
            logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self):
        """
        Arrête le cluster Dispy.
        
        Ferme toutes les connexions et nettoie les ressources.
        À appeler à la fin de l'utilisation du client.
        """
        if self.cluster:
            # Fermer le cluster avec un timeout de 30 secondes
            self.cluster.close(timeout=30)
            self.cluster = None
            logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func, *args, timeout=30):
        """
        Soumet un job au cluster.
        
        Cette méthode interne crée un job Dispy et le soumet au cluster.
        Le job sera exécuté sur un nœud disponible.
        
        Args:
            worker_func: Fonction worker à exécuter (ex: fetch_ticker_worker)
            *args: Arguments à passer à la fonction worker
            timeout: Timeout en secondes (non utilisé directement ici, mais dans job())
        
        Returns:
            Job Dispy qui peut être appelé pour obtenir le résultat
        """
        # Vérifier que le cluster est démarré
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        # Soumettre le job au cluster
        # dep=[worker_func] indique que cette fonction doit être disponible sur le nœud
        job = self.cluster.submit(*args, dep=[worker_func])
        return job
    
    def fetch_ticker(self, exchange_id, symbol, config=None, timeout=30):
        """
        Récupère un ticker via le cluster.
        
        Cette méthode distribue la tâche sur le cluster et attend le résultat.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            symbol: Symbole à récupérer (ex: 'BTC/USDT')
            config: Configuration optionnelle (si None, charge depuis config)
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, data (ticker) ou error
        """
        # Charger la config depuis la config centralisée si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer la config de timeout depuis la config des jobs Dispy
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        # Soumettre le job au cluster
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            # Attendre le résultat du job (bloquant jusqu'à timeout)
            result = job(timeout=timeout)
            return result
        except Exception as e:
            # En cas d'erreur (timeout, réseau, etc.), retourner un résultat d'erreur
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id, symbol, timeframe='1m', limit=100, config=None, timeout=60):
        """
        Récupère des données OHLCV (bougies) via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h', '1d')
            limit: Nombre de bougies à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, timeframe, data (ohlcv) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer le timeout configuré
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        # Soumettre le job
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id, symbol, limit=20, config=None, timeout=30):
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, data (orderbook) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer le timeout configuré
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        # Soumettre le job
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id, symbol, limit=50, config=None, timeout=45):
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, data (trades) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer le timeout configuré
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        # Soumettre le job
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id, symbols, config=None, timeout=60):
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles (ex: ['BTC/USDT', 'ETH/USDT'])
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, results (dict par symbole) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Soumettre le job
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self):
        """
        Retourne le statut du cluster.
        
        Utile pour monitorer l'état du cluster et vérifier la disponibilité des nœuds.
        
        Returns:
            Dictionnaire avec le statut du cluster (status, nodes, jobs)
        """
        # Vérifier si le cluster est démarré
        if self.cluster is None:
            return {'status': 'not_started'}
        
        # Retourner le statut du cluster
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())  # Nombre de jobs en cours/terminés
        }
    
    def __enter__(self):
        """
        Context manager entry.
        
        Permet d'utiliser le client avec 'with':
        with DispyExchangeClient() as client:
            result = client.fetch_ticker(...)
        """
        # Démarrer le cluster automatiquement
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Context manager exit.
        
        Nettoie automatiquement les ressources quand on sort du bloc 'with'.
        """
        # Arrêter le cluster automatiquement
        self.stop()

```

Modifications terminées. Résumé :

## Tâches accomplies

1. **Environnement conda créé** : `cryptocluster` avec Python 3.9

2. **Annotations de type supprimées** dans tous les fichiers :
   - `exchanges/base_exchange.py`
   - `exchanges/exchange_factory.py`
   - `exchanges/exchange_manager.py`
   - `exchanges/dispy_workers.py`
   - `exchanges/dispy_client.py`
   - `config/exchanges_config.py`

3. **Commentaires ajoutés** dans tous les fichiers :
   - Explications des fonctions et méthodes
   - Documentation des paramètres et retours
   - Notes sur les design patterns utilisés
   - Commentaires inline pour clarifier le code

Tous les fichiers sont maintenant sans annotations de type et commentés. L'environnement conda est prêt à être utilisé.

Pour activer l'environnement :
```powershell
conda activate cryptocluster
```

Puis installer les dépendances :
```powershell
pip install -r requirements.txt
```

```powershell
conda activate cryptocluster
```

```powershell
pip install -r requirements.txt
```

---

**User**

c'est quoi CCXT ?

je t'ai demander de recopier les codes sources de https://github.com/ccxt/ccxt , ou de t'en inspirer pour qu'on puisse se connecter à tout les exchanges de ce github.

---

**Cursor**

CCXT (CryptoCurrency eXchange Trading Library) est une bibliothèque open source unifiée qui permet de se connecter à plus de 100 exchanges de cryptomonnaies via une interface commune. Pour plus de détails, voir [CCXT sur GitHub](https://github.com/ccxt/ccxt) et [docs.ccxt.com](https://docs.ccxt.com).

Vérifiant la structure actuelle pour voir si nous devons cloner le code source ou si l’utilisation via pip suffit.


CCXT est une bibliothèque Python open source qui standardise l’accès à plus de 100 exchanges de cryptomonnaies.

Le code utilise déjà CCXT (`import ccxt`), mais il se limite à une liste fixe d’exchanges. Étendant pour supporter automatiquement tous les exchanges disponibles dans CCXT.


Installation de CCXT, puis modification du code pour détecter automatiquement tous les exchanges supportés :


Mise à jour du code pour détecter automatiquement tous les exchanges disponibles dans CCXT :


```python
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
    def create(exchange_id, config=None):
        """
        Crée une instance d'exchange.
        
        Cette méthode est le point d'entrée principal pour créer un exchange.
        Elle peut charger la configuration depuis .env si aucune n'est fournie.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance', 'coinbasepro')
            config: Configuration optionnelle (dictionnaire). Si None, charge depuis .env
        
        Returns:
            Instance de BaseExchange configurée (mais pas encore initialisée)
        """
        # Normaliser l'identifiant en minuscules
        exchange_id = exchange_id.lower()
        
        # Vérifier si l'exchange est dans notre liste (avertissement seulement)
        if exchange_id not in ExchangeFactory.SUPPORTED_EXCHANGES:
            logger.warning(f"Exchange {exchange_id} non supporté officiellement, tentative quand même...")
        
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
        Retourne la liste des exchanges supportés.
        
        Cette liste n'est pas exhaustive - CCXT supporte bien plus d'exchanges.
        C'est juste une liste des plus populaires pour référence.
        
        Returns:
            Liste des identifiants d'exchanges supportés
        """
        # Retourner une copie pour éviter que la liste originale soit modifiée
        return ExchangeFactory.SUPPORTED_EXCHANGES.copy()

```

```python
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
        Retourne la liste des exchanges supportés.
        
        Cette liste n'est pas exhaustive - CCXT supporte bien plus d'exchanges.
        C'est juste une liste des plus populaires pour référence.
        
        Returns:
            Liste des identifiants d'exchanges supportés
        """
        # Retourner une copie pour éviter que la liste originale soit modifiée
        return ExchangeFactory.SUPPORTED_EXCHANGES.copy()

```

```python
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

```

106 exchanges détectés. Créant un script de test et mettant à jour `__init__.py` :


```python
"""
Script pour lister tous les exchanges disponibles dans CCXT
Utile pour voir quels exchanges sont supportés
"""

from exchanges.exchange_factory import ExchangeFactory

if __name__ == "__main__":
    print("=" * 60)
    print("LISTE DE TOUS LES EXCHANGES DISPONIBLES DANS CCXT")
    print("=" * 60)
    
    # Récupérer tous les exchanges
    exchanges = ExchangeFactory.get_all_ccxt_exchanges()
    
    print(f"\nNombre total d'exchanges: {len(exchanges)}")
    print("\nListe complète:")
    print("-" * 60)
    
    # Afficher par colonnes (3 colonnes)
    cols = 3
    for i in range(0, len(exchanges), cols):
        row = exchanges[i:i+cols]
        # Formater chaque élément pour avoir la même largeur
        formatted = [f"{ex:<20}" for ex in row]
        print("  ".join(formatted))
    
    print("\n" + "=" * 60)
    print("Pour utiliser un exchange:")
    print("  from exchanges.exchange_manager import ExchangeManager")
    print("  manager = ExchangeManager()")
    print("  exchange = manager.register_exchange('binance')  # ou n'importe quel autre")
    print("=" * 60)

```

```python
"""
Module d'intégration CCXT pour DispyCluster
Gestion centralisée des exchanges de cryptomonnaies

Ce module permet de se connecter à TOUS les exchanges supportés par CCXT
(plus de 100 exchanges). Utilise la bibliothèque CCXT pour une interface unifiée.
"""

from .exchange_manager import ExchangeManager
from .exchange_factory import ExchangeFactory, get_all_ccxt_exchanges
from .base_exchange import BaseExchange

__all__ = [
    'ExchangeManager', 
    'ExchangeFactory', 
    'BaseExchange',
    'get_all_ccxt_exchanges'
]

# Fonction de convenance pour lister tous les exchanges
def get_all_ccxt_exchanges():
    """
    Fonction de convenance pour lister tous les exchanges disponibles.
    
    Returns:
        Liste de tous les identifiants d'exchanges disponibles dans CCXT
    """
    return ExchangeFactory.get_all_ccxt_exchanges()


```

Correction de l'import dans le script :


```python
"""
Script pour lister tous les exchanges disponibles dans CCXT
Utile pour voir quels exchanges sont supportés

Utilisation:
    python -m exchanges.list_all_exchanges
    ou depuis le répertoire racine:
    python exchanges/list_all_exchanges.py
"""

import sys
import os

# Ajouter le répertoire parent au path pour permettre l'import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from exchanges.exchange_factory import ExchangeFactory

if __name__ == "__main__":
    print("=" * 60)
    print("LISTE DE TOUS LES EXCHANGES DISPONIBLES DANS CCXT")
    print("=" * 60)
    
    # Récupérer tous les exchanges
    exchanges = ExchangeFactory.get_all_ccxt_exchanges()
    
    print(f"\nNombre total d'exchanges: {len(exchanges)}")
    print("\nListe complète:")
    print("-" * 60)
    
    # Afficher par colonnes (3 colonnes)
    cols = 3
    for i in range(0, len(exchanges), cols):
        row = exchanges[i:i+cols]
        # Formater chaque élément pour avoir la même largeur
        formatted = [f"{ex:<20}" for ex in row]
        print("  ".join(formatted))
    
    print("\n" + "=" * 60)
    print("Pour utiliser un exchange:")
    print("  from exchanges.exchange_manager import ExchangeManager")
    print("  manager = ExchangeManager()")
    print("  exchange = manager.register_exchange('binance')  # ou n'importe quel autre")
    print("=" * 60)


```

Correction de l'import dans `__init__.py` :


```python
"""
Module d'intégration CCXT pour DispyCluster
Gestion centralisée des exchanges de cryptomonnaies

Ce module permet de se connecter à TOUS les exchanges supportés par CCXT
(plus de 100 exchanges). Utilise la bibliothèque CCXT pour une interface unifiée.
"""

from .exchange_manager import ExchangeManager
from .exchange_factory import ExchangeFactory
from .base_exchange import BaseExchange

__all__ = [
    'ExchangeManager', 
    'ExchangeFactory', 
    'BaseExchange',
    'get_all_ccxt_exchanges'
]

# Fonction de convenance pour lister tous les exchanges
def get_all_ccxt_exchanges():
    """
    Fonction de convenance pour lister tous les exchanges disponibles.
    
    Returns:
        Liste de tous les identifiants d'exchanges disponibles dans CCXT
    """
    return ExchangeFactory.get_all_ccxt_exchanges()


```

Tout fonctionne. Rédaction d'un document résumant les changements :


```markdown
# Intégration CCXT - Support de tous les exchanges

## Qu'est-ce que CCXT ?

**CCXT** (CryptoCurrency eXchange Trading Library) est une bibliothèque open source Python (et aussi JavaScript, PHP, C#, Go) qui fournit une **interface unifiée** pour se connecter à plus de 100 exchanges de cryptomonnaies.

### Avantages de CCXT

- **Interface unifiée** : même code pour tous les exchanges
- **100+ exchanges supportés** : Binance, Coinbase, Kraken, Bybit, KuCoin, OKX, etc.
- **Fonctionnalités complètes** : récupération de prix, trades, carnets d'ordres, historique, trading, etc.
- **Maintenu activement** : communauté importante (39k+ stars sur GitHub)
- **Documentation complète** : [docs.ccxt.com](https://docs.ccxt.com)

## Ce qui a été fait

### 1. Installation de CCXT

CCXT est installé dans l'environnement conda `cryptocluster` :
```bash
pip install ccxt
```

### 2. Détection automatique de tous les exchanges

Le code a été modifié pour **détecter automatiquement TOUS les exchanges disponibles** dans CCXT, au lieu d'utiliser une liste fixe.

**Fichier modifié : `exchanges/exchange_factory.py`**

- Nouvelle méthode `get_all_ccxt_exchanges()` : détecte automatiquement tous les exchanges
- Méthode `is_exchange_available()` : vérifie si un exchange est disponible
- Méthode `create()` améliorée : supporte maintenant n'importe quel exchange CCXT

### 3. Liste complète des exchanges

**106 exchanges sont disponibles** dans CCXT, notamment :

- Binance, Binance US, Binance Coin-M, Binance USD-M
- Coinbase, Coinbase Pro, Coinbase Advanced, Coinbase International
- Kraken, Kraken Futures
- Bybit, KuCoin, KuCoin Futures
- OKX, OKX US
- Bitget, Gate.io, Huobi, MEXC, BingX
- Bitfinex, Bitstamp, Gemini, Poloniex
- Et bien d'autres...

Voir la liste complète avec :
```bash
python -m exchanges.list_all_exchanges
```

## Utilisation

### Lister tous les exchanges disponibles

```python
from exchanges.exchange_factory import ExchangeFactory

# Récupérer tous les exchanges
exchanges = ExchangeFactory.get_all_ccxt_exchanges()
print(f"Nombre d'exchanges: {len(exchanges)}")
print(exchanges)
```

### Utiliser n'importe quel exchange

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()

# Utiliser n'importe quel exchange de CCXT
exchange = manager.register_exchange('binance')        # Binance
exchange = manager.register_exchange('kraken')         # Kraken
exchange = manager.register_exchange('bitfinex')       # Bitfinex
exchange = manager.register_exchange('coinbasepro')    # Coinbase Pro
# etc. - n'importe quel des 106 exchanges !
```

### Vérifier si un exchange est disponible

```python
from exchanges.exchange_factory import ExchangeFactory

if ExchangeFactory.is_exchange_available('binance'):
    print("Binance est disponible !")
```

## Configuration

Pour utiliser un exchange, tu dois configurer ses clés API dans le fichier `.env` :

```bash
# Exemple pour Binance
BINANCE_API_KEY=ta_cle_api
BINANCE_API_SECRET=ton_secret

# Exemple pour Kraken
KRAKEN_API_KEY=ta_cle_api
KRAKEN_API_SECRET=ton_secret

# Pour un exchange non listé, utilise la convention :
# {EXCHANGE_ID}_API_KEY et {EXCHANGE_ID}_API_SECRET
# Exemple pour Bitfinex :
BITFINEX_API_KEY=ta_cle_api
BITFINEX_API_SECRET=ton_secret
```

## Différences avec l'ancienne version

### Avant
- Liste fixe de ~17 exchanges
- Impossible d'utiliser un exchange non listé
- Nécessitait de modifier le code pour ajouter un exchange

### Maintenant
- **106 exchanges automatiquement détectés**
- Utilise n'importe quel exchange CCXT directement
- Pas besoin de modifier le code pour ajouter un exchange
- Détection dynamique à partir de CCXT

## Liens utiles

- [CCXT GitHub](https://github.com/ccxt/ccxt) - 39k+ stars
- [CCXT Documentation](https://docs.ccxt.com) - Documentation officielle
- [Liste des exchanges CCXT](https://docs.ccxt.com/#/README?id=supported-cryptocurrency-exchange-markets)

## Notes importantes

1. **Pas de copie du code source CCXT** : On utilise CCXT comme bibliothèque via `pip install ccxt`. Pas besoin de copier le code source.

2. **Mise à jour automatique** : Quand CCXT ajoute un nouvel exchange, il sera automatiquement disponible sans modifier notre code.

3. **Clés API** : Chaque exchange nécessite ses propres clés API. Certains exchanges nécessitent aussi un passphrase (Coinbase, KuCoin, OKX, Bitget).

4. **Sandbox/Testnet** : Beaucoup d'exchanges supportent un mode sandbox pour tester sans risques.

```

Tout est prêt. Résumé final :

## Ce qui a été fait

### Réponse à ta question : C'est quoi CCXT ?

**CCXT** (CryptoCurrency eXchange Trading Library) est une bibliothèque Python open source qui standardise l’accès à plus de 100 exchanges de cryptomonnaies via une interface unifiée. Source : [https://github.com/ccxt/ccxt](https://github.com/ccxt/ccxt)

### Modifications apportées

1. Installation de CCXT dans l'environnement conda
2. Détection automatique des exchanges : le code détecte maintenant automatiquement tous les exchanges disponibles dans CCXT (106 exchanges)
3. Support de tous les exchanges : tu peux utiliser n'importe quel exchange supporté par CCXT, sans modifier le code

### Utilisation

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()

# Utiliser n'importe des 106 exchanges disponibles !
exchange = manager.register_exchange('binance')
exchange = manager.register_exchange('kraken')
exchange = manager.register_exchange('bitfinex')
# etc...
```

### Lister tous les exchanges

```bash
python -m exchanges.list_all_exchanges
```

### Documentation

J'ai créé `docs/ccxt_integration.md` avec tous les détails.

**Note importante** : On n'a pas besoin de copier le code source de CCXT. On l'utilise comme bibliothèque (via `pip install ccxt`), et le code détecte automatiquement tous les exchanges disponibles. C'est plus simple et plus maintenable.

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()

# Utiliser n'importe des 106 exchanges disponibles !
exchange = manager.register_exchange('binance')
exchange = manager.register_exchange('kraken')
exchange = manager.register_exchange('bitfinex')
# etc...
```

```shellscript
python -m exchanges.list_all_exchanges
```

