"""
Workers de trading pour l'exécution d'ordres

Ce module réexporte les workers de trading depuis exchanges/dispy_trading_workers.py
pour maintenir la compatibilité avec l'architecture modulaire.

Les workers sont des fonctions qui s'exécutent sur les nœuds du cluster Dispy
pour créer, annuler et gérer des ordres de trading sur les exchanges.
"""

# Réexporter les workers depuis dispy_trading_workers
from exchanges.dispy_trading_workers import (
    create_order_worker,
    cancel_order_worker,
    fetch_order_worker,
    fetch_open_orders_worker,
    execute_signal_worker
)

__all__ = [
    'create_order_worker',
    'cancel_order_worker',
    'fetch_order_worker',
    'fetch_open_orders_worker',
    'execute_signal_worker'
]

