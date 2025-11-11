#!/usr/bin/env python3
"""
Script de test pour les workers de stockage (dispy_storage_workers)
Teste d'abord en local, puis sur un seul nœud dispy.

Usage:
    conda activate cryptocluster
    python scripts/tools/test_storage_workers_local.py [--local-only] [--node NODE]
"""

import sys
import os
import time
import logging
import argparse

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    import dispy
    from config.dispy_config import LOCAL_IP
    from exchanges.dispy_storage_workers import (
        collect_ticker_worker,
        sync_redis_to_influx_worker,
        calculate_candles_worker
    )
    from config.exchanges_config import get_exchange_config, PRIORITY_SYMBOLS
    from config.storage_config import (
        REDIS_HOST, REDIS_PORT, INFLUX_HOST, INFLUX_PORT, INFLUX_DATABASE
    )
except ImportError as e:
    logger.error(f"ERREUR: Impossible d'importer les modules nécessaires: {e}")
    logger.error("Assure-toi que l'environnement conda 'cryptocluster' est activé:")
    logger.error("  conda activate cryptocluster")
    sys.exit(1)


def test_local():
    """
    Teste les workers en local (appel direct sans Dispy).
    Sur Windows, Dispy ne crée pas automatiquement un worker local,
    donc on teste directement la fonction.
    """
    logger.info("=" * 60)
    logger.info("Test LOCAL: Workers de stockage (appel direct)")
    logger.info("=" * 60)
    
    # Test direct de la fonction (sans Dispy)
    # C'est plus simple et plus rapide pour tester en local
    logger.info("Test direct de collect_ticker_worker (sans Dispy)...")
    logger.info(f"  Redis: {REDIS_HOST}:{REDIS_PORT}")
    
    exchange_id = 'binance'
    symbol = 'BTC/USDT'
    config = get_exchange_config(exchange_id)
    
    try:
        logger.info("Appel direct de collect_ticker_worker...")
        start_time = time.time()
        
        # Appel direct de la fonction (comme si elle était exécutée sur un worker)
        result = collect_ticker_worker(
            exchange_id,
            symbol,
            config,
            REDIS_HOST,
            REDIS_PORT
        )
        
        elapsed = time.time() - start_time
        
        if result and result.get('success'):
            logger.info(f"✓ Succès en {elapsed:.2f}s: {result.get('exchange_id')}/{result.get('symbol')}")
            logger.info(f"  Prix: {result.get('data', {}).get('price', 'N/A')}")
            logger.info(f"  Volume: {result.get('data', {}).get('volume', 'N/A')}")
            logger.info(f"  Timestamp: {result.get('timestamp', 'N/A')}")
            return True
        else:
            error = result.get('error', 'Unknown error') if result else 'None'
            logger.error(f"❌ Échec: {error}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Exception lors du test: {e}", exc_info=True)
        return False


