"""
Modèles SQLAlchemy pour les trades et positions
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Trade(Base):
    """
    Trades exécutés.
    
    Stocke l'historique complet des trades.
    """
    __tablename__ = "trades"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=True)
    
    symbol = Column(String(20), nullable=False, index=True)
    exchange_id = Column(String(50), nullable=False, index=True)
    
    # Type de trade
    trade_type = Column(String(10), nullable=False)  # BUY, SELL
    
    # Prix et quantité
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=True)  # None si position ouverte
    quantity = Column(Float, nullable=False)
    
    # Frais
    fees = Column(Float, default=0.0)
    
    # PnL
    pnl = Column(Float, nullable=True)  # Profit/Perte en valeur absolue
    pnl_percent = Column(Float, nullable=True)  # Profit/Perte en pourcentage
    
    # Statut
    status = Column(String(20), default="open")  # open, closed, cancelled
    
    # Timestamps
    entry_timestamp = Column(DateTime, nullable=False, index=True)
    exit_timestamp = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Relations
    position = relationship("Position", back_populates="trade", uselist=False)
    # Note: Signal référence Trade via trade_id, mais pas de relation inverse nécessaire


class Position(Base):
    """
    Positions ouvertes.
    
    Suit les positions actuellement ouvertes.
    """
    __tablename__ = "positions"
    
    id = Column(Integer, primary_key=True, index=True)
    trade_id = Column(Integer, ForeignKey("trades.id"), nullable=False, unique=True)
    
    symbol = Column(String(20), nullable=False, index=True)
    exchange_id = Column(String(50), nullable=False, index=True)
    
    # Quantité et prix
    quantity = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    current_price = Column(Float, nullable=True)  # Mis à jour régulièrement
    
    # PnL non réalisé
    unrealized_pnl = Column(Float, default=0.0)
    unrealized_pnl_percent = Column(Float, default=0.0)
    
    # Timestamps
    opened_at = Column(DateTime, nullable=False, index=True, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relations
    trade = relationship("Trade", back_populates="position")

