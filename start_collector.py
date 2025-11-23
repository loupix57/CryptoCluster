#!/usr/bin/env python3
"""
Script de démarrage du collector distribué
Lance le pipeline complet de collecte, stockage et calculs

Usage:
    python start_collector.py                    # Pipeline complet
    python start_collector.py --only-candles     # Seulement les bougies
    python start_collector.py --only-tickers      # Seulement la collecte de tickers
    python start_collector.py --only-strategies   # Seulement les stratégies
    python start_collector.py --no-collect        # Sans collecte
    python start_collector.py --no-strategies     # Sans stratégies
"""

import sys
import logging
import argparse
from exchanges.orchestration.distributed_collector import DistributedCollector

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Fonction principale."""
    # Parser les arguments en ligne de commande
    parser = argparse.ArgumentParser(
        description='Collector distribué CryptoCluster',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Exemples:
  python start_collector.py                    # Pipeline complet
  python start_collector.py --only-candles     # Seulement les bougies 1m (dernière période)
  python start_collector.py --only-candles-multi  # Plusieurs timeframes (1m, 5m, 15m, 1h)
  python start_collector.py --only-candles-multi --timeframes 1m 6m 15m 1h 4h  # Timeframes personnalisés
  python start_collector.py --only-candles-multi --historical  # Toutes les bougies historiques
  python start_collector.py --only-tickers      # Seulement la collecte de tickers
  python start_collector.py --only-strategies   # Seulement les stratégies
  python start_collector.py --no-collect        # Sans collecte
  python start_collector.py --no-strategies     # Sans stratégies
  python start_collector.py --no-sync           # Sans synchronisation
        '''
    )
    
    parser.add_argument('--only-candles', action='store_true',
                       help='Exécuter seulement le calcul des bougies (pas de collecte, sync, ni stratégies)')
    parser.add_argument('--only-tickers', action='store_true',
                       help='Exécuter seulement la collecte des tickers (pas de sync, bougies, ni stratégies)')
    parser.add_argument('--only-strategies', action='store_true',
                       help='Exécuter seulement le calcul des stratégies (pas de collecte, sync, ni bougies)')
    parser.add_argument('--only-candles-multi', action='store_true',
                       help='Calculer plusieurs timeframes de bougies (1m, 5m, 15m, 1h) sans pipeline')
    parser.add_argument('--timeframes', nargs='+', default=['1m', '5m', '15m', '1h'],
                       help='Timeframes à calculer (défaut: 1m 5m 15m 1h)')
    parser.add_argument('--historical', action='store_true',
                       help='Calculer toutes les bougies historiques depuis le début (au lieu de seulement la dernière)')
    parser.add_argument('--no-collect', action='store_true',
                       help='Désactiver la collecte des tickers')
    parser.add_argument('--no-sync', action='store_true',
                       help='Désactiver la synchronisation Redis → InfluxDB')
    parser.add_argument('--no-candles', action='store_true',
                       help='Désactiver le calcul des bougies')
    parser.add_argument('--no-strategies', action='store_true',
                       help='Désactiver le calcul des stratégies')
    parser.add_argument('--collect-interval', type=int, default=1,
                       help='Intervalle de collecte en secondes (défaut: 1)')
    parser.add_argument('--sync-interval', type=int, default=60,
                       help='Intervalle de synchronisation en secondes (défaut: 60)')
    
    args = parser.parse_args()
    
    # Déterminer quelles étapes activer
    if args.only_candles_multi:
        # Mode spécial : calculer plusieurs timeframes sans pipeline
        enable_collect = False
        enable_sync = False
        enable_candles = False  # On utilisera calculate_multiple_timeframes_distributed
        enable_strategies = False
        mode = 'only_candles'
    elif args.only_candles:
        enable_collect = False
        enable_sync = False
        enable_candles = True
        enable_strategies = False
        mode = 'only_candles'
    elif args.only_tickers:
        enable_collect = True
        enable_sync = False
        enable_candles = False
        enable_strategies = False
        mode = 'only_tickers'
    elif args.only_strategies:
        enable_collect = False
        enable_sync = False
        enable_candles = False
        enable_strategies = True
        mode = 'only_strategies'
    else:
        enable_collect = not args.no_collect
        enable_sync = not args.no_sync
        enable_candles = not args.no_candles
        enable_strategies = not args.no_strategies
        mode = 'full_pipeline'
    
    # Afficher la configuration
    print("=" * 60)
    print("CryptoCluster - Collector distribué")
    print("=" * 60)
    print("\nConfiguration:")
    print("  - Nœud de stockage: node6.lan (Redis + InfluxDB)")
    print("  - Exchange: Binance")
    print("  - Cryptos: BTC, ETH, BNB, SOL, XRP")
    print("\nÉtapes activées:")
    print(f"  - Collecte: {'✓' if enable_collect else '✗'} (intervalle: {args.collect_interval}s)")
    print(f"  - Sync: {'✓' if enable_sync else '✗'}")
    print(f"  - Bougies: {'✓' if enable_candles else '✗'}")
    print(f"  - Stratégies: {'✓' if enable_strategies else '✗'}")
    print(f"\nIntervalle de synchronisation: {args.sync_interval}s")
    print("\nAppuyez sur Ctrl+C pour arrêter\n")
    print("=" * 60)
    
    # Créer le collector avec le mode approprié
    collector = DistributedCollector(mode=mode)
    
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
        # Si on fait seulement les bougies, tickers ou stratégies, on peut éviter la recherche d'arbitrage
        skip_arbitrage = args.only_candles or args.only_candles_multi or args.only_tickers or args.only_strategies or (not enable_collect and not enable_strategies)
        collector.start(skip_arbitrage=skip_arbitrage)
        
        # Si mode only_candles_multi, calculer directement les timeframes multiples
        if args.only_candles_multi:
            mode_str = "historique" if args.historical else "dernière période"
            logger.info(f"Calcul de {len(args.timeframes)} timeframes ({mode_str}): {', '.join(args.timeframes)}")
            results = collector.calculate_multiple_timeframes_distributed(
                timeframes=args.timeframes,
                historical=args.historical
            )
            
            # Afficher un résumé
            logger.info("\n" + "=" * 60)
            logger.info("Résumé du calcul des bougies:")
            for tf in args.timeframes:
                tf_results = results.get(tf, [])
                success = sum(1 for r in tf_results if r.get('success'))
                total = len(tf_results)
                candles = sum(r.get('candles_created', 0) for r in tf_results if r.get('success'))
                logger.info(f"  {tf}: {success}/{total} succès, {candles} bougie(s)")
            logger.info("=" * 60)
        else:
            # Démarrer le pipeline avec les options choisies
            pipeline_thread = threading.Thread(
                target=collector.run_full_pipeline,
                args=(args.collect_interval, args.sync_interval,
                      enable_collect, enable_sync, enable_candles, enable_strategies),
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

