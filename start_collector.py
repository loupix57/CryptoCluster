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
import subprocess
from exchanges.orchestration.distributed_collector import DistributedCollector
from inventory.nodes import get_workers
from config.storage_config import REDIS_HOST, REDIS_PORT, INFLUX_HOST, INFLUX_PORT, INFLUX_DATABASE

# Configuration du logging (sera mis à jour après parsing des args)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def restart_dispy_workers(no_logs=False):
    """
    Redémarre les services dispy_worker sur tous les nœuds workers.
    
    Utilise SSH pour exécuter 'sudo systemctl restart dispy_worker' sur chaque nœud.
    
    Args:
        no_logs (bool): Si True, affiche une barre de progression sur stdout au lieu des logs
    """
    import sys
    
    workers = get_workers()
    if not workers:
        if not no_logs:
            logger.warning("Aucun worker trouvé dans la configuration")
        return False
    
    total_workers = len(workers)
    success_count = 0
    fail_count = 0
    
    if no_logs:
        # Afficher une barre de progression sur stdout
        sys.stdout.write(f"\n🔄 Redémarrage de {total_workers} workers...\n")
        sys.stdout.flush()
    else:
        logger.info("Redémarrage des services dispy_worker...")
    
    for index, node in enumerate(workers, 1):
        try:
            if not no_logs:
                logger.info(f"  → Redémarrage sur {node}...")
            
            # Exécuter la commande SSH pour redémarrer le service
            cmd = ['ssh', f'pi@{node}', 'sudo systemctl restart dispy_worker']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                success_count += 1
                if not no_logs:
                    logger.info(f"  ✓ {node} redémarré")
                else:
                    # Barre de progression
                    bar_length = 40
                    filled = int(bar_length * index / total_workers)
                    bar = '█' * filled + '░' * (bar_length - filled)
                    percent = (index / total_workers) * 100
                    sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - ✓ {node}")
                    sys.stdout.flush()
            else:
                fail_count += 1
                if not no_logs:
                    logger.warning(f"  ✗ {node} : {result.stderr.strip()}")
                else:
                    bar_length = 40
                    filled = int(bar_length * index / total_workers)
                    bar = '█' * filled + '░' * (bar_length - filled)
                    percent = (index / total_workers) * 100
                    sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - ✗ {node}")
                    sys.stdout.flush()
        except subprocess.TimeoutExpired:
            fail_count += 1
            if not no_logs:
                logger.warning(f"  ✗ {node} : timeout")
            else:
                bar_length = 40
                filled = int(bar_length * index / total_workers)
                bar = '█' * filled + '░' * (bar_length - filled)
                percent = (index / total_workers) * 100
                sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - ✗ {node} (timeout)")
                sys.stdout.flush()
        except Exception as e:
            fail_count += 1
            if not no_logs:
                logger.warning(f"  ✗ {node} : {e}")
            else:
                bar_length = 40
                filled = int(bar_length * index / total_workers)
                bar = '█' * filled + '░' * (bar_length - filled)
                percent = (index / total_workers) * 100
                sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - ✗ {node} (erreur)")
                sys.stdout.flush()
    
    # Afficher le résultat final
    if no_logs:
        # Effacer la ligne de progression et afficher le résultat
        sys.stdout.write("\r" + " " * 100 + "\r")
        sys.stdout.flush()
        if success_count == total_workers:
            sys.stdout.write(f"✅ {success_count}/{total_workers} workers redémarrés avec succès\n")
        else:
            sys.stdout.write(f"⚠️  {success_count}/{total_workers} workers redémarrés, {fail_count} erreurs\n")
        sys.stdout.flush()
    else:
        logger.info(f"Redémarrage terminé : {success_count} succès, {fail_count} échecs")
    
    return fail_count == 0


