#!/usr/bin/env python3
"""
Script de test pour vérifier que tous les nœuds Dispy fonctionnent correctement.
Envoie un job à chaque nœud et vérifie qu'ils répondent tous.

Usage:
    conda activate cryptocluster
    python scripts/tools/test_all_dispy_nodes.py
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
# FONCTIONS DE TEST
# ============================================================================

def test_nodes_distribution(cluster, cluster_nodes):
    """
    Teste tous les nœuds en envoyant plusieurs jobs en parallèle
    et vérifie qu'ils sont bien distribués sur différents nœuds.
    
    Args:
        cluster: Cluster Dispy
        cluster_nodes: Liste des nœuds configurés
    
    Returns:
        Dictionnaire avec les résultats pour chaque nœud
    """
    # cluster: instance Dispy, cluster_nodes: liste de chaînes
    logger.info("Envoi de jobs en parallèle pour tester la distribution...")
    
    # Envoyer un job pour chaque nœud configuré
    jobs = []
    for idx, node_name in enumerate(cluster_nodes, 1):
        test_data = {
            'node_name': node_name,
            'test_id': idx,
            'message': f'Test pour {node_name}'
        }
        job = cluster.submit(str(idx), test_data)
        jobs.append((job, node_name, idx))
    
    logger.info(f"  {len(jobs)} jobs envoyés, attente des résultats...")
    
    # Collecter les résultats
    results = {}
    nodes_used = {}  # Pour tracker quels nœuds ont été utilisés
    
    for job, node_name, test_id in jobs:
        try:
            result = job()
            
            if result is None:
                logger.error(f"    ❌ {node_name}: Le job a retourné None")
                results[node_name] = {
                    'success': False,
                    'result': {'error': 'Job returned None'}
                }
                continue
            
            if result.get('success'):
                hostname = result.get('hostname', 'Unknown')
                node_ip = result.get('node_info', 'Unknown')
                
                # Tracker les nœuds utilisés
                if hostname not in nodes_used:
                    nodes_used[hostname] = []
                nodes_used[hostname].append(node_name)
                
                results[node_name] = {
                    'success': True,
                    'result': result,
                    'executed_on': hostname
                }
                logger.info(f"    ✓ {node_name} -> exécuté sur {hostname} (PID: {result.get('pid')})")
            else:
                logger.error(f"    ❌ {node_name}: Job échoué - {result.get('error')}")
                results[node_name] = {
                    'success': False,
                    'result': result
                }
                
        except Exception as e:
            logger.error(f"    ❌ {node_name}: Exception - {e}")
            if hasattr(job, 'status'):
                logger.error(f"      Statut job: {job.status}")
            if hasattr(job, 'exception') and job.exception:
                logger.error(f"      Exception job: {job.exception}")
            results[node_name] = {
                'success': False,
                'result': {'error': str(e)}
            }
    
    # Afficher la distribution
    logger.info("")
    logger.info("Distribution des jobs sur les nœuds:")
    for hostname, node_names in nodes_used.items():
        logger.info(f"  {hostname}: {len(node_names)} job(s) - {', '.join(node_names)}")
    
    return results


def test_all_nodes():
    """
    Teste tous les nœuds du cluster.
    
    Returns:
        Dictionnaire avec les résultats pour chaque nœud
    """
    # Retourne un dict des résultats par nœud
    logger.info("=" * 60)
    logger.info("Test de tous les nœuds Dispy")
    logger.info("=" * 60)
    
    # Récupérer la liste des workers
    cluster_nodes = get_workers()
    logger.info(f"\nNœuds à tester: {len(cluster_nodes)}")
    for i, node in enumerate(cluster_nodes, 1):
        logger.info(f"  {i}. {node}")
    
    if not cluster_nodes:
        logger.error("Aucun nœud trouvé dans la configuration !")
        return {}
    
    # Créer le cluster
    cluster = None
    results = {}
    
    try:
        logger.info(f"\nCréation du cluster Dispy...")
        logger.info(f"  IP locale (scheduler): {LOCAL_IP}")
        logger.info(f"  Nœuds workers: {len(cluster_nodes)}")
        
        cluster = dispy.JobCluster(
            test_worker,
            nodes=cluster_nodes,
            host=LOCAL_IP,
            reentrant=True
        )
        
        # Attendre que les workers se connectent
        logger.info("\nAttente de 10 secondes pour que les workers se connectent...")
        time.sleep(10)
        
        # Vérifier les workers connectés
        status = cluster.status()
        connected_nodes = len(status.nodes) if hasattr(status, 'nodes') else 0
        logger.info(f"Workers connectés: {connected_nodes}/{len(cluster_nodes)}")
        
        if connected_nodes == 0:
            logger.error("❌ Aucun worker connecté !")
            logger.error("   Vérifie que les services dispy_worker sont démarrés sur tous les nœuds")
            return {}
        
        # Afficher les nœuds connectés
        if hasattr(status, 'nodes') and status.nodes:
            logger.info("\nNœuds connectés:")
            for node_info in status.nodes:
                node_name = getattr(node_info, 'name', 'Unknown')
                node_ip = getattr(node_info, 'ip_addr', 'Unknown')
                node_cpus = getattr(node_info, 'avail_cpus', 'Unknown')
                logger.info(f"  - {node_name} ({node_ip}) - CPUs: {node_cpus}")
        
        # Tester tous les nœuds en parallèle
        logger.info("\n" + "=" * 60)
        logger.info("Test de tous les nœuds (jobs en parallèle)")
        logger.info("=" * 60)
        logger.info("")
        
        results = test_nodes_distribution(cluster, cluster_nodes)
        
        return results
        
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}", exc_info=True)
        return {}
    finally:
        if cluster:
            logger.info("\nFermeture du cluster...")
            try:
                cluster.close()
            except:
                pass


def print_summary(results):
    """
    Affiche un résumé des résultats des tests.
    
    Args:
        results: Dictionnaire avec les résultats pour chaque nœud
    """
    # results: dict {node_name: infos de test}
    logger.info("")
    logger.info("=" * 60)
    logger.info("RÉSUMÉ DES TESTS")
    logger.info("=" * 60)
    
    if not results:
        logger.error("Aucun résultat à afficher")
        return
    
    success_count = 0
    failed_nodes = []
    
    for node_name, node_result in results.items():
        success = node_result.get('success', False)
        if success:
            success_count += 1
            status = "✓ RÉUSSI"
            executed_on = node_result.get('executed_on', 'Unknown')
            result_info = node_result.get('result', {})
            hostname = result_info.get('hostname', executed_on)
            logger.info(f"{node_name:20s} {status:15s} exécuté sur {hostname}")
        else:
            status = "❌ ÉCHOUÉ"
            error = node_result.get('result', {}).get('error', 'Unknown error')
            logger.error(f"{node_name:20s} {status:15s} - {error}")
            failed_nodes.append(node_name)
    
    logger.info("")
    logger.info(f"Total: {success_count}/{len(results)} nœuds fonctionnent correctement")
    
    # Vérifier si tous les jobs ont été exécutés sur le même nœud
    unique_hostnames = set()
    for node_result in results.values():
        if node_result.get('success'):
            executed_on = node_result.get('executed_on')
            if executed_on:
                unique_hostnames.add(executed_on)
    
    if len(unique_hostnames) == 1 and len(results) > 1:
        logger.warning("")
        logger.warning("⚠️  ATTENTION: Tous les jobs ont été exécutés sur le même nœud !")
        logger.warning(f"   Nœud utilisé: {list(unique_hostnames)[0]}")
        logger.warning("   Cela peut indiquer:")
        logger.warning("   - Un problème de configuration réseau")
        logger.warning("   - Tous les nœuds ont le même hostname (erreur de configuration)")
        logger.warning("   - Un problème de distribution des jobs par Dispy")
    elif len(unique_hostnames) > 1:
        logger.info(f"✓ Jobs distribués sur {len(unique_hostnames)} nœud(s) différents")
    
    if success_count == len(results):
        logger.info("✓ Tous les nœuds fonctionnent correctement !")
    else:
        logger.warning(f"⚠️  {len(failed_nodes)} nœud(s) en échec:")
        for node in failed_nodes:
            logger.warning(f"   - {node}")
        logger.warning("\n   Vérifie que le service dispy_worker est démarré sur ces nœuds:")
        for node in failed_nodes:
            logger.warning(f"      ssh pi@{node} 'sudo systemctl status dispy_worker'")


def main():
    """Fonction principale"""
    logger.info("Démarrage du test de tous les nœuds Dispy...")
    logger.info("")
    
    try:
        # Tester tous les nœuds
        results = test_all_nodes()
        
        # Afficher le résumé
        print_summary(results)
        
        # Code de sortie
        if not results:
            return 1
        
        success_count = sum(1 for r in results.values() if r.get('success', False))
        if success_count == len(results):
            return 0
        else:
            return 1
            
    except KeyboardInterrupt:
        logger.info("")
        logger.info("Interruption par l'utilisateur (Ctrl+C)")
        return 130
    except Exception as e:
        logger.error(f"Erreur fatale: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except Exception as e:
        logger.error(f"Erreur fatale: {e}", exc_info=True)
        sys.exit(1)

