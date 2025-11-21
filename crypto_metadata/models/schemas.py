"""
Schémas de données pour les métadonnées crypto
Utilise Pydantic pour la validation et la sérialisation
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class MarketData(BaseModel):
    """Données de marché"""
    market_cap: Optional[float] = None
    current_price: Optional[float] = None
    total_volume: Optional[float] = None
    price_change_24h: Optional[float] = None


class ContractInfo(BaseModel):
    """Informations sur un contrat blockchain"""
    address: str
    contract_name: Optional[str] = None
    verified: Optional[bool] = None
    creator: Optional[str] = None
    creation_timestamp: Optional[int] = None
    creation_block: Optional[int] = None
    creation_tx_hash: Optional[str] = None
    compiler_version: Optional[str] = None
    optimization_used: Optional[str] = None


class PatentInfo(BaseModel):
    """Informations sur un brevet"""
    patent_number: Optional[str] = None
    patent_title: Optional[str] = None
    inventor: Optional[str] = None
    filing_date: Optional[str] = None
    publication_date: Optional[str] = None


class CryptoMetadata(BaseModel):
    """Métadonnées complètes d'une cryptomonnaie"""
    symbol: str
    name: Optional[str] = None
    coingecko_id: Optional[str] = None
    
    # Market data
    market_data: Optional[MarketData] = None
    
    # Informations générales
    description: Optional[str] = None
    homepage: Optional[str] = None
    genesis_date: Optional[str] = None
    categories: List[str] = Field(default_factory=list)
    
    # Données techniques
    hashing_algorithm: Optional[str] = None
    consensus_algorithm: Optional[str] = None
    proof_type: Optional[str] = None
    
    # Réseaux sociaux
    twitter_handle: Optional[str] = None
    github_repo: Optional[str] = None
    
    # Contrats blockchain
    contracts: List[ContractInfo] = Field(default_factory=list)
    contract_count: int = 0
    
    # Brevets
    patents: List[PatentInfo] = Field(default_factory=list)
    patent_count: int = 0
    
    # Métadonnées système
    collected_at: Optional[str] = None
    sources: Dict[str, Any] = Field(default_factory=dict)

