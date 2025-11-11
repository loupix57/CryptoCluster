#!/usr/bin/env python3
"""
Script de test pour vérifier que les jobs Dispy fonctionnent correctement.
Teste l'envoi et la réception de jobs sur le cluster.

Usage:
    python scripts/tools/test_dispy_jobs.py
    
    ou avec conda activé:
    conda activate cryptocluster
    python scripts/tools/test_dispy_jobs.py
"""

import sys
import os
import time
import logging

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    from exchanges.dispy_client import DispyExchangeClient
    from exchanges.dispy_storage_workers import collect_ticker_worker
    from config.exchanges_config import get_exchange_config
except ImportError as e:
    print(f"ERREUR: Impossible d'importer les modules nécessaires: {e}")
    print("Assure-toi que l'environnement conda 'cryptocluster' est activé:")
    print("  conda activate cryptocluster")
    sys.exit(1)

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_simple_job():
    """Test simple : soumettre un job et attendre le résultat"""
    logger.info("=" * 60)
    logger.info("Test 1: Job simple (collect_ticker_worker)")
    logger.info("=" * 60)
    
    # Charger les workers depuis nodes.yaml
    from inventory.nodes import get_workers
    cluster_nodes = get_workers()
    
    logger.info(f"Démarrage du client Dispy avec {len(cluster_nodes)} workers: {cluster_nodes}")
    
    # Créer le client
    client = DispyExchangeClient(cluster_nodes=cluster_nodes, workers=[collect_ticker_worker])
    
    try:
        # Démarrer le cluster
        logger.info("Démarrage du cluster...")
        client.start()
        logger.info("Cluster démarré")
        
        # Attendre un peu pour que les workers se connectent
        logger.info("Attente de 3 secondes pour que les workers se connectent...")
        time.sleep(3)
        
        # Test avec BTC/USDT
        exchange_id = 'binance'
        symbol = 'BTC/USDT'
        config = get_exchange_config(exchange_id)
        
        logger.info(f"Soumission d'un job: {exchange_id}/{symbol}")
        logger.info("  - Worker: collect_ticker_worker")
        logger.info("  - Redis: localhost:6379")
        
        # Soumettre le job
        job = client._submit_job(
            collect_ticker_worker,
            exchange_id,
            symbol,
            config,
            'localhost',  # Redis host
            6379,         # Redis port
            timeout=10    # 10 secondes de timeout
        )
        
        logger.info(f"Job soumis: ID={job.id if hasattr(job, 'id') else 'N/A'}")
        logger.info("Attente du résultat (timeout: 15 secondes)...")
        
        start_time = time.time()
        try:
            # Attendre le résultat (le timeout est géré lors de la soumission)
            # Dans Dispy, on appelle job() sans timeout en argument
            result = job()
            elapsed = time.time() - start_time
            
            logger.info(f"Résultat reçu en {elapsed:.2f}s")
            
            if result is None:
                logger.error("❌ ERREUR: Le job a retourné None")
                logger.error("  Vérification du statut du job...")
                if hasattr(job, 'status'):
                    logger.error(f"  - Statut: {job.status}")
                if hasattr(job, 'exception'):
                    logger.error(f"  - Exception: {job.exception}")
                if hasattr(job, 'result'):
                    logger.error(f"  - job.result: {job.result}")
                return False
            else:
                logger.info("✓ Job terminé avec succès")
                logger.info(f"  - Résultat: {result}")
                if result.get('success'):
                    data = result.get('data', {})
                    logger.info(f"  - Prix: {data.get('price', 'N/A')}")
                    logger.info(f"  - Volume: {data.get('volume', 'N/A')}")
                    return True
                else:
                    error = result.get('error', 'Unknown error')
                    logger.error(f"  - Erreur: {error}")
                    return False
                    
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"❌ Exception lors de l'attente du résultat (après {elapsed:.2f}s): {e}", exc_info=True)
            return False
            
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}", exc_info=True)
        return False
    finally:
        # Nettoyer
        logger.info("Arrêt du cluster...")
        try:
            client.stop()
            logger.info("Cluster arrêté")
        except Exception as e:
            logger.error(f"Erreur lors de l'arrêt: {e}")


def test_multiple_jobs():
    """Test avec plusieurs jobs en parallèle"""
    logger.info("")
    logger.info("=" * 60)
    logger.info("Test 2: Plusieurs jobs en parallèle")
    logger.info("=" * 60)
    
    from inventory.nodes import get_workers
    cluster_nodes = get_workers()
    
    client = DispyExchangeClient(cluster_nodes=cluster_nodes, workers=[collect_ticker_worker])
    
    try:
        logger.info("Démarrage du cluster...")
        client.start()
        time.sleep(3)
        
        # Liste de symboles à tester
        symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT']
        exchange_id = 'binance'
        config = get_exchange_config(exchange_id)
        
        logger.info(f"Soumission de {len(symbols)} jobs...")
        jobs = []
        for symbol in symbols:
            job = client._submit_job(
                collect_ticker_worker,
                exchange_id,
                symbol,
                config,
                'localhost',
                6379,
                timeout=10
            )
            jobs.append((job, symbol))
            logger.info(f"  - Job soumis pour {symbol}: ID={job.id if hasattr(job, 'id') else 'N/A'}")
        
        logger.info("Attente des résultats...")
        results = []
        for job, symbol in jobs:
            try:
                # Appeler job() sans timeout (le timeout est géré lors de la soumission)
                result = job()
                if result is None:
                    logger.error(f"❌ {symbol}: None")
                    if hasattr(job, 'status'):
                        logger.error(f"   Statut: {job.status}")
                    if hasattr(job, 'exception'):
                        logger.error(f"   Exception: {job.exception}")
                    results.append(False)
                elif result.get('success'):
                    price = result.get('data', {}).get('price', 'N/A')
                    logger.info(f"✓ {symbol}: {price}")
                    results.append(True)
                else:
                    error = result.get('error', 'Unknown')
                    logger.warning(f"⚠ {symbol}: {error}")
                    results.append(False)
            except Exception as e:
                logger.error(f"❌ {symbol}: Exception - {e}")
                results.append(False)
        
        success_count = sum(results)
        logger.info(f"Résultat: {success_count}/{len(symbols)} jobs réussis")
        return success_count == len(symbols)
        
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}", exc_info=True)
        return False
    finally:
        logger.info("Arrêt du cluster...")
        try:
            client.stop()
        except Exception as e:
            logger.error(f"Erreur lors de l'arrêt: {e}")


def main():
    """Fonction principale"""
    logger.info("Démarrage des tests Dispy...")
    logger.info("")
    
    # Test 1: Job simple
    test1_result = test_simple_job()
    
    # Attendre un peu entre les tests
    time.sleep(2)
    
    # Test 2: Plusieurs jobs
    test2_result = test_multiple_jobs()
    
    # Résumé
    logger.info("")
    logger.info("=" * 60)
    logger.info("RÉSUMÉ DES TESTS")
    logger.info("=" * 60)
    logger.info(f"Test 1 (Job simple): {'✓ RÉUSSI' if test1_result else '❌ ÉCHOUÉ'}")
    logger.info(f"Test 2 (Jobs multiples): {'✓ RÉUSSI' if test2_result else '❌ ÉCHOUÉ'}")
    
    if test1_result and test2_result:
        logger.info("")
        logger.info("✓ Tous les tests sont réussis !")
        return 0
    else:
        logger.info("")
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