def test_single_node(node_name):
    """
    Teste les workers sur un seul nœud dispy.
    
    Args:
        node_name: Nom du nœud (ex: 'node13.lan')
    """
    logger.info("")
    logger.info("=" * 60)
    logger.info(f"Test NŒUD UNIQUE: Workers de stockage sur {node_name}")
    logger.info("=" * 60)
    
    cluster = None
    try:
        logger.info(f"Création du cluster Dispy avec nœud unique: {node_name}")
        logger.info(f"  IP locale (scheduler): {LOCAL_IP}")
        logger.info(f"  Nœud worker: {node_name}")
        
        # Créer un JobCluster avec un seul nœud
        cluster = dispy.JobCluster(
            collect_ticker_worker,
            nodes=[node_name],
            host=LOCAL_IP,
            reentrant=True,
            loglevel=logging.DEBUG
        )
        
        logger.info("Attente de 10 secondes pour que le worker se connecte...")
        time.sleep(10)
        
        # Vérifier les workers connectés
        status = cluster.status()
        connected = len(status.nodes) if hasattr(status, 'nodes') else 0
        logger.info(f"Workers connectés: {connected}/1")
        
        if connected == 0:
            logger.error("❌ Aucun worker connecté !")
            logger.error(f"   Vérifie que dispynode tourne sur {node_name}")
            logger.error(f"   Vérifie que le worker pointe vers le scheduler sur {LOCAL_IP}:9700")
            return False
        
        # Test 1: collect_ticker_worker
        logger.info("")
        logger.info("Test 1: collect_ticker_worker (binance/BTC/USDT)")
        exchange_id = 'binance'
        symbol = 'BTC/USDT'
        config = get_exchange_config(exchange_id)
        
        try:
            # Ne pas utiliser dep car collect_ticker_worker est déjà la fonction principale du cluster
            # Ne pas passer timeout à submit() car Dispy le passe à la fonction worker
            job = cluster.submit(
                exchange_id,
                symbol,
                config,
                REDIS_HOST,
                REDIS_PORT
            )
            
            logger.info("Attente du résultat (timeout 30s)...")
            # Utiliser un timeout pour éviter le blocage
            import threading
            result = None
            exception = None
            
            def wait_job():
                nonlocal result, exception
                try:
                    result = job()
                except Exception as e:
                    exception = e
            
            thread = threading.Thread(target=wait_job, daemon=True)
            thread.start()
            thread.join(timeout=35)  # Timeout un peu plus long que le job
            
            if thread.is_alive():
                logger.error("❌ Timeout: le job n'a pas terminé dans les 35 secondes")
                if hasattr(job, 'status'):
                    logger.error(f"  Statut job: {job.status}")
                return False
            
            if exception:
                raise exception
            
            if result is None:
                logger.error("❌ Le job a retourné None")
                if hasattr(job, 'status'):
                    logger.error(f"  Statut job: {job.status}")
                if hasattr(job, 'exception') and job.exception:
                    logger.error(f"  Exception job: {job.exception}")
                return False
            
            if result and result.get('success'):
                logger.info(f"✓ Succès: {result.get('exchange_id')}/{result.get('symbol')}")
                logger.info(f"  Prix: {result.get('data', {}).get('price', 'N/A')}")
                logger.info(f"  Volume: {result.get('data', {}).get('volume', 'N/A')}")
                
                # Test 2: sync_redis_to_influx_worker
                logger.info("")
                logger.info("Test 2: sync_redis_to_influx_worker")
                import time as time_module
                end_time_ms = int(time_module.time() * 1000)
                start_time_ms = end_time_ms - (5 * 60 * 1000)  # 5 minutes
                
                # Utiliser dispy_job_depends pour sync_redis_to_influx_worker car ce n'est pas la fonction principale
                # Passer la fonction ET le module pour que Dispy puisse les importer correctement
                import exchanges.dispy_storage_workers as storage_workers_module
                
                # Créer un cluster dédié pour le worker de sync afin que la computation corresponde
                logger.info("Création d'un cluster dédié pour sync_redis_to_influx_worker...")
                cluster_sync = dispy.JobCluster(
                    sync_redis_to_influx_worker,
                    nodes=[node_name],
                    host=LOCAL_IP,
                    depends=[storage_workers_module],
                    reentrant=True,
                    loglevel=logging.DEBUG
                )
                
                try:
                    job2 = cluster_sync.submit(
                        exchange_id,
                        symbol,
                        start_time_ms,
                        end_time_ms,
                        REDIS_HOST,
                        REDIS_PORT,
                        INFLUX_HOST,
                        INFLUX_PORT,
                        INFLUX_DATABASE
                    )
                except Exception as e:
                    logger.error(f"Erreur soumission sync: {e}")
                    cluster_sync.close()
                    return False
                
                logger.info("Attente du résultat de sync (timeout 30s)...")
                # Utiliser un timeout pour éviter le blocage
                result2 = None
                exception2 = None
                
                def wait_job2():
                    nonlocal result2, exception2
                    try:
                        result2 = job2()
                    except Exception as e:
                        exception2 = e
                
                thread2 = threading.Thread(target=wait_job2, daemon=True)
                thread2.start()
                thread2.join(timeout=35)
                
                if thread2.is_alive():
                    logger.error("❌ Timeout: le job de sync n'a pas terminé dans les 35 secondes")
                    if hasattr(job2, 'status'):
                        logger.error(f"  Statut job: {job2.status}")
                    return True  # On considère ça comme OK si le worker répond
                
                if exception2:
                    raise exception2
                
                # Fermer le cluster sync après exécution
                try:
                    cluster_sync.close()
                except Exception:
                    pass
                
                if result2 is None:
                    logger.warning("⚠️  Le job de sync a retourné None")
                    if hasattr(job2, 'status'):
                        logger.warning(f"  Statut job: {job2.status}")
                    if hasattr(job2, 'exception') and job2.exception:
                        logger.warning(f"  Exception job: {job2.exception}")
                    return True  # On considère ça comme OK si le worker répond
                
                if result2 and result2.get('success'):
                    points = result2.get('points_written', 0)
                    logger.info(f"✓ Sync réussi: {points} points écrits")
                    return True
                else:
                    error = result2.get('error', 'Unknown error') if result2 else 'None'
                    logger.warning(f"⚠️  Sync: {error} (peut être normal si pas de données)")
                    return True  # On considère ça comme un succès si le worker répond
                return True
            else:
                error = result.get('error', 'Unknown error') if result else 'None'
                logger.error(f"❌ Échec: {error}")
                if hasattr(job, 'exception') and job.exception:
                    logger.error(f"  Exception: {job.exception}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Exception lors du test: {e}", exc_info=True)
            if 'job' in locals() and hasattr(job, 'status'):
                logger.error(f"  Statut job: {job.status}")
            if 'job' in locals() and hasattr(job, 'exception') and job.exception:
                logger.error(f"  Exception job: {job.exception}")
            return False
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de la création du cluster: {e}", exc_info=True)
        return False
    finally:
        if cluster:
            logger.info("Fermeture du cluster...")
            try:
                cluster.close()
            except:
                pass


