"""
Configuration pour RedisTimeSeries et InfluxDB

Charge la configuration depuis nodes.yaml pour utiliser le storage_node.
"""

import os
from dotenv import load_dotenv
from inventory.nodes import get_storage_node, get_influx_node, get_influx_histo_node

# Charger les variables d'environnement depuis le fichier .env
# Cela permet d'utiliser CANDLE_TIMEFRAMES depuis .env
load_dotenv()

# Récupérer le nœud de stockage depuis nodes.yaml
STORAGE_NODE = get_storage_node()

# Récupérer le nœud InfluxDB depuis nodes.yaml (ou storage_node par défaut)
INFLUX_NODE = get_influx_node()

# Récupérer le nœud InfluxDB pour l'historique depuis nodes.yaml (ou storage_node par défaut)
INFLUX_HISTO_NODE = get_influx_histo_node()

# Configuration RedisTimeSeries
# Sur quel nœud est RedisTimeSeries (depuis nodes.yaml)
REDIS_HOST = os.getenv('REDIS_HOST', STORAGE_NODE)
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))

# Configuration InfluxDB
# Nœud InfluxDB (depuis nodes.yaml, ou storage_node par défaut)
# Peut être surchargé via variable d'environnement INFLUX_HOST
INFLUX_HOST = os.getenv('INFLUX_HOST', INFLUX_NODE)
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

# Configuration des timeframes pour les bougies
# Timeframes calculés automatiquement lors de la collecte de tickers
# Peut être surchargé via variable d'environnement CANDLE_TIMEFRAMES (format: "1m,5m,15m")
CANDLE_TIMEFRAMES_ENV = os.getenv('CANDLE_TIMEFRAMES', '')
if CANDLE_TIMEFRAMES_ENV:
    # Parser depuis la variable d'environnement (format: "1m,5m,15m" ou "1m 5m 15m")
    CANDLE_TIMEFRAMES = [tf.strip() for tf in CANDLE_TIMEFRAMES_ENV.replace(',', ' ').split()]
else:
    # Valeur par défaut
    CANDLE_TIMEFRAMES = ['1m']

# Configuration InfluxDB complète
INFLUX_CONFIG = {
    'host': INFLUX_HOST,
    'port': INFLUX_PORT,
    'database': INFLUX_DATABASE,
    'username': INFLUX_USER if INFLUX_USER else None,
    'password': INFLUX_PASSWORD if INFLUX_PASSWORD else None
}

# Configuration InfluxDB pour l'historique
# Nœud InfluxDB pour l'historique (depuis nodes.yaml, ou storage_node par défaut)
# Peut être surchargé via variable d'environnement INFLUX_HISTO_HOST
INFLUX_HISTO_HOST = os.getenv('INFLUX_HISTO_HOST', INFLUX_HISTO_NODE)
INFLUX_HISTO_PORT = int(os.getenv('INFLUX_HISTO_PORT', 8086))
INFLUX_HISTO_DATABASE = os.getenv('INFLUX_HISTO_DATABASE', 'crypto_histo')
INFLUX_HISTO_USER = os.getenv('INFLUX_HISTO_USER', '')
INFLUX_HISTO_PASSWORD = os.getenv('INFLUX_HISTO_PASSWORD', '')

# Configuration InfluxDB historique complète
INFLUX_HISTO_CONFIG = {
    'host': INFLUX_HISTO_HOST,
    'port': INFLUX_HISTO_PORT,
    'database': INFLUX_HISTO_DATABASE,
    'username': INFLUX_HISTO_USER if INFLUX_HISTO_USER else None,
    'password': INFLUX_HISTO_PASSWORD if INFLUX_HISTO_PASSWORD else None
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


def get_influx_histo_config():
    """
    Retourne la configuration InfluxDB pour l'historique des chandelles.
    
    Returns:
        dict: Configuration InfluxDB historique avec host, port, database, username, password
    """
    return INFLUX_HISTO_CONFIG.copy()

def get_candle_timeframes():
    """
    Retourne la liste des timeframes à calculer automatiquement.
    
    Returns:
        list: Liste des timeframes (ex: ['1m', '5m', '15m'])
    """
    return CANDLE_TIMEFRAMES.copy()
