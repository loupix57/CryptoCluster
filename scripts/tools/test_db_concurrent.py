"""
Script de test pour les bases de donnees avec connexions simultanees

Teste Redis et InfluxDB sur node6.lan avec 42 connexions simultanees.
Mesure les performances d'ecriture et de lecture.
"""

import os
import sys
import time
import threading
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
import redis
from influxdb import InfluxDBClient

# Ajouter le repertoire racine du projet au PYTHONPATH
# Le script est dans scripts/tools/, donc on remonte de 2 niveaux
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.storage_config import get_redis_config, get_influx_config, get_influx_histo_config


# Nombre de connexions simultanees (peut etre surcharge via variable d'environnement)
NUM_CONNECTIONS = int(os.getenv('NUM_CONNECTIONS', '42'))

# Nombre d'operations par connexion (peut etre surcharge via variable d'environnement)
OPS_PER_CONNECTION = int(os.getenv('OPS_PER_CONNECTION', '100'))


class RedisTester:
    """Testeur pour Redis avec connexions simultanees"""
    
    def __init__(self, config):
        self.config = config
        self.results = {
            'writes': {'success': 0, 'errors': 0, 'times': []},
            'reads': {'success': 0, 'errors': 0, 'times': []}
        }
    
    def write_test(self, connection_id):
        """
        Test d'ecriture pour une connexion
        
        Args:
            connection_id: ID de la connexion (0 a NUM_CONNECTIONS-1)
        
        Returns:
            dict: Resultats du test
        """
        client = None
        try:
            # Ajouter un petit delai aleatoire pour eviter de saturer le serveur
            # avec toutes les connexions en meme temps
            time.sleep(random.uniform(0, 0.1 * (connection_id % 10)))
            
            # Creer une nouvelle connexion Redis avec des timeouts plus longs
            # pour les connexions distantes
            client = redis.Redis(
                host=self.config['host'],
                port=self.config['port'],
                db=self.config['db'],
                decode_responses=True,
                socket_connect_timeout=10,  # Augmente de 5 a 10 secondes
                socket_timeout=10,  # Augmente de 5 a 10 secondes
                retry_on_timeout=True,  # Retry automatique en cas de timeout
                health_check_interval=30  # Verifier la sante de la connexion
            )
            
            # Test de connexion avec retry
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    client.ping()
                    break
                except (redis.ConnectionError, redis.TimeoutError) as e:
                    if attempt < max_retries - 1:
                        time.sleep(0.5 * (attempt + 1))  # Backoff exponentiel
                    else:
                        raise
            
            write_times = []
            errors = 0
            
            # Effectuer des écritures
            for i in range(OPS_PER_CONNECTION):
                key = f"test:concurrent:{connection_id}:{i}"
                value = f"value_{connection_id}_{i}_{random.random()}"
                
                start = time.time()
                try:
                    client.set(key, value)
                    elapsed = time.time() - start
                    write_times.append(elapsed)
                except Exception as e:
                    errors += 1
                    # Afficher seulement les 5 premieres erreurs pour eviter le spam
                    if errors <= 5:
                        print(f"Erreur ecriture Redis connexion {connection_id}, op {i}: {e}")
            
            return {
                'connection_id': connection_id,
                'success': OPS_PER_CONNECTION - errors,
                'errors': errors,
                'times': write_times
            }
            
        except Exception as e:
            print(f"Erreur connexion Redis {connection_id}: {e}")
            return {
                'connection_id': connection_id,
                'success': 0,
                'errors': OPS_PER_CONNECTION,
                'times': []
            }
        finally:
            if client:
                client.close()
    
    def read_test(self, connection_id):
        """
        Test de lecture pour une connexion
        
        Args:
            connection_id: ID de la connexion
        
        Returns:
            dict: Resultats du test
        """
        client = None
        try:
            # Ajouter un petit delai aleatoire pour eviter de saturer le serveur
            time.sleep(random.uniform(0, 0.1 * (connection_id % 10)))
            
            # Creer une nouvelle connexion Redis avec des timeouts plus longs
            client = redis.Redis(
                host=self.config['host'],
                port=self.config['port'],
                db=self.config['db'],
                decode_responses=True,
                socket_connect_timeout=10,  # Augmente de 5 a 10 secondes
                socket_timeout=10,  # Augmente de 5 a 10 secondes
                retry_on_timeout=True,  # Retry automatique en cas de timeout
                health_check_interval=30  # Verifier la sante de la connexion
            )
            
            # Test de connexion avec retry
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    client.ping()
                    break
                except (redis.ConnectionError, redis.TimeoutError) as e:
                    if attempt < max_retries - 1:
                        time.sleep(0.5 * (attempt + 1))  # Backoff exponentiel
                    else:
                        raise
            
            read_times = []
            errors = 0
            
            # Effectuer des lectures
            for i in range(OPS_PER_CONNECTION):
                key = f"test:concurrent:{connection_id}:{i}"
                
                start = time.time()
                try:
                    value = client.get(key)
                    elapsed = time.time() - start
                    read_times.append(elapsed)
                    if value is None:
                        errors += 1
                except Exception as e:
                    errors += 1
                    # Afficher seulement les 5 premieres erreurs pour eviter le spam
                    if errors <= 5:
                        print(f"Erreur lecture Redis connexion {connection_id}, op {i}: {e}")
            
            return {
                'connection_id': connection_id,
                'success': OPS_PER_CONNECTION - errors,
                'errors': errors,
                'times': read_times
            }
            
        except Exception as e:
            # Afficher seulement les 10 premieres erreurs de connexion
            if connection_id < 10:
                print(f"Erreur connexion Redis {connection_id}: {e}")
            return {
                'connection_id': connection_id,
                'success': 0,
                'errors': OPS_PER_CONNECTION,
                'times': []
            }
        finally:
            if client:
                client.close()
    
    def run_write_test(self):
        """Lance le test d'ecriture avec toutes les connexions simultanees"""
        print(f"\n=== Test d'ecriture Redis avec {NUM_CONNECTIONS} connexions simultanees ===")
        print(f"Chaque connexion effectue {OPS_PER_CONNECTION} ecritures")
        
        start_time = time.time()
        results = []
        
        # Limiter le nombre de workers pour eviter de saturer le serveur
        # Utiliser au maximum 50 workers simultanes, meme si on a plus de connexions
        max_workers = min(NUM_CONNECTIONS, 50)
        if max_workers < NUM_CONNECTIONS:
            print(f"Note: Limitation a {max_workers} workers simultanes pour eviter la saturation")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(self.write_test, i) for i in range(NUM_CONNECTIONS)]
            
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        total_time = time.time() - start_time
        
        # Agreger les resultats
        total_success = sum(r['success'] for r in results)
        total_errors = sum(r['errors'] for r in results)
        all_times = []
        for r in results:
            all_times.extend(r['times'])
        
        avg_time = sum(all_times) / len(all_times) if all_times else 0
        min_time = min(all_times) if all_times else 0
        max_time = max(all_times) if all_times else 0
        
        # Compter les connexions qui ont echoue completement
        failed_connections = sum(1 for r in results if r['success'] == 0)
        
        print(f"\nResultats ecriture Redis:")
        print(f"  Temps total: {total_time:.2f}s")
        print(f"  Operations reussies: {total_success}")
        print(f"  Operations echouees: {total_errors}")
        if failed_connections > 0:
            print(f"  Connexions echouees: {failed_connections}/{NUM_CONNECTIONS}")
        print(f"  Temps moyen par operation: {avg_time*1000:.2f}ms")
        print(f"  Temps min: {min_time*1000:.2f}ms")
        print(f"  Temps max: {max_time*1000:.2f}ms")
        print(f"  Debit: {total_success/total_time:.0f} ops/s")
        
        return {
            'total_time': total_time,
            'total_success': total_success,
            'total_errors': total_errors,
            'avg_time': avg_time,
            'min_time': min_time,
            'max_time': max_time,
            'throughput': total_success/total_time if total_time > 0 else 0
        }
    
    def run_read_test(self):
        """Lance le test de lecture avec toutes les connexions simultanees"""
        print(f"\n=== Test de lecture Redis avec {NUM_CONNECTIONS} connexions simultanees ===")
        print(f"Chaque connexion effectue {OPS_PER_CONNECTION} lectures")
        
        start_time = time.time()
        results = []
        
        # Limiter le nombre de workers pour eviter de saturer le serveur
        # Utiliser au maximum 50 workers simultanes, meme si on a plus de connexions
        max_workers = min(NUM_CONNECTIONS, 50)
        if max_workers < NUM_CONNECTIONS:
            print(f"Note: Limitation a {max_workers} workers simultanes pour eviter la saturation")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(self.read_test, i) for i in range(NUM_CONNECTIONS)]
            
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        total_time = time.time() - start_time
        
        # Agreger les resultats
        total_success = sum(r['success'] for r in results)
        total_errors = sum(r['errors'] for r in results)
        all_times = []
        for r in results:
            all_times.extend(r['times'])
        
        avg_time = sum(all_times) / len(all_times) if all_times else 0
        min_time = min(all_times) if all_times else 0
        max_time = max(all_times) if all_times else 0
        
        # Compter les connexions qui ont echoue completement
        failed_connections = sum(1 for r in results if r['success'] == 0)
        
        print(f"\nResultats lecture Redis:")
        print(f"  Temps total: {total_time:.2f}s")
        print(f"  Operations reussies: {total_success}")
        print(f"  Operations echouees: {total_errors}")
        if failed_connections > 0:
            print(f"  Connexions echouees: {failed_connections}/{NUM_CONNECTIONS}")
        print(f"  Temps moyen par operation: {avg_time*1000:.2f}ms")
        print(f"  Temps min: {min_time*1000:.2f}ms")
        print(f"  Temps max: {max_time*1000:.2f}ms")
        print(f"  Debit: {total_success/total_time:.0f} ops/s")
        
        return {
            'total_time': total_time,
            'total_success': total_success,
            'total_errors': total_errors,
            'avg_time': avg_time,
            'min_time': min_time,
            'max_time': max_time,
            'throughput': total_success/total_time if total_time > 0 else 0
        }


