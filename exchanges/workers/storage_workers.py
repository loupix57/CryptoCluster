"""
Workers de stockage pour la collecte et synchronisation des données

Ce module réexporte les workers de stockage depuis exchanges/dispy_storage_workers.py
pour maintenir la compatibilité avec l'architecture modulaire.

Les workers sont des fonctions qui s'exécutent sur les nœuds du cluster Dispy
pour collecter des données depuis les exchanges et les stocker dans Redis/InfluxDB.
"""

# Ajouter le répertoire racine au PYTHONPATH si nécessaire
import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH en premier (pour les nœuds distants)
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')

# Détecter le répertoire racine du projet
_project_root = None
for path in sys.path:
    if os.path.exists(os.path.join(path, 'exchanges', 'dispy_storage_workers.py')):
        _project_root = path
        break

if _project_root is None:
    known_paths = ['/opt/cryptocluster', '/home/pi/Documents/CryptoCluster', os.getcwd()]
    for known_path in known_paths:
        if os.path.exists(os.path.join(known_path, 'exchanges', 'dispy_storage_workers.py')):
            _project_root = known_path
            if _project_root not in sys.path:
                sys.path.insert(0, _project_root)
            break

# Réexporter les workers depuis dispy_storage_workers
# Utiliser importlib pour gérer les imports de manière robuste
try:
    import importlib.util
    if _project_root:
        module_path = os.path.join(_project_root, 'exchanges', 'dispy_storage_workers.py')
        if os.path.exists(module_path):
            spec = importlib.util.spec_from_file_location("dispy_storage_workers", module_path)
            if spec and spec.loader:
                dispy_storage_workers = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(dispy_storage_workers)
                collect_ticker_worker = dispy_storage_workers.collect_ticker_worker
                collect_trades_worker = dispy_storage_workers.collect_trades_worker
                sync_redis_to_influx_worker = dispy_storage_workers.sync_redis_to_influx_worker
                calculate_candles_worker = dispy_storage_workers.calculate_candles_worker
            else:
                raise ImportError("Could not load spec")
        else:
            raise ImportError(f"Module file not found: {module_path}")
    else:
        # Fallback : essayer d'importer directement
        from exchanges.dispy_storage_workers import (
            collect_ticker_worker,
            collect_trades_worker,
            sync_redis_to_influx_worker,
            calculate_candles_worker
        )
except Exception as e:
    # Dernier recours : importer depuis le répertoire exchanges
    try:
        exchanges_dir = os.path.join(_project_root or '.', 'exchanges')
        if exchanges_dir not in sys.path:
            sys.path.insert(0, exchanges_dir)
        import dispy_storage_workers
        collect_ticker_worker = dispy_storage_workers.collect_ticker_worker
        collect_trades_worker = dispy_storage_workers.collect_trades_worker
        sync_redis_to_influx_worker = dispy_storage_workers.sync_redis_to_influx_worker
        calculate_candles_worker = dispy_storage_workers.calculate_candles_worker
    except Exception as e2:
        # Si tout échoue, définir des fonctions stub pour éviter les erreurs d'import
        def collect_ticker_worker(*args, **kwargs):
            raise ImportError(f"Could not import collect_ticker_worker: {e}, {e2}")
        def collect_trades_worker(*args, **kwargs):
            raise ImportError(f"Could not import collect_trades_worker: {e}, {e2}")
        def sync_redis_to_influx_worker(*args, **kwargs):
            raise ImportError(f"Could not import sync_redis_to_influx_worker: {e}, {e2}")
        def calculate_candles_worker(*args, **kwargs):
            raise ImportError(f"Could not import calculate_candles_worker: {e}, {e2}")

__all__ = [
    'collect_ticker_worker',
    'collect_trades_worker',
    'sync_redis_to_influx_worker',
    'calculate_candles_worker'
]

