"""
Opérations CRUD pour les métadonnées crypto
"""

from sqlalchemy.orm import Session
from database.models.crypto import CryptoMetadata, CryptoContract, CryptoRelationship, CryptoPlatform


def get_crypto_metadata(db: Session, symbol: str):
    """
    Récupère les métadonnées d'une crypto.
    
    Args:
        db: Session de base de données
        symbol: Symbole de la crypto (ex: 'BTC')
    
    Returns:
        Instance de CryptoMetadata ou None
    """
    return db.query(CryptoMetadata).filter(CryptoMetadata.symbol == symbol.upper()).first()


def get_all_crypto_metadata(db: Session, skip: int = 0, limit: int = 100):
    """
    Récupère toutes les métadonnées crypto.
    
    Args:
        db: Session de base de données
        skip: Nombre d'éléments à sauter
        limit: Nombre maximum d'éléments à retourner
    
    Returns:
        Liste de CryptoMetadata
    """
    return db.query(CryptoMetadata).offset(skip).limit(limit).all()


def create_crypto_metadata(db: Session, metadata_data: dict):
    """
    Crée ou met à jour les métadonnées d'une crypto.
    
    Args:
        db: Session de base de données
        metadata_data: Dictionnaire avec les données de métadonnées
    
    Returns:
        Instance de CryptoMetadata créée/mise à jour
    """
    symbol = metadata_data.get("symbol", "").upper()
    
    # Chercher si existe déjà
    existing = db.query(CryptoMetadata).filter(CryptoMetadata.symbol == symbol).first()
    
    if existing:
        # Mettre à jour
        for key, value in metadata_data.items():
            if hasattr(existing, key) and value is not None:
                setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Créer nouveau
        metadata_data["symbol"] = symbol
        crypto = CryptoMetadata(**metadata_data)
        db.add(crypto)
        db.commit()
        db.refresh(crypto)
        return crypto


def create_crypto_contract(db: Session, crypto_id: int, contract_data: dict):
    """
    Crée un contrat blockchain pour une crypto.
    
    Args:
        db: Session de base de données
        crypto_id: ID de la crypto
        contract_data: Dictionnaire avec les données du contrat
    
    Returns:
        Instance de CryptoContract créée
    """
    contract = CryptoContract(crypto_id=crypto_id, **contract_data)
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return contract


def get_crypto_contracts(db: Session, symbol: str):
    """
    Récupère tous les contrats d'une crypto.
    
    Args:
        db: Session de base de données
        symbol: Symbole de la crypto
    
    Returns:
        Liste de CryptoContract
    """
    crypto = get_crypto_metadata(db, symbol)
    if not crypto:
        return []
    return crypto.contracts


def create_crypto_relationship(db: Session, crypto_id: int, relationship_data: dict):
    """
    Crée une relation entre cryptos.
    
    Args:
        db: Session de base de données
        crypto_id: ID de la crypto
        relationship_data: Dictionnaire avec les données de relation
    
    Returns:
        Instance de CryptoRelationship créée
    """
    relationship = CryptoRelationship(crypto_id=crypto_id, **relationship_data)
    db.add(relationship)
    db.commit()
    db.refresh(relationship)
    return relationship


def get_crypto_relationships(db: Session, symbol: str):
    """
    Récupère toutes les relations d'une crypto.
    
    Args:
        db: Session de base de données
        symbol: Symbole de la crypto
    
    Returns:
        Liste de CryptoRelationship
    """
    crypto = get_crypto_metadata(db, symbol)
    if not crypto:
        return []
    return crypto.relationships

