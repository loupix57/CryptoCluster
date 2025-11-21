#!/usr/bin/env python3
"""
Script de démarrage du collector distribué
Lance le pipeline complet de collecte, stockage et calculs
"""

import sys
import logging
from exchanges.orchestration.distributed_collector import DistributedCollector

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Fonction principale."""
    print("=" * 60)
    print("CryptoCluster - Collector distribué")
    print("=" * 60)
    print("\nConfiguration:")
    print("  - Nœud de stockage: node6.lan (Redis + InfluxDB)")
    print("  - Exchange: Binance")
    print("  - Cryptos: BTC, ETH, BNB, SOL, XRP")
    print("\nPipeline: Collecte → RedisTimeSeries → InfluxDB → Stratégies")
    print("\nAppuyez sur Ctrl+C pour arrêter\n")
    print("=" * 60)
    
    # Créer le collector avec les valeurs par défaut
    collector = DistributedCollector()
    
    import signal
    import threading
    
    # Flag global pour indiquer qu'on doit s'arrêter
    _shutdown_requested = threading.Event()
    
    def signal_handler(sig, frame):
        """Gestionnaire pour Ctrl+C"""
        # Utiliser logger au lieu de print pour éviter les erreurs de reentrant call
        logger.info("\n\nArrêt demandé par l'utilisateur (Ctrl+C)...")
        
        # Activer le flag d'arrêt global
        _shutdown_requested.set()
        
        # Activer le flag d'arrêt du collector si il existe
        if hasattr(collector, '_stop_flag'):
            collector._stop_flag.set()
            logger.info("Flag d'arrêt activé")
        
        # Ne pas appeler sys.exit() ici, laisser le code principal s'arrêter proprement
        # Cela permet au finally de s'exécuter
    
    # Enregistrer le gestionnaire de signal
    if hasattr(signal, 'SIGINT'):
        signal.signal(signal.SIGINT, signal_handler)
    
    try:
        # Démarrer le client Dispy et détecter les paires disponibles
        logger.info("Démarrage du collector...")
        collector.start()
        
        # Démarrer le pipeline complet dans un thread séparé pour pouvoir le contrôler
        # - Collecte continue toutes les secondes
        # - Sync et calculs toutes les 60 secondes
        pipeline_thread = threading.Thread(
            target=collector.run_full_pipeline,
            args=(1, 60),  # collect_interval=1, sync_interval=60
            daemon=False
        )
        pipeline_thread.start()
        
        # Attendre que le pipeline se termine ou qu'on demande l'arrêt
        while pipeline_thread.is_alive():
            pipeline_thread.join(timeout=1)
            # Si on a demandé l'arrêt, le flag est déjà défini, le pipeline devrait s'arrêter
            if _shutdown_requested.is_set() and pipeline_thread.is_alive():
                # Attendre encore un peu pour que le pipeline réagisse
                logger.info("Attente de l'arrêt du pipeline...")
                pipeline_thread.join(timeout=10)
                if pipeline_thread.is_alive():
                    logger.warning("Le pipeline n'a pas terminé dans les 10 secondes")
                break
        
    except KeyboardInterrupt:
        print("\n\nArrêt demandé par l'utilisateur (Ctrl+C)...")
        logger.info("Arrêt du collector")
        _shutdown_requested.set()
    except Exception as e:
        logger.error(f"Erreur lors de l'exécution: {e}", exc_info=True)
        _shutdown_requested.set()
        sys.exit(1)
    finally:
        # Arrêter proprement
        logger.info("Nettoyage en cours...")
        if hasattr(collector, '_stop_flag'):
            collector._stop_flag.set()
        
        # Arrêter le client Dispy
        try:
            collector.stop()
        except Exception as e:
            logger.error(f"Erreur lors de l'arrêt du client Dispy: {e}")
        
        print("\nCollector arrêté proprement.")
        logger.info("Collector arrêté")
        
        # Forcer la sortie pour éviter que des threads daemon bloquent
        import os
        os._exit(0)


if __name__ == '__main__':
    main()

