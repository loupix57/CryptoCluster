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
import signal
import json
import base64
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

# Configuration du logging avec flush pour affichage immédiat
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True  # Forcer la reconfiguration si déjà configuré
)
logger = logging.getLogger(__name__)

# S'assurer que les logs s'affichent immédiatement
import sys
for handler in logging.getLogger().handlers:
    if isinstance(handler, logging.StreamHandler):
        handler.stream = sys.stdout
        handler.flush()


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
    parser.add_argument('--months', type=int,
                       help='Nombre de mois à récupérer depuis maintenant (ignoré si --start-date ou --days est fourni)')
    parser.add_argument('--years', type=int,
                       help='Nombre d\'années à récupérer depuis maintenant (ignoré si --start-date, --days ou --months est fourni)')
    parser.add_argument('--limit', type=int, default=2000,
                       help='Nombre de bougies par requête (défaut: 2000, optimisé automatiquement selon timeframe)')
    parser.add_argument('--chunk-days', type=float, default=None,
                       help='Diviser la période en chunks de N jours pour paralléliser (défaut: auto basé sur 4 cœurs × nombre de nœuds, peut être un décimal ex: 0.5 pour 12 heures)')
    parser.add_argument('--jobs-per-core', type=float, default=1.0,
                       help='Nombre de jobs par cœur de processeur pour le calcul auto (défaut: 1.0, peut être augmenté à 1.5-2.0 pour des machines plus puissantes)')
    parser.add_argument('--no-logs', action='store_true',
                       help='Ne pas afficher les logs individuels à l\'écran (les logs restent dans les fichiers)')
    parser.add_argument('--restart-workers', action='store_true',
                       help='Redémarrer les services dispy_worker avant de démarrer la récupération')
    parser.add_argument('--clear-db', action='store_true',
                       help='Vider la base de données InfluxDB Historique avant de démarrer (ATTENTION: irréversible!)')
    
    args = parser.parse_args()

    # Gestion robuste de Ctrl+C: on arrête le cluster et la barre de progression
    client_ref = {'client': None, 'progress_stop': None}
    stop_event = threading.Event()
    def handle_sigint(signum, frame):
        # On stoppe tout de suite pour éviter les blocages lors des joins
        stop_event.set()
        if client_ref['progress_stop'] is not None:
            client_ref['progress_stop'].set()
        if client_ref['client'] is not None:
            try:
                client_ref['client'].stop()
            except Exception:
                pass
        sys.exit(1)
    signal.signal(signal.SIGINT, handle_sigint)
    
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
    
    # Normaliser les timeframes en minuscules (Binance et autres exchanges exigent des minuscules)
    timeframes = [tf.lower() for tf in timeframes]
    
    # Déterminer les symboles
    # Par défaut, utiliser PRIORITY_SYMBOLS (générés depuis AUTO_PAIR_ASSETS si défini dans .env)
    if args.all_symbols:
        symbols = PRIORITY_SYMBOLS
        if not args.no_logs:
            logger.info(f"Récupération pour {len(symbols)} symboles prioritaires (--all-symbols)")
    elif args.symbol:
        symbols = [args.symbol]
        if not args.no_logs:
            logger.info(f"Récupération pour 1 symbole: {args.symbol}")
    else:
        # Par défaut, utiliser PRIORITY_SYMBOLS (générés depuis .env ou liste par défaut)
        symbols = PRIORITY_SYMBOLS
        if not args.no_logs:
            # Vérifier la source des symboles
            from config.exchanges_config import AUTO_PAIR_ASSETS, AUTO_GENERATED_SYMBOLS
            import os
            priority_quotes = os.getenv('PRIORITY_QUOTES', '')
            if AUTO_PAIR_ASSETS and AUTO_GENERATED_SYMBOLS:
                # Afficher la source réelle (PRIORITY_QUOTES ou AUTO_PAIR_ASSETS)
                if priority_quotes and AUTO_PAIR_ASSETS == priority_quotes:
                    source = f"générés depuis PRIORITY_QUOTES={priority_quotes}"
                else:
                    source = f"générés depuis AUTO_PAIR_ASSETS={AUTO_PAIR_ASSETS}"
            else:
                source = "liste par défaut (DEFAULT_PRIORITY_SYMBOLS)"
            logger.info(f"Récupération pour {len(symbols)} symboles prioritaires ({source})")
            if len(symbols) > 0:
                # Afficher tous les symboles (pas seulement les 10 premiers)
                if len(symbols) <= 20:
                    logger.info(f"  Symboles: {', '.join(symbols)}")
                else:
                    logger.info(f"  Symboles ({len(symbols)}): {', '.join(symbols[:15])} ... (+{len(symbols)-15} autres)")
                    logger.info(f"  Tous les symboles: {', '.join(symbols)}")
    
    # Déterminer les dates
    # Priorité: start_date > years > months > days
    if args.start_date:
        start_date = datetime.strptime(args.start_date, '%Y-%m-%d')
    elif args.years:
        # Calculer depuis N années
        start_date = datetime.now() - timedelta(days=args.years * 365)
    elif args.months:
        # Calculer depuis N mois (approximation: 30 jours par mois)
        start_date = datetime.now() - timedelta(days=args.months * 30)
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
    
    # Filtrer les symboles pour ne garder que ceux disponibles sur l'exchange
    if not args.no_logs:
        print("Vérification des paires disponibles sur l'exchange...")
        sys.stdout.flush()
    
    # Essayer d'importer ccxt pour le filtrage (peut échouer sur Windows à cause de DLL Rust)
    # Note: get_exchange_config est déjà importé au début du fichier, pas besoin de le réimporter
    ccxt_available = False
    valid_combinations = None  # Liste des combinaisons paire/timeframe validées
    try:
        import ccxt
        ccxt_available = True
    except ImportError as import_error:
        logger.debug(f"Impossible d'importer ccxt localement: {import_error}")
        # On essaiera via SSH sur un worker Linux
    
    if ccxt_available:
        # Filtrage local avec CCXT
        try:
            exchange_config = get_exchange_config(args.exchange)
            
            # Créer l'exchange CCXT pour vérifier les paires disponibles
            exchange_class = getattr(ccxt, args.exchange)
            ccxt_exchange = exchange_class({
                'apiKey': exchange_config.get('api_key', ''),
                'secret': exchange_config.get('api_secret', ''),
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'}
            })
            
            # Charger les marchés
            markets = ccxt_exchange.load_markets()
            available_symbols = set(markets.keys())
            
            # Récupérer les timeframes supportés par l'exchange
            exchange_timeframes = set(ccxt_exchange.timeframes.keys()) if hasattr(ccxt_exchange, 'timeframes') and ccxt_exchange.timeframes else set()
            
            # Filtrer les symboles : disponibles ET actifs
            original_count = len(symbols)
            original_symbols = symbols.copy()  # Garder une copie pour l'affichage
            symbols = []
            inactive_symbols = []
            
            for symbol in original_symbols:
                if symbol in available_symbols:
                    market = markets[symbol]
                    # Vérifier que le marché est actif
                    if market.get('active', True):
                        symbols.append(symbol)
                    else:
                        inactive_symbols.append(symbol)
            
            filtered_count = len(symbols)
            unavailable_symbols = [s for s in original_symbols if s not in available_symbols]
            
            # Vérifier les timeframes supportés par l'exchange (liste officielle)
            invalid_timeframes_list = []
            valid_timeframes_list = []
            for tf in timeframes:
                if exchange_timeframes and tf not in exchange_timeframes:
                    invalid_timeframes_list.append(tf)
                else:
                    valid_timeframes_list.append(tf)
            
            # Si certains timeframes ne sont pas dans la liste officielle, les exclure
            if invalid_timeframes_list:
                if not args.no_logs:
                    print(f"Timeframes non supportés par {args.exchange}: {', '.join(invalid_timeframes_list)}")
                    sys.stdout.flush()
                timeframes = valid_timeframes_list
            
            if not timeframes:
                logger.error(f"Aucun timeframe valide pour {args.exchange}")
                sys.exit(1)
            
            # Validation finale : tester chaque combinaison paire/timeframe
            # On teste avec une petite période récente (dernières 24h) pour être plus réaliste
            if not args.no_logs:
                print("Validation des combinaisons paire/timeframe...")
                sys.stdout.flush()
            
            valid_combinations = []
            invalid_combinations = []
            # Dictionnaire pour compter les échecs par timeframe
            timeframe_failures = {}
            
            # Calculer une date de test récente (il y a 24h)
            test_since = int((datetime.now() - timedelta(days=1)).timestamp() * 1000)
            
            # Tester avec une paire de référence (la première disponible) pour valider les timeframes
            # Si un timeframe échoue sur toutes les paires, on peut l'exclure
            test_symbol = symbols[0] if symbols else None
            
            if test_symbol:
                if not args.no_logs:
                    print(f"Test des timeframes avec la paire de référence {test_symbol}...")
                    sys.stdout.flush()
                
                # Tester chaque timeframe avec la paire de référence
                valid_timeframes_tested = []
                for timeframe in timeframes:
                    try:
                        # Tester avec un fetch récent (dernières 24h) pour vérifier que ça fonctionne
                        # Utiliser limit=10 pour tester plusieurs bougies
                        test_ohlcv = ccxt_exchange.fetch_ohlcv(test_symbol, timeframe, since=test_since, limit=10)
                        if test_ohlcv and len(test_ohlcv) > 0:
                            valid_timeframes_tested.append(timeframe)
                        else:
                            timeframe_failures[timeframe] = f"aucune donnée récente pour {test_symbol}"
                    except Exception as e:
                        # Si le fetch échoue, le timeframe n'est pas valide
                        timeframe_failures[timeframe] = str(e)
                
                # Filtrer les timeframes qui ont échoué
                if timeframe_failures:
                    if not args.no_logs:
                        print(f"Timeframes invalides détectés: {len(timeframe_failures)}")
                        for tf, reason in timeframe_failures.items():
                            print(f"  ✗ {tf}: {reason}")
                        sys.stdout.flush()
                    timeframes = valid_timeframes_tested
                
                if not timeframes:
                    logger.error(f"Aucun timeframe valide après test pour {args.exchange}")
                    sys.exit(1)
            
            # Maintenant tester chaque combinaison paire/timeframe avec les timeframes validés
            for symbol in symbols:
                for timeframe in timeframes:
                    try:
                        # Tester avec un fetch récent (dernières 24h) pour vérifier que ça fonctionne
                        # Utiliser limit=10 pour tester plusieurs bougies
                        test_ohlcv = ccxt_exchange.fetch_ohlcv(symbol, timeframe, since=test_since, limit=10)
                        if test_ohlcv and len(test_ohlcv) > 0:
                            valid_combinations.append((symbol, timeframe))
                        else:
                            invalid_combinations.append((symbol, timeframe))
                            if not args.no_logs:
                                logger.debug(f"Combinaison invalide {symbol}/{timeframe}: aucune donnée récente")
                    except Exception as e:
                        # Si le fetch échoue, la combinaison n'est pas valide
                        invalid_combinations.append((symbol, timeframe))
                        if not args.no_logs:
                            logger.debug(f"Combinaison invalide {symbol}/{timeframe}: {e}")
            
            if invalid_combinations:
                if not args.no_logs:
                    print(f"Combinaisons invalides détectées: {len(invalid_combinations)}")
                    # Afficher les premières combinaisons invalides
                    for symbol, timeframe in invalid_combinations[:10]:
                        print(f"  ✗ {symbol}/{timeframe}")
                    if len(invalid_combinations) > 10:
                        print(f"  ... et {len(invalid_combinations) - 10} autres")
                    sys.stdout.flush()
            
            # Filtrer les symboles pour ne garder que ceux avec au moins un timeframe valide
            symbols_with_valid_tf = set(s for s, tf in valid_combinations)
            symbols = [s for s in symbols if s in symbols_with_valid_tf]
            
            if not args.no_logs:
                if original_count != len(symbols) or unavailable_symbols or inactive_symbols:
                    print(f"Filtrage: {len(symbols)}/{original_count} paires valides sur {args.exchange}")
                    if unavailable_symbols:
                        print(f"  Paires non disponibles: {', '.join(unavailable_symbols)}")
                    if inactive_symbols:
                        print(f"  Paires inactives: {', '.join(inactive_symbols)}")
                    sys.stdout.flush()
                else:
                    print(f"Toutes les paires sont valides ({len(symbols)} paires)")
                    sys.stdout.flush()
                print(f"Combinaisons valides: {len(valid_combinations)} paire(s)/timeframe(s)")
                sys.stdout.flush()
            
            # Fermer l'exchange si la méthode close() existe
            if hasattr(ccxt_exchange, 'close'):
                try:
                    ccxt_exchange.close()
                except Exception:
                    pass  # Ignorer les erreurs de fermeture
            
            if not symbols:
                logger.error(f"Aucune paire valide sur {args.exchange} parmi les symboles configurés")
                sys.exit(1)
            
            if not valid_combinations:
                logger.error(f"Aucune combinaison paire/timeframe valide pour {args.exchange}")
                sys.exit(1)
                
        except Exception as e:
            logger.warning(f"Impossible de vérifier les paires localement: {e}")
            ccxt_available = False  # Fallback vers SSH
    
    if not ccxt_available and cluster_nodes:
        # Essayer de filtrer via SSH sur un worker Linux
        try:
            # Utiliser le premier worker disponible
            worker_node = cluster_nodes[0]
            if not args.no_logs:
                print(f"Filtrage via SSH sur {worker_node}...")
                sys.stdout.flush()
            
            # Créer un script Python à exécuter sur le worker
            import base64
            import json
            
            # Script à exécuter sur le worker
            remote_script = f'''
import sys
import os
sys.path.insert(0, '/opt/cryptocluster' if os.path.exists('/opt/cryptocluster') else '/home/pi/Documents/CryptoCluster')
import ccxt
from config.exchanges_config import get_exchange_config

exchange_id = '{args.exchange}'
symbols_to_check = {json.dumps(symbols)}

try:
    config = get_exchange_config(exchange_id)
    exchange = ccxt.{args.exchange}({{
        'apiKey': config.get('api_key', ''),
        'secret': config.get('api_secret', ''),
        'enableRateLimit': True,
        'options': {{'defaultType': 'spot'}}
    }})
    markets = exchange.load_markets()
    available_symbols = set(markets.keys())
    
    available = [s for s in symbols_to_check if s in available_symbols]
    unavailable = [s for s in symbols_to_check if s not in available_symbols]
    
    print("AVAILABLE:" + json.dumps(available))
    print("UNAVAILABLE:" + json.dumps(unavailable))
    if hasattr(exchange, 'close'):
        try:
            exchange.close()
        except Exception:
            pass
except Exception as e:
    print("ERROR:" + str(e))
    import traceback
    print("TRACEBACK:" + traceback.format_exc())
    sys.exit(1)
'''
            
            # Encoder le script en base64
            script_b64 = base64.b64encode(remote_script.encode('utf-8')).decode('ascii')
            
            # Exécuter via SSH
            cmd = f'ssh -o ConnectTimeout=10 -o StrictHostKeyChecking=no pi@{worker_node} "python3 -c \\"import base64,json;exec(base64.b64decode(\\\'{script_b64}\\\').decode(\\\'utf-8\\\'))\\"" 2>&1'
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                available = []
                unavailable = []
                
                for line in result.stdout.split('\n'):
                    if line.startswith('AVAILABLE:'):
                        available = json.loads(line.replace('AVAILABLE:', ''))
                    elif line.startswith('UNAVAILABLE:'):
                        unavailable = json.loads(line.replace('UNAVAILABLE:', ''))
                
                if available or unavailable:
                    original_count = len(symbols)
                    symbols = available
                    filtered_count = len(symbols)
                    
                    if not args.no_logs:
                        if original_count != filtered_count:
                            print(f"Filtrage: {filtered_count}/{original_count} paires disponibles sur {args.exchange}")
                            if unavailable:
                                print(f"  Paires non disponibles: {', '.join(unavailable)}")
                            sys.stdout.flush()
                        else:
                            print(f"Toutes les paires sont disponibles ({filtered_count} paires)")
                            sys.stdout.flush()
                    
                    if not symbols:
                        logger.error(f"Aucune paire disponible sur {args.exchange} parmi les symboles configurés")
                        sys.exit(1)
            else:
                error_msg = result.stderr.strip() if result.stderr else result.stdout.strip()
                if not error_msg:
                    error_msg = f"Code de retour: {result.returncode}"
                logger.warning(f"Impossible de filtrer via SSH: {error_msg}")
                if not args.no_logs:
                    print(f"Utilisation de toutes les paires configurées ({len(symbols)} paires)")
                    sys.stdout.flush()
                    
        except Exception as e:
            logger.warning(f"Impossible de filtrer via SSH: {e}")
            if not args.no_logs:
                print(f"Utilisation de toutes les paires configurées ({len(symbols)} paires)")
                sys.stdout.flush()
    elif not ccxt_available:
        # Pas de workers disponibles, on continue avec toutes les paires
        if not args.no_logs:
            print(f"Utilisation de toutes les paires configurées ({len(symbols)} paires)")
            sys.stdout.flush()
    
    # Afficher les informations AVANT de démarrer le cluster (pour éviter le blocage)
    if not args.no_logs:
        # Utiliser print pour forcer l'affichage immédiat
        print("\n" + "=" * 80)
        print("RÉCUPÉRATION HISTORIQUE DES BOUGIES (DispyCluster)")
        print("=" * 80)
        print(f"Exchange: {args.exchange}")
        print(f"Symboles: {len(symbols)} symboles")
        if len(symbols) <= 15:
            print(f"  Liste: {', '.join(symbols)}")
        else:
            print(f"  Liste: {', '.join(symbols[:15])} ... (+{len(symbols)-15} autres)")
        print(f"Timeframes: {', '.join(timeframes)}")
        if start_date:
            print(f"Date de début: {start_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print(f"Date de début: il y a 1 an (par défaut)")
        if end_date:
            print(f"Date de fin: {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print(f"Date de fin: maintenant ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
        if start_date:
            duration_days = (end_date or datetime.now()) - start_date
            print(f"Durée totale: {duration_days.days} jours")
        print(f"InfluxDB Historique: {influx_histo_config['host']}:{influx_histo_config['port']}/{influx_histo_config['database']}")
        print(f"Cluster Dispy: {len(cluster_nodes)} workers configurés")
        if args.chunk_days is not None:
            print(f"Chunk size: {args.chunk_days} jour(s) par chunk")
        else:
            print(f"Chunk size: auto (sera calculé après démarrage)")
        print(f"Limit par requête: {args.limit} bougies")
        print("=" * 80 + "\n")
        sys.stdout.flush()  # Forcer le flush pour affichage immédiat
        
        # Aussi logger pour les fichiers de log
        logger.info("=" * 80)
        logger.info("RÉCUPÉRATION HISTORIQUE DES BOUGIES (DispyCluster)")
        logger.info("=" * 80)
        logger.info(f"Exchange: {args.exchange}")
        logger.info(f"Symboles: {len(symbols)} symboles")
        if len(symbols) <= 15:
            logger.info(f"  Liste: {', '.join(symbols)}")
        else:
            logger.info(f"  Liste: {', '.join(symbols[:15])} ... (+{len(symbols)-15} autres)")
        logger.info(f"Timeframes: {', '.join(timeframes)}")
        if start_date:
            logger.info(f"Date de début: {start_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            logger.info(f"Date de début: il y a 1 an (par défaut)")
        if end_date:
            logger.info(f"Date de fin: {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            logger.info(f"Date de fin: maintenant ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
        if start_date:
            duration_days = (end_date or datetime.now()) - start_date
            logger.info(f"Durée totale: {duration_days.days} jours")
        logger.info(f"InfluxDB Historique: {influx_histo_config['host']}:{influx_histo_config['port']}/{influx_histo_config['database']}")
        logger.info(f"Cluster Dispy: {len(cluster_nodes)} workers configurés")
        logger.info(f"Chunk size: {args.chunk_days} jour(s) par chunk")
        logger.info(f"Limit par requête: {args.limit} bougies")
        logger.info("=" * 80)
    
    # Initialiser le client Dispy
    client = DispyExchangeClient(
        cluster_nodes=cluster_nodes,
        workers=[fetch_historical_ohlcv_worker],
        use_remote_scheduler=False
    )
    client_ref['client'] = client
    
    # Stocker no_logs pour l'utiliser après le bloc try
    no_logs = args.no_logs
    
    try:
        # Démarrer le cluster
        if not args.no_logs:
            print("Démarrage du cluster Dispy...")
            sys.stdout.flush()
            logger.info("Démarrage du cluster Dispy...")
        client.start()
        
        # Attendre que les workers se connectent (jusqu'à 30 secondes)
        # Les workers peuvent prendre du temps à se connecter, surtout s'ils redémarrent
        if not args.no_logs:
            print("Attente de la connexion des workers...")
            sys.stdout.flush()
        max_wait = 30  # Maximum 30 secondes d'attente (augmenté pour laisser le temps aux workers)
        wait_interval = 2  # Vérifier toutes les 2 secondes
        waited = 0
        num_workers = 0
        last_num_workers = 0
        
        while waited < max_wait:
            cluster_status = client.get_cluster_status()
            num_workers = cluster_status.get('num_nodes', 0) if cluster_status else 0
            
            # Afficher la progression si le nombre de workers change
            if not args.no_logs and num_workers != last_num_workers:
                print(f"  {num_workers}/{len(cluster_nodes)} workers connectés...")
                sys.stdout.flush()
                last_num_workers = num_workers
            
            # Si on a tous les workers ou qu'on attend depuis 10 secondes avec au moins 1 worker, on continue
            if num_workers >= len(cluster_nodes):
                if not args.no_logs:
                    print(f"  ✓ Tous les workers connectés ({num_workers}/{len(cluster_nodes)})")
                    sys.stdout.flush()
                break
            elif num_workers > 0 and waited >= 10:
                # On a au moins 1 worker et on a attendu 10 secondes, on continue avec ceux qui sont connectés
                if not args.no_logs:
                    print(f"  ⚠ {num_workers}/{len(cluster_nodes)} workers connectés après {waited}s, continuation...")
                    sys.stdout.flush()
                break
            
            time.sleep(wait_interval)
            waited += wait_interval
        
        # Utiliser le nombre de workers connectés, ou le nombre configuré en fallback
        if num_workers == 0:
            num_workers = len(cluster_nodes)
            if not args.no_logs:
                logger.warning(f"Aucun worker connecté après {waited}s, utilisation du nombre configuré ({num_workers})")
                print(f"  ⚠ Aucun worker connecté, utilisation du nombre configuré ({num_workers})")
                sys.stdout.flush()
        
        if not args.no_logs:
            print(f"Cluster démarré avec {num_workers} workers disponibles")
            sys.stdout.flush()
            logger.info(f"Cluster démarré avec {num_workers} workers disponibles")
            if num_workers != len(cluster_nodes):
                logger.warning(f"Attention: {num_workers} workers connectés sur {len(cluster_nodes)} configurés")
                print(f"  ⚠ {num_workers} workers connectés sur {len(cluster_nodes)} configurés")
                print(f"  Vérifie que les services dispy_worker sont démarrés sur tous les nœuds")
                sys.stdout.flush()
        
        # Préparer tous les jobs avec division en chunks si nécessaire
        jobs = []
        
        # Calculer chunk_days optimal si non spécifié : 4 cœurs × nombre de nœuds connectés
        if args.chunk_days is None:
            # Utiliser le nombre réel de workers connectés (déjà récupéré plus haut)
            # Si aucun worker n'est connecté, utiliser le nombre configuré
            num_workers_connected = num_workers if num_workers > 0 else len(cluster_nodes)
            
            # Calculer la durée totale en jours
            if start_date:
                total_days = (end_date or datetime.now()) - start_date
                total_days_float = total_days.total_seconds() / 86400.0
            elif args.days:
                total_days_float = float(args.days)
            else:
                total_days_float = 365.0  # Par défaut 1 an
            
            # Nombre de cœurs par nœud (4 pour Raspberry Pi 2/3) × nombre de nœuds connectés
            cores_per_node = 4
            jobs_per_core = args.jobs_per_core  # Par défaut 1.0
            total_cores = cores_per_node * num_workers_connected
            
            # Calculer chunk_days pour avoir le bon nombre de jobs par cœur
            # Pour Raspberry Pi 2/3, on utilise 1 job/cœur par défaut
            # car les tâches sont I/O-bound (réseau + InfluxDB) mais les Pi sont moins puissants
            # On peut augmenter à 1.0-2.0 pour des machines plus puissantes
            # On veut : (total_days / chunk_days) × symboles × timeframes ≈ total_cores × jobs_per_core
            # Donc : chunk_days ≈ total_days / ((total_cores × jobs_per_core) / (symboles × timeframes))
            if total_cores > 0 and len(symbols) > 0 and len(timeframes) > 0:
                target_jobs = total_cores * jobs_per_core
                chunk_days = total_days_float / (target_jobs / (len(symbols) * len(timeframes)))
                # Limiter entre 0.1 jour (2.4h) et 7 jours max
                chunk_days = max(0.1, min(7.0, chunk_days))
            else:
                chunk_days = 1.0  # Fallback
            
            if not args.no_logs:
                print(f"Chunk size auto-calculé: {chunk_days:.3f} jour(s) (4 cœurs × {num_workers_connected} nœuds = {total_cores} cœurs, {jobs_per_core} jobs/cœur = {int(total_cores * jobs_per_core)} jobs max)")
                sys.stdout.flush()
        else:
            chunk_days = args.chunk_days
        
        # Calculer les chunks de dates si on a une période définie
        if start_date and end_date:
            total_days = (end_date - start_date).days
            if total_days > chunk_days:
                # Diviser en chunks
                chunks = []
                current_start = start_date
                while current_start < end_date:
                    current_end = min(current_start + timedelta(days=chunk_days), end_date)
                    chunks.append((current_start, current_end))
                    current_start = current_end
            else:
                chunks = [(start_date, end_date)]
        elif start_date:
            # Seulement date de début, créer un chunk jusqu'à maintenant
            total_days = (datetime.now() - start_date).days
            if total_days > chunk_days:
                chunks = []
                current_start = start_date
                while current_start < datetime.now():
                    current_end = min(current_start + timedelta(days=chunk_days), datetime.now())
                    chunks.append((current_start, current_end))
                    current_start = current_end
            else:
                chunks = [(start_date, datetime.now())]
        elif args.days:
            # Nombre de jours depuis maintenant
            start_dt = datetime.now() - timedelta(days=args.days)
            if args.days > chunk_days:
                chunks = []
                current_start = start_dt
                while current_start < datetime.now():
                    current_end = min(current_start + timedelta(days=chunk_days), datetime.now())
                    chunks.append((current_start, current_end))
                    current_start = current_end
            else:
                chunks = [(start_dt, datetime.now())]
        else:
            # Pas de dates spécifiques, un seul chunk par défaut
            chunks = [(None, None)]
        
        if not args.no_logs:
            print(f"Période divisée en {len(chunks)} chunks de {chunk_days} jour(s) chacun")
            sys.stdout.flush()
            logger.info(f"Période divisée en {len(chunks)} chunks de {chunk_days} jour(s) chacun")
            if len(chunks) > 1:
                print(f"  Chunks: {len(chunks)} périodes de ~{chunk_days} jour(s)")
                sys.stdout.flush()
                logger.info(f"  Chunks: {len(chunks)} périodes de ~{chunk_days} jour(s)")
        
        # Calculer le nombre max de jobs en parallèle (10 nœuds × 4 cœurs = 40 jobs max)
        # Utiliser le nombre réel de workers connectés (déjà récupéré plus haut)
        # Si aucun worker n'est connecté, utiliser le nombre configuré
        num_workers_connected = num_workers if num_workers > 0 else len(cluster_nodes)
        cores_per_node = 4
        max_parallel_jobs = cores_per_node * num_workers_connected
        
        if not args.no_logs:
            print(f"Limite de jobs en parallèle: {max_parallel_jobs} (4 cœurs × {num_workers_connected} nœuds)")
            sys.stdout.flush()
            logger.info(f"Limite de jobs en parallèle: {max_parallel_jobs} (4 cœurs × {num_workers_connected} nœuds)")
        
        # Créer les jobs groupés par chunk pour soumission par batch
        # Structure: jobs_by_chunk[chunk_index] = [(symbol, timeframe, chunk_start, chunk_end), ...]
        jobs_by_chunk = {}
        chunk_index = 0
        
        if valid_combinations:
            # Utiliser uniquement les combinaisons validées
            for symbol, timeframe in valid_combinations:
                exchange_config = get_exchange_config(args.exchange)
                for chunk_start, chunk_end in chunks:
                    if chunk_index not in jobs_by_chunk:
                        jobs_by_chunk[chunk_index] = []
                    jobs_by_chunk[chunk_index].append((args.exchange, symbol, timeframe, exchange_config, chunk_start, chunk_end))
                    chunk_index += 1
        else:
            # Fallback : créer toutes les combinaisons (si validation non disponible)
            for symbol in symbols:
                for timeframe in timeframes:
                    exchange_config = get_exchange_config(args.exchange)
                    for chunk_start, chunk_end in chunks:
                        if chunk_index not in jobs_by_chunk:
                            jobs_by_chunk[chunk_index] = []
                        jobs_by_chunk[chunk_index].append((args.exchange, symbol, timeframe, exchange_config, chunk_start, chunk_end))
                        chunk_index += 1
        
        # Reorganiser les jobs en batches de max_parallel_jobs
        # Pour éviter de surcharger InfluxDB, on soumet les jobs par batch
        all_jobs_batches = []
        current_batch = []
        
        for chunk_idx, chunk_jobs in jobs_by_chunk.items():
            for job_data in chunk_jobs:
                current_batch.append(job_data)
                # Quand on atteint max_parallel_jobs, créer un nouveau batch
                if len(current_batch) >= max_parallel_jobs:
                    all_jobs_batches.append(current_batch)
                    current_batch = []
        
        # Ajouter le dernier batch s'il n'est pas vide
        if current_batch:
            all_jobs_batches.append(current_batch)
        
        total_jobs = sum(len(batch) for batch in all_jobs_batches)
        
        if not args.no_logs:
            print(f"Préparation de {total_jobs} jobs en {len(all_jobs_batches)} batch(s) de max {max_parallel_jobs} jobs")
            print(f"  Détail: {len(symbols) if not valid_combinations else len(set(s for s, _ in valid_combinations))} symboles × {len(timeframes)} timeframes × {len(chunks)} chunks = {total_jobs} jobs")
            sys.stdout.flush()
            logger.info(f"Préparation de {total_jobs} jobs en {len(all_jobs_batches)} batch(s)")
        
        # Traiter les jobs par batch pour éviter de surcharger InfluxDB
        total_results = []
        
        for batch_idx, job_batch in enumerate(all_jobs_batches):
            if not args.no_logs:
                print(f"\n{'=' * 80}")
                print(f"Batch {batch_idx + 1}/{len(all_jobs_batches)}: {len(job_batch)} jobs")
                print(f"{'=' * 80}")
                sys.stdout.flush()
                logger.info(f"Traitement batch {batch_idx + 1}/{len(all_jobs_batches)}: {len(job_batch)} jobs")
            
            # Soumettre les jobs du batch
            submitted_jobs = []
            for job_data in job_batch:
                if len(job_data) == 6:
                    # Format avec chunks
                    exchange_id, symbol, timeframe, exchange_config, chunk_start, chunk_end = job_data
                    # Utiliser les dates du chunk
                    if chunk_start is None:
                        start_timestamp = int((datetime.now() - timedelta(days=365)).timestamp() * 1000)
                    else:
                        start_timestamp = int(chunk_start.timestamp() * 1000)
                    
                    if chunk_end is None:
                        end_timestamp = int(datetime.now().timestamp() * 1000)
                    else:
                        end_timestamp = int(chunk_end.timestamp() * 1000)
                else:
                    # Format ancien (backward compatibility)
                    exchange_id, symbol, timeframe, exchange_config = job_data
                    # Convertir les dates en timestamps
                    if start_date is None:
                        start_timestamp = int((datetime.now() - timedelta(days=365)).timestamp() * 1000)
                    else:
                        start_timestamp = int(start_date.timestamp() * 1000)
                    
                    if end_date is None:
                        end_timestamp = int(datetime.now().timestamp() * 1000)
                    else:
                        end_timestamp = int(end_date.timestamp() * 1000)
                
                if not args.no_logs:
                    logger.debug(f"Soumission job: {exchange_id}/{symbol}/{timeframe} ({datetime.fromtimestamp(start_timestamp/1000)} -> {datetime.fromtimestamp(end_timestamp/1000)})")
                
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
                    timeout=900  # 15 minutes par job (augmenté pour les gros volumes)
                )
                
                if job is None:
                    if not args.no_logs:
                        logger.error(f"Échec soumission job: {exchange_id}/{symbol}/{timeframe} (job is None)")
                    # Créer un résultat d'erreur
                    submitted_jobs.append((None, exchange_id, symbol, timeframe))
                else:
                    submitted_jobs.append((job, exchange_id, symbol, timeframe))
            
            if not args.no_logs:
                logger.info(f"Batch {batch_idx + 1}: {len(submitted_jobs)} jobs soumis, attente des résultats...")
            
            # Attendre les résultats de ce batch avant de passer au suivant
            batch_results = []
            completed_count = {'value': 0}
            completed_lock = threading.Lock()
            progress_stop = threading.Event()
            batch_start_time = time.time()
            
            # Thread pour afficher la barre de progression du batch
            def show_progress():
                """Affiche une barre de progression sur une seule ligne avec \r"""
                bar_length = 50
                progress_line = "\r"
                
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
                    progress_line = f"\r⏳ Batch {batch_idx + 1}/{len(all_jobs_batches)}: [{bar}] {completed}/{len(submitted_jobs)} ({percent:.1f}%)"
                    sys.stdout.write(progress_line)
                    sys.stdout.flush()
                
                # Effacer la ligne finale
                clear_line = "\r" + " " * max(len(progress_line), 1) + "\r"
                sys.stdout.write(clear_line)
                sys.stdout.flush()
            
            progress_thread = threading.Thread(target=show_progress, daemon=True)
            progress_thread.start()
            client_ref['progress_stop'] = progress_stop
            
            def wait_job(job, exchange_id, symbol, timeframe, result_list, index):
                """Attendre un job dans un thread séparé avec timeout explicite"""
                # Si job est None, erreur de soumission
                if job is None:
                    result_list[index] = {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'error': 'Job submission failed (job is None)',
                        'candles_fetched': 0,
                        'candles_stored': 0
                    }
                    with completed_lock:
                        completed_count['value'] += 1
                    return
                
                job_result = {'done': False, 'result': None, 'error': None}
                job_cancelled = {'value': False}  # Flag pour n'annuler qu'une seule fois
                
                # Référence au cluster pour pouvoir annuler le job si nécessaire
                cluster_ref = client.cluster if hasattr(client, 'cluster') else None
                
                def execute_job():
                    """Exécuter le job dans un thread séparé"""
                    try:
                        if stop_event.is_set():
                            raise KeyboardInterrupt()
                        # Appel job() sans timeout - le timeout est géré via threading
                        # Dans Dispy, job() ne prend pas de paramètre timeout
                        # Logs réduits pour optimiser les performances
                        logger.debug(f"Début job: {exchange_id}/{symbol}/{timeframe}")
                        
                        # Vérifier périodiquement si on doit arrêter (Ctrl+C)
                        # Utiliser le flag job_cancelled pour n'annuler qu'une seule fois
                        import threading as th
                        def check_stop():
                            while not job_result['done'] and not stop_event.is_set():
                                time.sleep(1)
                                if stop_event.is_set() and not job_cancelled['value']:
                                    # Forcer l'arrêt du job via cluster.cancel() (une seule fois)
                                    job_cancelled['value'] = True
                                    try:
                                        if cluster_ref:
                                            # Vérifier que le job est encore dans la liste avant d'essayer de l'annuler
                                            if hasattr(cluster_ref, '_jobs') and job in cluster_ref._jobs:
                                                cluster_ref.cancel(job)
                                                logger.debug(f"Job {exchange_id}/{symbol}/{timeframe} annulé (Ctrl+C)")
                                    except Exception as cancel_err:
                                        # Ignorer les erreurs d'annulation (job peut déjà être terminé)
                                        logger.debug(f"Impossible d'annuler le job (déjà terminé?): {cancel_err}")
                        
                        stop_checker = th.Thread(target=check_stop, daemon=True)
                        stop_checker.start()
                        
                        # Appeler job() sans paramètre - le timeout est géré par thread.join()
                        res = job()
                        
                        # Pas de log "terminé" pour optimiser
                        job_result['result'] = res
                        job_result['done'] = True
                    except KeyboardInterrupt:
                        job_result['error'] = 'Interrupted'
                        job_result['done'] = True
                    except Exception as job_error:
                        error_msg = str(job_error)
                        if not args.no_logs:
                            logger.error(f"Erreur job {exchange_id}/{symbol}/{timeframe}: {error_msg}")
                        else:
                            # En mode no_logs, afficher quand même les erreurs importantes
                            logger.error(f"Erreur {exchange_id}/{symbol}/{timeframe}: {error_msg}")
                        job_result['error'] = f'Job execution error: {error_msg}'
                        job_result['done'] = True
                
                # Exécuter le job dans un thread avec timeout
                import threading
                job_thread = threading.Thread(target=execute_job, daemon=True)
                job_thread.start()
                
                # Vérifier périodiquement le statut du job pour diagnostiquer les blocages
                start_time = time.time()
                check_interval = 60  # Vérifier toutes les 60 secondes (réduit pour optimiser)
                last_check = start_time
                total_timeout = 920  # 15 minutes + marge
                
                # Attendre la fin du thread avec vérifications périodiques
                while job_thread.is_alive() and not job_result['done']:
                    elapsed = time.time() - start_time
                    
                    # Vérifier le timeout total
                    if elapsed >= total_timeout:
                        break
                    
                    # Afficher le statut périodiquement avec plus de détails
                    current_time = time.time()
                    if current_time - last_check >= check_interval:
                        job_info = []
                        try:
                            if hasattr(job, 'status'):
                                job_info.append(f"status={job.status}")
                            if hasattr(job, 'node'):
                                job_info.append(f"node={job.node}")
                            if hasattr(job, 'start_time'):
                                job_info.append(f"start_time={job.start_time}")
                            if hasattr(job, 'end_time'):
                                job_info.append(f"end_time={job.end_time}")
                            if hasattr(job, 'exception') and job.exception:
                                job_info.append(f"exception={job.exception}")
                            if hasattr(job, 'result') and job.result is not None:
                                job_info.append(f"result_exists=True")
                        except Exception as e:
                            job_info.append(f"error_checking={e}")
                        
                        # Logs périodiques réduits (seulement si job prend du temps)
                        # Afficher seulement toutes les 60 secondes pour réduire le bruit
                        if elapsed >= 60:
                            info_str = f"Job {exchange_id}/{symbol}/{timeframe} en cours depuis {elapsed:.0f}s"
                            if job_info:
                                info_str += f" ({', '.join(job_info)})"
                            
                            if not args.no_logs:
                                logger.info(info_str)
                        last_check = current_time  # Mettre à jour last_check
                        
                        # Détecter les jobs bloqués avec status=5 (Done) ou status=6 (Running) mais sans résultat
                        # Status 5 = Done dans Dispy, Status 6 = Running
                        # Si job() reste bloqué, c'est un problème
                        try:
                            job_status = getattr(job, 'status', None)
                            
                            # Gérer les jobs avec status=6 (Running) qui restent bloqués trop longtemps
                            if job_status == 6 and elapsed > 300:  # Status Running mais bloqué depuis plus de 5 minutes
                                if not job_result['done'] and not job_cancelled.get('value', False):
                                    logger.warning(f"Job {exchange_id}/{symbol}/{timeframe} en status Running depuis {elapsed:.0f}s, probablement bloqué")
                                    # Essayer d'annuler le job
                                    job_cancelled['value'] = True
                                    if cluster_ref:
                                        try:
                                            # Vérifier que le job est encore dans la liste avant d'essayer de l'annuler
                                            if hasattr(cluster_ref, '_jobs') and job in cluster_ref._jobs:
                                                cluster_ref.cancel(job)
                                                logger.debug(f"Job {exchange_id}/{symbol}/{timeframe} bloqué (status=6), annulé")
                                            else:
                                                # Job déjà retiré de la liste, forcer la fin
                                                job_result['error'] = f'Job bloqué (status=Running depuis {elapsed:.0f}s)'
                                                job_result['done'] = True
                                        except Exception as cancel_error:
                                            # Ignorer les erreurs d'annulation
                                            logger.debug(f"Impossible d'annuler le job (status=6): {cancel_error}")
                                            # Forcer la fin quand même
                                            job_result['error'] = f'Job bloqué (status=Running depuis {elapsed:.0f}s)'
                                            job_result['done'] = True
                            
                            # Gérer les jobs avec status=5 (Done) mais sans résultat
                            elif job_status == 5 and elapsed > 120:  # Status Done mais bloqué depuis plus de 2 minutes
                                # Le job est marqué comme Done mais reste bloqué
                                # Essayer de récupérer le résultat ou l'exception directement
                                if hasattr(job, 'exception') and job.exception:
                                    logger.warning(f"Job bloqué avec exception: {job.exception}, forçage de la fin")
                                    if not job_result['done']:
                                        job_result['error'] = f'Job exception: {job.exception}'
                                        job_result['done'] = True
                                        break
                                elif hasattr(job, 'result') and job.result is not None:
                                    logger.warning(f"Job bloqué avec résultat disponible, récupération directe...")
                                    if not job_result['done']:
                                        try:
                                            job_result['result'] = job.result
                                            job_result['done'] = True
                                            logger.info(f"Résultat récupéré directement depuis job.result")
                                            break
                                        except Exception as e:
                                            logger.warning(f"Impossible de récupérer job.result: {e}")
                                else:
                                    # Status Done mais pas de résultat ni d'exception = job bloqué
                                    if elapsed > 180 and not job_cancelled.get('value', False):  # Bloqué depuis plus de 3 minutes
                                        # Essayer d'annuler le job via cluster.cancel() (une seule fois)
                                        job_cancelled['value'] = True
                                        if cluster_ref and not job_result['done']:
                                            try:
                                                # Vérifier que le job est encore dans la liste avant d'essayer de l'annuler
                                                if hasattr(cluster_ref, '_jobs') and job in cluster_ref._jobs:
                                                    cluster_ref.cancel(job)
                                                    logger.debug(f"Job {exchange_id}/{symbol}/{timeframe} bloqué depuis {elapsed:.0f}s, annulé")
                                                else:
                                                    # Job déjà retiré, forcer la fin
                                                    job_result['error'] = f'Job bloqué (status=Done mais pas de résultat après {elapsed:.0f}s)'
                                                    job_result['done'] = True
                                            except Exception as cancel_error:
                                                # Ignorer les erreurs d'annulation
                                                logger.debug(f"Impossible d'annuler le job: {cancel_error}")
                                                # Forcer la fin quand même
                                                job_result['error'] = f'Job bloqué (status=Done mais pas de résultat après {elapsed:.0f}s)'
                                                job_result['done'] = True
                                    
                                    if elapsed > 300:  # Bloqué depuis plus de 5 minutes, forcer la fin
                                        if not job_result['done']:
                                            logger.error(f"Job {exchange_id}/{symbol}/{timeframe} bloqué depuis {elapsed:.0f}s, forçage timeout")
                                            job_result['error'] = f'Job bloqué (status=Done mais pas de résultat après {elapsed:.0f}s)'
                                            job_result['done'] = True
                                            break
                        except Exception as e:
                            pass  # Ignorer les erreurs lors de la vérification
                    
                    # Attendre un peu avant de vérifier à nouveau (join avec timeout court)
                    job_thread.join(timeout=5)
                
                if not job_result['done']:
                    # Timeout - le job n'a pas terminé
                    # Vérifier le statut du job si possible
                    job_status = "unknown"
                    job_node = "unknown"
                    if hasattr(job, 'status'):
                        job_status = str(job.status)
                    if hasattr(job, 'node'):
                        job_node = str(job.node)
                    
                    error_msg = f'Job timeout after 15 minutes (job may still be running on worker {job_node}, status: {job_status})'
                    if not args.no_logs:
                        logger.error(f"Timeout job {exchange_id}/{symbol}/{timeframe}: {error_msg}")
                    else:
                        logger.error(f"Timeout {exchange_id}/{symbol}/{timeframe}")
                    
                    result_list[index] = {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'error': error_msg,
                        'candles_fetched': 0,
                        'candles_stored': 0
                    }
                elif job_result['error']:
                    # Erreur lors de l'exécution
                    result_list[index] = {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'error': job_result['error'],
                        'candles_fetched': 0,
                        'candles_stored': 0
                    }
                elif job_result['result'] is None:
                    # Résultat None
                    result_list[index] = {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'error': 'Job returned None (timeout or worker crash)',
                        'candles_fetched': 0,
                        'candles_stored': 0
                    }
                else:
                    # Succès
                    result_list[index] = job_result['result']
                
                # Marquer comme terminé
                with completed_lock:
                    completed_count['value'] += 1
            
            # Créer les threads pour attendre les jobs du batch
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
            
            # Attendre que tous les threads du batch se terminent (avec gestion d'interruption)
            try:
                for thread in threads:
                    thread.join()
            except KeyboardInterrupt:
                # Interruption détectée, arrêter proprement
                stop_event.set()
                if not args.no_logs:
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
            
            # Arrêter la barre de progression du batch
            progress_stop.set()
            progress_thread.join(timeout=1)
            
            # Récupérer les résultats du batch
            for result in result_list:
                if result:
                    batch_results.append(result)
                    total_results.append(result)
            
            batch_duration = time.time() - batch_start_time
            if not args.no_logs:
                print(f"\nBatch {batch_idx + 1} terminé: {len(batch_results)} résultats en {batch_duration:.1f}s")
                sys.stdout.flush()
                logger.info(f"Batch {batch_idx + 1} terminé: {len(batch_results)} résultats en {batch_duration:.1f}s")
        
        # Tous les batches sont terminés
        if not args.no_logs:
            print(f"\n{'=' * 80}")
            print(f"Tous les batches terminés: {len(total_results)} résultats au total")
            print(f"{'=' * 80}\n")
            sys.stdout.flush()
        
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
        # Arrêter le cluster proprement (avec timeout court)
        try:
            if not no_logs:
                logger.info("Arrêt du cluster Dispy...")
            client.stop(timeout=3)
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
    # Compter les erreurs : soit dans 'errors' (liste), soit dans 'error' (string)
    total_errors = sum(len(r.get('errors', [])) for r in total_results) + sum(1 for r in total_results if not r.get('success') and 'error' in r and 'errors' not in r)
    successful = sum(1 for r in total_results if r.get('success'))
    error_count = len(total_results) - successful
    success_rate = (successful / max(len(total_results), 1)) * 100
    
    # Afficher les stats finales dans un tableau (en dehors des logs)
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
    
    # Afficher les erreurs si nécessaire - toujours afficher si erreurs, même en mode no-logs
    if error_count > 0:
        # Afficher dans stdout pour être sûr que c'est visible
        sys.stdout.write("\n")
        sys.stdout.write("=" * 80 + "\n")
        sys.stdout.write("ERREURS DÉTECTÉES:\n")
        sys.stdout.write("=" * 80 + "\n")
        error_displayed = 0
        for result in total_results:
            if not result.get('success'):
                exchange_id = result.get('exchange_id', 'unknown')
                symbol = result.get('symbol', 'unknown')
                timeframe = result.get('timeframe', 'unknown')
                
                if 'errors' in result and result['errors']:
                    for error in result['errors'][:2]:  # Max 2 erreurs par job
                        sys.stdout.write(f"  ✗ {exchange_id}/{symbol}/{timeframe}: {error}\n")
                        error_displayed += 1
                        if error_displayed >= 10:  # Max 10 erreurs affichées
                            break
                elif 'error' in result:
                    sys.stdout.write(f"  ✗ {exchange_id}/{symbol}/{timeframe}: {result['error']}\n")
                    error_displayed += 1
                else:
                    sys.stdout.write(f"  ✗ {exchange_id}/{symbol}/{timeframe}: Erreur inconnue\n")
                    error_displayed += 1
                
                if error_displayed >= 10:
                    break
        
        if error_count > error_displayed:
            sys.stdout.write(f"  ... et {error_count - error_displayed} autres erreurs\n")
        sys.stdout.write("=" * 80 + "\n")
        sys.stdout.flush()
        
        # Aussi dans les logs si pas en mode no-logs
        if not no_logs:
            logger.warning("")
            logger.warning("Erreurs détectées (voir ci-dessus)")
    
    # Aussi dans les logs pour l'historique
    if interrupted:
        log_msg = f"⚠️  Récupération historique interrompue: {len(total_results)} jobs | ✓{successful} ✗{error_count} ({success_rate:.1f}% succès) | {total_stored} bougies stockées"
        if fetch_duration > 0:
            log_msg += f" | Durée: {duration_str}"
    else:
        log_msg = f"✅ Récupération historique terminée: {len(total_results)} jobs | ✓{successful} ✗{error_count} ({success_rate:.1f}% succès) | {total_stored} bougies stockées | Durée: {duration_str}"
    
    logger.info(log_msg)
    
    # Code de sortie : 0 si succès complet, 1 si erreurs ou interruption
    exit_code = 1 if (interrupted or total_errors > 0) else 0
    sys.stdout.flush()
    os._exit(exit_code)


if __name__ == "__main__":
    main()

