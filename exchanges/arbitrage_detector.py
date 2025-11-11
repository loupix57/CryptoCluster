"""
Détection d'opportunités d'arbitrage triangulaire
Récupère les paires disponibles et détecte les cycles d'arbitrage
"""

import logging
import ccxt
from collections import defaultdict

logger = logging.getLogger(__name__)


class ArbitrageDetector:
    """
    Détecte les opportunités d'arbitrage triangulaire.
    
    Exemple : EUR → BTC → ETH → XRP → EUR
    """
    
    def __init__(self, exchange_id='binance', config=None):
        """
        Initialise le détecteur d'arbitrage.
        
        Args:
            exchange_id (str): Identifiant de l'exchange (ex: 'binance')
            config (dict, optional): Configuration pour l'exchange
        """
        self.exchange_id = exchange_id
        self.config = config or {}
        self.exchange = None
        self.available_pairs = set()
        self.markets = {}
        
    def initialize(self):
        """Initialise la connexion à l'exchange et charge les marchés."""
        try:
            exchange_class = getattr(ccxt, self.exchange_id.lower())
            exchange_config = self._prepare_config()
            self.exchange = exchange_class(exchange_config)
            self.exchange.load_markets()
            
            # Récupérer toutes les paires disponibles
            self.markets = self.exchange.markets
            self.available_pairs = set(self.exchange.symbols)
            
            logger.info(f"Exchange {self.exchange_id} initialisé : {len(self.available_pairs)} paires disponibles")
            return True
            
        except Exception as e:
            logger.error(f"Erreur initialisation exchange {self.exchange_id}: {e}")
            return False
    
    def _prepare_config(self):
        """Prépare la configuration pour CCXT."""
        config = {
            'apiKey': self.config.get('api_key'),
            'secret': self.config.get('api_secret'),
            'enableRateLimit': True,
            'timeout': self.config.get('timeout', 30000),
            'options': {}
        }
        
        if self.config.get('sandbox', False):
            config['sandbox'] = True
            
        return config
    
    def get_available_pairs_by_quote(self, quote_assets=None):
        """
        Récupère les paires disponibles filtrées par quote asset.
        
        Args:
            quote_assets (list, optional): Liste des quote assets (ex: ['USDT', 'EUR', 'BTC', 'ETH'])
                                         Si None, retourne toutes les paires
        
        Returns:
            dict: {quote: [paires]} (ex: {'USDT': ['BTC/USDT', 'ETH/USDT'], 'EUR': ['BTC/EUR']})
        """
        if not self.available_pairs:
            logger.warning("Aucune paire disponible, initialiser l'exchange d'abord")
            return {}
        
        pairs_by_quote = defaultdict(list)
        
        for pair in self.available_pairs:
            try:
                # Séparer base et quote (ex: 'BTC/USDT' -> base='BTC', quote='USDT')
                parts = pair.split('/')
                if len(parts) == 2:
                    base, quote = parts
                    
                    # Filtrer par quote si demandé
                    if quote_assets is None or quote in quote_assets:
                        pairs_by_quote[quote].append(pair)
            except Exception as e:
                logger.debug(f"Erreur parsing paire {pair}: {e}")
                continue
        
        return dict(pairs_by_quote)
    
    def get_cross_pairs(self, base_assets=None):
        """
        Récupère les paires croisées (ex: BTC/ETH, ETH/XRP).
        
        Args:
            base_assets (list, optional): Liste des base assets à rechercher
                                        (ex: ['BTC', 'ETH', 'XRP'])
        
        Returns:
            list: Liste des paires croisées disponibles
        """
        if not self.available_pairs:
            return []
        
        cross_pairs = []
        base_assets = set(base_assets) if base_assets else set()
        
        for pair in self.available_pairs:
            try:
                parts = pair.split('/')
                if len(parts) == 2:
                    base, quote = parts
                    
                    # Une paire croisée = base ET quote sont des cryptos (pas stablecoins)
                    # Exclure les stablecoins classiques
                    stablecoins = {'USDT', 'USDC', 'BUSD', 'TUSD', 'DAI', 'EUR', 'USD', 'GBP'}
                    
                    if base not in stablecoins and quote not in stablecoins:
                        # Si base_assets spécifié, filtrer
                        if not base_assets or (base in base_assets and quote in base_assets):
                            cross_pairs.append(pair)
            except Exception as e:
                logger.debug(f"Erreur parsing paire {pair}: {e}")
                continue
        
        return cross_pairs
    
    def filter_desired_pairs(self, desired_pairs):
        """
        Filtre les paires désirées pour ne garder que celles disponibles sur l'exchange.
        
        Args:
            desired_pairs (list): Liste des paires désirées (ex: ['BTC/USDT', 'BTC/EUR'])
        
        Returns:
            list: Liste des paires disponibles
        """
        if not self.available_pairs:
            return []
        
        available = [pair for pair in desired_pairs if pair in self.available_pairs]
        unavailable = [pair for pair in desired_pairs if pair not in self.available_pairs]
        
        if unavailable:
            logger.info(f"Paires non disponibles sur {self.exchange_id}: {unavailable}")
        
        logger.info(f"Paires disponibles: {len(available)}/{len(desired_pairs)}")
        return available
    
    def find_arbitrage_cycles(self, start_asset='EUR', min_cycle_length=3, max_cycle_length=4):
        """
        Trouve les cycles d'arbitrage possibles.
        
        Args:
            start_asset (str): Asset de départ (ex: 'EUR', 'USDT')
            min_cycle_length (int): Longueur minimale du cycle (nombre de trades)
            max_cycle_length (int): Longueur maximale du cycle
        
        Returns:
            list: Liste des cycles trouvés (ex: [['EUR', 'BTC', 'ETH', 'EUR']])
        """
        if not self.available_pairs:
            logger.warning("Aucune paire disponible")
            return []
        
        # Construire le graphe des paires disponibles
        graph = self._build_trading_graph()
        
        # Trouver les cycles depuis start_asset
        cycles = []
        visited = set()
        
        def dfs(current_asset, path, remaining_steps):
            """Recherche en profondeur pour trouver les cycles."""
            if remaining_steps == 0:
                # On a atteint la longueur max, vérifier si on peut revenir au start
                if current_asset in graph.get(start_asset, []):
                    cycle = path + [start_asset]
                    cycles.append(cycle)
                return
            
            if current_asset not in graph:
                return
            
            # Visiter les voisins
            for next_asset in graph[current_asset]:
                if next_asset not in visited or (remaining_steps == 1 and next_asset == start_asset):
                    visited.add(next_asset)
                    dfs(next_asset, path + [next_asset], remaining_steps - 1)
                    visited.discard(next_asset)
        
        # Chercher les cycles de longueur min_cycle_length à max_cycle_length
        for length in range(min_cycle_length, max_cycle_length + 1):
            visited.clear()
            visited.add(start_asset)
            dfs(start_asset, [start_asset], length - 1)
        
        return cycles
    
    def _build_trading_graph(self):
        """
        Construit un graphe des paires disponibles.
        
        Returns:
            dict: {asset: [assets_accessible]} (ex: {'EUR': ['BTC'], 'BTC': ['ETH', 'USDT']})
        """
        graph = defaultdict(set)
        
        for pair in self.available_pairs:
            try:
                parts = pair.split('/')
                if len(parts) == 2:
                    base, quote = parts
                    # On peut acheter base avec quote
                    graph[quote].add(base)
                    # On peut aussi acheter quote avec base (paire inverse)
                    # Mais seulement si la paire inverse existe
                    inverse_pair = f"{quote}/{base}"
                    if inverse_pair in self.available_pairs:
                        graph[base].add(quote)
            except Exception as e:
                logger.debug(f"Erreur parsing paire {pair}: {e}")
                continue
        
        return {k: list(v) for k, v in graph.items()}
    
    def calculate_arbitrage_profit(self, cycle, prices):
        """
        Calcule le profit potentiel d'un cycle d'arbitrage.
        
        Args:
            cycle (list): Cycle d'arbitrage (ex: ['EUR', 'BTC', 'ETH', 'EUR'])
            prices (dict): Prix des paires (ex: {'BTC/EUR': 50000, 'ETH/BTC': 0.05, 'ETH/EUR': 2500})
        
        Returns:
            dict: {'profit_percent': float, 'profit_absolute': float, 'cycle': list}
        """
        if len(cycle) < 3:
            return None
        
        # Capital initial (1 unité de l'asset de départ)
        capital = 1.0
        start_asset = cycle[0]
        
        # Simuler le cycle
        for i in range(len(cycle) - 1):
            current_asset = cycle[i]
            next_asset = cycle[i + 1]
            
            # Trouver la paire pour convertir current -> next
            pair = f"{next_asset}/{current_asset}"
            inverse_pair = f"{current_asset}/{next_asset}"
            
            if pair in prices:
                # Acheter next_asset avec current_asset
                price = prices[pair]
                capital = capital / price
            elif inverse_pair in prices:
                # Acheter next_asset avec current_asset (paire inverse)
                price = prices[inverse_pair]
                capital = capital * price
            else:
                # Paire non disponible
                logger.warning(f"Paire manquante pour {current_asset} -> {next_asset}")
                return None
        
        # Calculer le profit
        profit_absolute = capital - 1.0
        profit_percent = profit_absolute * 100
        
        return {
            'profit_percent': profit_percent,
            'profit_absolute': profit_absolute,
            'cycle': cycle,
            'final_capital': capital
        }
    
    def get_all_available_pairs_for_collection(self):
        """
        Récupère toutes les paires disponibles utiles pour la collecte.
        
        Inclut :
        - Paires USDT principales
        - Paires EUR
        - Paires croisées
        
        Returns:
            list: Liste des paires à collecter
        """
        if not self.available_pairs:
            return []
        
        # Quote assets d'intérêt
        quote_assets = ['USDT', 'EUR', 'BTC', 'ETH', 'BNB']
        
        # Récupérer les paires par quote
        pairs_by_quote = self.get_available_pairs_by_quote(quote_assets)
        
        # Récupérer les paires croisées
        cross_pairs = self.get_cross_pairs(['BTC', 'ETH', 'XRP', 'BNB', 'SOL', 'ADA', 'DOT'])
        
        # Combiner toutes les paires
        all_pairs = set()
        
        # Ajouter les paires USDT principales
        usdt_pairs = pairs_by_quote.get('USDT', [])
        # Filtrer pour garder les principales
        main_cryptos = ['BTC', 'ETH', 'BNB', 'SOL', 'XRP', 'ADA', 'DOGE', 'DOT', 
                       'MATIC', 'LINK', 'AVAX', 'UNI', 'LTC', 'ATOM']
        for pair in usdt_pairs:
            base = pair.split('/')[0]
            if base in main_cryptos:
                all_pairs.add(pair)
        
        # Ajouter toutes les paires EUR
        all_pairs.update(pairs_by_quote.get('EUR', []))
        
        # Ajouter les paires croisées
        all_pairs.update(cross_pairs)
        
        # Ajouter les paires de référence
        if 'EUR/USDT' in self.available_pairs:
            all_pairs.add('EUR/USDT')
        if 'EUR/USDC' in self.available_pairs:
            all_pairs.add('EUR/USDC')
        
        return sorted(list(all_pairs))

