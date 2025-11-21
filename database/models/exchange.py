"""
Modèles SQLAlchemy pour les exchanges
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Exchange(Base):
    """
    Exchanges de cryptomonnaies.
    
    Stocke les informations sur les exchanges configurés.
    """
    __tablename__ = "exchanges"
    
    id = Column(Integer, primary_key=True, index=True)
    exchange_id = Column(String(50), unique=True, index=True, nullable=False)  # binance, coinbase, etc.
    name = Column(String(100), nullable=True)
    url = Column(String(255), nullable=True)
    
    # Configuration
    api_key = Column(String(255), nullable=True)  # Chiffré en production
    api_secret = Column(String(255), nullable=True)  # Chiffré en production
    sandbox = Column(Boolean, default=False)
    
    # Statut
    active = Column(Boolean, default=True)
    rate_limit = Column(Integer, nullable=True)  # Requêtes par seconde
    
    # Métadonnées
    metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relations
    trading_pairs = relationship("TradingPair", back_populates="exchange", cascade="all, delete-orphan")


class TradingPair(Base):
    """
    Paires de trading disponibles sur un exchange.
    
    Stocke les paires configurées et leurs métadonnées.
    """
    __tablename__ = "trading_pairs"
    
    id = Column(Integer, primary_key=True, index=True)
    exchange_id = Column(Integer, ForeignKey("exchanges.id"), nullable=False)
    
    symbol = Column(String(20), nullable=False, index=True)  # BTC/USDT
    base = Column(String(10), nullable=False)  # BTC
    quote = Column(String(10), nullable=False)  # USDT
    
    # Statut
    active = Column(Boolean, default=True)
    
    # Métadonnées
    fees = Column(JSON, nullable=True)  # {maker: 0.001, taker: 0.001}
    limits = Column(JSON, nullable=True)  # {min_amount: 0.001, max_amount: 1000}
    precision = Column(JSON, nullable=True)  # {price: 2, amount: 8}
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    last_trade_at = Column(DateTime, nullable=True)
    
    # Relations
    exchange = relationship("Exchange", back_populates="trading_pairs")