class InfluxTester:
    """Testeur pour InfluxDB avec connexions simultanees"""
    
    def __init__(self, config):
        self.config = config
        self.results = {
            'writes': {'success': 0, 'errors': 0, 'times': []},
            'reads': {'success': 0, 'errors': 0, 'times': []}
        }
    
    def write_test(self, connection_id):
        """
        Test d'ecriture pour une connexion
        
        Args:
            connection_id: ID de la connexion
        
        Returns:
            dict: Resultats du test
        """
        client = None
        try:
            # Creer une nouvelle connexion InfluxDB
            client = InfluxDBClient(
                host=self.config['host'],
                port=self.config['port'],
                database=self.config['database'],
                username=self.config.get('username'),
                password=self.config.get('password')
            )
            
            # Verifier la connexion
            client.ping()
            
            write_times = []
            errors = 0
            
            # Effectuer des ecritures
            base_time = datetime.utcnow()
            for i in range(OPS_PER_CONNECTION):
                timestamp = base_time + timedelta(seconds=i)
                
                # Creer un point de donnees (simule une bougie)
                point = {
                    "measurement": "test_candles",
                    "tags": {
                        "exchange": "test",
                        "symbol": f"TEST/USDT",
                        "timeframe": "1m",
                        "connection": str(connection_id)
                    },
                    "time": timestamp.isoformat(),
                    "fields": {
                        "open": random.uniform(100, 200),
                        "high": random.uniform(100, 200),
                        "low": random.uniform(100, 200),
                        "close": random.uniform(100, 200),
                        "volume": random.uniform(1000, 10000)
                    }
                }
                
                start = time.time()
                try:
                    client.write_points([point])
                    elapsed = time.time() - start
                    write_times.append(elapsed)
                except Exception as e:
                    errors += 1
                    print(f"Erreur ecriture InfluxDB connexion {connection_id}, op {i}: {e}")
            
            return {
                'connection_id': connection_id,
                'success': OPS_PER_CONNECTION - errors,
                'errors': errors,
                'times': write_times
            }
            
        except Exception as e:
            print(f"Erreur connexion InfluxDB {connection_id}: {e}")
            return {
                'connection_id': connection_id,
                'success': 0,
                'errors': OPS_PER_CONNECTION,
                'times': []
            }
        finally:
            if client:
                client.close()
    
    def read_test(self, connection_id):
        """
        Test de lecture pour une connexion
        
        Args:
            connection_id: ID de la connexion
        
        Returns:
            dict: Resultats du test
        """
        client = None
        try:
            # Creer une nouvelle connexion InfluxDB
            client = InfluxDBClient(
                host=self.config['host'],
                port=self.config['port'],
                database=self.config['database'],
                username=self.config.get('username'),
                password=self.config.get('password')
            )
            
            # Verifier la connexion
            client.ping()
            
            read_times = []
            errors = 0
            
            # Effectuer des lectures
            for i in range(OPS_PER_CONNECTION):
                query = f'''
                SELECT open, high, low, close, volume
                FROM test_candles
                WHERE exchange = 'test' AND symbol = 'TEST/USDT' AND connection = '{connection_id}'
                ORDER BY time DESC LIMIT 1
                '''
                
                start = time.time()
                try:
                    result = client.query(query)
                    elapsed = time.time() - start
                    read_times.append(elapsed)
                    
                    # Verifier qu'on a des resultats
                    points = list(result.get_points())
                    if not points:
                        errors += 1
                except Exception as e:
                    errors += 1
                    print(f"Erreur lecture InfluxDB connexion {connection_id}, op {i}: {e}")
            
            return {
                'connection_id': connection_id,
                'success': OPS_PER_CONNECTION - errors,
                'errors': errors,
                'times': read_times
            }
            
        except Exception as e:
            print(f"Erreur connexion InfluxDB {connection_id}: {e}")
            return {
                'connection_id': connection_id,
                'success': 0,
                'errors': OPS_PER_CONNECTION,
                'times': []
            }
        finally:
            if client:
                client.close()
    
    def run_write_test(self, label="InfluxDB"):
        """Lance le test d'ecriture avec toutes les connexions simultanees"""
        print(f"\n=== Test d'ecriture {label} avec {NUM_CONNECTIONS} connexions simultanees ===")
        print(f"Chaque connexion effectue {OPS_PER_CONNECTION} ecritures")
        
        start_time = time.time()
        results = []
        
        with ThreadPoolExecutor(max_workers=NUM_CONNECTIONS) as executor:
            futures = [executor.submit(self.write_test, i) for i in range(NUM_CONNECTIONS)]
            
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        total_time = time.time() - start_time
        
        # Agreger les resultats
        total_success = sum(r['success'] for r in results)
        total_errors = sum(r['errors'] for r in results)
        all_times = []
        for r in results:
            all_times.extend(r['times'])
        
        avg_time = sum(all_times) / len(all_times) if all_times else 0
        min_time = min(all_times) if all_times else 0
        max_time = max(all_times) if all_times else 0
        
        print(f"\nResultats ecriture {label}:")
        print(f"  Temps total: {total_time:.2f}s")
        print(f"  Operations reussies: {total_success}")
        print(f"  Operations echouees: {total_errors}")
        print(f"  Temps moyen par operation: {avg_time*1000:.2f}ms")
        print(f"  Temps min: {min_time*1000:.2f}ms")
        print(f"  Temps max: {max_time*1000:.2f}ms")
        print(f"  Debit: {total_success/total_time:.0f} ops/s")
        
        return {
            'total_time': total_time,
            'total_success': total_success,
            'total_errors': total_errors,
            'avg_time': avg_time,
            'min_time': min_time,
            'max_time': max_time,
            'throughput': total_success/total_time if total_time > 0 else 0
        }
    
    def run_read_test(self, label="InfluxDB"):
        """Lance le test de lecture avec toutes les connexions simultanees"""
        print(f"\n=== Test de lecture {label} avec {NUM_CONNECTIONS} connexions simultanees ===")
        print(f"Chaque connexion effectue {OPS_PER_CONNECTION} lectures")
        
        start_time = time.time()
        results = []
        
        with ThreadPoolExecutor(max_workers=NUM_CONNECTIONS) as executor:
            futures = [executor.submit(self.read_test, i) for i in range(NUM_CONNECTIONS)]
            
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        total_time = time.time() - start_time
        
        # Agreger les resultats
        total_success = sum(r['success'] for r in results)
        total_errors = sum(r['errors'] for r in results)
        all_times = []
        for r in results:
            all_times.extend(r['times'])
        
        avg_time = sum(all_times) / len(all_times) if all_times else 0
        min_time = min(all_times) if all_times else 0
        max_time = max(all_times) if all_times else 0
        
        print(f"\nResultats lecture {label}:")
        print(f"  Temps total: {total_time:.2f}s")
        print(f"  Operations reussies: {total_success}")
        print(f"  Operations echouees: {total_errors}")
        print(f"  Temps moyen par operation: {avg_time*1000:.2f}ms")
        print(f"  Temps min: {min_time*1000:.2f}ms")
        print(f"  Temps max: {max_time*1000:.2f}ms")
        print(f"  Debit: {total_success/total_time:.0f} ops/s")
        
        return {
            'total_time': total_time,
            'total_success': total_success,
            'total_errors': total_errors,
            'avg_time': avg_time,
            'min_time': min_time,
            'max_time': max_time,
            'throughput': total_success/total_time if total_time > 0 else 0
        }


