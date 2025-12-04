"""
Script de test simple pour les connexions simultanees aux bases de donnees

Teste Redis et InfluxDB avec un nombre configurable de connexions simultanees.
Utile pour verifier que les optimisations fonctionnent correctement.
"""

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# Ajouter le repertoire racine au PYTHONPATH
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.storage_config import get_redis_config, get_influx_config
import redis
from influxdb import InfluxDBClient


def test_redis_connection(connection_id, config):
    """Test une connexion Redis"""
    client = None
    try:
        client = redis.Redis(
            host=config['host'],
            port=config['port'],
            db=config['db'],
            decode_responses=True,
            socket_connect_timeout=10,
            socket_timeout=10,
            retry_on_timeout=True
        )
        
        # Test de connexion
        start = time.time()
        client.ping()
        elapsed = time.time() - start
        
        return {
            'success': True,
            'connection_id': connection_id,
            'time': elapsed
        }
    except Exception as e:
        return {
            'success': False,
            'connection_id': connection_id,
            'error': str(e)
        }
    finally:
        if client:
            try:
                client.close()
            except:
                pass


def test_influx_connection(connection_id, config):
    """Test une connexion InfluxDB"""
    client = None
    try:
        client = InfluxDBClient(
            host=config['host'],
            port=config['port'],
            database=config['database'],
            username=config.get('username'),
            password=config.get('password'),
            timeout=10
        )
        
        # Test de connexion
        start = time.time()
        client.ping()
        elapsed = time.time() - start
        
        return {
            'success': True,
            'connection_id': connection_id,
            'time': elapsed
        }
    except Exception as e:
        return {
            'success': False,
            'connection_id': connection_id,
            'error': str(e)
        }
    finally:
        if client:
            try:
                client.close()
            except:
                pass


def test_connections(num_connections=50):
    """Test les connexions simultanees"""
    print("=" * 70)
    print("Test de connexions simultanees")
    print("=" * 70)
    print(f"Nombre de connexions: {num_connections}")
    print()
    
    # Recuperer les configurations
    redis_config = get_redis_config()
    influx_config = get_influx_config()
    
    print(f"Redis: {redis_config['host']}:{redis_config['port']}")
    print(f"InfluxDB: {influx_config['host']}:{influx_config['port']}")
    print()
    
    # Test Redis
    print("=" * 70)
    print("TEST REDIS")
    print("=" * 70)
    
    start_time = time.time()
    results_redis = []
    
    with ThreadPoolExecutor(max_workers=min(num_connections, 50)) as executor:
        futures = [executor.submit(test_redis_connection, i, redis_config) 
                  for i in range(num_connections)]
        
        for future in as_completed(futures):
            results_redis.append(future.result())
    
    total_time = time.time() - start_time
    
    # Analyser les resultats Redis
    success_redis = sum(1 for r in results_redis if r['success'])
    failed_redis = num_connections - success_redis
    times_redis = [r['time'] for r in results_redis if r['success']]
    
    print(f"Connexions reussies: {success_redis}/{num_connections}")
    if failed_redis > 0:
        print(f"Connexions echouees: {failed_redis}")
        # Afficher les 5 premieres erreurs
        errors = [r for r in results_redis if not r['success']]
        for err in errors[:5]:
            print(f"  Connexion {err['connection_id']}: {err.get('error', 'Unknown')}")
    
    if times_redis:
        avg_time = sum(times_redis) / len(times_redis)
        min_time = min(times_redis)
        max_time = max(times_redis)
        print(f"Temps moyen: {avg_time*1000:.2f}ms")
        print(f"Temps min: {min_time*1000:.2f}ms")
        print(f"Temps max: {max_time*1000:.2f}ms")
    
    print(f"Temps total: {total_time:.2f}s")
    print()
    
    # Test InfluxDB
    print("=" * 70)
    print("TEST INFLUXDB")
    print("=" * 70)
    
    start_time = time.time()
    results_influx = []
    
    with ThreadPoolExecutor(max_workers=min(num_connections, 50)) as executor:
        futures = [executor.submit(test_influx_connection, i, influx_config) 
                  for i in range(num_connections)]
        
        for future in as_completed(futures):
            results_influx.append(future.result())
    
    total_time = time.time() - start_time
    
    # Analyser les resultats InfluxDB
    success_influx = sum(1 for r in results_influx if r['success'])
    failed_influx = num_connections - success_influx
    times_influx = [r['time'] for r in results_influx if r['success']]
    
    print(f"Connexions reussies: {success_influx}/{num_connections}")
    if failed_influx > 0:
        print(f"Connexions echouees: {failed_influx}")
        # Afficher les 5 premieres erreurs
        errors = [r for r in results_influx if not r['success']]
        for err in errors[:5]:
            print(f"  Connexion {err['connection_id']}: {err.get('error', 'Unknown')}")
    
    if times_influx:
        avg_time = sum(times_influx) / len(times_influx)
        min_time = min(times_influx)
        max_time = max(times_influx)
        print(f"Temps moyen: {avg_time*1000:.2f}ms")
        print(f"Temps min: {min_time*1000:.2f}ms")
        print(f"Temps max: {max_time*1000:.2f}ms")
    
    print(f"Temps total: {total_time:.2f}s")
    print()
    
    # Resume
    print("=" * 70)
    print("RESUME")
    print("=" * 70)
    print(f"Redis: {success_redis}/{num_connections} connexions reussies")
    print(f"InfluxDB: {success_influx}/{num_connections} connexions reussies")
    
    if success_redis == num_connections and success_influx == num_connections:
        print("✅ Toutes les connexions ont reussi!")
        return 0
    else:
        print("⚠️  Certaines connexions ont echoue")
        return 1


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Test de connexions simultanees')
    parser.add_argument('-n', '--num-connections', type=int, default=50,
                       help='Nombre de connexions simultanees (default: 50)')
    
    args = parser.parse_args()
    
    exit_code = test_connections(args.num_connections)
    sys.exit(exit_code)

