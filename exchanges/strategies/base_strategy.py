"""
Classe de base pour les stratégies de trading (Strategy Pattern)
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple
import pandas as pd
from dataclasses import dataclass


@dataclass
class Signal:
    """Représente un signal de trading."""
    symbol: str
    exchange_id: str
    signal_type: str  # 'BUY', 'SELL', 'HOLD'
    strength: float  # 0.0 à 1.0 (force du signal)
    price: float
    timestamp: pd.Timestamp
    reason: str  # Raison du signal
    metadata: Dict = None  # Informations supplémentaires


@dataclass
class Trade:
    """Représente un trade exécuté."""
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry_price: float
    exit_price: float
    amount: float
    pnl: float
    pnl_percent: float


class BaseStrategy(ABC):
    """
    Classe abstraite de base pour toutes les stratégies (Strategy Pattern).
    
    Chaque stratégie doit implémenter:
    - generate_signal(): Génère un signal basé sur les données
    - backtest(): Exécute un backtest de la stratégie
    """
    
    def __init__(self, name: str, params: Dict = None):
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
    def generate_signal(self, df: pd.DataFrame, current_index: int) -> Optional[Signal]:
        """
        Génère un signal de trading basé sur les données.
        
        Args:
            df: DataFrame avec les données OHLCV
            current_index: Index de la période actuelle
        
        Returns:
            Signal ou None si aucun signal
        """
        pass
    
    @abstractmethod
    def backtest(self, df: pd.DataFrame, initial_capital: float = 10000.0) -> Tuple[List[Trade], pd.Series]:
        """
        Exécute un backtest de la stratégie.
        
        Args:
            df: DataFrame avec les données OHLCV
            initial_capital: Capital initial
        
        Returns:
            Tuple (liste de trades, série de l'equity curve)
        """
        pass
    
    def validate_data(self, df: pd.DataFrame, min_periods: int = None) -> bool:
        """
        Valide que les données sont suffisantes pour la stratégie.
        
        Args:
            df: DataFrame avec les données
            min_periods: Nombre minimum de périodes (utilise self.min_periods si None)
        
        Returns:
            True si les données sont valides
        """
        required_columns = ['open', 'high', 'low', 'close']
        if not all(col in df.columns for col in required_columns):
            return False
        
        min_p = min_periods or self.min_periods
        return len(df) >= min_p
    
    def get_required_columns(self) -> List[str]:
        """
        Retourne les colonnes requises pour cette stratégie.
        
        Returns:
            Liste des colonnes requises
        """
        return ['open', 'high', 'low', 'close']
    
    def __str__(self) -> str:
        return f"{self.name}({self.params})"
    
    def __repr__(self) -> str:
        return self.__str__()

