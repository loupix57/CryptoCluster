"""
Factory pour créer des stratégies (Factory Pattern)
"""

from .base_strategy import BaseStrategy
from .candlestick_strategies import (
    EngulfingStrategy,
    HammerShootingStarStrategy,
    ThreeSoldiersCrowsStrategy,
    CombinedCandlestickStrategy
)
import logging

logger = logging.getLogger(__name__)


# Import des stratégies existantes (à adapter)
# Note: Les workers de stratégies sont maintenant dans exchanges.workers.strategy_workers
try:
    from exchanges.workers.strategy_workers import backtest_strategy_worker as _execute_strategy
except ImportError:
    # Fallback vers l'ancien module si le nouveau n'existe pas
    try:
        from exchanges.dispy_strategy_workers import _execute_strategy
    except ImportError:
        pass


class StrategyFactory:
    """
    Factory pour créer des instances de stratégies (Factory Pattern).
    
    Permet de créer des stratégies de manière centralisée et extensible.
    """
    
    # Registre des stratégies disponibles
    _strategies = {
        # Stratégies basées sur chandelles
        'engulfing': EngulfingStrategy,
        'hammer_shooting_star': HammerShootingStarStrategy,
        'three_soldiers_crows': ThreeSoldiersCrowsStrategy,
        'combined_candlestick': CombinedCandlestickStrategy,
    }
    
    @classmethod
    def register_strategy(cls, name, strategy_class):
        """
        Enregistre une nouvelle stratégie dans la factory.
        
        Args:
            name: Nom de la stratégie
            strategy_class: Classe de la stratégie
        """
        cls._strategies[name] = strategy_class
        logger.info(f"Stratégie '{name}' enregistrée")
    
    @classmethod
    def create(cls, strategy_name, params=None):
        """
        Crée une instance de stratégie.
        
        Args:
            strategy_name: Nom de la stratégie
            params: Paramètres de la stratégie
        
        Returns:
            Instance de la stratégie ou None si non trouvée
        """
        # strategy_name: chaîne, params: dict optionnel
        strategy_class = cls._strategies.get(strategy_name.lower())
        
        if strategy_class is None:
            logger.warning(f"Stratégie '{strategy_name}' non trouvée")
            return None
        
        try:
            return strategy_class(params=params)
        except Exception as e:
            logger.error(f"Erreur lors de la création de la stratégie '{strategy_name}': {e}")
            return None
    
    @classmethod
    def list_strategies(cls):
        """
        Liste toutes les stratégies disponibles.
        
        Returns:
            Liste des noms de stratégies
        """
        return list(cls._strategies.keys())
    
    @classmethod
    def is_strategy_available(cls, strategy_name):
        """
        Vérifie si une stratégie est disponible.
        
        Args:
            strategy_name: Nom de la stratégie
        
        Returns:
            True si la stratégie est disponible
        """
        return strategy_name.lower() in cls._strategies


# Fonction helper pour compatibilité avec l'ancien code
def create_strategy(strategy_name, params=None):
    """
    Fonction helper pour créer une stratégie.
    
    Args:
        strategy_name: Nom de la stratégie
        params: Paramètres de la stratégie
    
    Returns:
        Instance de la stratégie
    """
    return StrategyFactory.create(strategy_name, params)

