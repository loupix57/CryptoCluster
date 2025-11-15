"""
Router pour les health checks
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime
from api.models.schemas import HealthStatus
from api.services.influx_service import get_influx_service
from api.services.redis_service import get_redis_service
from api.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthStatus)
async def health_check():
    """Vérifie l'état de santé de l'API et des services"""
    try:
        # Vérifier Redis
        redis_service = get_redis_service()
        redis_connected = False
        try:
            redis_service.client.ping()
            redis_connected = True
        except:
            pass
        
        # Vérifier InfluxDB
        influx_service = get_influx_service()
        influx_connected = False
        try:
            influx_service.client.ping()
            influx_connected = True
        except:
            pass
        
        status = "healthy" if (redis_connected and influx_connected) else "degraded"
        
        return HealthStatus(
            status=status,
            version="1.0.0",
            redis_connected=redis_connected,
            influx_connected=influx_connected,
            timestamp=datetime.utcnow().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors du health check: {str(e)}")

