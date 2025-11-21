"""
Workers de stratégies pour le calcul d'indicateurs et backtesting

Ce module réexporte les workers de stratégies depuis exchanges/dispy_strategy_workers.py
pour maintenir la compatibilité avec l'architecture modulaire.

Les workers sont des fonctions qui s'exécutent sur les nœuds du cluster Dispy
pour calculer des indicateurs techniques et effectuer des backtests de stratégies.
"""

# Réexporter les workers depuis dispy_strategy_workers
from exchanges.dispy_strategy_workers import (
    calculate_indicator_worker,
    backtest_strategy_worker
)

__all__ = [
    'calculate_indicator_worker',
    'backtest_strategy_worker'
]