def cleanup_redis_test_data():
    """Nettoie les donnees de test Redis"""
    client = None
    try:
        config = get_redis_config()
        
        # Essayer plusieurs fois avec retry
        max_retries = 3
        for attempt in range(max_retries):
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
                
                # Test de connexion avec timeout court
                client.ping()
                break
            except (redis.ConnectionError, redis.TimeoutError) as e:
                if attempt < max_retries - 1:
                    time.sleep(1 * (attempt + 1))  # Backoff exponentiel
                else:
                    raise
        
        # Supprimer toutes les cles de test par batch pour eviter les timeouts
        # Utiliser SCAN au lieu de KEYS pour etre plus efficace
        keys_to_delete = []
        cursor = 0
        max_iterations = 100  # Limiter les iterations pour eviter les boucles infinies
        
        for _ in range(max_iterations):
            cursor, keys = client.scan(cursor, match="test:concurrent:*", count=1000)
            keys_to_delete.extend(keys)
            if cursor == 0:
                break
        
        if keys_to_delete:
            # Supprimer par batch de 1000 cles pour eviter les timeouts
            batch_size = 1000
            for i in range(0, len(keys_to_delete), batch_size):
                batch = keys_to_delete[i:i+batch_size]
                client.delete(*batch)
            print(f"  Nettoyage Redis: {len(keys_to_delete)} cles supprimees")
        else:
            print(f"  Nettoyage Redis: aucune cle a supprimer")
        
        if client:
            client.close()
            
    except (redis.ConnectionError, redis.TimeoutError):
        print(f"  Nettoyage Redis: connexion impossible (Redis non accessible ou timeout)")
    except Exception as e:
        print(f"  Nettoyage Redis: erreur ({type(e).__name__}: {str(e)[:50]})")
    finally:
        if client:
            try:
                client.close()
            except:
                pass


