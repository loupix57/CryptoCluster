"""
Tests unitaires pour BaseStrategy
"""

import pytest
from exchanges.strategies.base_strategy import BaseStrategy, Signal, Trade
from datetime import datetime


class TestStrategy(BaseStrategy):
    """
    Stratégie de test pour tester BaseStrategy.
    """
    def __init__(self, name="test_strategy"):
        super().__init__(name)
        self.call_count = 0
    
    def generate_signal(self, df, current_index):
        """
        Génère un signal de test.
        """
        self.call_count += 1
        import pandas as pd
        return Signal(
            symbol='BTC/USDT',
            exchange_id='binance',
            signal_type='BUY',
            strength=0.8,
            price=df.iloc[current_index]['close'],
            timestamp=pd.Timestamp.now(),
            reason='Test signal',
            metadata={'test': True}
        )
    
    def backtest(self, df, initial_capital=10000.0):
        """
        Backtest de test.
        """
        trades = []
        equity_curve = [initial_capital]
        return trades, pd.Series(equity_curve)


class TestBaseStrategy:
    """
    Tests pour la classe BaseStrategy.
    """
    
    def test_strategy_initialization(self):
        """
        Test l'initialisation d'une stratégie.
        """
        strategy = TestStrategy("test")
        
        assert strategy.name == "test"
        assert strategy.call_count == 0
    
    def test_generate_signal(self):
        """
        Test la génération d'un signal.
        """
        import pandas as pd
        strategy = TestStrategy()
        df = pd.DataFrame({
            'open': [100.0],
            'high': [105.0],
            'low': [95.0],
            'close': [102.0]
        })
        
        signal = strategy.generate_signal(df, 0)
        
        assert signal is not None
        assert signal.signal_type == 'BUY'
        assert signal.strength == 0.8
        assert signal.metadata['test'] is True
        assert strategy.call_count == 1
    
    def test_signal_creation(self):
        """
        Test la création d'un objet Signal.
        """
        import pandas as pd
        signal = Signal(
            symbol='BTC/USDT',
            exchange_id='binance',
            signal_type='SELL',
            strength=0.9,
            price=100.0,
            timestamp=pd.Timestamp.now(),
            reason='Test',
            metadata={'price': 100.0}
        )
        
        assert signal.signal_type == 'SELL'
        assert signal.strength == 0.9
        assert signal.metadata['price'] == 100.0
    
    def test_trade_creation(self):
        """
        Test la création d'un objet Trade.
        """
        import pandas as pd
        trade = Trade(
            entry_time=pd.Timestamp.now(),
            exit_time=pd.Timestamp.now(),
            entry_price=100.0,
            exit_price=110.0,
            amount=1.0,
            pnl=10.0,
            pnl_percent=10.0
        )
        
        assert trade.entry_price == 100.0
        assert trade.exit_price == 110.0
        assert trade.amount == 1.0
        assert trade.pnl == 10.0
    
    def test_generate_multiple_signals(self):
        """
        Test la génération de plusieurs signaux.
        """
        import pandas as pd
        
        strategy = TestStrategy()
        df = pd.DataFrame({
            'open': [100.0, 105.0, 110.0],
            'high': [105.0, 110.0, 115.0],
            'low': [95.0, 100.0, 105.0],
            'close': [102.0, 107.0, 112.0]
        })
        
        signals = []
        for i in range(len(df)):
            signal = strategy.generate_signal(df, i)
            signals.append(signal)
        
        assert len(signals) == 3
        assert all(s.signal_type == 'BUY' for s in signals)
        assert strategy.call_count == 3

