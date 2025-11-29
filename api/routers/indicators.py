"""
Router pour les indicateurs techniques
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from api.services.indicator_service import IndicatorService

router = APIRouter(prefix="/api/indicators", tags=["indicators"])


def get_indicator_service():
    """Dependency pour IndicatorService"""
    return IndicatorService()


@router.get("/{exchange_id}/{symbol}/{indicator_name}")
async def get_indicator(
    exchange_id: str,
    symbol: str,
    indicator_name: str,
    service: IndicatorService = Depends(get_indicator_service)
):
    """
    Récupère la dernière valeur d'un indicateur.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        indicator_name: Nom de l'indicateur (ex: 'RSI', 'SMA_20', 'EMA_50')
    
    Returns:
        Dernière valeur de l'indicateur avec timestamp
    """
    result = service.get_latest_indicator(exchange_id, symbol, indicator_name)
    
    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"Indicateur {indicator_name} non trouvé pour {exchange_id}/{symbol}"
        )
    
    return {
        "exchange_id": exchange_id,
        "symbol": symbol,
        "indicator_name": indicator_name,
        "value": result["value"],
        "timestamp_ms": result["timestamp_ms"]
    }


@router.get("/{exchange_id}/{symbol}/{indicator_name}/history")
async def get_indicator_history(
    exchange_id: str,
    symbol: str,
    indicator_name: str,
    from_timestamp_ms: int = Query(None, description="Timestamp de début (ms)"),
    to_timestamp_ms: int = Query(None, description="Timestamp de fin (ms)"),
    service: IndicatorService = Depends(get_indicator_service)
):
    """
    Récupère l'historique d'un indicateur.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        indicator_name: Nom de l'indicateur
        from_timestamp_ms: Timestamp de début (optionnel)
        to_timestamp_ms: Timestamp de fin (optionnel)
    
    Returns:
        Historique de l'indicateur
    """
    history = service.get_indicator_history(
        exchange_id,
        symbol,
        indicator_name,
        from_timestamp_ms,
        to_timestamp_ms
    )
    
    return {
        "exchange_id": exchange_id,
        "symbol": symbol,
        "indicator_name": indicator_name,
        "history": history,
        "count": len(history)
    }


@router.get("/{exchange_id}/{symbol}/{strategy_name}/signal")
async def get_signal(
    exchange_id: str,
    symbol: str,
    strategy_name: str,
    service: IndicatorService = Depends(get_indicator_service)
):
    """
    Récupère le dernier signal d'une stratégie.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        strategy_name: Nom de la stratégie
    
    Returns:
        Dernier signal avec type et force
    """
    result = service.get_latest_signal(exchange_id, symbol, strategy_name)
    
    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"Signal non trouvé pour {strategy_name} sur {exchange_id}/{symbol}"
        )
    
    return {
        "exchange_id": exchange_id,
        "symbol": symbol,
        "strategy_name": strategy_name,
        **result
    }


@router.get("/{exchange_id}/{symbol}/{strategy_name}/signals/history")
async def get_signal_history(
    exchange_id: str,
    symbol: str,
    strategy_name: str,
    from_timestamp_ms: int = Query(None, description="Timestamp de début (ms)"),
    to_timestamp_ms: int = Query(None, description="Timestamp de fin (ms)"),
    service: IndicatorService = Depends(get_indicator_service)
):
    """
    Récupère l'historique des signaux d'une stratégie.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        strategy_name: Nom de la stratégie
        from_timestamp_ms: Timestamp de début (optionnel)
        to_timestamp_ms: Timestamp de fin (optionnel)
    
    Returns:
        Historique des signaux
    """
    history = service.get_signal_history(
        exchange_id,
        symbol,
        strategy_name,
        from_timestamp_ms,
        to_timestamp_ms
    )
    
    return {
        "exchange_id": exchange_id,
        "symbol": symbol,
        "strategy_name": strategy_name,
        "history": history,
        "count": len(history)
    }

