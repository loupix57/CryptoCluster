"""
Wrapper pour les workers de stockage Dispy
Ce module charge dynamiquement les fonctions sans dépendre du module source
pour éviter les problèmes d'import avec Dispy
"""

import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH en premier
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')

# Charger dynamiquement les fonctions depuis le module
def _load_storage_workers():
    """Charge les fonctions workers depuis le module"""
    try:
        import exchanges.dispy_storage_workers as storage_workers
        return storage_workers
    except ImportError:
        # Si l'import échoue, essayer de charger directement depuis le fichier
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "dispy_storage_workers",
            "/opt/cryptocluster/exchanges/dispy_storage_workers.py"
        )
        if spec and spec.loader:
            storage_workers = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(storage_workers)
            return storage_workers
        raise

# Charger le module une fois
_storage_workers_module = None

def get_collect_ticker_worker():
    """Retourne collect_ticker_worker"""
    global _storage_workers_module
    if _storage_workers_module is None:
        _storage_workers_module = _load_storage_workers()
    return _storage_workers_module.collect_ticker_worker

def get_sync_redis_to_influx_worker():
    """Retourne sync_redis_to_influx_worker"""
    global _storage_workers_module
    if _storage_workers_module is None:
        _storage_workers_module = _load_storage_workers()
    return _storage_workers_module.sync_redis_to_influx_worker

def get_collect_trades_worker():
    """Retourne collect_trades_worker"""
    global _storage_workers_module
    if _storage_workers_module is None:
        _storage_workers_module = _load_storage_workers()
    return _storage_workers_module.collect_trades_worker

def get_calculate_candles_worker():
    """Retourne calculate_candles_worker"""
    global _storage_workers_module
    if _storage_workers_module is None:
        _storage_workers_module = _load_storage_workers()
    return _storage_workers_module.calculate_candles_worker

# Exporter les fonctions directement pour compatibilité
try:
    _module = _load_storage_workers()
    collect_ticker_worker = _module.collect_ticker_worker
    sync_redis_to_influx_worker = _module.sync_redis_to_influx_worker
    collect_trades_worker = _module.collect_trades_worker
    calculate_candles_worker = _module.calculate_candles_worker
except:
    # Si le chargement échoue, définir des fonctions vides qui lèveront une erreur
    def _error_func(*args, **kwargs):
        raise RuntimeError("Impossible de charger les workers de stockage")
    collect_ticker_worker = _error_func
    sync_redis_to_influx_worker = _error_func
    collect_trades_worker = _error_func
    calculate_candles_worker = _error_func

