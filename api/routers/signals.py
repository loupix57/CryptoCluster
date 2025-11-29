"""
Router pour les signaux de trading

Ce router expose les endpoints pour récupérer les signaux de trading
générés par les stratégies. Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

from fastapi import APIRouter, HTTPException, Query
from api.models.schemas import Signal

# Créer le router FastAPI
router = APIRouter()

# TODO: Implémenter le stockage des signaux (Redis ou base de données)
# Pour l'instant, on simule avec une liste en mémoire
# Cette liste sera remplacée par un stockage persistant plus tard
_signals_cache = []


@router.get("/signals")
async def get_signals(
    exchange=Query(None, description="Filtrer par exchange (optionnel)"),
    symbol=Query(None, description="Filtrer par symbole (optionnel)"),
    signal_type=Query(None, description="Filtrer par type: BUY, SELL, HOLD (optionnel)"),
    limit=Query(100, description="Nombre maximum de signaux à retourner")
):
    """
    Récupère les signaux de trading.
    
    Permet de filtrer les signaux par exchange, symbole ou type.
    Les signaux sont triés par timestamp décroissant (plus récents en premier).
    
    Args:
        exchange: Filtrer par identifiant d'exchange (optionnel)
        symbol: Filtrer par symbole de trading (optionnel)
        signal_type: Filtrer par type de signal: BUY, SELL, HOLD (optionnel)
        limit: Nombre maximum de signaux (1 à 1000)
    
    Returns:
        Liste de Signal triés par timestamp décroissant
    
    Note:
        Actuellement utilise un cache en mémoire. À remplacer par Redis ou base de données.
    """
    try:
        # Convertir limit en int et valider
        limit_int = int(limit) if limit else 100
        if limit_int < 1 or limit_int > 1000:
            limit_int = 100  # Valeur par défaut si invalide
        
        # Filtrer les signaux
        filtered = _signals_cache.copy()
        
        if exchange:
            filtered = [s for s in filtered if s.exchange_id == exchange]
        if symbol:
            filtered = [s for s in filtered if s.symbol == symbol]
        if signal_type:
            filtered = [s for s in filtered if s.signal_type == signal_type]
        
        # Trier par timestamp décroissant et limiter
        filtered.sort(key=lambda x: x.timestamp, reverse=True)
        return filtered[:limit_int]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")


@router.get("/signals/latest")
async def get_latest_signal(
    exchange=Query(None, description="Filtrer par exchange (optionnel)"),
    symbol=Query(None, description="Filtrer par symbole (optionnel)")
):
    """
    Récupère le dernier signal de trading.
    
    Utile pour avoir le signal le plus récent, éventuellement filtré
    par exchange ou symbole.
    
    Args:
        exchange: Filtrer par exchange (optionnel)
        symbol: Filtrer par symbole (optionnel)
    
    Returns:
        Signal le plus récent ou None si aucun signal
    """
    try:
        signals = await get_signals(exchange=exchange, symbol=symbol, limit=1)
        return signals[0] if signals else None
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

