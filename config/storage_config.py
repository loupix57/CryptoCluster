"""
Configuration pour RedisTimeSeries et InfluxDB
"""

import os

# Configuration RedisTimeSeries
# Sur quel nœud est RedisTimeSeries (orchestrateur)
REDIS_HOST = os.getenv('REDIS_HOST', 'node8.lan')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))

# Configuration InfluxDB
# Nœud de stockage avec InfluxDB
INFLUX_HOST = os.getenv('INFLUX_HOST', 'node8.lan')
INFLUX_PORT = int(os.getenv('INFLUX_PORT', 8086))
INFLUX_DATABASE = os.getenv('INFLUX_DATABASE', 'crypto')
INFLUX_USER = os.getenv('INFLUX_USER', '')
INFLUX_PASSWORD = os.getenv('INFLUX_PASSWORD', '')

# Rétention des données
RETENTION_POLICIES = {
    'ticks': '15d',      # 15 jours pour les ticks
    'candles': '90d',   # 90 jours pour les bougies
    'redis': 3 * 24 * 60 * 60 * 1000  # 3 jours en millisecondes pour RedisTimeSeries
}

# Configuration InfluxDB complète
INFLUX_CONFIG = {
    'host': INFLUX_HOST,
    'port': INFLUX_PORT,
    'database': INFLUX_DATABASE,
    'username': INFLUX_USER if INFLUX_USER else None,
    'password': INFLUX_PASSWORD if INFLUX_PASSWORD else None
}

# Configuration Redis complète
REDIS_CONFIG = {
    'host': REDIS_HOST,
    'port': REDIS_PORT,
    'db': REDIS_DB,
    'decode_responses': True
}

def get_redis_config():
    """
    Retourne la configuration Redis.
    
    Returns:
        dict: Configuration Redis avec host, port, db, decode_responses
    """
    return REDIS_CONFIG.copy()

def get_influx_config():
    """
    Retourne la configuration InfluxDB.
    
    Returns:
        dict: Configuration InfluxDB avec host, port, database, username, password
    """
    return INFLUX_CONFIG.copy()

