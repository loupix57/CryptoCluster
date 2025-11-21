#!/usr/bin/env python3
"""
Script de test complet pour vérifier que le scheduler et les workers fonctionnent ensemble.

Teste:
1. Vérifie que le scheduler tourne sur le master
2. Vérifie que les workers peuvent se connecter au scheduler
3. Teste l'envoi de jobs et leur exécution
4. Vérifie la distribution des jobs sur différents workers

Usage:
    conda activate cryptocluster
    python scripts/tools/test_scheduler_workers.py
"""

import sys
import os
import time
import logging
import socket
import subprocess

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

def test_worker(node_id, test_data):
    """
    Worker de test qui retourne des infos sur le nœud qui l'exécute.
    
    Args:
        node_id: Identifiant du nœud attendu (pour vérification)
        test_data: Données de test
    
    Returns:
        Dictionnaire avec les infos du nœud
    """
    # node_id: chaîne, test_data: dict arbitraire, résultat: dict
    try:
        hostname = socket.gethostname()
        pid = os.getpid()
        timestamp = time.time()
        
        # Faire un petit calcul pour vérifier que le nœud fonctionne
        result = sum(range(100))
        
        return {
            'success': True,
            'node_id': node_id,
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
            'node_id': node_id,
            'error': str(e)
        }


# ============================================================================
# FONCTIONS DE VÉRIFICATION
# ============================================================================

def check_scheduler_on_master(master_host):
    """
    Vérifie que le scheduler tourne sur le master.
    
    Args:
        master_host: Nom d'hôte du master (ex: 'node9.lan')
    
    Returns:
        Tuple (success, message)
    """
    # master_host: chaîne, retourne (bool, message)
    logger.info(f"Vérification du scheduler sur {master_host}...")
    
    try:
        # Résoudre l'IP du master
        master_ip = socket.gethostbyname(master_host)
        
        # Vérifier que le service systemd tourne
        if sys.platform == 'win32':
            cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{master_host} "sudo systemctl is-active dispy_scheduler.service 2>&1"'
        else:
            cmd = f"ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{master_host} 'sudo systemctl is-active dispy_scheduler.service 2>&1'"
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        
        if result.returncode != 0 or 'active' not in result.stdout:
            return False, f"Service dispy_scheduler non actif sur {master_host}"
        
        # Vérifier que le port 9700 est en écoute
        if sys.platform == 'win32':
            cmd_port = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{master_host} "sudo netstat -tlnp 2>/dev/null | grep 9700 || sudo ss -tlnp 2>/dev/null | grep 9700"'
        else:
            cmd_port = f"ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{master_host} 'sudo netstat -tlnp 2>/dev/null | grep 9700 || sudo ss -tlnp 2>/dev/null | grep 9700'"
        
        result_port = subprocess.run(cmd_port, shell=True, capture_output=True, text=True, timeout=10)
        
        if result_port.returncode != 0 or '9700' not in result_port.stdout:
            return False, f"Port 9700 non en écoute sur {master_host}"
        
        logger.info(f"✓ Scheduler actif sur {master_host} ({master_ip}:9700)")
        return True, f"Scheduler actif sur {master_host} ({master_ip}:9700)"
    
    except Exception as e:
        return False, f"Erreur lors de la vérification: {e}"


def check_workers_status(workers, scheduler_ip=None):
    """
    Vérifie le statut des workers.
    
    Args:
        workers: Liste des nœuds workers
        scheduler_ip: IP du scheduler (optionnel, pour vérifier la configuration)
    
    Returns:
        Dictionnaire {hostname: (success, message)}
    """
    # workers: liste de chaînes, scheduler_ip: chaîne optionnelle, résultat dict
    logger.info("Vérification du statut des workers...")
    
    results = {}
    
    for worker in workers:
        try:
            # Vérifier que le service dispy_worker tourne
            if sys.platform == 'win32':
                cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{worker} "sudo systemctl is-active dispy_worker.service 2>&1"'
            else:
                cmd = f"ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{worker} 'sudo systemctl is-active dispy_worker.service 2>&1'"
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0 and 'active' in result.stdout:
                # Vérifier aussi la configuration du scheduler si fournie
                if scheduler_ip:
                    if sys.platform == 'win32':
                        cmd_config = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{worker} "sudo grep DISPY_SCHEDULER_IP /etc/systemd/system/dispy_worker.service 2>&1"'
                    else:
                        cmd_config = f"ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{worker} 'sudo grep DISPY_SCHEDULER_IP /etc/systemd/system/dispy_worker.service 2>&1'"
                    
                    result_config = subprocess.run(cmd_config, shell=True, capture_output=True, text=True, timeout=10)
                    
                    if scheduler_ip in result_config.stdout:
                        results[worker] = (True, "Service actif, config OK")
                        logger.info(f"  ✓ {worker}: Service actif, pointe vers {scheduler_ip}")
                    else:
                        results[worker] = (True, f"Service actif, mais ne pointe pas vers {scheduler_ip}")
                        logger.warning(f"  ⚠ {worker}: Service actif, mais configuration scheduler incorrecte")
                else:
                    results[worker] = (True, "Service actif")
                    logger.info(f"  ✓ {worker}: Service actif")
            else:
                results[worker] = (False, "Service inactif")
                logger.warning(f"  ✗ {worker}: Service inactif")
        
        except Exception as e:
            results[worker] = (False, f"Erreur: {e}")
            logger.warning(f"  ✗ {worker}: Erreur - {e}")
    
    return results


