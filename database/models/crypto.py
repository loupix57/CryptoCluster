"""
Modèles SQLAlchemy pour les métadonnées crypto
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class CryptoMetadata(Base):
    """
    Métadonnées principales d'une cryptomonnaie.
    
    Contient les informations générales, market data, et données techniques.
    """
    __tablename__ = "crypto_metadata"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=True)
    coingecko_id = Column(String(50), nullable=True, index=True)
    
    # Market data
    market_cap = Column(Float, nullable=True)
    current_price = Column(Float, nullable=True)
    total_volume = Column(Float, nullable=True)
    price_change_24h = Column(Float, nullable=True)
    
    # Informations générales
    description = Column(Text, nullable=True)
    homepage = Column(String(255), nullable=True)
    genesis_date = Column(DateTime, nullable=True)
    categories = Column(JSON, nullable=True)  # Liste de catégories
    
    # Données techniques
    hashing_algorithm = Column(String(50), nullable=True)
    consensus_algorithm = Column(String(50), nullable=True)
    proof_type = Column(String(50), nullable=True)
    
    # Réseaux sociaux
    twitter_handle = Column(String(100), nullable=True)
    github_repo = Column(String(255), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    last_collected_at = Column(DateTime, nullable=True)
    
    # Relations
    contracts = relationship("CryptoContract", back_populates="crypto", cascade="all, delete-orphan")
    relationships = relationship("CryptoRelationship", back_populates="crypto", cascade="all, delete-orphan")
    platforms = relationship("CryptoPlatform", back_populates="crypto", cascade="all, delete-orphan")


class CryptoContract(Base):
    """
    Contrats blockchain d'une cryptomonnaie.
    
    Stocke les adresses des contrats sur différentes blockchains.
    """
    __tablename__ = "crypto_contracts"
    
    id = Column(Integer, primary_key=True, index=True)
    crypto_id = Column(Integer, ForeignKey("crypto_metadata.id"), nullable=False)
    
    address = Column(String(255), nullable=False, index=True)
    platform = Column(String(50), nullable=False)  # ethereum, binance-smart-chain, etc.
    contract_name = Column(String(100), nullable=True)
    
    # Informations sur le contrat
    verified = Column(Boolean, default=False)
    creator = Column(String(255), nullable=True)
    creation_timestamp = Column(DateTime, nullable=True)
    creation_block = Column(Integer, nullable=True)
    creation_tx_hash = Column(String(255), nullable=True)
    
    # Code source (référence, pas le code complet)
    compiler_version = Column(String(50), nullable=True)
    optimization_used = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relations
    crypto = relationship("CryptoMetadata", back_populates="contracts")


class CryptoRelationship(Base):
    """
    Relations entre cryptomonnaies.
    
    Wrapped tokens, forks, bridges, etc.
    """
    __tablename__ = "crypto_relationships"
    
    id = Column(Integer, primary_key=True, index=True)
    crypto_id = Column(Integer, ForeignKey("crypto_metadata.id"), nullable=False)
    
    related_symbol = Column(String(10), nullable=False, index=True)
    relationship_type = Column(String(50), nullable=False)  # wrapped, fork, bridge, etc.
    description = Column(Text, nullable=True)
    
    # Métadonnées supplémentaires
    metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relations
    crypto = relationship("CryptoMetadata", back_populates="relationships")


class CryptoPlatform(Base):
    """
    Plateformes blockchain où une crypto est présente.
    
    Pour les tokens multi-blockchain (bridges).
    """
    __tablename__ = "crypto_platforms"
    
    id = Column(Integer, primary_key=True, index=True)
    crypto_id = Column(Integer, ForeignKey("crypto_metadata.id"), nullable=False)
    
    platform_id = Column(String(50), nullable=False)  # ethereum, binance-smart-chain, etc.
    platform_name = Column(String(100), nullable=False)
    address = Column(String(255), nullable=True)
    is_native = Column(Boolean, default=False)  # Si c'est la blockchain native
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relations
    crypto = relationship("CryptoMetadata", back_populates="platforms")

