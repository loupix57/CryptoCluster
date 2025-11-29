"""
Router pour les bougies OHLCV

Ce router expose les endpoints pour récupérer les données de bougies
depuis InfluxDB. Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

from fastapi import APIRouter, HTTPException, Query
from api.models.schemas import CandlesResponse, Candle
from api.services.influx_service import get_influx_service

# Créer le router FastAPI
router = APIRouter()


@router.get("/candles", response_model=CandlesResponse)
async def get_candles(
    exchange=Query(..., description="Identifiant de l'exchange (ex: binance)"),
    symbol=Query(..., description="Symbole de trading (ex: BTC/USDT)"),
    timeframe=Query("1m", description="Timeframe (1m, 5m, 1h, 1d, etc.)"),
    limit=Query(1000, description="Nombre de bougies à récupérer"),
    start_time=Query(None, description="Timestamp de début (format ISO, optionnel)"),
    end_time=Query(None, description="Timestamp de fin (format ISO, optionnel)")
):
    """
    Récupère les bougies OHLCV depuis InfluxDB.
    
    Exemple d'utilisation:
        GET /api/candles?exchange=binance&symbol=BTC/USDT&timeframe=1h&limit=100
    
    Args:
        exchange: Identifiant de l'exchange
        symbol: Symbole de trading
        timeframe: Période des bougies
        limit: Nombre maximum de bougies (1 à 10000)
        start_time: Filtrer à partir de cette date (optionnel)
        end_time: Filtrer jusqu'à cette date (optionnel)
    
    Returns:
        CandlesResponse avec la liste des bougies
    """
    try:
        # Convertir limit en int et valider
        limit_int = int(limit) if limit else 1000
        if limit_int < 1 or limit_int > 10000:
            raise HTTPException(
                status_code=400,
                detail="limit doit être entre 1 et 10000"
            )
        
        influx_service = get_influx_service()
        candles_data = influx_service.get_candles(
            exchange_id=exchange,
            symbol=symbol,
            timeframe=timeframe,
            limit=limit_int,
            start_time=start_time,
            end_time=end_time
        )
        
        if candles_data is None:
            raise HTTPException(
                status_code=404,
                detail=f"Aucune donnée trouvée pour {exchange}/{symbol}/{timeframe}"
            )
        
        candles = [Candle(**c) for c in candles_data]
        
        return CandlesResponse(
            exchange=exchange,
            symbol=symbol,
            timeframe=timeframe,
            candles=candles,
            count=len(candles)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération des bougies: {str(e)}")


@router.get("/candles/latest", response_model=Candle)
async def get_latest_candle(
    exchange=Query(..., description="Identifiant de l'exchange"),
    symbol=Query(..., description="Symbole de trading"),
    timeframe=Query("1m", description="Timeframe")
):
    """
    Récupère la dernière bougie disponible.
    
    Utile pour avoir le prix actuel et les dernières données OHLCV.
    
    Args:
        exchange: Identifiant de l'exchange
        symbol: Symbole de trading
        timeframe: Période des bougies
    
    Returns:
        Candle avec la dernière bougie
    """
    try:
        influx_service = get_influx_service()
        candle_data = influx_service.get_latest_candle(
            exchange_id=exchange,
            symbol=symbol,
            timeframe=timeframe
        )
        
        if candle_data is None:
            raise HTTPException(
                status_code=404,
                detail=f"Aucune bougie trouvée pour {exchange}/{symbol}/{timeframe}"
            )
        
        return Candle(**candle_data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")


@router.get("/exchanges")
async def get_exchanges():
    """
    Récupère la liste des exchanges disponibles dans InfluxDB.
    
    Utile pour savoir quels exchanges ont des données disponibles.
    
    Returns:
        Liste des identifiants d'exchanges (ex: ['binance', 'kraken', ...])
    """
    try:
        influx_service = get_influx_service()
        exchanges = influx_service.get_available_exchanges()
        return exchanges
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")


@router.get("/symbols")
async def get_symbols(
    exchange=Query(..., description="Identifiant de l'exchange")
):
    """
    Récupère la liste des symboles disponibles pour un exchange.
    
    Utile pour savoir quelles paires de trading sont disponibles.
    
    Args:
        exchange: Identifiant de l'exchange
    
    Returns:
        Liste des symboles (ex: ['BTC/USDT', 'ETH/USDT', ...])
    """
    try:
        influx_service = get_influx_service()
        symbols = influx_service.get_available_symbols(exchange_id=exchange)
        return symbols
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

