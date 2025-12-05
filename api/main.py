"""
Point d'entrée principal de l'API FastAPI

Ce module initialise l'application FastAPI et configure tous les routers.
Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routers import candles, strategies, signals, websocket, health, metadata, indicators, social
from api.config import settings

# Créer l'application FastAPI
# title et description apparaissent dans la documentation automatique (/docs)
app = FastAPI(
    title="CryptoCluster API",
    description="API pour le système de trading crypto distribué",
    version="1.0.0"
)

# Configuration CORS (Cross-Origin Resource Sharing)
# Permet au frontend (qui tourne sur un autre port) de faire des requêtes
# vers cette API sans erreur CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,  # Liste des origines autorisées
    allow_credentials=True,  # Autoriser les cookies/credentials
    allow_methods=["*"],  # Autoriser toutes les méthodes HTTP (GET, POST, etc.)
    allow_headers=["*"],  # Autoriser tous les headers
)

# Inclure tous les routers dans l'application
# Chaque router gère un groupe d'endpoints (candles, strategies, etc.)
# Le prefix="/api" ajoute /api devant toutes les routes
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(candles.router, prefix="/api", tags=["candles"])
app.include_router(strategies.router, prefix="/api", tags=["strategies"])
app.include_router(signals.router, prefix="/api", tags=["signals"])
app.include_router(websocket.router, prefix="/api", tags=["websocket"])
app.include_router(metadata.router, tags=["metadata"])
app.include_router(indicators.router, tags=["indicators"])
app.include_router(social.router, tags=["social"])


@app.get("/")
async def root():
    """
    Point d'entrée de l'API.
    
    Retourne des informations basiques sur l'API.
    Utile pour vérifier que l'API fonctionne.
    
    Returns:
        Dictionnaire avec message, version et lien vers la documentation
    """
    return {
        "message": "CryptoCluster API",
        "version": "1.0.0",
        "docs": "/docs"  # Lien vers la documentation interactive Swagger
    }

