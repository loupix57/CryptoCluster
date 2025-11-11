#!/usr/bin/env python3
"""
Script de monitoring pour CryptoCluster
Affiche l'état du système : workers Dispy, Redis, InfluxDB, collecte
"""

import sys
import os
from datetime import datetime, timedelta

# Ajouter le répertoire racine du projet au PYTHONPATH (2 niveaux au-dessus)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import subprocess
import socket
from collections import defaultdict

try:
    import redis
except ImportError:
    redis = None

try:
    from influxdb import InfluxDBClient
except ImportError:
    InfluxDBClient = None

from inventory.nodes import get_workers, get_master, get_storage_node
from config.storage_config import (
    REDIS_HOST, REDIS_PORT, REDIS_DB,
    INFLUX_HOST, INFLUX_PORT, INFLUX_DATABASE, INFLUX_USER, INFLUX_PASSWORD
)


def print_section(title, char="="):
    """Affiche une section avec un titre"""
    print(f"\n{char * 60}")
    print(f"{title}")
    print(f"{char * 60}")


def check_dispy_workers():
    """Vérifie l'état des workers Dispy"""
    print_section("Workers Dispy")
    
    workers = get_workers()
    master = get_master()
    
    print(f"Scheduler: {master}")
    print(f"Workers: {len(workers)}")
    print()
    
    working = []
    not_working = []
    
    for worker in workers:
        try:
            # Résoudre l'IP du worker
            worker_ip = socket.gethostbyname(worker)
            
            # Vérifier si dispynode tourne
            # Utiliser ssh avec redirection d'erreur pour Windows
            if sys.platform == 'win32':
                cmd = f'ssh -o ConnectTimeout=3 -o BatchMode=yes pi@{worker} "pgrep -f dispynode" 2>$null'
            else:
                cmd = f"ssh -o ConnectTimeout=3 -o BatchMode=yes pi@{worker} 'pgrep -f dispynode' 2>/dev/null"
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0 and result.stdout.strip():
                pid = result.stdout.strip().split('\n')[0]
                working.append((worker, worker_ip, pid))
                print(f"  ✓ {worker} ({worker_ip}) - PID: {pid}")
            else:
                not_working.append((worker, worker_ip))
                print(f"  ✗ {worker} ({worker_ip}) - Non démarré")
                
        except socket.gaierror:
            not_working.append((worker, "DNS error"))
            print(f"  ✗ {worker} - Erreur DNS")
        except Exception as e:
            not_working.append((worker, str(e)))
            print(f"  ✗ {worker} - Erreur: {e}")
    
    print(f"\nRésumé: {len(working)}/{len(workers)} workers actifs")
    if not_working:
        print(f"Nœuds en erreur: {', '.join([w[0] for w in not_working])}")
    
    return len(working), len(not_working)


def check_redis():
    """Vérifie l'état de Redis et RedisTimeSeries"""
    print_section("Redis & RedisTimeSeries")
    
    print(f"Host: {REDIS_HOST}:{REDIS_PORT}")
    
    if not redis:
        print("  ✗ Module redis non installé")
        return False, 0, {}
    
    try:
        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True, socket_timeout=5)
        
        # Test de connexion
        r.ping()
        print(f"  ✓ Connexion Redis OK")
        
        # Vérifier RedisTimeSeries
        try:
            modules = r.execute_command('MODULE', 'LIST')
            timeseries_loaded = any('timeseries' in str(m).lower() for m in modules)
            if timeseries_loaded:
                print(f"  ✓ RedisTimeSeries chargé")
            else:
                print(f"  ⚠ RedisTimeSeries non chargé")
        except:
            print(f"  ⚠ Impossible de vérifier les modules")
        
        # Compter les clés
        all_keys = r.keys('*')
        tick_keys = r.keys('tick:*')
        price_keys = r.keys('tick:*:price')
        
        print(f"  Clés totales: {len(all_keys)}")
        print(f"  Clés tick:*: {len(tick_keys)}")
        
        # Obtenir les dernières valeurs
        latest_values = {}
        if price_keys:
            print(f"\n  Dernières valeurs (top 5):")
            for key in price_keys[:5]:
                try:
                    result = r.execute_command('TS.GET', key)
                    if result:
                        timestamp_ms, value = result
                        timestamp = datetime.fromtimestamp(timestamp_ms / 1000)
                        age = datetime.now() - timestamp
                        latest_values[key] = {
                            'value': value,
                            'timestamp': timestamp,
                            'age_seconds': age.total_seconds()
                        }
                        symbol = key.split(':')[2]
                        print(f"    {symbol}: {value} (il y a {int(age.total_seconds())}s)")
                except Exception as e:
                    pass
        
        # Statistiques par exchange
        exchanges = defaultdict(int)
        for key in tick_keys:
            parts = key.split(':')
            if len(parts) >= 2:
                exchanges[parts[1]] += 1
        
        if exchanges:
            print(f"\n  Séries par exchange:")
            for exchange, count in sorted(exchanges.items()):
                print(f"    {exchange}: {count} séries")
        
        return True, len(tick_keys), latest_values
        
    except redis.ConnectionError:
        print(f"  ✗ Impossible de se connecter à Redis")
        print(f"    Vérifie que Redis est démarré sur {REDIS_HOST}:{REDIS_PORT}")
        return False, 0, {}
    except Exception as e:
        print(f"  ✗ Erreur: {e}")
        return False, 0, {}


