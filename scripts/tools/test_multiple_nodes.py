#!/usr/bin/env python3
"""
Test de distribution des jobs sur plusieurs nœuds avec le scheduler distant.

Envoie plusieurs jobs en parallèle et vérifie qu'ils sont bien distribués
sur différents nœuds.

Usage:
    conda activate cryptocluster
    python scripts/tools/test_multiple_nodes.py [--jobs 10] [--nodes node6.lan,node7.lan]
"""

import sys
import os
import time
import logging
import socket
import argparse

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    import dispy
    from inventory.nodes import get_workers, get_master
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
# WORKER DE TEST
# ============================================================================

def test_worker(job_id, test_data):
    """
    Worker de test qui retourne des infos sur le nœud qui l'exécute.
    
    Args:
        job_id: Identifiant du job
        test_data: Données de test
    
    Returns:
        Dictionnaire avec les infos du nœud
    """
    try:
        hostname = socket.gethostname()
        pid = os.getpid()
        timestamp = time.time()
        
        # Faire un petit calcul pour vérifier que le nœud fonctionne
        result = sum(range(1000))
        
        # Simuler un peu de travail
        time.sleep(0.1)
        
        return {
            'success': True,
            'job_id': job_id,
            'hostname': hostname,
            'pid': pid,
            'timestamp': timestamp,
            'test_data': test_data,
            'calculation_result': result,
            'node_info': f"{hostname} (PID: {pid})"
        }
    except Exception as e:
        return {
            'success': False,
            'job_id': job_id,
            'error': str(e)
        }


# ============================================================================
# FONCTION DE TEST
# ============================================================================

