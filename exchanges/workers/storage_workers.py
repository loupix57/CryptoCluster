"""
Workers de stockage pour la collecte et synchronisation des données

Ce module réexporte les workers de stockage depuis exchanges/dispy_storage_workers.py
pour maintenir la compatibilité avec l'architecture modulaire.

Les workers sont des fonctions qui s'exécutent sur les nœuds du cluster Dispy
pour collecter des données depuis les exchanges et les stocker dans Redis/InfluxDB.
"""

# Réexporter les workers depuis dispy_storage_workers
# Cela permet de garder une structure modulaire tout en réutilisant le code existant
from exchanges.dispy_storage_workers import (
    collect_ticker_worker,
    collect_trades_worker,
    sync_redis_to_influx_worker,
    calculate_candles_worker
)

__all__ = [
    'collect_ticker_worker',
    'collect_trades_worker',
    'sync_redis_to_influx_worker',
    'calculate_candles_worker'
]

