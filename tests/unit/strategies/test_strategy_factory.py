"""
Tests unitaires pour StrategyFactory
"""

import pytest
from exchanges.strategies.strategy_factory import StrategyFactory
from exchanges.strategies.candlestick_strategies import (
    EngulfingStrategy,
    HammerShootingStarStrategy,
    ThreeSoldiersCrowsStrategy
)


class TestStrategyFactory:
    """
    Tests pour StrategyFactory.
    """
    
    def test_create_engulfing_strategy(self):
        """
        Test la création d'une EngulfingStrategy.
        """
        strategy = StrategyFactory.create('engulfing')
        
        assert strategy is not None
        assert isinstance(strategy, EngulfingStrategy)
        # Le nom peut varier selon l'implémentation
        assert hasattr(strategy, 'name')
    
    def test_create_hammer_shooting_star_strategy(self):
        """
        Test la création d'une HammerShootingStarStrategy.
        """
        strategy = StrategyFactory.create('hammer_shooting_star')
        
        assert strategy is not None
        assert isinstance(strategy, HammerShootingStarStrategy)
    
    def test_create_three_soldiers_crows_strategy(self):
        """
        Test la création d'une ThreeSoldiersCrowsStrategy.
        """
        strategy = StrategyFactory.create('three_soldiers_crows')
        
        assert strategy is not None
        assert isinstance(strategy, ThreeSoldiersCrowsStrategy)
    
    def test_create_unknown_strategy(self):
        """
        Test qu'une stratégie inconnue retourne None.
        """
        strategy = StrategyFactory.create('unknown_strategy')
        
        assert strategy is None
    
    def test_list_strategies(self):
        """
        Test la récupération de la liste des stratégies supportées.
        """
        strategies = StrategyFactory.list_strategies()
        
        assert isinstance(strategies, list)
        assert 'engulfing' in strategies
        assert 'hammer_shooting_star' in strategies
        assert 'three_soldiers_crows' in strategies
    
    def test_create_multiple_strategies(self):
        """
        Test la création de plusieurs stratégies.
        """
        strategy_names = ['engulfing', 'hammer_shooting_star']
        strategies = {}
        for name in strategy_names:
            strategy = StrategyFactory.create(name)
            if strategy:
                strategies[name] = strategy
        
        assert len(strategies) == 2
        assert 'engulfing' in strategies
        assert 'hammer_shooting_star' in strategies
        assert isinstance(strategies['engulfing'], EngulfingStrategy)