def cleanup_influx_test_data(config=None):
    """Nettoie les donnees de test InfluxDB"""
    if config is None:
        config = get_influx_config()
    
    client = None
    try:
        # Essayer plusieurs fois avec retry
        max_retries = 3
        for attempt in range(max_retries):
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
                client.ping()
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(1 * (attempt + 1))  # Backoff exponentiel
                else:
                    raise
        
        # Supprimer les donnees de test
        query = "DROP MEASUREMENT test_candles"
        try:
            client.query(query)
            db_name = config.get('database', 'unknown')
            print(f"  Nettoyage InfluxDB ({db_name}): mesure test_candles supprimee")
        except Exception:
            # La mesure n'existe peut-etre pas encore
            db_name = config.get('database', 'unknown')
            print(f"  Nettoyage InfluxDB ({db_name}): mesure inexistante ou erreur")
        
        if client:
            client.close()
            
    except Exception as e:
        db_name = config.get('database', 'unknown')
        print(f"  Nettoyage InfluxDB ({db_name}): connexion impossible ({type(e).__name__}: {str(e)[:50]})")
    finally:
        if client:
            try:
                client.close()
            except:
                pass


def main():
    """Fonction principale"""
    print("=" * 70)
    print("Test des bases de donnees avec connexions simultanees")
    print("=" * 70)
    print(f"Nombre de connexions simultanees: {NUM_CONNECTIONS}")
    print(f"Operations par connexion: {OPS_PER_CONNECTION}")
    print(f"Total d'operations: {NUM_CONNECTIONS * OPS_PER_CONNECTION}")
    
    # Recuperer les configurations
    redis_config = get_redis_config()
    influx_config = get_influx_config()
    influx_histo_config = get_influx_histo_config()
    
    # Si on est sur un serveur distant, utiliser localhost
    # Sinon utiliser la config normale
    import socket
    hostname = socket.gethostname()
    if any(node in hostname.lower() for node in ['node6', 'node8', 'raspberry-6', 'raspberry-8']):
        redis_config = redis_config.copy()
        redis_config['host'] = 'localhost'
        influx_config = influx_config.copy()
        influx_config['host'] = 'localhost'
        influx_histo_config = influx_histo_config.copy()
        influx_histo_config['host'] = 'localhost'
    
    print(f"\nConfiguration Redis: {redis_config['host']}:{redis_config['port']}")
    print(f"Configuration InfluxDB: {influx_config['host']}:{influx_config['port']}")
    print(f"Configuration InfluxDB Historique: {influx_histo_config['host']}:{influx_histo_config['port']}")
    
    # Nettoyer les anciennes donnees de test
    print("\nNettoyage des anciennes donnees de test...")
    cleanup_redis_test_data()
    cleanup_influx_test_data(influx_config)
    cleanup_influx_test_data(influx_histo_config)
    
    # Tests Redis
    print("\n" + "=" * 70)
    print("TESTS REDIS")
    print("=" * 70)
    
    redis_tester = RedisTester(redis_config)
    
    # Test d'ecriture Redis
    redis_write_results = redis_tester.run_write_test()
    
    # Attendre un peu pour que les ecritures soient bien propagees
    time.sleep(1)
    
    # Test de lecture Redis
    redis_read_results = redis_tester.run_read_test()
    
    # Tests InfluxDB
    print("\n" + "=" * 70)
    print("TESTS INFLUXDB")
    print("=" * 70)
    
    influx_tester = InfluxTester(influx_config)
    
    # Test d'ecriture InfluxDB
    influx_write_results = influx_tester.run_write_test()
    
    # Attendre un peu pour que les ecritures soient bien propagees
    time.sleep(2)
    
    # Test de lecture InfluxDB
    influx_read_results = influx_tester.run_read_test()
    
    # Tests InfluxDB Historique
    print("\n" + "=" * 70)
    print("TESTS INFLUXDB HISTORIQUE")
    print("=" * 70)
    
    influx_histo_tester = InfluxTester(influx_histo_config)
    
    # Test d'ecriture InfluxDB Historique
    influx_histo_write_results = influx_histo_tester.run_write_test("InfluxDB Historique")
    
    # Attendre un peu pour que les ecritures soient bien propagees
    time.sleep(2)
    
    # Test de lecture InfluxDB Historique
    influx_histo_read_results = influx_histo_tester.run_read_test("InfluxDB Historique")
    
    # Resume final
    print("\n" + "=" * 70)
    print("RESUME DES TESTS")
    print("=" * 70)
    
    print("\nRedis:")
    print(f"  Ecriture: {redis_write_results['total_success']} succes, "
          f"{redis_write_results['throughput']:.0f} ops/s")
    print(f"  Lecture: {redis_read_results['total_success']} succes, "
          f"{redis_read_results['throughput']:.0f} ops/s")
    
    print("\nInfluxDB:")
    print(f"  Ecriture: {influx_write_results['total_success']} succes, "
          f"{influx_write_results['throughput']:.0f} ops/s")
    print(f"  Lecture: {influx_read_results['total_success']} succes, "
          f"{influx_read_results['throughput']:.0f} ops/s")
    
    print("\nInfluxDB Historique:")
    print(f"  Ecriture: {influx_histo_write_results['total_success']} succes, "
          f"{influx_histo_write_results['throughput']:.0f} ops/s")
    print(f"  Lecture: {influx_histo_read_results['total_success']} succes, "
          f"{influx_histo_read_results['throughput']:.0f} ops/s")
    
    # Nettoyage final - s'assurer que toutes les donnees de test sont supprimees
    print("\n" + "=" * 70)
    print("NETTOYAGE FINAL DES DONNEES DE TEST")
    print("=" * 70)
    print("\nSuppression de toutes les donnees de test...")
    
    cleanup_redis_test_data()
    cleanup_influx_test_data(influx_config)
    cleanup_influx_test_data(influx_histo_config)
    
    print("\nNettoyage termine - toutes les donnees de test ont ete supprimees")
    print("\nTests termines!")


if __name__ == "__main__":
    main()

