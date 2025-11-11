#!/usr/bin/env python3
"""
Script pour vérifier la connexion InfluxDB et les données
"""

import sys
import os

# Ajouter le répertoire racine au PYTHONPATH (2 niveaux au-dessus)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import socket
from datetime import datetime
from config.storage_config import INFLUX_HOST, INFLUX_PORT, INFLUX_DATABASE, INFLUX_USER, INFLUX_PASSWORD


def test_connection(host, port):
    """Test de connexion réseau"""
    print(f"\nTest de connexion réseau vers {host}:{port}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((host, port))
        sock.close()
        if result == 0:
            print(f"   ✓ Port {port} est ouvert sur {host}")
            return True
        else:
            print(f"   ✗ Port {port} est fermé ou inaccessible sur {host}")
            return False
    except socket.gaierror as e:
        print(f"   ✗ Erreur de résolution DNS: {e}")
        print(f"   Vérifie que {host} est résolu correctement")
        return False
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        return False


def test_influxdb(host, port, database, username=None, password=None):
    """Test de connexion InfluxDB"""
    print(f"\nTest de connexion InfluxDB vers {host}:{port}...")
    try:
        from influxdb import InfluxDBClient
        
        # Créer le client InfluxDB
        client = InfluxDBClient(
            host=host,
            port=port,
            database=database,
            username=username if username else None,
            password=password if password else None,
            timeout=5
        )
        
        # Test de connexion (ping)
        try:
            version = client.ping()
            print(f"   ✓ Connexion InfluxDB réussie")
            print(f"   Version InfluxDB: {version}")
            return client
        except Exception as e:
            print(f"   ✗ Erreur de ping InfluxDB: {e}")
            return None
            
    except ImportError:
        print(f"   ✗ Module influxdb-client non installé")
        print(f"   Installe-le avec: pip install influxdb")
        return None
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        return None


def check_database(client, database):
    """Vérifier que la base de données existe"""
    print(f"\nVérification de la base de données '{database}'...")
    try:
        # Lister toutes les bases de données
        databases = client.get_list_database()
        db_names = [db['name'] for db in databases]
        
        print(f"   Bases de données disponibles: {len(db_names)}")
        for db in db_names:
            marker = "✓" if db == database else " "
            print(f"   {marker} {db}")
        
        if database in db_names:
            print(f"   ✓ Base de données '{database}' existe")
            return True
        else:
            print(f"   ✗ Base de données '{database}' n'existe pas")
            print(f"   Création de la base de données...")
            try:
                client.create_database(database)
                print(f"   ✓ Base de données '{database}' créée")
                return True
            except Exception as e:
                print(f"   ✗ Erreur lors de la création: {e}")
                return False
                
    except Exception as e:
        print(f"   ✗ Erreur lors de la vérification: {e}")
        return False


def check_measurements(client, database):
    """Vérifier les measurements (séries de temps) disponibles"""
    print(f"\nVérification des measurements...")
    try:
        # Lister les measurements
        measurements = client.query("SHOW MEASUREMENTS", database=database)
        
        if measurements:
            # Extraire les noms des measurements
            measurement_list = []
            for series in measurements:
                for point in series:
                    measurement_list.append(point['name'])
            
            print(f"   Measurements disponibles: {len(measurement_list)}")
            if measurement_list:
                print(f"   Exemples de measurements:")
                for m in measurement_list[:10]:
                    print(f"     - {m}")
            else:
                print(f"   ⚠ Aucune measurement trouvée")
                print(f"   Les données ne sont pas encore synchronisées depuis RedisTimeSeries")
            return measurement_list
        else:
            print(f"   ⚠ Aucune measurement trouvée")
            return []
            
    except Exception as e:
        print(f"   ✗ Erreur lors de la vérification des measurements: {e}")
        return []


def check_data_points(client, database, measurement=None):
    """Vérifier les points de données récents"""
    print(f"\nVérification des points de données...")
    try:
        if measurement:
            # Vérifier une measurement spécifique
            query = f'SELECT * FROM "{measurement}" ORDER BY time DESC LIMIT 10'
            print(f"   Requête: {query}")
        else:
            # Vérifier toutes les measurements
            query = 'SELECT * FROM /.*/ ORDER BY time DESC LIMIT 10'
            print(f"   Récupération des 10 derniers points de toutes les measurements...")
        
        result = client.query(query, database=database)
        
        if result:
            point_count = 0
            for series in result:
                for point in series:
                    point_count += 1
                    timestamp = point.get('time', 'N/A')
                    if isinstance(timestamp, str):
                        try:
                            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                            timestamp = dt.strftime('%Y-%m-%d %H:%M:%S')
                        except:
                            pass
                    print(f"   Point {point_count}:")
                    print(f"     Time: {timestamp}")
                    for key, value in point.items():
                        if key != 'time':
                            print(f"     {key}: {value}")
                    if point_count >= 10:
                        break
                    print()
            
            if point_count > 0:
                print(f"   ✓ {point_count} point(s) de données trouvé(s)")
                return point_count
            else:
                print(f"   ⚠ Aucun point de données trouvé")
                return 0
        else:
            print(f"   ⚠ Aucun résultat")
            return 0
            
    except Exception as e:
        print(f"   ✗ Erreur lors de la vérification des points: {e}")
        return 0


def check_series(client, database):
    """Vérifier les séries de temps disponibles"""
    print(f"\nVérification des séries de temps...")
    try:
        # Lister les séries
        result = client.query("SHOW SERIES", database=database)
        
        if result:
            series_list = []
            for series in result:
                for point in series:
                    series_list.append(point.get('key', 'N/A'))
            
            print(f"   Séries disponibles: {len(series_list)}")
            if series_list:
                print(f"   Exemples de séries:")
                for s in series_list[:10]:
                    print(f"     - {s}")
            else:
                print(f"   ⚠ Aucune série trouvée")
            return series_list
        else:
            print(f"   ⚠ Aucune série trouvée")
            return []
            
    except Exception as e:
        print(f"   ✗ Erreur lors de la vérification des séries: {e}")
        return []


def main():
    print("=" * 60)
    print("Vérification InfluxDB")
    print("=" * 60)
    
    print(f"\nConfiguration InfluxDB:")
    print(f"  Host: {INFLUX_HOST}")
    print(f"  Port: {INFLUX_PORT}")
    print(f"  Database: {INFLUX_DATABASE}")
    print(f"  User: {INFLUX_USER if INFLUX_USER else '(aucun)'}")
    print(f"  Password: {'***' if INFLUX_PASSWORD else '(aucun)'}")
    
    # Test de connexion réseau
    if not test_connection(INFLUX_HOST, INFLUX_PORT):
        print(f"\n{'='*60}")
        print("Vérifications à faire sur InfluxDB:")
        print(f"{'='*60}")
        print(f"1. InfluxDB est démarré: sudo systemctl status influxdb")
        print(f"2. InfluxDB écoute sur toutes les interfaces")
        print(f"3. Le firewall permet la connexion: sudo ufw allow {INFLUX_PORT}/tcp")
        print(f"4. InfluxDB écoute sur le port {INFLUX_PORT}: sudo netstat -tlnp | grep {INFLUX_PORT}")
        return
    
    # Test de connexion InfluxDB
    client = test_influxdb(INFLUX_HOST, INFLUX_PORT, INFLUX_DATABASE, INFLUX_USER, INFLUX_PASSWORD)
    
    if not client:
        print(f"\n{'='*60}")
        print("Vérifications à faire:")
        print(f"{'='*60}")
        print(f"1. InfluxDB est démarré sur {INFLUX_HOST}:{INFLUX_PORT}")
        print(f"2. Les identifiants sont corrects (user/password)")
        print(f"3. Le module influxdb-client est installé: pip install influxdb")
        return
    
    # Vérifier la base de données
    if not check_database(client, INFLUX_DATABASE):
        print(f"\n✗ Impossible de créer ou accéder à la base de données")
        return
    
    # Vérifier les measurements
    measurements = check_measurements(client, INFLUX_DATABASE)
    
    # Vérifier les séries
    series = check_series(client, INFLUX_DATABASE)
    
    # Vérifier les points de données
    if measurements:
        # Vérifier les points de la première measurement
        first_measurement = measurements[0]
        print(f"\n{'='*60}")
        print(f"Vérification des données pour '{first_measurement}'")
        print(f"{'='*60}")
        check_data_points(client, INFLUX_DATABASE, first_measurement)
    else:
        # Vérifier toutes les measurements
        check_data_points(client, INFLUX_DATABASE)
    
    print(f"\n{'='*60}")
    print("Vérification terminée")
    print(f"{'='*60}")
    
    if not measurements:
        print(f"\n⚠ Aucune donnée trouvée dans InfluxDB")
        print(f"\nProchaines étapes:")
        print(f"1. Vérifie que le collector tourne: python start_collector.py")
        print(f"2. Vérifie que la synchronisation RedisTimeSeries → InfluxDB fonctionne")
        print(f"3. Vérifie les logs du collector pour voir s'il y a des erreurs")
        print(f"4. Attends quelques cycles de synchronisation (toutes les 60 secondes)")
    else:
        print(f"\n✓ InfluxDB fonctionne correctement")
        print(f"  - {len(measurements)} measurement(s) disponible(s)")
        print(f"  - {len(series)} série(s) de temps disponible(s)")


if __name__ == '__main__':
    main()