def test_multiple_nodes(workers, num_jobs=10, master_host=None):
    """
    Teste la distribution des jobs sur plusieurs nœuds.
    
    Args:
        workers: Liste des nœuds workers à tester
        num_jobs: Nombre de jobs à envoyer
        master_host: Hostname du master (si None, lit depuis nodes.yaml)
    """
    # workers: liste de chaînes, num_jobs: entier, master_host: chaîne optionnelle
    if master_host is None:
        master_host = get_master()
    
    # Résoudre l'IP du master
    try:
        master_ip = socket.gethostbyname(master_host)
    except Exception as e:
        logger.error(f"Impossible de résoudre {master_host}: {e}")
        return False
    
    logger.info("=" * 60)
    logger.info("Test de distribution sur plusieurs nœuds")
    logger.info("=" * 60)
    logger.info("")
    logger.info(f"Scheduler: {master_host} ({master_ip}:9700)")
    logger.info(f"Workers: {len(workers)}")
    logger.info(f"Jobs à envoyer: {num_jobs}")
    logger.info("")
    
    cluster = None
    try:
        # Créer le cluster avec le scheduler distant
        logger.info("Création du SharedJobCluster...")
        cluster = dispy.SharedJobCluster(
            test_worker,
            nodes=workers,
            scheduler_host=master_ip,
            reentrant=True
        )
        
        # Attendre que les workers se connectent
        logger.info(f"Attente de 15 secondes pour que les workers se connectent...")
        time.sleep(15)
        
        # Vérifier les workers connectés
        status = cluster.status()
        connected_nodes = len(status.nodes) if hasattr(status, 'nodes') else 0
        logger.info(f"Workers connectés: {connected_nodes}/{len(workers)}")
        
        if connected_nodes == 0:
            logger.error("❌ Aucun worker connecté !")
            return False
        
        # Afficher les nœuds connectés
        if hasattr(status, 'nodes') and status.nodes:
            logger.info("")
            logger.info("Nœuds connectés:")
            for node_info in status.nodes:
                node_name = getattr(node_info, 'name', 'Unknown')
                node_ip = getattr(node_info, 'ip_addr', 'Unknown')
                node_cpus = getattr(node_info, 'avail_cpus', 'Unknown')
                logger.info(f"  - {node_name} ({node_ip}) - CPUs: {node_cpus}")
        
        # Envoyer plusieurs jobs en parallèle
        logger.info("")
        logger.info("=" * 60)
        logger.info(f"Envoi de {num_jobs} jobs en parallèle...")
        logger.info("=" * 60)
        logger.info("")
        
        jobs = []
        start_time = time.time()
        
        for job_id in range(1, num_jobs + 1):
            test_data = {
                'job_id': job_id,
                'message': f'Test job {job_id}',
                'timestamp': time.time()
            }
            job = cluster.submit(job_id, test_data)
            jobs.append((job, job_id))
        
        logger.info(f"{len(jobs)} jobs envoyés, attente des résultats...")
        
        # Collecter les résultats
        results = {}
        nodes_used = {}
        failed_jobs = []
        
        for job, job_id in jobs:
            try:
                result = job()
                
                if result is None:
                    logger.error(f"  ❌ Job {job_id}: Le job a retourné None")
                    failed_jobs.append(job_id)
                    results[job_id] = {'success': False, 'error': 'Job returned None'}
                    continue
                
                if result.get('success'):
                    hostname = result.get('hostname', 'Unknown')
                    
                    # Tracker les nœuds utilisés
                    if hostname not in nodes_used:
                        nodes_used[hostname] = []
                    nodes_used[hostname].append(job_id)
                    
                    results[job_id] = {
                        'success': True,
                        'result': result,
                        'executed_on': hostname
                    }
                    logger.info(f"  ✓ Job {job_id:3d} -> exécuté sur {hostname}")
                else:
                    logger.error(f"  ❌ Job {job_id}: Job échoué - {result.get('error')}")
                    failed_jobs.append(job_id)
                    results[job_id] = {
                        'success': False,
                        'result': result
                    }
            
            except Exception as e:
                logger.error(f"  ❌ Job {job_id}: Exception - {e}")
                failed_jobs.append(job_id)
                results[job_id] = {
                    'success': False,
                    'error': str(e)
                }
        
        elapsed_time = time.time() - start_time
        
        # Afficher la distribution
        logger.info("")
        logger.info("=" * 60)
        logger.info("RÉSULTATS")
        logger.info("=" * 60)
        logger.info("")
        logger.info(f"Temps total: {elapsed_time:.2f} secondes")
        logger.info(f"Jobs envoyés: {num_jobs}")
        logger.info(f"Jobs réussis: {num_jobs - len(failed_jobs)}")
        logger.info(f"Jobs échoués: {len(failed_jobs)}")
        logger.info(f"Nœuds utilisés: {len(nodes_used)}")
        logger.info("")
        
        logger.info("Distribution des jobs sur les nœuds:")
        for hostname, job_ids in sorted(nodes_used.items()):
            logger.info(f"  {hostname:20s}: {len(job_ids):3d} job(s) - {', '.join(map(str, sorted(job_ids)))}")
        
        if failed_jobs:
            logger.warning("")
            logger.warning(f"Jobs échoués: {', '.join(map(str, failed_jobs))}")
        
        # Vérifier la distribution
        logger.info("")
        if len(nodes_used) == 1 and num_jobs > 1:
            logger.warning("⚠️  ATTENTION: Tous les jobs ont été exécutés sur le même nœud !")
            logger.warning(f"   Nœud utilisé: {list(nodes_used.keys())[0]}")
        elif len(nodes_used) > 1:
            logger.info(f"✓ Jobs distribués sur {len(nodes_used)} nœud(s) différents")
            # Calculer la distribution idéale
            ideal_per_node = num_jobs / len(nodes_used)
            logger.info(f"  Distribution idéale: ~{ideal_per_node:.1f} jobs par nœud")
        
        cluster.close()
        
        return len(failed_jobs) == 0
    
    except Exception as e:
        logger.error(f"Erreur lors du test: {e}", exc_info=True)
        if cluster:
            try:
                cluster.close()
            except:
                pass
        return False


def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(
        description='Test de distribution des jobs sur plusieurs nœuds'
    )
    parser.add_argument(
        '--jobs',
        type=int,
        default=20,
        help='Nombre de jobs à envoyer (défaut: 20)'
    )
    parser.add_argument(
        '--nodes',
        type=str,
        default=None,
        help='Liste des nœuds à tester (séparés par des virgules, ex: node6.lan,node7.lan). Si non fourni, utilise tous les workers.'
    )
    parser.add_argument(
        '--master',
        type=str,
        default=None,
        help='Hostname du master (si non fourni, lit depuis nodes.yaml)'
    )
    
    args = parser.parse_args()
    
    # Récupérer les workers
    if args.nodes:
        workers = [n.strip() for n in args.nodes.split(',')]
    else:
        workers = get_workers()
    
    logger.info("=" * 60)
    logger.info("Test de distribution sur plusieurs nœuds")
    logger.info("=" * 60)
    logger.info("")
    logger.info(f"Nœuds à tester: {len(workers)}")
    for i, node in enumerate(workers, 1):
        logger.info(f"  {i}. {node}")
    logger.info("")
    
    # Lancer le test
    success = test_multiple_nodes(
        workers=workers,
        num_jobs=args.jobs,
        master_host=args.master
    )
    
    logger.info("")
    if success:
        logger.info("=" * 60)
        logger.info("✓ Tous les tests sont passés avec succès !")
        logger.info("=" * 60)
        return 0
    else:
        logger.error("=" * 60)
        logger.error("✗ Certains tests ont échoué")
        logger.error("=" * 60)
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


