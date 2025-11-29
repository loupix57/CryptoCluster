"""
Chargeur de données pour l'entraînement et l'inference
"""

import logging
import pandas as pd
from influxdb import InfluxDBClient

logger = logging.getLogger(__name__)


class DataLoader:
    """
    Chargeur de données depuis InfluxDB ou fichiers.
    """
    
    @staticmethod
    def load_from_influxdb(exchange_id, symbol, timeframe='1m',
                           limit=1000, influx_host='localhost',
                           influx_port=8086, influx_database='crypto'):
        """
        Charge des données depuis InfluxDB.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole de trading
            timeframe: Timeframe des bougies
            limit: Nombre de bougies à charger
            influx_host: Host InfluxDB
            influx_port: Port InfluxDB
            influx_database: Base de données InfluxDB
        
        Returns:
            DataFrame pandas avec les données ou None si échec
        """
        # exchange_id/symbol: chaînes, timeframe: chaîne, limit: int, retourne DataFrame ou None
        try:
            influx = InfluxDBClient(host=influx_host, port=influx_port, database=influx_database)
            
            query = f'''
            SELECT open, high, low, close, volume
            FROM candles
            WHERE exchange = '{exchange_id}' AND symbol = '{symbol}' AND timeframe = '{timeframe}'
            ORDER BY time DESC
            LIMIT {limit}
            '''
            
            result = influx.query(query)
            
            if not result:
                logger.warning(f"Aucune donnée trouvée pour {exchange_id}/{symbol}")
                return None
            
            points = list(result.get_points())
            if not points:
                logger.warning(f"Aucun point trouvé pour {exchange_id}/{symbol}")
                return None
            
            df = pd.DataFrame(points)
            df['time'] = pd.to_datetime(df['time'])
            df = df.sort_values('time')
            df = df.set_index('time')
            
            # Convertir en float
            for col in ['open', 'high', 'low', 'close', 'volume']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            logger.info(f"Chargé {len(df)} bougies depuis InfluxDB")
            return df
            
        except Exception as e:
            logger.error(f"Erreur lors du chargement depuis InfluxDB: {e}")
            return None
    
    @staticmethod
    def load_from_csv(file_path):
        """
        Charge des données depuis un fichier CSV.
        
        Args:
            file_path: Chemin vers le fichier CSV
        
        Returns:
            DataFrame pandas avec les données ou None si échec
        """
        # file_path: chemin vers le CSV, retourne DataFrame ou None
        try:
            df = pd.read_csv(file_path)
            logger.info(f"Chargé {len(df)} lignes depuis {file_path}")
            return df
        except Exception as e:
            logger.error(f"Erreur lors du chargement depuis CSV: {e}")
            return None

