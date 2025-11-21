"""
Routes API pour les métadonnées crypto
Intégration avec SQLAlchemy
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from database.crud import crypto as crud_crypto
from database.models.crypto import CryptoMetadata
from api.models.schemas import CryptoMetadata as CryptoMetadataSchema

router = APIRouter(prefix="/api/metadata", tags=["metadata"])


@router.get("/{symbol}")
async def get_metadata(symbol: str, db: Session = Depends(get_db)):
    """
    Récupère les métadonnées d'une cryptomonnaie.
    
    Args:
        symbol: Symbole de la crypto (ex: 'BTC', 'ETH')
        db: Session de base de données (injectée)
    
    Returns:
        Métadonnées de la crypto
    """
    metadata = crud_crypto.get_crypto_metadata(db, symbol)
    
    if not metadata:
        raise HTTPException(status_code=404, detail=f"Métadonnées non trouvées pour {symbol}")
    
    return {
        "symbol": metadata.symbol,
        "name": metadata.name,
        "market_cap": metadata.market_cap,
        "current_price": metadata.current_price,
        "total_volume": metadata.total_volume,
        "price_change_24h": metadata.price_change_24h,
        "description": metadata.description,
        "homepage": metadata.homepage,
        "genesis_date": metadata.genesis_date.isoformat() if metadata.genesis_date else None,
        "categories": metadata.categories,
        "hashing_algorithm": metadata.hashing_algorithm,
        "twitter_handle": metadata.twitter_handle,
        "github_repo": metadata.github_repo,
        "contracts": [
            {
                "address": c.address,
                "platform": c.platform,
                "contract_name": c.contract_name,
                "verified": c.verified,
                "creator": c.creator,
                "creation_timestamp": c.creation_timestamp.isoformat() if c.creation_timestamp else None,
            }
            for c in metadata.contracts
        ],
        "relationships": [
            {
                "related_symbol": r.related_symbol,
                "relationship_type": r.relationship_type,
                "description": r.description,
            }
            for r in metadata.relationships
        ],
        "platforms": [
            {
                "platform_id": p.platform_id,
                "platform_name": p.platform_name,
                "address": p.address,
                "is_native": p.is_native,
            }
            for p in metadata.platforms
        ],
        "last_collected_at": metadata.last_collected_at.isoformat() if metadata.last_collected_at else None,
    }


@router.get("/")
async def list_metadata(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Liste toutes les métadonnées crypto.
    
    Args:
        skip: Nombre d'éléments à sauter
        limit: Nombre maximum d'éléments
        db: Session de base de données
    
    Returns:
        Liste des métadonnées
    """
    metadata_list = crud_crypto.get_all_crypto_metadata(db, skip=skip, limit=limit)
    
    return {
        "count": len(metadata_list),
        "items": [
            {
                "symbol": m.symbol,
                "name": m.name,
                "market_cap": m.market_cap,
                "current_price": m.current_price,
            }
            for m in metadata_list
        ]
    }


@router.get("/{symbol}/contracts")
async def get_contracts(symbol: str, db: Session = Depends(get_db)):
    """
    Récupère les contrats blockchain d'une crypto.
    
    Args:
        symbol: Symbole de la crypto
        db: Session de base de données
    
    Returns:
        Liste des contrats
    """
    contracts = crud_crypto.get_crypto_contracts(db, symbol)
    
    if not contracts:
        raise HTTPException(status_code=404, detail=f"Aucun contrat trouvé pour {symbol}")
    
    return {
        "symbol": symbol,
        "contracts": [
            {
                "address": c.address,
                "platform": c.platform,
                "contract_name": c.contract_name,
                "verified": c.verified,
                "creator": c.creator,
                "creation_timestamp": c.creation_timestamp.isoformat() if c.creation_timestamp else None,
                "creation_block": c.creation_block,
                "creation_tx_hash": c.creation_tx_hash,
            }
            for c in contracts
        ]
    }


@router.get("/{symbol}/relationships")
async def get_relationships(symbol: str, db: Session = Depends(get_db)):
    """
    Récupère les relations d'une crypto.
    
    Args:
        symbol: Symbole de la crypto
        db: Session de base de données
    
    Returns:
        Liste des relations
    """
    relationships = crud_crypto.get_crypto_relationships(db, symbol)
    
    return {
        "symbol": symbol,
        "relationships": [
            {
                "related_symbol": r.related_symbol,
                "relationship_type": r.relationship_type,
                "description": r.description,
                "metadata": r.metadata,
            }
            for r in relationships
        ]
    }

