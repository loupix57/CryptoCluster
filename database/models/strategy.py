"""
Modèles SQLAlchemy pour les stratégies et signaux
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Strategy(Base):
    """
    Stratégies de trading.
    
    Stocke les stratégies configurées et leurs paramètres.
    """
    __tablename__ = "strategies"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    
    # Configuration
    params = Column(JSON, nullable=True)  # Paramètres de la stratégie
    active = Column(Boolean, default=False)
    
    # Performance globale (agrégée)
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    total_pnl = Column(Float, default=0.0)
    total_pnl_percent = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relations
    signals = relationship("Signal", back_populates="strategy")


class Signal(Base):
    """
    Signaux de trading générés par les stratégies.
    
    Stocke tous les signaux (BUY/SELL/HOLD) générés.
    """
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=False)
    
    symbol = Column(String(20), nullable=False, index=True)
    exchange_id = Column(String(50), nullable=False, index=True)
    
    signal_type = Column(String(10), nullable=False)  # BUY, SELL, HOLD
    strength = Column(Float, nullable=False)  # 0.0 à 1.0
    price = Column(Float, nullable=False)
    
    reason = Column(Text, nullable=True)
    metadata = Column(JSON, nullable=True)
    
    # Résultat (si trade exécuté)
    executed = Column(Boolean, default=False)
    trade_id = Column(Integer, ForeignKey("trades.id"), nullable=True)
    
    # Timestamps
    timestamp = Column(DateTime, nullable=False, index=True, server_default=func.now())
    created_at = Column(DateTime, server_default=func.now())
    
    # Relations
    strategy = relationship("Strategy", back_populates="signals")