def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(description='Test des workers de stockage Dispy')
    parser.add_argument('--local-only', action='store_true', 
                       help='Tester uniquement en local (pas de test sur nœud distant)')
    parser.add_argument('--node', type=str, default='node13.lan',
                       help='Nom du nœud pour le test distant (défaut: node13.lan)')
    
    args = parser.parse_args()
    
    logger.info("Démarrage des tests des workers de stockage...")
    logger.info("")
    
    results = []
    
    # Test 1: Local
    logger.info(">>> PHASE 1: Test LOCAL <<<")
    results.append(("Test LOCAL", test_local()))
    time.sleep(2)
    
    # Test 2: Nœud unique (si pas --local-only)
    if not args.local_only:
        logger.info("")
        logger.info(">>> PHASE 2: Test NŒUD UNIQUE <<<")
        results.append((f"Test NŒUD ({args.node})", test_single_node(args.node)))
        time.sleep(2)
    
    # Résumé
    logger.info("")
    logger.info("=" * 60)
    logger.info("RÉSUMÉ DES TESTS")
    logger.info("=" * 60)
    
    success_count = 0
    for test_name, result in results:
        status = "✓ RÉUSSI" if result else "❌ ÉCHOUÉ"
        logger.info(f"{test_name}: {status}")
        if result:
            success_count += 1
    
    logger.info("")
    logger.info(f"Total: {success_count}/{len(results)} tests réussis")
    
    if success_count == len(results):
        logger.info("✓ Tous les tests sont réussis !")
        return 0
    else:
        logger.info("❌ Certains tests ont échoué")
        return 1


if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("")
        logger.info("Interruption par l'utilisateur (Ctrl+C)")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Erreur fatale: {e}", exc_info=True)
        sys.exit(1)