def clear_databases():
    """
    Vide les bases de données RedisTimeSeries et InfluxDB via SSH.
    
    ATTENTION : Cette opération est irréversible !
    
    Utilise SSH pour exécuter les commandes directement sur le serveur.
    """
    logger.warning("=" * 60)
    logger.warning("VIDAGE DES BASES DE DONNÉES")
    logger.warning("=" * 60)
    logger.warning("Cette opération va supprimer TOUTES les données !")
    logger.warning("  - RedisTimeSeries : toutes les séries")
    logger.warning("  - InfluxDB : toutes les measurements")
    logger.warning("=" * 60)
    
    # Vider RedisTimeSeries via SSH
    redis_cleared = False
    try:
        logger.info(f"Vidage RedisTimeSeries via SSH ({REDIS_HOST})...")
        # Utiliser redis-cli via SSH pour supprimer toutes les séries
        # Utiliser -o StrictHostKeyChecking=no et -o BatchMode=yes pour éviter les prompts
        cmd = f'ssh -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5 pi@{REDIS_HOST} "redis-cli --scan --pattern \\"tick:*\\" | xargs -r redis-cli DEL && redis-cli --scan --pattern \\"trade:*\\" | xargs -r redis-cli DEL && redis-cli --scan --pattern \\"candle:*\\" | xargs -r redis-cli DEL"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            logger.info("✓ RedisTimeSeries vidé")
            redis_cleared = True
        else:
            # Vérifier si c'est juste qu'il n'y a pas de clés (code de retour peut être non-zéro si xargs n'a rien)
            if "xargs" in result.stderr.lower() or len(result.stderr.strip()) == 0:
                logger.info("✓ RedisTimeSeries déjà vide")
                redis_cleared = True
            else:
                logger.warning(f"✗ Erreur vidage RedisTimeSeries: {result.stderr}")
    except subprocess.TimeoutExpired:
        logger.error("✗ Timeout lors du vidage RedisTimeSeries")
    except Exception as ssh_error:
        logger.error(f"✗ Erreur SSH pour RedisTimeSeries: {ssh_error}")
    
    # Vider InfluxDB via SSH
    influx_cleared = False
    try:
        logger.info(f"Vidage InfluxDB via SSH ({INFLUX_HOST})...")
        # Utiliser influx via SSH pour supprimer et recréer la base
        # Utiliser -o StrictHostKeyChecking=no et -o BatchMode=yes pour éviter les prompts
        cmd = f'ssh -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5 pi@{INFLUX_HOST} "influx -execute \\"DROP DATABASE {INFLUX_DATABASE}\\" && influx -execute \\"CREATE DATABASE {INFLUX_DATABASE}\\""'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            logger.info("✓ InfluxDB vidé (base supprimée et recréée)")
            influx_cleared = True
        else:
            # Afficher les détails pour le débogage
            if result.stdout:
                logger.debug(f"Sortie SSH InfluxDB: {result.stdout}")
            if result.stderr:
                logger.debug(f"Erreur SSH InfluxDB: {result.stderr}")
            
            # Vérifier si la base n'existe pas (erreur normale si on essaie de supprimer une base inexistante)
            if "database not found" in result.stderr.lower() or "does not exist" in result.stderr.lower():
                # Créer la base si elle n'existe pas
                create_cmd = f'ssh -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5 pi@{INFLUX_HOST} "influx -execute \\"CREATE DATABASE {INFLUX_DATABASE}\\""'
                create_result = subprocess.run(create_cmd, shell=True, capture_output=True, text=True, timeout=10)
                if create_result.returncode == 0:
                    logger.info("✓ InfluxDB créé (base n'existait pas)")
                    influx_cleared = True
                else:
                    logger.warning(f"✗ Erreur création InfluxDB: {create_result.stderr}")
                    if create_result.stdout:
                        logger.debug(f"Sortie création InfluxDB: {create_result.stdout}")
            else:
                # Vérifier si c'est un problème de connexion SSH
                if "connection refused" in result.stderr.lower() or "could not resolve" in result.stderr.lower():
                    logger.error(f"✗ Erreur de connexion SSH vers {INFLUX_HOST}: {result.stderr}")
                else:
                    logger.warning(f"✗ Erreur vidage InfluxDB: {result.stderr}")
    except subprocess.TimeoutExpired:
        logger.error(f"✗ Timeout lors du vidage InfluxDB (connexion SSH vers {INFLUX_HOST})")
    except Exception as ssh_error:
        logger.error(f"✗ Erreur SSH pour InfluxDB ({INFLUX_HOST}): {ssh_error}")
    
    logger.info("=" * 60)
    if redis_cleared and influx_cleared:
        logger.info("✓ Vidage terminé avec succès")
    elif redis_cleared or influx_cleared:
        logger.warning("⚠ Vidage partiel (certaines bases n'ont pas pu être vidées)")
    else:
        logger.error("✗ Échec du vidage (vérifie les connexions SSH)")
    logger.info("=" * 60)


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
    parser.add_argument('--restart-workers', action='store_true',
                       help='Redémarrer les services dispy_worker avant de démarrer le collector')
    parser.add_argument('--clear-db', action='store_true',
                       help='Vider les bases de données (RedisTimeSeries et InfluxDB) avant de démarrer')
    parser.add_argument('--no-logs', action='store_true',
                       help='Ne pas afficher les logs individuels à l\'écran (les logs restent dans les fichiers)')
    parser.add_argument('--log-level', type=str, default='INFO',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                       help='Niveau de log (défaut: INFO)')
    
    args = parser.parse_args()
    
    # Configurer le niveau de log
    log_level = getattr(logging, args.log_level.upper(), logging.INFO)
    logging.getLogger().setLevel(log_level)
    # Mettre à jour tous les loggers existants
    for logger_name in logging.Logger.manager.loggerDict:
        logging.getLogger(logger_name).setLevel(log_level)
    logger.info(f"Niveau de log configuré: {args.log_level}")
    
    # Vider les bases de données si demandé
    if args.clear_db:
        logger.warning("⚠️  ATTENTION : Vidage des bases de données demandé")
        response = input("Êtes-vous sûr de vouloir supprimer TOUTES les données ? (oui/non): ")
        if response.lower() in ['oui', 'o', 'yes', 'y']:
            clear_databases()
        else:
            logger.info("Vidage annulé")
            return
    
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
    print(f"  - Logs individuels: {'✗' if args.no_logs else '✓'}")
    print(f"  - Niveau de log: {args.log_level}")
    print(f"\nIntervalle de synchronisation: {args.sync_interval}s")
    print("\nAppuyez sur Ctrl+C pour arrêter\n")
    print("=" * 60)
    
    # Créer le collector avec le mode approprié
    collector = DistributedCollector(mode=mode, no_logs=args.no_logs)
    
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
        # Redémarrer les workers si demandé
        if args.restart_workers:
            if restart_dispy_workers(no_logs=args.no_logs):
                if not args.no_logs:
                    logger.info("✓ Tous les workers redémarrés avec succès")
                # Attendre un peu pour que les services se stabilisent
                import time
                if not args.no_logs:
                    logger.info("Attente de 5 secondes pour la stabilisation des services...")
                time.sleep(5)
            else:
                if not args.no_logs:
                    logger.warning("⚠️  Certains workers n'ont pas pu être redémarrés")
                else:
                    # En mode no-logs, on continue quand même
                    import time
                    time.sleep(5)
        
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

