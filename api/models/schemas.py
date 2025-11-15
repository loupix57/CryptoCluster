"""
Schémas Pydantic pour les réponses API

Ces modèles définissent la structure des données renvoyées par l'API.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

from pydantic import BaseModel


class Candle(BaseModel):
    """
    Modèle pour une bougie OHLCV (Open, High, Low, Close, Volume).
    
    Utilisé pour représenter les données de marché historiques.
    """
    timestamp: str  # Timestamp ISO de la bougie
    open: float     # Prix d'ouverture
    high: float     # Prix le plus haut
    low: float      # Prix le plus bas
    close: float    # Prix de clôture
    volume: float   # Volume échangé


class CandlesResponse(BaseModel):
    """
    Réponse pour une liste de bougies.
    
    Contient les métadonnées (exchange, symbol, timeframe) et la liste des bougies.
    """
    exchange: str   # Identifiant de l'exchange
    symbol: str     # Symbole de trading (ex: BTC/USDT)
    timeframe: str  # Timeframe (1m, 5m, 1h, etc.)
    candles: list   # Liste de Candle
    count: int      # Nombre de bougies retournées


class Ticker(BaseModel):
    """
    Modèle pour un ticker (dernière cotation).
    
    Représente le dernier prix et volume disponible pour un symbole.
    """
    exchange: str   # Identifiant de l'exchange
    symbol: str     # Symbole de trading
    price: float    # Dernier prix
    volume: float = None      # Dernier volume (optionnel)
    timestamp: str = None    # Timestamp de la dernière mise à jour (optionnel)


class Signal(BaseModel):
    """
    Modèle pour un signal de trading.
    
    Représente un signal généré par une stratégie (BUY, SELL, HOLD).
    """
    symbol: str     # Symbole de trading
    exchange_id: str  # Identifiant de l'exchange
    signal_type: str  # Type de signal: 'BUY', 'SELL', ou 'HOLD'
    strength: float   # Force du signal (0.0 à 1.0)
    price: float      # Prix au moment du signal
    timestamp: str    # Timestamp ISO du signal
    reason: str       # Raison du signal (description)
    strategy: str     # Nom de la stratégie qui a généré le signal
    metadata: dict = None  # Informations supplémentaires (optionnel)


class StrategyInfo(BaseModel):
    """
    Informations sur une stratégie de trading.
    
    Contient les détails d'une stratégie disponible dans le système.
    """
    name: str       # Nom de la stratégie
    description: str = None  # Description de la stratégie (optionnel)
    params: dict = None     # Paramètres de la stratégie (optionnel)
    active: bool = False    # Si la stratégie est actuellement active


class StrategyPerformance(BaseModel):
    """
    Performance d'une stratégie de trading.
    
    Statistiques sur les trades exécutés par une stratégie.
    """
    strategy_name: str      # Nom de la stratégie
    total_trades: int       # Nombre total de trades
    winning_trades: int     # Nombre de trades gagnants
    losing_trades: int      # Nombre de trades perdants
    win_rate: float         # Taux de réussite (0.0 à 1.0)
    total_pnl: float        # Profit/Perte total en valeur absolue
    total_pnl_percent: float # Profit/Perte total en pourcentage


class HealthStatus(BaseModel):
    """
    Statut de santé de l'API.
    
    Utilisé pour vérifier que l'API et ses dépendances (Redis, InfluxDB) fonctionnent.
    """
    status: str     # 'healthy' ou 'degraded'
    version: str    # Version de l'API
    redis_connected: bool   # Si Redis est accessible
    influx_connected: bool  # Si InfluxDB est accessible
    timestamp: str  # Timestamp du check

