"""
Script pour récupérer et enregistrer l'historique des bougies depuis les exchanges.

Ce script utilise DispyCluster pour distribuer la récupération de l'historique
sur plusieurs workers en parallèle.

Ce script permet de :
- Récupérer l'historique OHLCV depuis les exchanges (CCXT)
- Enregistrer les données dans InfluxDB Historique
- Distribuer les tâches sur le cluster Dispy
- Gérer les limites de rate et les gaps
- Récupérer plusieurs timeframes en une seule exécution
"""

import sys
import os
import time
import argparse
import logging
import threading
import subprocess
from datetime import datetime, timedelta

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.storage_config import get_influx_histo_config, get_candle_timeframes, INFLUX_HISTO_HOST, INFLUX_HISTO_PORT, INFLUX_HISTO_DATABASE
from config.exchanges_config import ENABLED_EXCHANGES, PRIORITY_SYMBOLS, get_exchange_config
from exchanges.dispy_storage_workers import fetch_historical_ohlcv_worker
from exchanges.orchestration.dispy_client import DispyExchangeClient
from inventory.nodes import get_workers

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def restart_dispy_workers(no_logs=False):
    """
    Redémarre les services dispy_worker sur tous les nœuds workers.
    
    Utilise SSH pour exécuter 'sudo systemctl restart dispy_worker' sur chaque nœud.
    
    Args:
        no_logs (bool): Si True, affiche une barre de progression sur stdout au lieu des logs
    """
    workers = get_workers()
    if not workers:
        if not no_logs:
            logger.warning("Aucun worker trouvé dans la configuration")
        return False
    
    total_workers = len(workers)
    success_count = 0
    fail_count = 0
    
    if no_logs:
        sys.stdout.write(f"\n🔄 Redémarrage de {total_workers} workers...\n")
        sys.stdout.flush()
    else:
        logger.info("Redémarrage des services dispy_worker...")
    
    for index, node in enumerate(workers, 1):
        try:
            if not no_logs:
                logger.info(f"  → Redémarrage sur {node}...")
            
            # Exécuter la commande SSH pour redémarrer le service
            # Utiliser -o StrictHostKeyChecking=no et -o BatchMode=yes pour éviter les prompts
            cmd = ['ssh', '-o', 'StrictHostKeyChecking=no', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', 
                   f'pi@{node}', 'sudo systemctl restart dispy_worker']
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


def clear_influx_histo_db(no_logs=False):
    """
    Vide la base de données InfluxDB Historique.
    
    ATTENTION : Cette opération est irréversible !
    
    Args:
        no_logs (bool): Si True, affiche moins de logs
    """
    if not no_logs:
        logger.warning("=" * 60)
        logger.warning("VIDAGE DE LA BASE INFLUXDB HISTORIQUE")
        logger.warning("=" * 60)
        logger.warning("Cette opération va supprimer TOUTES les données historiques !")
        logger.warning("=" * 60)
    
    try:
        if not no_logs:
            logger.info(f"Vidage InfluxDB Historique via SSH ({INFLUX_HISTO_HOST})...")
        
        # Utiliser influx via SSH pour supprimer et recréer la base
        # Utiliser -o StrictHostKeyChecking=no et -o BatchMode=yes pour éviter les prompts
        cmd = f'ssh -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5 pi@{INFLUX_HISTO_HOST} "influx -execute \\"DROP DATABASE {INFLUX_HISTO_DATABASE}\\" && influx -execute \\"CREATE DATABASE {INFLUX_HISTO_DATABASE}\\""'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            if not no_logs:
                logger.info("✓ InfluxDB Historique vidé (base supprimée et recréée)")
            return True
        else:
            # Vérifier si la base n'existe pas (erreur normale si on essaie de supprimer une base inexistante)
            if "database not found" in result.stderr.lower() or "does not exist" in result.stderr.lower():
                # Créer la base si elle n'existe pas
                create_cmd = f'ssh -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5 pi@{INFLUX_HISTO_HOST} "influx -execute \\"CREATE DATABASE {INFLUX_HISTO_DATABASE}\\""'
                create_result = subprocess.run(create_cmd, shell=True, capture_output=True, text=True, timeout=10)
                if create_result.returncode == 0:
                    if not no_logs:
                        logger.info("✓ InfluxDB Historique créé (base n'existait pas)")
                    return True
                else:
                    if not no_logs:
                        logger.warning(f"✗ Erreur création InfluxDB Historique: {create_result.stderr}")
                    return False
            else:
                if not no_logs:
                    logger.warning(f"✗ Erreur vidage InfluxDB Historique: {result.stderr}")
                return False
    except subprocess.TimeoutExpired:
        if not no_logs:
            logger.error("✗ Timeout lors du vidage InfluxDB Historique")
        return False
    except Exception as ssh_error:
        if not no_logs:
            logger.error(f"✗ Erreur SSH pour InfluxDB Historique: {ssh_error}")
        return False