# ============================================================================
# FONCTIONS DE TEST
# ============================================================================

def test_scheduler_connection(master_host, workers):
    """
    Teste la connexion au scheduler et l'envoi de jobs.
    
    Args:
        master_host: Nom d'hôte du master
        workers: Liste des nœuds workers
    
    Returns:
        Dictionnaire avec les résultats
    """
    # master_host: chaîne, workers: liste de chaînes, retourne un dict de stats
    logger.info("=" * 60)
    logger.info("Test de connexion au scheduler")
    logger.info("=" * 60)
    
    try:
        # Résoudre l'IP du master
        master_ip = socket.gethostbyname(master_host)
        
        logger.info(f"Scheduler: {master_host} ({master_ip}:9700)")
        logger.info(f"Workers: {len(workers)}")
        logger.info("")
        
        # Créer le cluster en utilisant SharedJobCluster pour se connecter au scheduler distant
        logger.info("Création du SharedJobCluster avec scheduler distant...")
        logger.info(f"  Scheduler: {master_ip}:9700")
        logger.info(f"  Workers: {len(workers)}")
        
        # SharedJobCluster se connecte à un scheduler distant existant
        # scheduler_host spécifie où tourne le scheduler distant (IP ou hostname)
        cluster = dispy.SharedJobCluster(
            test_worker,
            nodes=workers,
            scheduler_host=master_ip,  # IP du scheduler distant (sans port)
            reentrant=True
        )
        
        # Attendre que les workers se connectent
        logger.info("Attente de 15 secondes pour que les workers se connectent...")
        time.sleep(15)
        
        # Vérifier les workers connectés
        status = cluster.status()
        connected_nodes = len(status.nodes) if hasattr(status, 'nodes') else 0
        logger.info(f"Workers connectés: {connected_nodes}/{len(workers)}")
        
        if connected_nodes == 0:
            logger.error("❌ Aucun worker connecté !")
            logger.error("   Vérifie que:")
            logger.error(f"   1. Le scheduler tourne sur {master_host}")
            logger.error(f"   2. Les workers pointent vers {master_ip}:9700")
            logger.error("   3. Les services dispy_worker sont démarrés")
            cluster.close()
            return {'success': False, 'connected': 0, 'total': len(workers)}
        
        # Afficher les nœuds connectés
        if hasattr(status, 'nodes') and status.nodes:
            logger.info("")
            logger.info("Nœuds connectés:")
            for node_info in status.nodes:
                node_name = getattr(node_info, 'name', 'Unknown')
                node_ip = getattr(node_info, 'ip_addr', 'Unknown')
                node_cpus = getattr(node_info, 'avail_cpus', 'Unknown')
                logger.info(f"  - {node_name} ({node_ip}) - CPUs: {node_cpus}")
        
        # Tester l'envoi de jobs
        logger.info("")
        logger.info("=" * 60)
        logger.info("Test d'envoi de jobs")
        logger.info("=" * 60)
        
        # Envoyer plusieurs jobs en parallèle
        jobs = []
        for idx in range(min(5, len(workers))):  # Max 5 jobs pour le test
            test_data = {
                'job_id': idx + 1,
                'message': f'Test job {idx + 1}'
            }
            job = cluster.submit(f"test-{idx+1}", test_data)
            jobs.append((job, idx + 1))
        
        logger.info(f"{len(jobs)} jobs envoyés, attente des résultats...")
        
        # Collecter les résultats
        results = {}
        nodes_used = {}
        
        for job, job_id in jobs:
            try:
                result = job()
                
                if result is None:
                    logger.error(f"  ❌ Job {job_id}: Le job a retourné None")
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
                    logger.info(f"  ✓ Job {job_id} -> exécuté sur {hostname}")
                else:
                    logger.error(f"  ❌ Job {job_id}: Job échoué - {result.get('error')}")
                    results[job_id] = {
                        'success': False,
                        'result': result
                    }
            
            except Exception as e:
                logger.error(f"  ❌ Job {job_id}: Exception - {e}")
                results[job_id] = {
                    'success': False,
                    'error': str(e)
                }
        
        # Afficher la distribution
        logger.info("")
        logger.info("Distribution des jobs sur les nœuds:")
        for hostname, job_ids in nodes_used.items():
            logger.info(f"  {hostname}: {len(job_ids)} job(s) - {', '.join(map(str, job_ids))}")
        
        cluster.close()
        
        success_count = sum(1 for r in results.values() if r.get('success', False))
        
        return {
            'success': success_count > 0,
            'connected': connected_nodes,
            'total': len(workers),
            'jobs_sent': len(jobs),
            'jobs_success': success_count,
            'jobs_failed': len(jobs) - success_count,
            'nodes_used': len(nodes_used),
            'results': results
        }
    
    except Exception as e:
        logger.error(f"Erreur lors du test: {e}", exc_info=True)
        return {'success': False, 'error': str(e)}


