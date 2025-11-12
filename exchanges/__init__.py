"""
Module d'intégration CCXT pour DispyCluster
Gestion centralisée des exchanges de cryptomonnaies

Ce module permet de se connecter à TOUS les exchanges supportés par CCXT
(plus de 100 exchanges). Utilise la bibliothèque CCXT pour une interface unifiée.
"""

# IMPORTANT: Ajouter /opt/cryptocluster au PYTHONPATH dès l'import du package
# Cela permet à Dispy d'importer exchanges.dispy_storage_workers même si
# le PYTHONPATH n'est pas configuré au moment de l'import
import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH si disponible (pour les nœuds distants)
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')

# Imports paresseux pour éviter que Dispy essaie de résoudre les dépendances
# lors de la sérialisation des fonctions worker
__all__ = [
    'ExchangeManager', 
    'ExchangeFactory', 
    'BaseExchange',
    'get_all_ccxt_exchanges'
]

# Lazy imports pour éviter les problèmes avec Dispy
def _lazy_import():
    """Import paresseux des modules pour éviter les problèmes avec Dispy"""
    from .core.exchange_manager import ExchangeManager
    from .core.exchange_factory import ExchangeFactory
    from .core.base_exchange import BaseExchange
    return ExchangeManager, ExchangeFactory, BaseExchange

# Proxy pour les imports
def __getattr__(name):
    if name in ('ExchangeManager', 'ExchangeFactory', 'BaseExchange'):
        ExchangeManager, ExchangeFactory, BaseExchange = _lazy_import()
        if name == 'ExchangeManager':
            return ExchangeManager
        elif name == 'ExchangeFactory':
            return ExchangeFactory
        elif name == 'BaseExchange':
            return BaseExchange
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

# Fonction de convenance pour lister tous les exchanges
def get_all_ccxt_exchanges():
    """
    Fonction de convenance pour lister tous les exchanges disponibles.
    
    Returns:
        Liste de tous les identifiants d'exchanges disponibles dans CCXT
    """
    _, ExchangeFactory, _ = _lazy_import()
    return ExchangeFactory.get_all_ccxt_exchanges()