def convert_timeframe_to_seconds(timeframe):
    """
    Convertit un timeframe (ex: '1m', '5m', '1h') en secondes.
    
    Args:
        timeframe: Timeframe au format CCXT (ex: '1m', '5m', '1h', '1d')
    
    Returns:
        Nombre de secondes
    """
    unit = timeframe[-1]
    value = int(timeframe[:-1])
    
    multipliers = {
        's': 1,
        'm': 60,
        'h': 3600,
        'd': 86400,
        'w': 604800
    }
    
    return value * multipliers.get(unit, 60)


def fetch_historical_with_dispy(
    client,
    exchange_id,
    symbol,
    timeframe,
    start_date=None,
    end_date=None,
    limit_per_request=1000,
    influx_histo_config=None,
    exchange_config=None
):
    """
    Récupère l'historique depuis un exchange via DispyCluster et l'enregistre dans InfluxDB Historique.
    
    Args:
        client: Client DispyCluster
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        timeframe: Timeframe des bougies (ex: '1m', '5m', '1h')
        start_date: Date de début (datetime ou None pour depuis le début)
        end_date: Date de fin (datetime ou None pour jusqu'à maintenant)
        limit_per_request: Nombre de bougies par requête (défaut: 1000)
        influx_histo_config: Configuration InfluxDB Historique
        exchange_config: Configuration de l'exchange
    
    Returns:
        Dictionnaire avec success, candles_fetched, candles_stored, errors
    """
    if influx_histo_config is None:
        influx_histo_config = get_influx_histo_config()
    
    # Convertir les dates en timestamps
    if start_date is None:
        # Par défaut, commencer il y a 1 an
        start_timestamp = int((datetime.now() - timedelta(days=365)).timestamp() * 1000)
    else:
        start_timestamp = int(start_date.timestamp() * 1000)
    
    if end_date is None:
        end_timestamp = int(datetime.now().timestamp() * 1000)
    else:
        end_timestamp = int(end_date.timestamp() * 1000)
    
    if exchange_config is None:
        exchange_config = get_exchange_config(exchange_id)
    
    # Soumettre le job au cluster Dispy
    logger.info(f"Soumission job historique {exchange_id}/{symbol}/{timeframe} depuis {datetime.fromtimestamp(start_timestamp/1000)} jusqu'à {datetime.fromtimestamp(end_timestamp/1000)}")
    
    job = client._submit_job(
        fetch_historical_ohlcv_worker,
        exchange_id,
        symbol,
        timeframe,
        start_timestamp,
        end_timestamp,
        limit_per_request,
        influx_histo_config['host'],
        influx_histo_config['port'],
        influx_histo_config['database'],
        exchange_config,
        timeout=600  # 10 minutes par job
    )
    
    # Attendre le résultat
    try:
        result = job()
        return result
    except Exception as e:
        logger.error(f"Erreur lors de l'exécution du job {exchange_id}/{symbol}/{timeframe}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'error': str(e),
            'candles_fetched': 0,
            'candles_stored': 0
        }


