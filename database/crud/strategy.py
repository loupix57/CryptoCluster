"""
Opérations CRUD pour les stratégies et signaux
"""

from sqlalchemy.orm import Session
from sqlalchemy import desc
from database.models.strategy import Strategy, Signal


def get_strategy(db: Session, strategy_id: int):
    """Récupère une stratégie par ID."""
    return db.query(Strategy).filter(Strategy.id == strategy_id).first()


def get_strategy_by_name(db: Session, name: str):
    """Récupère une stratégie par nom."""
    return db.query(Strategy).filter(Strategy.name == name).first()


def get_all_strategies(db: Session, active_only: bool = False):
    """
    Récupère toutes les stratégies.
    
    Args:
        db: Session de base de données
        active_only: Si True, retourne uniquement les stratégies actives
    
    Returns:
        Liste de Strategy
    """
    query = db.query(Strategy)
    if active_only:
        query = query.filter(Strategy.active == True)
    return query.all()


def create_strategy(db: Session, strategy_data: dict):
    """
    Crée une nouvelle stratégie.
    
    Args:
        db: Session de base de données
        strategy_data: Dictionnaire avec les données de la stratégie
    
    Returns:
        Instance de Strategy créée
    """
    strategy = Strategy(**strategy_data)
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return strategy


def create_signal(db: Session, signal_data: dict):
    """
    Crée un nouveau signal.
    
    Args:
        db: Session de base de données
        signal_data: Dictionnaire avec les données du signal
    
    Returns:
        Instance de Signal créée
    """
    signal = Signal(**signal_data)
    db.add(signal)
    db.commit()
    db.refresh(signal)
    return signal


def get_signals(
    db: Session,
    symbol: str = None,
    exchange_id: str = None,
    strategy_id: int = None,
    limit: int = 100
):
    """
    Récupère les signaux avec filtres optionnels.
    
    Args:
        db: Session de base de données
        symbol: Filtrer par symbole
        exchange_id: Filtrer par exchange
        strategy_id: Filtrer par stratégie
        limit: Nombre maximum de résultats
    
    Returns:
        Liste de Signal
    """
    query = db.query(Signal)
    
    if symbol:
        query = query.filter(Signal.symbol == symbol)
    if exchange_id:
        query = query.filter(Signal.exchange_id == exchange_id)
    if strategy_id:
        query = query.filter(Signal.strategy_id == strategy_id)
    
    return query.order_by(desc(Signal.timestamp)).limit(limit).all()


def get_latest_signal(db: Session, symbol: str = None, exchange_id: str = None):
    """
    Récupère le dernier signal.
    
    Args:
        db: Session de base de données
        symbol: Filtrer par symbole
        exchange_id: Filtrer par exchange
    
    Returns:
        Instance de Signal ou None
    """
    query = db.query(Signal)
    
    if symbol:
        query = query.filter(Signal.symbol == symbol)
    if exchange_id:
        query = query.filter(Signal.exchange_id == exchange_id)
    
    return query.order_by(desc(Signal.timestamp)).first()

