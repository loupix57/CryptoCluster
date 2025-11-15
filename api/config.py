"""
Configuration de l'API

Ce module gère toute la configuration de l'API FastAPI.
Les valeurs peuvent être surchargées via des variables d'environnement.
"""

import os

# Note: On évite pydantic_settings pour Python 3.9, on utilise os.getenv directement


class Settings:
    """
    Configuration de l'API
    
    Toutes les valeurs peuvent être surchargées via des variables d'environnement.
    """
    
    # Configuration de l'API FastAPI
    # Host sur lequel l'API écoute (0.0.0.0 = toutes les interfaces)
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    
    # Port sur lequel l'API écoute
    API_PORT = int(os.getenv("API_PORT", "8000"))
    
    # CORS - Origines autorisées pour les requêtes cross-origin
    # Ajoute ici les URLs de ton frontend (Next.js, etc.)
    CORS_ORIGINS = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
    ]
    
    # Configuration Redis
    # Host Redis (généralement node8.lan dans ton setup)
    REDIS_HOST = os.getenv("REDIS_HOST", "node8.lan")
    
    # Port Redis (par défaut 6379)
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    
    # Base de données Redis (0 par défaut)
    REDIS_DB = int(os.getenv("REDIS_DB", "0"))
    
    # Configuration InfluxDB
    # Host InfluxDB (généralement node8.lan dans ton setup)
    INFLUX_HOST = os.getenv("INFLUX_HOST", "node8.lan")
    
    # Port InfluxDB (par défaut 8086)
    INFLUX_PORT = int(os.getenv("INFLUX_PORT", "8086"))
    
    # Nom de la base de données InfluxDB
    INFLUX_DATABASE = os.getenv("INFLUX_DATABASE", "crypto")
    
    # Utilisateur InfluxDB (optionnel, vide par défaut)
    INFLUX_USER = os.getenv("INFLUX_USER", "")
    
    # Mot de passe InfluxDB (optionnel, vide par défaut)
    INFLUX_PASSWORD = os.getenv("INFLUX_PASSWORD", "")
    
    # WebSocket - Intervalle de heartbeat en secondes
    # Le serveur envoie un message heartbeat toutes les X secondes
    # pour maintenir la connexion active
    WS_HEARTBEAT_INTERVAL = 30


# Instance globale de la configuration
settings = Settings()

