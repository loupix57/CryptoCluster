#!/usr/bin/env python3
"""
Test rapide du collector avec le scheduler distant.

Vérifie que le collector peut se connecter au scheduler distant
et détecter les paires disponibles.

Usage:
    conda activate cryptocluster
    python scripts/tools/test_collector_scheduler.py
"""

import sys
import os
import logging
import time

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    from exchanges.distributed_collector import DistributedCollector
    from inventory.nodes import get_master, get_workers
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


def test_collector_scheduler():
    """Test rapide du collector avec le scheduler distant."""
    logger.info("=" * 60)
    logger.info("Test du collector avec le scheduler distant")
    logger.info("=" * 60)
    logger.info("")
    
    # Récupérer la configuration
    master = get_master()
    workers = get_workers()
    
    logger.info(f"Scheduler distant: {master}")
    logger.info(f"Workers: {len(workers)}")
    logger.info("")
    
    collector = None
    try:
        # Créer le collector
        logger.info("Création du DistributedCollector...")
        collector = DistributedCollector()
        
        # Démarrer le collector (va se connecter au scheduler distant)
        logger.info("Démarrage du collector (connexion au scheduler distant)...")
        collector.start()
        
        # Vérifier que le client Dispy est démarré
        if not collector.client.cluster:
            logger.error("❌ Le client Dispy n'est pas démarré !")
            return False
        
        # Vérifier les workers connectés
        status = collector.client.cluster.status()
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
        
        # Vérifier que des paires ont été détectées
        logger.info("")
        if not collector.exchange_assignments:
            logger.warning("⚠️ Aucune paire assignée !")
            logger.warning("Vérifie que la détection des paires a fonctionné.")
            return False
        
        total_pairs = sum(len(a['symbols']) for a in collector.exchange_assignments.values())
        logger.info(f"✅ {total_pairs} paires détectées et assignées")
        
        # Afficher la répartition
        logger.info("")
        logger.info("Répartition des paires:")
        for node, assignment in collector.exchange_assignments.items():
            symbols = assignment.get('symbols', [])
            logger.info(f"  {node}: {len(symbols)} paires - {', '.join(symbols[:5])}{'...' if len(symbols) > 5 else ''}")
        
        # Test d'une collecte unique
        logger.info("")
        logger.info("=" * 60)
        logger.info("Test d'une collecte unique...")
        logger.info("=" * 60)
        logger.info("")
        
        collector._collect_once()
        
        logger.info("")
        logger.info("=" * 60)
        logger.info("✓ Test réussi !")
        logger.info("=" * 60)
        logger.info("")
        logger.info("Le collector est prêt à utiliser le scheduler distant.")
        logger.info("Tu peux maintenant lancer le collector complet avec:")
        logger.info("  python start_collector.py")
        
        return True
    
    except Exception as e:
        logger.error(f"Erreur lors du test: {e}", exc_info=True)
        return False
    
    finally:
        if collector:
            try:
                collector.stop()
            except:
                pass


def main():
    """Fonction principale."""
    try:
        success = test_collector_scheduler()
        return 0 if success else 1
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