def check_influxdb():
    """Vérifie l'état d'InfluxDB"""
    print_section("InfluxDB")
    
    print(f"Host: {INFLUX_HOST}:{INFLUX_PORT}")
    print(f"Database: {INFLUX_DATABASE}")
    
    if not InfluxDBClient:
        print("  ✗ Module influxdb non installé")
        return False, 0, []
    
    try:
        client = InfluxDBClient(
            host=INFLUX_HOST,
            port=INFLUX_PORT,
            database=INFLUX_DATABASE,
            username=INFLUX_USER if INFLUX_USER else None,
            password=INFLUX_PASSWORD if INFLUX_PASSWORD else None,
            timeout=5
        )
        
        # Test de connexion
        version = client.ping()
        print(f"  ✓ Connexion InfluxDB OK (version: {version})")
        
        # Vérifier les measurements
        query = 'SHOW MEASUREMENTS'
        result = client.query(query, database=INFLUX_DATABASE)
        
        measurements = []
        if result:
            for series in result:
                for point in series:
                    measurements.append(point.get('name', ''))
        
        print(f"  Measurements: {len(measurements)}")
        
        if measurements:
            print(f"    {', '.join(measurements[:5])}")
            if len(measurements) > 5:
                print(f"    ... et {len(measurements) - 5} autres")
        
        # Compter les points récents (dernières 24h)
        point_counts = {}
        for measurement in measurements[:3]:  # Top 3 measurements
            try:
                query = f'SELECT COUNT(*) FROM "{measurement}" WHERE time > now() - 24h'
                result = client.query(query, database=INFLUX_DATABASE)
                if result:
                    for series in result:
                        for point in series:
                            count = point.get('count_value', 0)
                            point_counts[measurement] = count
            except:
                pass
        
        if point_counts:
            print(f"\n  Points (24h):")
            for measurement, count in point_counts.items():
                print(f"    {measurement}: {count:,} points")
        
        return True, len(measurements), measurements
        
    except Exception as e:
        print(f"  ✗ Erreur: {e}")
        return False, 0, []


def check_collection_status(redis_ok, redis_series, latest_values):
    """Vérifie le statut de la collecte"""
    print_section("Statut de la collecte")
    
    if not redis_ok:
        print("  ⚠ Redis non accessible, impossible de vérifier la collecte")
        return
    
    if redis_series == 0:
        print("  ⚠ Aucune série trouvée dans Redis")
        print("    Le collector n'a peut-être pas encore démarré")
        return
    
    print(f"  Séries actives: {redis_series}")
    
    if latest_values:
        # Vérifier l'âge des dernières valeurs
        now = datetime.now()
        fresh_count = 0
        stale_count = 0
        
        for key, info in latest_values.items():
            age = info['age_seconds']
            if age < 10:  # Moins de 10 secondes = frais
                fresh_count += 1
            elif age > 60:  # Plus d'1 minute = périmé
                stale_count += 1
        
        print(f"  Séries fraîches (<10s): {fresh_count}")
        print(f"  Séries périmées (>60s): {stale_count}")
        
        if stale_count > 0:
            print(f"  ⚠ Certaines séries ne sont pas à jour")
            print(f"    Vérifie que le collector tourne et fonctionne")
        else:
            print(f"  ✓ Collecte active")
    else:
        print(f"  ⚠ Aucune valeur récente trouvée")
        print(f"    Les clés existent mais sont peut-être vides")


def main():
    """Fonction principale"""
    print("=" * 60)
    print("CryptoCluster - Monitoring système")
    print("=" * 60)
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Vérifier les workers Dispy
    working_count, not_working_count = check_dispy_workers()
    
    # Vérifier Redis
    redis_ok, redis_series, latest_values = check_redis()
    
    # Vérifier InfluxDB
    influx_ok, influx_measurements, measurements = check_influxdb()
    
    # Vérifier le statut de la collecte
    check_collection_status(redis_ok, redis_series, latest_values)
    
    # Résumé final
    print_section("Résumé", "=")
    
    status = []
    if working_count > 0:
        status.append(f"✓ {working_count} workers actifs")
    if not_working_count > 0:
        status.append(f"✗ {not_working_count} workers inactifs")
    if redis_ok:
        status.append(f"✓ Redis OK ({redis_series} séries)")
    else:
        status.append("✗ Redis inaccessible")
    if influx_ok:
        status.append(f"✓ InfluxDB OK ({influx_measurements} measurements)")
    else:
        status.append("✗ InfluxDB inaccessible")
    
    for s in status:
        print(f"  {s}")
    
    print()
    
    # Suggestions (chemins mis à jour)
    if not_working_count > 0:
        print("💡 Actions recommandées:")
        print("  - Vérifie les nœuds inactifs: .\\scripts\\dispy\\diagnose_dispy_nodes.ps1")
        print("  - Redémarre les services: .\\scripts\\dispy\\deploy_dispy_worker.ps1")
    
    if not redis_ok:
        print("💡 Actions recommandées:")
        print(f"  - Vérifie Redis: python scripts\\monitoring\\check_redis.py")
        print(f"  - Vérifie que Redis est démarré sur {REDIS_HOST}")
    
    if not influx_ok:
        print("💡 Actions recommandées:")
        print(f"  - Vérifie InfluxDB: python scripts\\monitoring\\check_influxdb.py")
        print(f"  - Vérifie que InfluxDB est démarré sur {INFLUX_HOST}")
    
    if redis_ok and redis_series == 0:
        print("💡 Actions recommandées:")
        print("  - Lance le collector: python start_collector.py")
        print("  - Vérifie les logs pour voir s'il y a des erreurs")


if __name__ == '__main__':
    main()