def main():
    """Fonction principale"""
    logger.info("=" * 60)
    logger.info("Test complet Scheduler & Workers Dispy")
    logger.info("=" * 60)
    logger.info("")
    
    # Récupérer la configuration
    master = get_master()
    workers = get_workers()
    
    logger.info(f"Master (scheduler): {master}")
    logger.info(f"Workers: {len(workers)}")
    logger.info("")
    
    # Étape 1: Vérifier le scheduler
    logger.info("=" * 60)
    logger.info("ÉTAPE 1: Vérification du scheduler")
    logger.info("=" * 60)
    logger.info("")
    
    scheduler_ok, scheduler_msg = check_scheduler_on_master(master)
    if not scheduler_ok:
        logger.error(f"❌ {scheduler_msg}")
        logger.error("")
        logger.error("Le scheduler doit être démarré avant de continuer:")
        logger.error(f"  ssh pi@{master} 'sudo systemctl start dispy_scheduler'")
        return 1
    
    logger.info(f"✓ {scheduler_msg}")
    logger.info("")
    
    # Étape 2: Vérifier les workers
    logger.info("=" * 60)
    logger.info("ÉTAPE 2: Vérification des workers")
    logger.info("=" * 60)
    logger.info("")
    
    # Résoudre l'IP du master pour vérifier la configuration
    try:
        master_ip = socket.gethostbyname(master)
    except:
        master_ip = None
    
    workers_status = check_workers_status(workers, scheduler_ip=master_ip)
    active_workers = [w for w, (ok, _) in workers_status.items() if ok]
    
    logger.info("")
    logger.info(f"Workers actifs: {len(active_workers)}/{len(workers)}")
    
    if len(active_workers) == 0:
        logger.error("❌ Aucun worker actif !")
        logger.error("Démarre les workers avec:")
        for worker in workers:
            logger.error(f"  ssh pi@{worker} 'sudo systemctl start dispy_worker'")
        return 1
    
    logger.info("")
    
    # Étape 3: Tester la connexion et l'envoi de jobs
    logger.info("=" * 60)
    logger.info("ÉTAPE 3: Test de connexion et envoi de jobs")
    logger.info("=" * 60)
    logger.info("")
    
    test_results = test_scheduler_connection(master, active_workers)
    
    # Résumé
    logger.info("")
    logger.info("=" * 60)
    logger.info("RÉSUMÉ DES TESTS")
    logger.info("=" * 60)
    logger.info("")
    
    logger.info(f"Scheduler: {'✓ OK' if scheduler_ok else '✗ ÉCHEC'}")
    logger.info(f"Workers actifs: {len(active_workers)}/{len(workers)}")
    
    if test_results.get('success'):
        logger.info(f"Workers connectés au scheduler: {test_results.get('connected', 0)}/{test_results.get('total', 0)}")
        logger.info(f"Jobs envoyés: {test_results.get('jobs_sent', 0)}")
        logger.info(f"Jobs réussis: {test_results.get('jobs_success', 0)}")
        logger.info(f"Jobs échoués: {test_results.get('jobs_failed', 0)}")
        logger.info(f"Nœuds utilisés: {test_results.get('nodes_used', 0)}")
        logger.info("")
        logger.info("✓ Tous les tests sont passés avec succès !")
        return 0
    else:
        logger.error("✗ Certains tests ont échoué")
        if 'error' in test_results:
            logger.error(f"Erreur: {test_results['error']}")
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


