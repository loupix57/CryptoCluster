#!/usr/bin/env python3
"""
Script de test avec des jobs Dispy TRÈS SIMPLES (sans dépendances).
Teste l'envoi et la réception de jobs basiques pour diagnostiquer les problèmes.

Usage:
    conda activate cryptocluster
    python scripts/tools/test_dispy_simple.py
"""

import sys
import os
import time
import logging
import socket

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    import dispy
    from config.dispy_config import LOCAL_IP
    from inventory.nodes import get_workers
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


# ============================================================================
# WORKERS TRÈS SIMPLES (sans dépendances)
# ============================================================================

def echo_worker(message):
    """
    Worker ultra-simple : retourne le message avec des infos sur le nœud.
    
    Args:
        message: Message à retourner
    
    Returns:
        Dictionnaire avec message, hostname, timestamp, pid
    """
    try:
        hostname = socket.gethostname()
        pid = os.getpid()
        timestamp = time.time()
        
        return {
            'success': True,
            'message': message,
            'hostname': hostname,
            'pid': pid,
            'timestamp': timestamp,
            'node_info': f"{hostname} (PID: {pid})"
        }
    except Exception as e:
        return {
            'success': False,
            'message': message,
            'error': str(e)
        }


def add_worker(a, b):
    """
    Worker ultra-simple : addition de deux nombres.
    
    Args:
        a: Premier nombre
        b: Deuxième nombre
    
    Returns:
        Dictionnaire avec le résultat
    """
    try:
        result = a + b
        return {
            'success': True,
            'a': a,
            'b': b,
            'result': result,
            'operation': f"{a} + {b} = {result}"
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def multiply_worker(a, b):
    """
    Worker ultra-simple : multiplication de deux nombres.
    
    Args:
        a: Premier nombre
        b: Deuxième nombre
    
    Returns:
        Dictionnaire avec le résultat
    """
    try:
        result = a * b
        return {
            'success': True,
            'a': a,
            'b': b,
            'result': result,
            'operation': f"{a} * {b} = {result}"
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def sum_list_worker(numbers):
    """
    Worker ultra-simple : somme d'une liste de nombres.
    
    Args:
        numbers: Liste de nombres
    
    Returns:
        Dictionnaire avec la somme
    """
    try:
        total = sum(numbers)
        return {
            'success': True,
            'numbers': numbers,
            'count': len(numbers),
            'sum': total,
            'average': total / len(numbers) if numbers else 0
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def delay_worker(seconds, message="Delay completed"):
    """
    Worker qui attend X secondes puis retourne un message.
    Utile pour tester les timeouts.
    
    Args:
        seconds: Nombre de secondes à attendre
        message: Message à retourner
    
    Returns:
        Dictionnaire avec le message et le temps écoulé
    """
    try:
        start = time.time()
        time.sleep(seconds)
        elapsed = time.time() - start
        
        return {
            'success': True,
            'message': message,
            'requested_delay': seconds,
            'actual_delay': elapsed,
            'hostname': socket.gethostname()
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


# ============================================================================
# TESTS
# ============================================================================

def test_echo():
    """Test 1: Echo worker (le plus simple)"""
    logger.info("=" * 60)
    logger.info("Test 1: Echo Worker (job ultra-simple)")
    logger.info("=" * 60)
    
    cluster_nodes = get_workers()
    logger.info(f"Démarrage du cluster avec {len(cluster_nodes)} workers...")
    
    cluster = None
    try:
        cluster = dispy.JobCluster(
            echo_worker,
            nodes=cluster_nodes,
            host=LOCAL_IP,
            reentrant=True
        )
        
        logger.info("Attente de 5 secondes pour que les workers se connectent...")
        time.sleep(5)
        
        # Vérifier les workers connectés
        status = cluster.status()
        connected = len(status.nodes) if hasattr(status, 'nodes') else 0
        logger.info(f"Workers connectés: {connected}/{len(cluster_nodes)}")
        
        if connected == 0:
            logger.error("❌ Aucun worker connecté !")
            return False
        
        # Soumettre un job
        logger.info("Soumission d'un job echo...")
        job = cluster.submit("Hello from Dispy!")
        
        # Attendre le résultat avec timeout
        timeout_seconds = 15
        logger.info(f"Attente du résultat (timeout {timeout_seconds}s)...")
        try:
            # Appel bloquant; pas de timeout supporté par cette version
            result = job()
        except Exception as e:
            logger.error(f"❌ Exception durant l'attente du job: {e}")
            if hasattr(job, 'status'):
                logger.error(f"   Statut: {job.status}")
            if hasattr(job, 'exception') and job.exception:
                logger.error(f"   Exception: {job.exception}")
            # Statut cluster pour debug
            try:
                st = cluster.status()
                connected_nodes = len(st.nodes) if hasattr(st, 'nodes') else 'N/A'
                logger.error(f"   Workers connectés (au timeout): {connected_nodes}")
            except Exception:
                pass
            return False
        if result is None:
            logger.error("❌ Le job a retourné None")
            if hasattr(job, 'status'):
                logger.error(f"   Statut: {job.status}")
            if hasattr(job, 'exception'):
                logger.error(f"   Exception: {job.exception}")
            return False
        elif result.get('success'):
            logger.info(f"✓ Job réussi !")
            logger.info(f"   Message: {result.get('message')}")
            logger.info(f"   Node: {result.get('node_info')}")
            logger.info(f"   Timestamp: {result.get('timestamp')}")
            return True
        else:
            logger.error(f"❌ Job échoué: {result.get('error')}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}", exc_info=True)
        return False
    finally:
        if cluster:
            logger.info("Fermeture du cluster...")
            try:
                cluster.close()
            except:
                pass


def test_calculations():
    """Test 2: Jobs de calcul simples"""
    logger.info("")
    logger.info("=" * 60)
    logger.info("Test 2: Jobs de calcul (add, multiply, sum)")
    logger.info("=" * 60)
    
    cluster_nodes = get_workers()
    
    # Créer 3 clusters séparés (un par type de calcul)
    # car chaque cluster doit avoir son worker principal disponible
    cluster_add = None
    cluster_multiply = None
    cluster_sum = None
    
    try:
        # Cluster pour addition
        logger.info("Création du cluster pour addition...")
        cluster_add = dispy.JobCluster(
            add_worker,
            nodes=cluster_nodes,
            host=LOCAL_IP,
            reentrant=True
        )
        
        # Cluster pour multiplication
        logger.info("Création du cluster pour multiplication...")
        cluster_multiply = dispy.JobCluster(
            multiply_worker,
            nodes=cluster_nodes,
            host=LOCAL_IP,
            reentrant=True
        )
        
        # Cluster pour somme
        logger.info("Création du cluster pour somme...")
        cluster_sum = dispy.JobCluster(
            sum_list_worker,
            nodes=cluster_nodes,
            host=LOCAL_IP,
            reentrant=True
        )
        
        logger.info("Attente de 5 secondes pour que les workers se connectent...")
        time.sleep(5)
        
        # Test addition
        logger.info("Test 1: Addition (10 + 20)")
        job1 = cluster_add.submit(10, 20)
        try:
            result1 = job1()
        except Exception as e:
            logger.error(f"❌ Addition échouée (exception): {e}")
            result1 = None
        
        if result1 and result1.get('success'):
            logger.info(f"✓ {result1.get('operation')}")
        else:
            logger.error(f"❌ Addition échouée: {result1}")
            if job1 and hasattr(job1, 'status'):
                logger.error(f"   Statut job: {job1.status}")
            if job1 and hasattr(job1, 'exception'):
                logger.error(f"   Exception: {job1.exception}")
        
        # Test multiplication
        logger.info("Test 2: Multiplication (7 * 8)")
        job2 = cluster_multiply.submit(7, 8)
        try:
            result2 = job2()
        except Exception as e:
            logger.error(f"❌ Multiplication échouée (exception): {e}")
            result2 = None
        
        if result2 and result2.get('success'):
            logger.info(f"✓ {result2.get('operation')}")
        else:
            logger.error(f"❌ Multiplication échouée: {result2}")
            if job2 and hasattr(job2, 'status'):
                logger.error(f"   Statut job: {job2.status}")
            if job2 and hasattr(job2, 'exception'):
                logger.error(f"   Exception: {job2.exception}")
        
        # Test somme
        logger.info("Test 3: Somme de liste ([1, 2, 3, 4, 5])")
        job3 = cluster_sum.submit([1, 2, 3, 4, 5])
        try:
            result3 = job3()
        except Exception as e:
            logger.error(f"❌ Somme échouée (exception): {e}")
            result3 = None
        
        if result3 and result3.get('success'):
            logger.info(f"✓ Somme: {result3.get('sum')} (moyenne: {result3.get('average')})")
        else:
            logger.error(f"❌ Somme échouée: {result3}")
            if job3 and hasattr(job3, 'status'):
                logger.error(f"   Statut job: {job3.status}")
            if job3 and hasattr(job3, 'exception'):
                logger.error(f"   Exception: {job3.exception}")
        
        # Résultat global
        success_count = sum([
            result1 and result1.get('success') if result1 else False,
            result2 and result2.get('success') if result2 else False,
            result3 and result3.get('success') if result3 else False
        ])
        
        return success_count == 3
        
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}", exc_info=True)
        return False
    finally:
        logger.info("Fermeture des clusters...")
        for cluster in [cluster_add, cluster_multiply, cluster_sum]:
            if cluster:
                try:
                    cluster.close()
                except:
                    pass


def test_multiple_echo():
    """Test 3: Plusieurs jobs echo en parallèle"""
    logger.info("")
    logger.info("=" * 60)
    logger.info("Test 3: Plusieurs jobs echo en parallèle")
    logger.info("=" * 60)
    
    cluster_nodes = get_workers()
    
    cluster = None
    try:
        cluster = dispy.JobCluster(
            echo_worker,
            nodes=cluster_nodes,
            host=LOCAL_IP,
            reentrant=True
        )
        
        logger.info("Attente de 5 secondes...")
        time.sleep(5)
        
        # Soumettre plusieurs jobs
        messages = ["Job 1", "Job 2", "Job 3", "Job 4", "Job 5"]
        jobs = []
        
        logger.info(f"Soumission de {len(messages)} jobs...")
        for msg in messages:
            job = cluster.submit(msg)
            jobs.append((job, msg))
        
        logger.info("Attente des résultats...")
        results = []
        for job, msg in jobs:
            try:
                result = job()
            except Exception as e:
                logger.error(f"❌ {msg} -> Exception: {e}")
                if hasattr(job, 'status'):
                    logger.error(f"   Statut: {job.status}")
                results.append(False)
                continue
            
            if result and result.get('success'):
                logger.info(f"✓ {msg} -> Node: {result.get('node_info')}")
                results.append(True)
            else:
                logger.error(f"❌ {msg} -> None ou erreur")
                if hasattr(job, 'status'):
                    logger.error(f"   Statut: {job.status}")
                results.append(False)
        
        success_count = sum(results)
        logger.info(f"Résultat: {success_count}/{len(messages)} jobs réussis")
        return success_count == len(messages)
        
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}", exc_info=True)
        return False
    finally:
        if cluster:
            logger.info("Fermeture du cluster...")
            try:
                cluster.close()
            except:
                pass


def test_timeout():
    """Test 4: Test de timeout (job qui prend du temps)"""
    logger.info("")
    logger.info("=" * 60)
    logger.info("Test 4: Test de timeout (job avec délai)")
    logger.info("=" * 60)
    
    cluster_nodes = get_workers()
    
    cluster = None
    try:
        cluster = dispy.JobCluster(
            delay_worker,
            nodes=cluster_nodes,
            host=LOCAL_IP,
            reentrant=True
        )
        
        logger.info("Attente de 5 secondes...")
        time.sleep(5)
        
        # Test avec délai court (devrait réussir)
        logger.info("Test 1: Délai de 2 secondes")
        job1 = cluster.submit(2, "Fast delay")
        try:
            result1 = job1()
        except Exception as e:
            logger.error(f"❌ Délai court échoué (exception): {e}")
            result1 = None
        
        if result1 and result1.get('success'):
            logger.info(f"✓ Délai court réussi: {result1.get('actual_delay'):.2f}s")
        else:
            logger.error(f"❌ Délai court échoué: {result1}")
        
        # Test avec délai long
        logger.info("Test 2: Délai de 3 secondes")
        job2 = cluster.submit(3, "Slow delay")
        try:
            result2 = job2()
        except Exception as e:
            logger.error(f"❌ Délai long échoué (exception): {e}")
            result2 = None
        
        if result2 and result2.get('success'):
            logger.info(f"✓ Délai long réussi: {result2.get('actual_delay'):.2f}s")
        else:
            logger.error(f"❌ Délai long échoué: {result2}")
            if hasattr(job2, 'status'):
                logger.error(f"   Statut: {job2.status}")
        
        success_count = sum([
            result1 and result1.get('success') if result1 else False,
            result2 and result2.get('success') if result2 else False
        ])
        
        return success_count >= 1  # Au moins un doit réussir
        
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}", exc_info=True)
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
    logger.info("Démarrage des tests Dispy (jobs ultra-simples)...")
    logger.info("")
    
    results = []
    
    # Test 1: Echo
    results.append(("Echo (job simple)", test_echo()))
    time.sleep(2)
    
    # Test 2: Calculs
    results.append(("Calculs (add, multiply, sum)", test_calculations()))
    time.sleep(2)
    
    # Test 3: Plusieurs jobs
    results.append(("Plusieurs jobs echo", test_multiple_echo()))
    time.sleep(2)
    
    # Test 4: Timeout
    results.append(("Test timeout", test_timeout()))
    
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

