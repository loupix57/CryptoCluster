"""
Modèles SQLAlchemy pour la base de données

Importe tous les modèles pour que SQLAlchemy les détecte
"""

from database.models.crypto import CryptoMetadata, CryptoContract, CryptoRelationship, CryptoPlatform
from database.models.exchange import Exchange, TradingPair
from database.models.strategy import Strategy, Signal
from database.models.trade import Trade, Position
from database.models.performance import StrategyPerformance

__all__ = [
    "CryptoMetadata",
    "CryptoContract",
    "CryptoRelationship",
    "CryptoPlatform",
    "Exchange",
    "TradingPair",
    "Strategy",
    "Signal",
    "Trade",
    "Position",
    "StrategyPerformance",
]

