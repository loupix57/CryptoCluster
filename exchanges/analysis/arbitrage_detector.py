"""
Détecteur d'arbitrage pour trouver les opportunités de trading

Ce module détecte les opportunités d'arbitrage en analysant les paires disponibles
sur un exchange et en trouvant des cycles de conversion possibles.

Par exemple, un cycle d'arbitrage pourrait être:
EUR → BTC → USDT → EUR
Si le taux de change final est supérieur à 1, il y a une opportunité d'arbitrage.
"""

import logging
import ccxt
from collections import defaultdict

logger = logging.getLogger(__name__)


class ArbitrageDetector:
    """
    Détecteur d'arbitrage pour trouver les opportunités de trading.
    
    Cette classe analyse les paires disponibles sur un exchange et trouve
    des cycles de conversion possibles qui pourraient générer un profit.
    
    Exemple d'utilisation:
        detector = ArbitrageDetector('binance', config)
        if detector.initialize():
            pairs = detector.filter_desired_pairs(['BTC/USDT', 'ETH/USDT'])
            cycles = detector.find_arbitrage_cycles('USDT', min_cycle_length=3, max_cycle_length=4)
    """
    
    def __init__(self, exchange_id, config=None):
        """
        Initialise le détecteur d'arbitrage.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            config: Configuration pour CCXT (dictionnaire avec api_key, api_secret, etc.)
                   Si None, utilise une configuration vide (lecture seule)
        """
        self.exchange_id = exchange_id
        self.config = config or {}
        self.exchange = None
        self.available_pairs = set()  # Ensemble des paires disponibles
        self.markets = {}  # Dictionnaire des marchés (pour accès rapide)
        
    def initialize(self):
        """
        Initialise le détecteur en se connectant à l'exchange et en chargeant les paires.
        
        Cette méthode:
        1. Crée une connexion à l'exchange via CCXT
        2. Charge les marchés disponibles
        3. Extrait toutes les paires disponibles
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        try:
            logger.info(f"Initialisation du détecteur d'arbitrage pour {self.exchange_id}...")
            
            # Créer l'exchange CCXT
            exchange_class = getattr(ccxt, self.exchange_id)
            
            # Préparer la configuration pour CCXT
            ccxt_config = {
                'apiKey': self.config.get('api_key'),
                'secret': self.config.get('api_secret'),
                'enableRateLimit': True,
                'timeout': self.config.get('timeout', 30000),
                'options': {}
            }
            
            # Gestion du sandbox/testnet
            if self.config.get('sandbox', False):
                ccxt_config['sandbox'] = True
            
            # Options spécifiques par exchange
            if self.exchange_id == 'coinbasepro':
                ccxt_config['password'] = self.config.get('passphrase')
            elif self.exchange_id in ['okx', 'okex']:
                ccxt_config['password'] = self.config.get('passphrase')
            elif self.exchange_id == 'kucoin':
                ccxt_config['password'] = self.config.get('passphrase')
            elif self.exchange_id == 'bitget':
                ccxt_config['password'] = self.config.get('passphrase')
            elif self.exchange_id == 'bybit':
                if self.config.get('testnet', False):
                    ccxt_config['options']['defaultType'] = 'test'
            
            # Créer l'instance de l'exchange
            self.exchange = exchange_class(ccxt_config)
            
            # Charger les marchés (liste toutes les paires disponibles)
            logger.info(f"Chargement des marchés depuis {self.exchange_id}...")
            self.markets = self.exchange.load_markets()
            
            # Extraire toutes les paires disponibles
            self.available_pairs = set(self.markets.keys())
            
            logger.info(f"✅ {len(self.available_pairs)} paires disponibles sur {self.exchange_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'initialisation du détecteur d'arbitrage: {e}")
            logger.error(f"   Exchange: {self.exchange_id}")
            logger.error(f"   Vérifie que CCXT est installé et que tu peux te connecter à l'exchange")
            return False
    
    def filter_desired_pairs(self, desired_pairs):
        """
        Filtre les paires désirées pour ne garder que celles disponibles sur l'exchange.
        
        Args:
            desired_pairs: Liste des paires désirées (ex: ['BTC/USDT', 'ETH/USDT'])
        
        Returns:
            Liste des paires désirées qui sont disponibles sur l'exchange
        """
        if not self.available_pairs:
            logger.warning("Aucune paire disponible, initialise d'abord le détecteur")
            return []
        
        # Filtrer pour ne garder que les paires disponibles
        available = [pair for pair in desired_pairs if pair in self.available_pairs]
        
        logger.info(f"Paires filtrées: {len(available)}/{len(desired_pairs)} disponibles")
        
        return available
    
    def find_arbitrage_cycles(self, start_asset='USDT', min_cycle_length=3, max_cycle_length=4):
        """
        Trouve les cycles d'arbitrage possibles à partir d'un asset de départ.
        
        Un cycle d'arbitrage est une séquence de conversions qui revient à l'asset de départ.
        Par exemple: USDT → BTC → ETH → USDT
        
        Args:
            start_asset: Asset de départ (ex: 'USDT', 'EUR', 'BTC')
            min_cycle_length: Longueur minimale du cycle (nombre de conversions)
            max_cycle_length: Longueur maximale du cycle
        
        Returns:
            Liste de cycles, chaque cycle est une liste d'assets
            Exemple: [['USDT', 'BTC', 'ETH', 'USDT'], ...]
        """
        if not self.available_pairs:
            logger.warning("Aucune paire disponible, initialise d'abord le détecteur")
            return []
        
        logger.info(f"Recherche de cycles d'arbitrage pour {start_asset} (longueur {min_cycle_length}-{max_cycle_length})...")
        
        # Construire un graphe de conversion
        # graph[asset1] = [asset2, asset3, ...] signifie qu'on peut convertir asset1 vers asset2, asset3, etc.
        graph = defaultdict(set)
        
        # Parcourir toutes les paires pour construire le graphe
        for pair in self.available_pairs:
            # Les paires sont au format 'BASE/QUOTE' (ex: 'BTC/USDT')
            # On peut convertir BASE → QUOTE et QUOTE → BASE (via la paire inverse)
            try:
                base, quote = pair.split('/')
                graph[base].add(quote)
                graph[quote].add(base)
            except ValueError:
                # Ignorer les paires au format non standard
                continue
        
        # Recherche de cycles avec DFS (Depth-First Search)
        cycles = []
        
        def dfs(current_asset, path, visited_edges):
            """
            Recherche en profondeur pour trouver les cycles.
            
            Args:
                current_asset: Asset actuel dans le chemin
                path: Chemin actuel (liste d'assets)
                visited_edges: Ensemble des arêtes visitées (pour éviter les cycles simples)
            """
            # Si on a atteint la longueur maximale, arrêter
            if len(path) > max_cycle_length:
                return
            
            # Si on est revenu au point de départ et que le cycle est assez long
            if current_asset == start_asset and len(path) >= min_cycle_length:
                cycles.append(path[:])  # Copier le chemin
                return
            
            # Explorer les assets accessibles depuis l'asset actuel
            for next_asset in graph.get(current_asset, []):
                # Créer une clé unique pour l'arête (pour éviter les allers-retours)
                edge = tuple(sorted([current_asset, next_asset]))
                
                # Éviter de revisiter la même arête dans le même chemin
                if edge not in visited_edges:
                    # Ajouter l'asset au chemin et l'arête aux arêtes visitées
                    path.append(next_asset)
                    visited_edges.add(edge)
                    
                    # Continuer la recherche
                    dfs(next_asset, path, visited_edges)
                    
                    # Retirer l'asset et l'arête (backtracking)
                    path.pop()
                    visited_edges.remove(edge)
        
        # Démarrer la recherche depuis l'asset de départ
        dfs(start_asset, [start_asset], set())
        
        logger.info(f"Trouvé {len(cycles)} cycles d'arbitrage pour {start_asset}")
        
        return cycles
    
    def get_available_pairs(self):
        """
        Retourne l'ensemble des paires disponibles sur l'exchange.
        
        Returns:
            Ensemble des paires disponibles (ex: {'BTC/USDT', 'ETH/USDT', ...})
        """
        return self.available_pairs.copy()
    
    def close(self):
        """
        Ferme la connexion à l'exchange et nettoie les ressources.
        
        Important: Appelle cette méthode quand tu n'as plus besoin du détecteur
        pour libérer les ressources.
        """
        if self.exchange:
            try:
                self.exchange.close()
            except:
                pass
            self.exchange = None

