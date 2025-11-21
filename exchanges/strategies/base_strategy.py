"""
Classe de base pour les stratégies de trading (Strategy Pattern)
"""

from abc import ABC, abstractmethod
import pandas as pd


class Signal:
    """Représente un signal de trading."""
    def __init__(self, symbol, exchange_id, signal_type,
                 strength, price, timestamp, reason, metadata=None):
        # symbol/exchange_id/signal_type: chaînes, strength: float [0,1]
        self.symbol = symbol
        self.exchange_id = exchange_id
        self.signal_type = signal_type  # 'BUY', 'SELL', 'HOLD'
        self.strength = strength
        self.price = price
        self.timestamp = timestamp
        self.reason = reason
        self.metadata = metadata or {}


class Trade:
    """Représente un trade exécuté."""
    def __init__(self, entry_time, exit_time, entry_price,
                 exit_price, amount, pnl, pnl_percent):
        self.entry_time = entry_time
        self.exit_time = exit_time
        self.entry_price = entry_price
        self.exit_price = exit_price
        self.amount = amount
        self.pnl = pnl
        self.pnl_percent = pnl_percent


class BaseStrategy(ABC):
    """
    Classe abstraite de base pour toutes les stratégies (Strategy Pattern).
    
    Chaque stratégie doit implémenter:
    - generate_signal(): Génère un signal basé sur les données
    - backtest(): Exécute un backtest de la stratégie
    """
    
    def __init__(self, name, params=None):
        """
        Initialise la stratégie.
        
        Args:
            name: Nom de la stratégie
            params: Paramètres de la stratégie
        """
        self.name = name
        self.params = params or {}
        self.min_periods = self.params.get('min_periods', 1)  # Nombre minimum de périodes nécessaires
    
    @abstractmethod
    def generate_signal(self, df, current_index):
        """
        Génère un signal de trading basé sur les données.
        
        Args:
            df: DataFrame avec les données OHLCV
            current_index: Index de la période actuelle
        
        Returns:
            Signal ou None si aucun signal
        """
        # df: DataFrame, current_index: int
        pass
    
    @abstractmethod
    def backtest(self, df, initial_capital=10000.0):
        """
        Exécute un backtest de la stratégie.
        
        Args:
            df: DataFrame avec les données OHLCV
            initial_capital: Capital initial
        
        Returns:
            Tuple (liste de trades, série de l'equity curve)
        """
        # df: DataFrame, initial_capital: float
        pass
    
    def validate_data(self, df, min_periods=None):
        """
        Valide que les données sont suffisantes pour la stratégie.
        
        Args:
            df: DataFrame avec les données
            min_periods: Nombre minimum de périodes (utilise self.min_periods si None)
        
        Returns:
            True si les données sont valides
        """
        # df: DataFrame, min_periods: int optionnel
        required_columns = ['open', 'high', 'low', 'close']
        if not all(col in df.columns for col in required_columns):
            return False
        
        min_p = min_periods or self.min_periods
        return len(df) >= min_p
    
    def get_required_columns(self):
        """
        Retourne les colonnes requises pour cette stratégie.
        
        Returns:
            Liste des colonnes requises
        """
        return ['open', 'high', 'low', 'close']
    
    def __str__(self):
        return f"{self.name}({self.params})"
    
    def __repr__(self):
        return self.__str__()