def main():
    """Fonction principale."""
    parser = argparse.ArgumentParser(
        description='Récupère et enregistre l\'historique des bougies depuis les exchanges',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Exemples:
  # Récupérer l'historique complet pour BTC/USDT sur Binance (1m)
  python scripts/tools/fetch_historical_data.py --exchange binance --symbol BTC/USDT --timeframe 1m

  # Récupérer les 30 derniers jours pour plusieurs timeframes
  python scripts/tools/fetch_historical_data.py --exchange binance --symbol BTC/USDT --timeframes 1m 5m 1h --days 30

  # Récupérer une plage de dates spécifique
  python scripts/tools/fetch_historical_data.py --exchange binance --symbol BTC/USDT --timeframe 1h --start-date 2024-01-01 --end-date 2024-12-31

  # Récupérer pour tous les symboles prioritaires
  python scripts/tools/fetch_historical_data.py --exchange binance --all-symbols --timeframe 1h --days 90
        '''
    )
    
    parser.add_argument('--exchange', required=True,
                       help='Identifiant de l\'exchange (ex: binance, kraken)')
    parser.add_argument('--symbol', 
                       help='Symbole de trading (ex: BTC/USDT). Ignoré si --all-symbols est utilisé')
    parser.add_argument('--all-symbols', action='store_true',
                       help='Récupérer pour tous les symboles prioritaires')
    parser.add_argument('--timeframe', 
                       help='Timeframe des bougies (ex: 1m, 5m, 1h, 1d)')
    parser.add_argument('--timeframes', nargs='+',
                       help='Plusieurs timeframes (ex: 1m 5m 1h)')
    parser.add_argument('--start-date', 
                       help='Date de début (format: YYYY-MM-DD). Par défaut: depuis le début disponible')
    parser.add_argument('--end-date',
                       help='Date de fin (format: YYYY-MM-DD). Par défaut: maintenant')
    parser.add_argument('--days', type=int,
                       help='Nombre de jours à récupérer depuis maintenant (ignoré si --start-date est fourni)')
    parser.add_argument('--limit', type=int, default=1000,
                       help='Nombre de bougies par requête (défaut: 1000)')
    parser.add_argument('--no-logs', action='store_true',
                       help='Ne pas afficher les logs individuels à l\'écran (les logs restent dans les fichiers)')
    parser.add_argument('--restart-workers', action='store_true',
                       help='Redémarrer les services dispy_worker avant de démarrer la récupération')
    parser.add_argument('--clear-db', action='store_true',
                       help='Vider la base de données InfluxDB Historique avant de démarrer (ATTENTION: irréversible!)')
    
    args = parser.parse_args()
    
    # Configurer le niveau de log selon no_logs
    if args.no_logs:
        # Réduire le niveau de log pour les handlers console
        for handler in logging.getLogger().handlers:
            if isinstance(handler, logging.StreamHandler):
                handler.setLevel(logging.WARNING)
        # Réduire aussi pour les loggers enfants
        logging.getLogger('exchanges').setLevel(logging.WARNING)
        logging.getLogger('dispy').setLevel(logging.WARNING)
    
    # Vider la base de données si demandé
    if args.clear_db:
        if not args.no_logs:
            logger.warning("⚠️  ATTENTION : Vidage de la base InfluxDB Historique demandé")
            response = input("Êtes-vous sûr de vouloir supprimer TOUTES les données historiques ? (oui/non): ")
            if response.lower() in ['oui', 'o', 'yes', 'y']:
                clear_influx_histo_db(no_logs=args.no_logs)
            else:
                logger.info("Vidage annulé")
                return
        else:
            # En mode no-logs, pas de confirmation interactive
            clear_influx_histo_db(no_logs=args.no_logs)
    
    # Redémarrer les workers si demandé
    if args.restart_workers:
        try:
            restart_dispy_workers(no_logs=args.no_logs)
            # Attendre un peu pour que les workers redémarrent
            if not args.no_logs:
                logger.info("Attente de 5 secondes pour que les workers redémarrent...")
            # Utiliser un sleep avec gestion d'interruption
            for _ in range(5):
                time.sleep(1)
        except KeyboardInterrupt:
            logger.warning("Interruption lors du redémarrage des workers")
            sys.exit(1)
    
    # Déterminer les timeframes
    if args.timeframes:
        timeframes = args.timeframes
        if not args.no_logs:
            logger.info(f"Timeframes spécifiés en ligne de commande: {timeframes}")
    elif args.timeframe:
        timeframes = [args.timeframe]
        if not args.no_logs:
            logger.info(f"Timeframe spécifié en ligne de commande: {timeframes}")
    else:
        # Utiliser les timeframes depuis la configuration (config/storage_config.py)
        # Peut être surchargé via variable d'environnement CANDLE_TIMEFRAMES
        timeframes = get_candle_timeframes()
        if not args.no_logs:
            logger.info(f"Utilisation des timeframes depuis la configuration: {timeframes}")
            logger.info(f"  (configuré dans config/storage_config.py ou variable CANDLE_TIMEFRAMES)")
    
    # Déterminer les symboles
    if args.all_symbols:
        symbols = PRIORITY_SYMBOLS
        if not args.no_logs:
            logger.info(f"Récupération pour {len(symbols)} symboles prioritaires")
    elif args.symbol:
        symbols = [args.symbol]
    else:
        logger.error("Il faut spécifier --symbol ou --all-symbols")
        sys.exit(1)
    
    # Déterminer les dates
    if args.start_date:
        start_date = datetime.strptime(args.start_date, '%Y-%m-%d')
    elif args.days:
        start_date = datetime.now() - timedelta(days=args.days)
    else:
        start_date = None  # Depuis le début disponible
    
    if args.end_date:
        end_date = datetime.strptime(args.end_date, '%Y-%m-%d')
    else:
        end_date = None  # Jusqu'à maintenant
    
    # Récupérer la configuration InfluxDB Historique
    influx_histo_config = get_influx_histo_config()
    
    # Récupérer les workers du cluster
    cluster_nodes = get_workers()
    
    if not args.no_logs:
        logger.info("=" * 80)
        logger.info("RÉCUPÉRATION HISTORIQUE DES BOUGIES (DispyCluster)")
        logger.info("=" * 80)
        logger.info(f"Exchange: {args.exchange}")
        logger.info(f"Symboles: {len(symbols)} symboles")
        logger.info(f"Timeframes: {', '.join(timeframes)}")
        if start_date:
            logger.info(f"Date de début: {start_date.strftime('%Y-%m-%d')}")
        else:
            logger.info(f"Date de début: il y a 1 an (par défaut)")
        if end_date:
            logger.info(f"Date de fin: {end_date.strftime('%Y-%m-%d')}")
        else:
            logger.info(f"Date de fin: maintenant")
        logger.info(f"InfluxDB Historique: {influx_histo_config['host']}:{influx_histo_config['port']}/{influx_histo_config['database']}")
        logger.info(f"Cluster Dispy: {len(cluster_nodes)} workers")
        logger.info("=" * 80)
    
    # Initialiser le client Dispy
    client = DispyExchangeClient(
        cluster_nodes=cluster_nodes,
        workers=[fetch_historical_ohlcv_worker],
        use_remote_scheduler=False
    )
    
    # Stocker no_logs pour l'utiliser après le bloc try
    no_logs = args.no_logs
    
    try:
        # Démarrer le cluster
        if not args.no_logs:
            logger.info("Démarrage du cluster Dispy...")
        client.start()
        if not args.no_logs:
            logger.info(f"Cluster démarré avec {len(client.cluster.status())} workers disponibles")
        
        # Préparer tous les jobs
        jobs = []
        for symbol in symbols:
            for timeframe in timeframes:
                exchange_config = get_exchange_config(args.exchange)
                jobs.append((args.exchange, symbol, timeframe, exchange_config))
        
        if not args.no_logs:
            logger.info(f"Préparation de {len(jobs)} jobs...")
        
        # Soumettre tous les jobs en parallèle
        submitted_jobs = []
        for exchange_id, symbol, timeframe, exchange_config in jobs:
            # Convertir les dates en timestamps
            if start_date is None:
                start_timestamp = int((datetime.now() - timedelta(days=365)).timestamp() * 1000)
            else:
                start_timestamp = int(start_date.timestamp() * 1000)
            
            if end_date is None:
                end_timestamp = int(datetime.now().timestamp() * 1000)
            else:
                end_timestamp = int(end_date.timestamp() * 1000)
            
            job = client._submit_job(
                fetch_historical_ohlcv_worker,
                exchange_id,
                symbol,
                timeframe,
                start_timestamp,
                end_timestamp,
                args.limit,
                influx_histo_config['host'],
                influx_histo_config['port'],
                influx_histo_config['database'],
                exchange_config,
                timeout=600  # 10 minutes par job
            )
            submitted_jobs.append((job, exchange_id, symbol, timeframe))
        
        if not args.no_logs:
            logger.info(f"{len(submitted_jobs)} jobs soumis, attente des résultats...")
        
        # Attendre les résultats avec progression
        total_results = []
        completed_count = {'value': 0}
        completed_lock = threading.Lock()
        progress_stop = threading.Event()
        fetch_start_time = time.time()
        
        # Thread pour afficher la barre de progression
        def show_progress():
            """Affiche une barre de progression sur une seule ligne avec \r"""
            import sys
            bar_length = 50
            
            while not progress_stop.is_set():
                time.sleep(0.5)  # Mise à jour toutes les 0.5 secondes
                
                with completed_lock:
                    completed = completed_count['value']
                
                if completed >= len(submitted_jobs):
                    break
                
                # Calculer le pourcentage
                percent = (completed / len(submitted_jobs)) * 100
                filled = int(bar_length * completed / len(submitted_jobs))
                
                # Créer la barre de progression
                bar = '█' * filled + '░' * (bar_length - filled)
                
                # Afficher sur stdout avec \r pour réécrire la même ligne
                progress_line = f"\r⏳ [{bar}] {completed}/{len(submitted_jobs)} ({percent:.1f}%)"
                sys.stdout.write(progress_line)
                sys.stdout.flush()
            
            # Effacer la ligne finale
            sys.stdout.write("\r" + " " * (len(progress_line) + 10) + "\r")
            sys.stdout.flush()
        
        progress_thread = threading.Thread(target=show_progress, daemon=True)
        progress_thread.start()
        
        def wait_job(job, exchange_id, symbol, timeframe, result_list, index):
            """Attendre un job dans un thread séparé"""
            try:
                result = job()
                result_list[index] = result
            except KeyboardInterrupt:
                # Ne pas propager KeyboardInterrupt dans les threads
                result_list[index] = {
                    'success': False,
                    'exchange_id': exchange_id,
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'error': 'Interrupted',
                    'candles_fetched': 0,
                    'candles_stored': 0
                }
            except Exception as e:
                result_list[index] = {
                    'success': False,
                    'exchange_id': exchange_id,
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'error': str(e),
                    'candles_fetched': 0,
                    'candles_stored': 0
                }
            finally:
                with completed_lock:
                    completed_count['value'] += 1
        
        # Créer les threads pour attendre les jobs
        result_list = [None] * len(submitted_jobs)
        threads = []
        for i, (job, exchange_id, symbol, timeframe) in enumerate(submitted_jobs):
            thread = threading.Thread(
                target=wait_job,
                args=(job, exchange_id, symbol, timeframe, result_list, i),
                daemon=True
            )
            thread.start()
            threads.append(thread)
        
        # Attendre que tous les threads se terminent (avec gestion d'interruption)
        try:
            for thread in threads:
                thread.join()
        except KeyboardInterrupt:
            # Interruption détectée, arrêter proprement
            if not no_logs:
                logger.warning("\n⚠️  Interruption détectée (Ctrl+C), arrêt en cours...")
            else:
                sys.stdout.write("\n⚠️  Interruption détectée (Ctrl+C), arrêt en cours...\n")
                sys.stdout.flush()
            
            # Arrêter la barre de progression
            progress_stop.set()
            progress_thread.join(timeout=0.5)
            
            # Marquer les jobs non terminés comme interrompus
            for i, result in enumerate(result_list):
                if result is None:
                    # Job non terminé, le marquer comme interrompu
                    job_info = submitted_jobs[i]
                    result_list[i] = {
                        'success': False,
                        'exchange_id': job_info[1],
                        'symbol': job_info[2],
                        'timeframe': job_info[3],
                        'error': 'Interrupted',
                        'candles_fetched': 0,
                        'candles_stored': 0
                    }
        
        # Arrêter la barre de progression
        progress_stop.set()
        progress_thread.join(timeout=1)
        
        # Récupérer les résultats
        for result in result_list:
            if result:
                total_results.append(result)
        
    except KeyboardInterrupt:
        # Interruption avant ou pendant la soumission des jobs
        if not no_logs:
            logger.warning("\n⚠️  Interruption détectée (Ctrl+C), arrêt en cours...")
        else:
            sys.stdout.write("\n⚠️  Interruption détectée (Ctrl+C), arrêt en cours...\n")
            sys.stdout.flush()
        
        # Récupérer les résultats partiels si disponibles
        if 'result_list' in locals():
            for result in result_list:
                if result:
                    total_results.append(result)
        
    finally:
        # Arrêter le cluster proprement
        try:
            if not no_logs:
                logger.info("Arrêt du cluster Dispy...")
            client.stop()
        except Exception as e:
            if not no_logs:
                logger.warning(f"Erreur lors de l'arrêt du cluster: {e}")
    
    # Calculer la durée totale (si fetch_start_time existe)
    if 'fetch_start_time' in locals():
        fetch_duration = time.time() - fetch_start_time
    else:
        fetch_duration = 0
    
    # Formater la durée de manière lisible
    if fetch_duration < 60:
        duration_str = f"{fetch_duration:.2f}s"
    else:
        minutes = int(fetch_duration // 60)
        seconds = fetch_duration % 60
        duration_str = f"{minutes}m {seconds:.2f}s"
    
    # Calculer les statistiques (gérer le cas où total_results est vide)
    if not total_results:
        if not no_logs:
            logger.warning("Aucun résultat disponible")
        else:
            sys.stdout.write("⚠️  Aucun résultat disponible\n")
            sys.stdout.flush()
        sys.exit(1)
    
    total_fetched = sum(r.get('candles_fetched', 0) for r in total_results)
    total_stored = sum(r.get('candles_stored', 0) for r in total_results)
    total_errors = sum(len(r.get('errors', [])) for r in total_results)
    successful = sum(1 for r in total_results if r.get('success'))
    error_count = len(total_results) - successful
    success_rate = (successful / max(len(total_results), 1)) * 100
    
    # Afficher les stats finales dans un tableau (en dehors des logs)
    import sys
    
    # Vérifier si l'interruption a eu lieu
    interrupted = any(r.get('error') == 'Interrupted' for r in total_results)
    status_icon = "⚠️" if interrupted else "✅"
    status_text = "INTERROMPUE" if interrupted else "TERMINÉE"
    
    # Tableau final
    table_lines = []
    table_lines.append("=" * 80)
    table_lines.append(f"{status_icon} RÉCUPÉRATION HISTORIQUE {status_text} - {datetime.now().strftime('%H:%M:%S')}")
    table_lines.append("=" * 80)
    table_lines.append(f"Total:        {len(total_results)} jobs")
    table_lines.append(f"Résultats:    ✓ {successful:>4} succès  |  ✗ {error_count:>4} erreurs  |  Taux: {success_rate:>5.1f}%")
    table_lines.append(f"Bougies:      {total_fetched:>10} récupérées  |  {total_stored:>10} stockées")
    if fetch_duration > 0:
        table_lines.append(f"Durée:        {duration_str}")
    if interrupted:
        table_lines.append(f"Note:         Récupération interrompue par l'utilisateur")
    table_lines.append("=" * 80)
    
    # Afficher le tableau
    for line in table_lines:
        sys.stdout.write(line + "\n")
    sys.stdout.flush()
    
    # Afficher les erreurs si nécessaire (limitées) - seulement si pas en mode no-logs
    if total_errors > 0 and not no_logs:
        logger.warning("")
        logger.warning("Erreurs détectées:")
        error_displayed = 0
        for result in total_results:
            if not result.get('success'):
                if 'errors' in result and result['errors']:
                    for error in result['errors'][:2]:  # Max 2 erreurs par job
                        logger.warning(f"  - {result['exchange_id']}/{result['symbol']}/{result['timeframe']}: {error}")
                        error_displayed += 1
                        if error_displayed >= 10:  # Max 10 erreurs affichées
                            break
                elif 'error' in result:
                    logger.warning(f"  - {result['exchange_id']}/{result['symbol']}/{result['timeframe']}: {result['error']}")
                    error_displayed += 1
                    if error_displayed >= 10:
                        break
                if error_displayed >= 10:
                    break
        if total_errors > 10:
            logger.warning(f"  ... et {total_errors - 10} autres erreurs")
    
    # Aussi dans les logs pour l'historique
    if interrupted:
        log_msg = f"⚠️  Récupération historique interrompue: {len(total_results)} jobs | ✓{successful} ✗{error_count} ({success_rate:.1f}% succès) | {total_stored} bougies stockées"
        if fetch_duration > 0:
            log_msg += f" | Durée: {duration_str}"
    else:
        log_msg = f"✅ Récupération historique terminée: {len(total_results)} jobs | ✓{successful} ✗{error_count} ({success_rate:.1f}% succès) | {total_stored} bougies stockées | Durée: {duration_str}"
    
    logger.info(log_msg)
    
    # Code de sortie : 0 si succès complet, 1 si erreurs ou interruption
    if interrupted or total_errors > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()

