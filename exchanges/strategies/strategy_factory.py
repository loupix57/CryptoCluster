"""
Factory pour créer des stratégies (Factory Pattern)
"""

from typing import Dict, Type, Optional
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
    _strategies: Dict[str, Type[BaseStrategy]] = {
        # Stratégies basées sur chandelles
        'engulfing': EngulfingStrategy,
        'hammer_shooting_star': HammerShootingStarStrategy,
        'three_soldiers_crows': ThreeSoldiersCrowsStrategy,
        'combined_candlestick': CombinedCandlestickStrategy,
    }
    
    @classmethod
    def register_strategy(cls, name: str, strategy_class: Type[BaseStrategy]):
        """
        Enregistre une nouvelle stratégie dans la factory.
        
        Args:
            name: Nom de la stratégie
            strategy_class: Classe de la stratégie
        """
        cls._strategies[name] = strategy_class
        logger.info(f"Stratégie '{name}' enregistrée")
    
    @classmethod
    def create(cls, strategy_name: str, params: Dict = None) -> Optional[BaseStrategy]:
        """
        Crée une instance de stratégie.
        
        Args:
            strategy_name: Nom de la stratégie
            params: Paramètres de la stratégie
        
        Returns:
            Instance de la stratégie ou None si non trouvée
        """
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
    def list_strategies(cls) -> list:
        """
        Liste toutes les stratégies disponibles.
        
        Returns:
            Liste des noms de stratégies
        """
        return list(cls._strategies.keys())
    
    @classmethod
    def is_strategy_available(cls, strategy_name: str) -> bool:
        """
        Vérifie si une stratégie est disponible.
        
        Args:
            strategy_name: Nom de la stratégie
        
        Returns:
            True si la stratégie est disponible
        """
        return strategy_name.lower() in cls._strategies


# Fonction helper pour compatibilité avec l'ancien code
def create_strategy(strategy_name: str, params: Dict = None) -> Optional[BaseStrategy]:
    """
    Fonction helper pour créer une stratégie.
    
    Args:
        strategy_name: Nom de la stratégie
        params: Paramètres de la stratégie
    
    Returns:
        Instance de la stratégie
    """
    return StrategyFactory.create(strategy_name, params)

