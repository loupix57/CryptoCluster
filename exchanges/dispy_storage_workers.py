"""
Workers Dispy pour la collecte et stockage distribué
Collecte depuis CCXT → RedisTimeSeries → InfluxDB
"""

# IMPORTANT: Ajouter le répertoire racine du projet au PYTHONPATH AVANT tous les autres imports
# pour que Dispy puisse importer ce module lors de la désérialisation
import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH en premier (pour les nœuds distants)
# Cela doit être fait AVANT toute autre opération pour que Dispy puisse importer le module
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')

# Détecter le répertoire racine du projet (CryptoCluster)
# Ce fichier est dans exchanges/dispy_storage_workers.py
# Le projet racine est donc 2 niveaux au-dessus
try:
    _current_file = os.path.abspath(__file__)
    _project_root = os.path.dirname(os.path.dirname(_current_file))
    
    # Ajouter le répertoire racine au PYTHONPATH s'il n'y est pas déjà
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)
except:
    # Si __file__ n'est pas disponible (par exemple lors de la sérialisation Dispy),
    # utiliser /opt/cryptocluster comme fallback
    _project_root = '/opt/cryptocluster'
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)

# Variable globale pour stocker le chemin du projet (utilisée dans les fonctions worker)
PROJECT_ROOT = _project_root

import logging
import logging.handlers
import time
import hashlib
import json

# Imports conditionnels pour éviter les erreurs si les modules ne sont pas disponibles
# Ces imports seront chargés une fois au niveau du module pour éviter de les recharger à chaque appel
try:
    import ccxt
    CCXT_AVAILABLE = True
except ImportError:
    CCXT_AVAILABLE = False
    ccxt = None

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None

# Cache global pour les connexions Redis (une par host:port)
_redis_connections_cache = {}

# Configurer le logger pour journalctl (syslog)
# Les workers Dispy s'exécutent dans le contexte du processus Python de Dispy
# Leurs logs doivent remonter vers stdout/stderr pour être capturés par journalctl
logger = logging.getLogger('dispy_worker.storage')
logger.setLevel(logging.DEBUG)

# Éviter les handlers dupliqués si le logger existe déjà
if not logger.handlers:
    # Ajouter un handler syslog si disponible (pour journalctl)
    try:
        # Sur Linux, utiliser /dev/log pour journalctl
        syslog_handler = logging.handlers.SysLogHandler(address='/dev/log')
        syslog_handler.setLevel(logging.INFO)
        syslog_formatter = logging.Formatter('dispy_worker[%(process)d]: %(name)s - %(levelname)s - %(message)s')
        syslog_handler.setFormatter(syslog_formatter)
        logger.addHandler(syslog_handler)
    except Exception:
        pass
    
    # Toujours ajouter stdout pour que les logs soient visibles
    # systemd capture stdout/stderr et les envoie dans journalctl
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.storage] - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)




def _prepare_config(exchange_id, config=None):
    """
    Prépare la configuration pour CCXT.
    
    Convertit notre format de configuration vers le format attendu par CCXT.
    Gère aussi les options spécifiques à certains exchanges (passphrase, testnet, etc.)
    
    Cette fonction est copiée ici pour éviter que Dispy essaie d'importer exchanges.dispy_workers
    sur les nœuds distants.
    
    Args:
        exchange_id: Identifiant de l'exchange
        config: Configuration au format de notre système (dictionnaire)
    
    Returns:
        Dictionnaire de configuration pour CCXT
    """
    # Si pas de config fournie, utiliser un dict vide
    if config is None:
        config = {}
    
    # Configuration de base pour CCXT
    ccxt_config = {
        'apiKey': config.get('api_key'),  # Clé API publique
        'secret': config.get('api_secret'),  # Clé API secrète
        'enableRateLimit': True,  # Activer le rate limiting automatique
        'timeout': config.get('timeout', 30000),  # Timeout en millisecondes
        'options': {}  # Options supplémentaires
    }
    
    # Gestion du sandbox/testnet
    # Le sandbox permet de tester sans utiliser de vraies clés API
    if config.get('sandbox', False):
        ccxt_config['sandbox'] = True
    
    # Options spécifiques par exchange
    # Certains exchanges nécessitent un passphrase en plus de la clé API
    if exchange_id == 'coinbasepro':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id in ['okx', 'okex']:
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'kucoin':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bitget':
        ccxt_config['password'] = config.get('passphrase')
    elif exchange_id == 'bybit':
        # Bybit utilise une option spéciale pour le testnet
        if config.get('testnet', False):
            ccxt_config['options']['defaultType'] = 'test'
    
    return ccxt_config


def collect_ticker_worker(exchange_id, symbol, config, redis_host='localhost', redis_port=6379,
                          influx_host='localhost', influx_port=8086, influx_database='crypto',
                          influx_histo_host=None, influx_histo_port=8086, influx_histo_database='crypto_histo',
                          update_candles=True, candle_timeframes=['1m'], **kwargs):
    """
    Collecte un ticker depuis un exchange et le stocke dans RedisTimeSeries.
    Optionnellement, calcule et met à jour les chandelles (bougies) dans InfluxDB local.
    
    Cette fonction est exécutée sur un nœud worker du cluster Dispy.
    Elle collecte les données depuis CCXT et les stocke dans RedisTimeSeries
    qui est généralement sur le Pi 1 (orchestrateur).
    Si update_candles=True, elle calcule aussi les bougies et les écrit dans InfluxDB local.
    
    Args:
        exchange_id: Identifiant de l'exchange (ex: 'binance')
        symbol: Symbole de trading (ex: 'BTC/USDT')
        config: Configuration pour CCXT (dictionnaire)
        redis_host: IP ou hostname du Pi avec RedisTimeSeries (ex: '192.168.1.10')
        redis_port: Port Redis (défaut 6379)
        influx_host: Host InfluxDB (généralement le storage_node, centralisé)
        influx_port: Port InfluxDB (défaut 8086)
        influx_database: Nom de la base de données InfluxDB (défaut 'crypto')
        update_candles: Si True, calcule et met à jour les bougies après avoir écrit le ticker (défaut True)
        candle_timeframes: Liste des timeframes à mettre à jour (défaut ['1m'])
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, timestamp, data, candles_updated
    """
    # Ajouter le répertoire racine du projet au PYTHONPATH si nécessaire
    # (nécessaire car Dispy transfère seulement le code de la fonction)
    import sys
    import os
    
    # Détecter le répertoire racine du projet
    # Quand Dispy transfère le code, __file__ n'est pas disponible
    # On doit chercher dans sys.path ou utiliser des chemins connus
    _project_root = None
    
    # Méthode 1: Chercher dans sys.path un répertoire qui contient exchanges/dispy_storage_workers.py
    for path in sys.path:
        if os.path.exists(os.path.join(path, 'exchanges', 'dispy_storage_workers.py')):
            _project_root = path
            break
    
    # Méthode 2: Utiliser les chemins connus (pour les nœuds distants)
    if _project_root is None:
        known_paths = ['/opt/cryptocluster', '/home/pi/Documents/CryptoCluster']
        for known_path in known_paths:
            if os.path.exists(os.path.join(known_path, 'exchanges', 'dispy_storage_workers.py')):
                _project_root = known_path
                break
    
    # Méthode 3: Utiliser le répertoire courant comme dernier recours
    if _project_root is None:
        _project_root = os.getcwd()
    
    # Ajouter au PYTHONPATH si trouvé et pas déjà présent
    if _project_root and _project_root not in sys.path:
        sys.path.insert(0, _project_root)
    
    # Pour compatibilité avec les nœuds distants (s'assurer que /opt/cryptocluster est toujours présent)
    if '/opt/cryptocluster' not in sys.path and os.path.exists('/opt/cryptocluster'):
        sys.path.insert(0, '/opt/cryptocluster')
    
    # Pour compatibilité avec /home/pi/Documents/CryptoCluster
    home_path = '/home/pi/Documents/CryptoCluster'
    if home_path not in sys.path and os.path.exists(home_path):
        sys.path.insert(0, home_path)
    
    # Importer les modules nécessaires
    # Dispy sérialise les fonctions, donc les variables globales ne sont pas toujours disponibles
    # On importe toujours localement pour être sûr
    try:
        # Essayer d'utiliser le module global si disponible
        if 'ccxt' in sys.modules:
            ccxt = sys.modules['ccxt']
        else:
            import ccxt
    except (ImportError, AttributeError):
        # Si ça échoue, importer normalement
        import ccxt
    
    try:
        if 'redis' in sys.modules:
            redis = sys.modules['redis']
        else:
            import redis
    except (ImportError, AttributeError):
        import redis
    
    import logging
    
    # Créer le logger dans la fonction (nécessaire car Dispy ne transfère pas les variables globales)
    logger = logging.getLogger('dispy_worker.storage')
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.storage] - %(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        logger.setLevel(logging.DEBUG)
    
    # Définir _prepare_config localement pour éviter les imports
    def _prepare_config_local(exchange_id, config=None):
        if config is None:
            config = {}
        ccxt_config = {
            'apiKey': config.get('api_key'),
            'secret': config.get('api_secret'),
            'enableRateLimit': True,
            'timeout': config.get('timeout', 30000),
            'options': {}
        }
        if config.get('sandbox', False):
            ccxt_config['sandbox'] = True
        if exchange_id == 'coinbasepro':
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id in ['okx', 'okex']:
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id == 'kucoin':
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id == 'bitget':
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id == 'bybit':
            if config.get('testnet', False):
                ccxt_config['options']['defaultType'] = 'test'
        return ccxt_config
    
    # Cache local pour les objets exchange (persiste entre les appels dans le même processus worker)
    # Ce cache est créé dans chaque worker pour éviter les problèmes de sérialisation Dispy
    # Pas besoin de lock car Dispy exécute les jobs séquentiellement dans chaque processus worker
    if not hasattr(collect_ticker_worker, '_exchange_cache'):
        collect_ticker_worker._exchange_cache = {}
    
    # Logs réduits pour améliorer les performances (moins de I/O)
    logger.debug(f"[collect_ticker_worker] Début: {exchange_id}/{symbol}")
    exchange = None
    try:
        # Utiliser le cache d'exchange pour éviter de recréer l'objet à chaque appel
        cache_key = f"{exchange_id}:{hash(str(config))}"
        
        if cache_key in collect_ticker_worker._exchange_cache:
            cached = collect_ticker_worker._exchange_cache[cache_key]
            # Vérifier si les markets doivent être rechargés (TTL de 1 heure)
            markets_ttl = 3600
            if time.time() - cached['markets_loaded_at'] < markets_ttl:
                exchange = cached['exchange']
                logger.debug(f"[collect_ticker_worker] Cache hit pour {exchange_id}")
            else:
                # Recharger les markets
                try:
                    cached['exchange'].load_markets()
                    cached['markets_loaded_at'] = time.time()
                    exchange = cached['exchange']
                    logger.debug(f"[collect_ticker_worker] Markets rechargés pour {exchange_id}")
                except Exception as e:
                    logger.warning(f"[collect_ticker_worker] Erreur rechargement markets: {e}")
                    del collect_ticker_worker._exchange_cache[cache_key]
        
        if exchange is None:
            # Créer un nouvel objet exchange
            logger.debug(f"[collect_ticker_worker] Création nouvel exchange {exchange_id}")
            exchange_class = getattr(ccxt, exchange_id.lower())
            exchange_config = _prepare_config_local(exchange_id, config)
            exchange_config['timeout'] = min(exchange_config.get('timeout', 30000), 10000)
            exchange = exchange_class(exchange_config)
            exchange.load_markets()
            
            # Mettre en cache
            collect_ticker_worker._exchange_cache[cache_key] = {
                'exchange': exchange,
                'markets_loaded_at': time.time()
            }
            
            # Limiter la taille du cache (max 10)
            if len(collect_ticker_worker._exchange_cache) > 10:
                oldest_key = min(collect_ticker_worker._exchange_cache.keys(),
                               key=lambda k: collect_ticker_worker._exchange_cache[k]['markets_loaded_at'])
                try:
                    old_exchange = collect_ticker_worker._exchange_cache[oldest_key]['exchange']
                    if hasattr(old_exchange, 'close'):
                        old_exchange.close()
                except:
                    pass
                del collect_ticker_worker._exchange_cache[oldest_key]
        
        # Vérifier que le symbole existe sur l'exchange avant de continuer
        # Cela évite les erreurs "does not have market symbol"
        if symbol not in exchange.markets:
            error_msg = f"{exchange_id} does not have market symbol {symbol}"
            logger.debug(f"[collect_ticker_worker] {error_msg}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': error_msg,
                'error_type': 'invalid_symbol'
            }
        
        # Récupérer le ticker
        ticker = exchange.fetch_ticker(symbol)
        timestamp_ms = int(time.time() * 1000)
        
        # Utiliser le cache de connexions Redis pour éviter de recréer la connexion à chaque appel
        redis_cache_key = f"{redis_host}:{redis_port}"
        
        # Cache local pour les connexions Redis (une par worker)
        if not hasattr(collect_ticker_worker, '_redis_cache'):
            collect_ticker_worker._redis_cache = {}
        
        r = None
        if redis_cache_key in collect_ticker_worker._redis_cache:
            # Réutiliser la connexion existante
            r = collect_ticker_worker._redis_cache[redis_cache_key]
            try:
                # Tester que la connexion est toujours valide
                r.ping()
                logger.debug(f"[collect_ticker_worker] Réutilisation connexion Redis {redis_cache_key}")
            except (redis.ConnectionError, redis.TimeoutError, OSError):
                # Connexion invalide, la supprimer du cache
                logger.debug(f"[collect_ticker_worker] Connexion Redis invalide, recréation...")
                del collect_ticker_worker._redis_cache[redis_cache_key]
                r = None
        
        # Créer une nouvelle connexion si nécessaire
        if r is None:
            max_redis_retries = 2
            redis_connected = False
            for retry in range(max_redis_retries):
                try:
                    r = redis.Redis(
                        host=redis_host, 
                        port=redis_port, 
                        decode_responses=True,
                        socket_connect_timeout=3,
                        socket_timeout=5,
                        socket_keepalive=True,
                        socket_keepalive_options={}
                    )
                    r.ping()
                    redis_connected = True
                    # Mettre en cache
                    collect_ticker_worker._redis_cache[redis_cache_key] = r
                    logger.debug(f"[collect_ticker_worker] Nouvelle connexion Redis créée {redis_cache_key}")
                    break
                except (redis.ConnectionError, redis.TimeoutError, OSError) as redis_err:
                    if retry < max_redis_retries - 1:
                        wait_time = 0.2 * (2 ** retry)
                        logger.debug(f"[collect_ticker_worker] Tentative connexion Redis {retry+1}/{max_redis_retries}: {redis_err}, attente {wait_time:.1f}s")
                        time.sleep(wait_time)
                    else:
                        error_msg = f"Timeout connecting to server ({redis_host}:{redis_port})"
                        logger.debug(f"[collect_ticker_worker] {error_msg}")
                        return {
                            'success': False,
                            'exchange_id': exchange_id,
                            'symbol': symbol,
                            'error': error_msg,
                            'error_type': 'redis_timeout'
                        }
        
        if r is None:
            error_msg = f"Impossible de se connecter à Redis ({redis_host}:{redis_port})"
            logger.debug(f"[collect_ticker_worker] {error_msg}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': error_msg,
                'error_type': 'redis_connection_failed'
            }
        
        # Créer les séries si elles n'existent pas (TS.CREATE)
        # Optimisation: créer les deux séries en une seule commande si possible
        series_price = f"tick:{exchange_id}:{symbol}:price"
        series_volume = f"tick:{exchange_id}:{symbol}:volume"
        
        retention_ms = 3 * 24 * 60 * 60 * 1000  # 3 jours en millisecondes
        
        # Créer les séries (ignorer si elles existent déjà)
        # On ne log pas en debug pour réduire le bruit dans les logs
        try:
            r.execute_command('TS.CREATE', series_price, 'RETENTION', retention_ms)
        except redis.ResponseError as e:
            if "key already exists" not in str(e).lower():
                logger.warning(f"Erreur création série {series_price}: {e}")
        
        try:
            r.execute_command('TS.CREATE', series_volume, 'RETENTION', retention_ms)
        except redis.ResponseError as e:
            if "key already exists" not in str(e).lower():
                logger.warning(f"Erreur création série {series_volume}: {e}")
        
        # Vérifier le dernier ticker enregistré pour éviter les doublons
        # Si un ticker a été enregistré il y a moins de 500ms, on skip pour éviter les doublons
        last_ticker_ts = None
        try:
            # TS.GET retourne [timestamp, value] ou None si la série est vide
            last_ticker_result = r.execute_command('TS.GET', series_price)
            if last_ticker_result:
                last_ticker_ts = int(last_ticker_result[0])
                # Si le dernier ticker a été enregistré il y a moins de 500ms, on skip
                time_diff_ms = timestamp_ms - last_ticker_ts
                if time_diff_ms < 500:
                    logger.debug(f"[collect_ticker_worker] Skip doublon {exchange_id}/{symbol}: dernier ticker il y a {time_diff_ms}ms")
                    return {
                        'success': True,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'timestamp': timestamp_ms,
                        'skipped': True,
                        'reason': f'Dernier ticker il y a {time_diff_ms}ms (< 500ms)',
                        'data': {
                            'price': ticker['last'],
                            'volume': ticker.get('baseVolume', 0),
                            'bid': ticker.get('bid'),
                            'ask': ticker.get('ask')
                        }
                    }
        except redis.ResponseError as e:
            # Si la série n'existe pas encore ou est vide, TS.GET peut échouer
            # C'est normal, on continue
            pass
        except Exception as e:
            # Autre erreur, on log mais on continue quand même
            logger.debug(f"[collect_ticker_worker] Erreur vérification dernier ticker: {e}")
        
        # Stocker dans RedisTimeSeries (TS.MADD pour batch - plus rapide)
        # TS.MADD permet d'ajouter plusieurs points en une seule commande (réduit la latence réseau)
        # IMPORTANT: On écrit d'abord le ticker, puis on calcule les chandelles après
        ticker_written = False
        try:
            # Utiliser TS.MADD pour ajouter price et volume en une seule commande
            # Format: TS.MADD key1 timestamp1 value1 key2 timestamp2 value2 ...
            r.execute_command(
                'TS.MADD',
                series_price, timestamp_ms, ticker['last'],
                series_volume, timestamp_ms, ticker.get('baseVolume', 0)
            )
            # S'assurer que l'écriture est bien commitée (flush)
            # RedisTimeSeries est synchrone, mais on force quand même un ping pour vérifier
            r.ping()
            ticker_written = True
            # Log seulement en debug pour réduire le bruit (collecte continue = beaucoup de logs)
            logger.debug(f"[collect_ticker_worker] ✓ Ticker écrit: {exchange_id}/{symbol}: {ticker['last']}")
            
            # Publier sur Redis Pub/Sub pour les WebSockets et autres subscribers
            # Format du channel: ticker:{exchange_id}:{symbol}
            # Format du message: JSON avec les données du ticker
            try:
                import json
                channel = f"ticker:{exchange_id}:{symbol}"
                message = json.dumps({
                    'type': 'ticker',
                    'exchange': exchange_id,
                    'symbol': symbol,
                    'price': ticker['last'],
                    'volume': ticker.get('baseVolume', 0),
                    'bid': ticker.get('bid'),
                    'ask': ticker.get('ask'),
                    'timestamp': timestamp_ms
                })
                r.publish(channel, message)
            except Exception as pub_error:
                # Ne pas faire échouer la collecte si la publication échoue
                logger.debug(f"[collect_ticker_worker] Erreur publication Pub/Sub: {pub_error}")
        except Exception as redis_error:
            # Fallback sur TS.ADD si TS.MADD échoue (compatibilité avec anciennes versions Redis)
            logger.warning(f"[collect_ticker_worker] TS.MADD échoué, fallback sur TS.ADD: {redis_error}")
            try:
                r.execute_command('TS.ADD', series_price, timestamp_ms, ticker['last'])
                r.execute_command('TS.ADD', series_volume, timestamp_ms, ticker.get('baseVolume', 0))
                # S'assurer que l'écriture est bien commitée
                r.ping()
                ticker_written = True
                logger.debug(f"[collect_ticker_worker] ✓ Ticker écrit (TS.ADD): {exchange_id}/{symbol}: {ticker['last']}")
            except Exception as e:
                logger.error(f"[collect_ticker_worker] Erreur écriture Redis: {e}")
                raise
        
        # Calculer et mettre à jour les chandelles si demandé
        # IMPORTANT: On ne calcule les chandelles QUE si le ticker a été écrit avec succès
        candles_updated = {}
        if update_candles and ticker_written:
            try:
                from influxdb import InfluxDBClient
                
                # Convertir timeframe en secondes
                timeframe_seconds_map = {
                    '1s': 1,
                    '1m': 60,
                    '5m': 300,
                    '15m': 900,
                    '1h': 3600,
                    '4h': 14400,
                    '1d': 86400
                }
                
                # Fonction pour calculer et écrire une chandelle pour un timeframe (exécutée en parallèle)
                def calculate_and_write_candle(timeframe):
                    """Calcule et écrit une chandelle pour un timeframe donné"""
                    try:
                        timeframe_seconds = timeframe_seconds_map.get(timeframe, 60)
                        
                        # Fenêtre de temps pour la dernière période
                        end_time_ms = timestamp_ms
                        start_time_ms = end_time_ms - (timeframe_seconds * 1000)
                        
                        # Récupérer les ticks depuis RedisTimeSeries pour cette période
                        # Utiliser la connexion Redis partagée (thread-safe)
                        price_data = r.execute_command('TS.RANGE', series_price, start_time_ms, end_time_ms)
                        volume_data = r.execute_command('TS.RANGE', series_volume, start_time_ms, end_time_ms)
                        
                        if not price_data:
                            return None
                        
                        # Calculer OHLCV
                        prices = [float(price) for _, price in price_data]
                        volumes = [float(vol) for _, vol in volume_data] if volume_data else []
                        
                        if not prices:
                            return None
                        
                        open_price = prices[0]
                        close_price = prices[-1]
                        high_price = max(prices)
                        low_price = min(prices)
                        total_volume = sum(volumes) if volumes else 0.0
                        
                        # Arrondir le timestamp au début de la période
                        candle_timestamp = (start_time_ms // (timeframe_seconds * 1000)) * (timeframe_seconds * 1000)
                        
                        # Créer le point InfluxDB
                        candle_point = {
                            "measurement": "candles",
                            "tags": {
                                "exchange": exchange_id,
                                "symbol": symbol,
                                "timeframe": timeframe
                            },
                            "fields": {
                                "open": open_price,
                                "high": high_price,
                                "low": low_price,
                                "close": close_price,
                                "volume": total_volume
                            },
                            "time": candle_timestamp * 1000000  # Nanosecondes
                        }
                        
                        # Créer une connexion InfluxDB pour ce thread (une par thread pour éviter les conflits)
                        influx_thread = InfluxDBClient(
                            host=influx_host,
                            port=influx_port,
                            database=influx_database,
                            timeout=5
                        )
                        
                        # Créer la base si elle n'existe pas
                        try:
                            influx_thread.create_database(influx_database)
                        except Exception:
                            pass
                        
                        # Écrire dans InfluxDB local (upsert automatique par InfluxDB si même timestamp)
                        influx_thread.write_points([candle_point])
                        influx_thread.close()
                        
                        # Écrire aussi dans InfluxDB historique si configuré
                        if influx_histo_host:
                            try:
                                influx_histo = InfluxDBClient(
                                    host=influx_histo_host,
                                    port=influx_histo_port,
                                    database=influx_histo_database,
                                    timeout=5
                                )
                                try:
                                    influx_histo.create_database(influx_histo_database)
                                except Exception:
                                    pass
                                
                                influx_histo.write_points([candle_point])
                                influx_histo.close()
                                logger.debug(f"[collect_ticker_worker] Bougie {timeframe} ecrite dans historique")
                            except Exception as histo_error:
                                logger.warning(f"[collect_ticker_worker] Erreur ecriture historique {timeframe}: {histo_error}")
                        
                        # Publier sur Redis Pub/Sub pour les WebSockets
                        try:
                            import json
                            channel = f"candle:{exchange_id}:{symbol}:{timeframe}"
                            candle_ts_ms = candle_point['time'] // 1000000
                            message = json.dumps({
                                'type': 'candle',
                                'exchange': exchange_id,
                                'symbol': symbol,
                                'timeframe': timeframe,
                                'timestamp': candle_ts_ms,
                                'open': open_price,
                                'high': high_price,
                                'low': low_price,
                                'close': close_price,
                                'volume': total_volume
                            })
                            r.publish(channel, message)
                        except Exception as pub_error:
                            logger.debug(f"[collect_ticker_worker] Erreur publication Pub/Sub: {pub_error}")
                        
                        return {
                            'timeframe': timeframe,
                            'timestamp': candle_timestamp,
                            'open': open_price,
                            'high': high_price,
                            'low': low_price,
                            'close': close_price,
                            'volume': total_volume
                        }
                    except Exception as candle_error:
                        logger.warning(f"[collect_ticker_worker] Erreur calcul bougie {timeframe}: {candle_error}")
                        return None
                
                # Exécuter le calcul et l'écriture des chandelles en parallèle avec ThreadPoolExecutor
                from concurrent.futures import ThreadPoolExecutor, as_completed
                
                # Utiliser max_workers pour limiter le nombre de threads (max 1 par timeframe)
                max_workers = min(len(candle_timeframes), 5)  # Max 5 threads pour éviter la surcharge
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    # Soumettre tous les timeframes en parallèle
                    future_to_timeframe = {
                        executor.submit(calculate_and_write_candle, timeframe): timeframe
                        for timeframe in candle_timeframes
                    }
                    
                    # Collecter les résultats au fur et à mesure
                    for future in as_completed(future_to_timeframe):
                        timeframe = future_to_timeframe[future]
                        try:
                            result = future.result()
                            if result:
                                candles_updated[result['timeframe']] = {
                                    'timestamp': result['timestamp'],
                                    'open': result['open'],
                                    'high': result['high'],
                                    'low': result['low'],
                                    'close': result['close'],
                                    'volume': result['volume']
                                }
                                logger.debug(f"[collect_ticker_worker] Bougie {result['timeframe']} mise à jour: {result['close']}")
                        except Exception as e:
                            logger.warning(f"[collect_ticker_worker] Erreur future pour {timeframe}: {e}")
                
                    
            except Exception as candles_error:
                # Ne pas faire échouer la collecte si l'update des bougies échoue
                logger.warning(f"[collect_ticker_worker] Erreur update bougies pour {exchange_id}/{symbol}: {candles_error}")
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timestamp': timestamp_ms,
            'data': {
                'price': ticker['last'],
                'volume': ticker.get('baseVolume', 0),
                'bid': ticker.get('bid'),
                'ask': ticker.get('ask')
            },
            'candles_updated': candles_updated
        }
        
    except ccxt.BadSymbol as e:
        # Symbole invalide ou inexistant sur l'exchange
        error_msg = str(e)
        logger.debug(f"[collect_ticker_worker] Symbole invalide {exchange_id}/{symbol}: {error_msg}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': error_msg,
            'error_type': 'invalid_symbol'
        }
    except (redis.ConnectionError, redis.TimeoutError, OSError) as e:
        # Erreur de connexion Redis
        error_msg = f"Timeout connecting to server ({redis_host}:{redis_port})"
        logger.debug(f"[collect_ticker_worker] Erreur Redis {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': error_msg,
            'error_type': 'redis_timeout'
        }
    except ccxt.NetworkError as e:
        # Erreur réseau (timeout, connexion, etc.)
        error_msg = f"Network error: {str(e)}"
        logger.debug(f"[collect_ticker_worker] Erreur réseau {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': error_msg,
            'error_type': 'network_error'
        }
    except Exception as e:
        # Autre erreur
        error_msg = str(e)
        logger.error(f"[collect_ticker_worker] ERREUR {exchange_id}/{symbol}: {e}", exc_info=True)
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': error_msg,
            'error_type': 'unknown_error'
        }
    finally:
        # Fermer les connexions proprement pour libérer les ressources
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
                logger.debug(f"[collect_ticker_worker] Exchange fermé")
            except Exception as e:
                logger.warning(f"[collect_ticker_worker] Erreur fermeture exchange: {e}")
        # Fermer la connexion Redis si elle existe
        if 'r' in locals():
            try:
                r.close()
            except:
                pass


def collect_trades_worker(exchange_id, symbol, limit, config, redis_host='localhost', redis_port=6379, **kwargs):
    """
    Collecte les trades récents et les stocke dans RedisTimeSeries.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        limit: Nombre de trades à récupérer
        config: Configuration CCXT
        redis_host: IP du Pi avec RedisTimeSeries
        redis_port: Port Redis
    
    Returns:
        Dictionnaire avec success, exchange_id, symbol, trades_count
    """
    # Ajouter /opt/cryptocluster au PYTHONPATH si disponible
    import sys
    if '/opt/cryptocluster' not in sys.path:
        sys.path.insert(0, '/opt/cryptocluster')
    
    # Importer tous les modules nécessaires après avoir ajouté le chemin
    import ccxt
    import time
    import redis
    import logging
    
    # Créer le logger dans la fonction (nécessaire car Dispy ne transfère pas les variables globales)
    logger = logging.getLogger('dispy_worker.storage')
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.storage] - %(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        logger.setLevel(logging.DEBUG)
    
    # Définir _prepare_config localement pour éviter les imports
    def _prepare_config_local(exchange_id, config=None):
        if config is None:
            config = {}
        ccxt_config = {
            'apiKey': config.get('api_key'),
            'secret': config.get('api_secret'),
            'enableRateLimit': True,
            'timeout': config.get('timeout', 30000),
            'options': {}
        }
        if config.get('sandbox', False):
            ccxt_config['sandbox'] = True
        if exchange_id == 'coinbasepro':
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id in ['okx', 'okex']:
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id == 'kucoin':
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id == 'bitget':
            ccxt_config['password'] = config.get('passphrase')
        elif exchange_id == 'bybit':
            if config.get('testnet', False):
                ccxt_config['options']['defaultType'] = 'test'
        return ccxt_config
    
    # Cache local pour les objets exchange (pas besoin de lock car Dispy exécute séquentiellement)
    if not hasattr(collect_trades_worker, '_exchange_cache'):
        collect_trades_worker._exchange_cache = {}
    
    exchange = None
    try:
        # Utiliser le cache d'exchange
        cache_key = f"{exchange_id}:{hash(str(config))}"
        
        if cache_key in collect_trades_worker._exchange_cache:
            cached = collect_trades_worker._exchange_cache[cache_key]
            markets_ttl = 3600
            if time.time() - cached['markets_loaded_at'] < markets_ttl:
                exchange = cached['exchange']
            else:
                try:
                    cached['exchange'].load_markets()
                    cached['markets_loaded_at'] = time.time()
                    exchange = cached['exchange']
                except Exception as e:
                    logger.warning(f"[collect_trades_worker] Erreur rechargement markets: {e}")
                    del collect_trades_worker._exchange_cache[cache_key]
        
        if exchange is None:
            exchange_class = getattr(ccxt, exchange_id.lower())
            exchange_config = _prepare_config_local(exchange_id, config)
            exchange = exchange_class(exchange_config)
            exchange.load_markets()
            
            collect_trades_worker._exchange_cache[cache_key] = {
                'exchange': exchange,
                'markets_loaded_at': time.time()
            }
            
            if len(collect_trades_worker._exchange_cache) > 10:
                oldest_key = min(collect_trades_worker._exchange_cache.keys(),
                               key=lambda k: collect_trades_worker._exchange_cache[k]['markets_loaded_at'])
                try:
                    old_exchange = collect_trades_worker._exchange_cache[oldest_key]['exchange']
                    if hasattr(old_exchange, 'close'):
                        old_exchange.close()
                except:
                    pass
                del collect_trades_worker._exchange_cache[oldest_key]
        
        # Vérifier que le symbole existe sur l'exchange avant de continuer
        # Cela évite les erreurs "does not have market symbol"
        if symbol not in exchange.markets:
            error_msg = f"{exchange_id} does not have market symbol {symbol}"
            logger.debug(f"[collect_trades_worker] {error_msg}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': error_msg,
                'error_type': 'invalid_symbol'
            }
        
        # Récupérer les trades
        trades = exchange.fetch_trades(symbol, limit=limit)
        
        # Connexion RedisTimeSeries avec timeouts pour éviter les blocages
        r = redis.Redis(
            host=redis_host, 
            port=redis_port, 
            decode_responses=True,
            socket_connect_timeout=3,  # 3 secondes pour se connecter
            socket_timeout=5  # 5 secondes pour les opérations
        )
        
        # Séries pour prix et volume des trades
        series_price = f"trade:{exchange_id}:{symbol}:price"
        series_volume = f"trade:{exchange_id}:{symbol}:volume"
        
        retention_ms = 3 * 24 * 60 * 60 * 1000  # 3 jours
        
        try:
            r.execute_command('TS.CREATE', series_price, 'RETENTION', retention_ms)
        except redis.ResponseError as e:
            if "key already exists" not in str(e):
                logger.warning(f"Erreur création série {series_price}: {e}")
        
        try:
            r.execute_command('TS.CREATE', series_volume, 'RETENTION', retention_ms)
        except redis.ResponseError as e:
            if "key already exists" not in str(e):
                logger.warning(f"Erreur création série {series_volume}: {e}")
        
        # Stocker chaque trade (TS.MADD pour batch)
        # TS.MADD prend : key1 timestamp1 value1 key2 timestamp2 value2 ...
        madd_args = []
        for trade in trades:
            timestamp_ms = trade.get('timestamp', int(time.time() * 1000))
            price = trade.get('price', 0)
            amount = trade.get('amount', 0)
            
            madd_args.extend([series_price, timestamp_ms, price])
            madd_args.extend([series_volume, timestamp_ms, amount])
        
        # Écriture batch (TS.MADD)
        if madd_args:
            r.execute_command('TS.MADD', *madd_args)
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'trades_count': len(trades)
        }
        
    except Exception as e:
        error_msg = str(e)
        # Detector les erreurs de symbole invalide de CCXT
        if 'does not have market symbol' in error_msg.lower() or 'invalid symbol' in error_msg.lower():
            logger.debug(f"[collect_trades_worker] Symbole invalide {exchange_id}/{symbol}: {error_msg}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': error_msg,
                'error_type': 'invalid_symbol'
            }
        logger.error(f"Erreur collect_trades_worker {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': error_msg
        }
    finally:
        if exchange and hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass


def _sync_redis_to_influx_worker_impl(exchange_id, symbol, start_time_ms, end_time_ms,
                                      redis_host='localhost', redis_port=6379,
                                      influx_host='localhost', influx_port=8086,
                                      influx_database='crypto'):
    """
    Synchronise les données de RedisTimeSeries vers InfluxDB local.
    
    Cette fonction est exécutée sur un worker, et écrit dans InfluxDB
    qui est local sur le même Pi que le worker.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        start_time_ms: Début de la fenêtre (millisecondes)
        end_time_ms: Fin de la fenêtre (millisecondes)
        redis_host: IP du Pi 1 (RedisTimeSeries)
        redis_port: Port Redis
        influx_host: Host InfluxDB local (généralement 'localhost')
        influx_port: Port InfluxDB
        influx_database: Nom de la base de données
    
    Returns:
        Dictionnaire avec success, points_written
    """
    # Ajouter /opt/cryptocluster au PYTHONPATH si disponible
    import sys
    if '/opt/cryptocluster' not in sys.path:
        sys.path.insert(0, '/opt/cryptocluster')
    
    # Importer tous les modules nécessaires après avoir ajouté le chemin
    import time
    import redis
    import logging
    from redis import Redis
    from influxdb import InfluxDBClient
    
    # Créer le logger dans la fonction (nécessaire car Dispy ne transfère pas les variables globales)
    logger = logging.getLogger('dispy_worker.storage')
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.storage] - %(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        logger.setLevel(logging.DEBUG)
    
    logger.info(f"[sync_redis_to_influx_worker] Début: {exchange_id}/{symbol} - Redis {redis_host}:{redis_port} -> InfluxDB {influx_host}:{influx_port}")
    try:
        # Connexion RedisTimeSeries distant (Pi 1)
        logger.debug(f"[sync_redis_to_influx_worker] Connexion Redis {redis_host}:{redis_port}...")
        r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True, socket_connect_timeout=5, socket_timeout=10)
        logger.debug(f"[sync_redis_to_influx_worker] Redis connecté")
        
        # Connexion InfluxDB local (même Pi que le worker)
        logger.debug(f"[sync_redis_to_influx_worker] Connexion InfluxDB {influx_host}:{influx_port}...")
        influx = InfluxDBClient(host=influx_host, port=influx_port, database=influx_database, timeout=10)
        logger.debug(f"[sync_redis_to_influx_worker] InfluxDB connecté")
        
        # Créer la base si elle n'existe pas
        try:
            logger.debug(f"[sync_redis_to_influx_worker] Création base {influx_database} si nécessaire...")
            influx.create_database(influx_database)
            logger.debug(f"[sync_redis_to_influx_worker] Base créée/vérifiée")
        except Exception as e:
            logger.debug(f"[sync_redis_to_influx_worker] Base existe déjà ou erreur: {e}")
        
        # Récupérer les ticks depuis RedisTimeSeries (TS.RANGE)
        series_price = f"tick:{exchange_id}:{symbol}:price"
        series_volume = f"tick:{exchange_id}:{symbol}:volume"
        
        logger.debug(f"[sync_redis_to_influx_worker] Récupération TS.RANGE {series_price} [{start_time_ms}..{end_time_ms}]...")
        # TS.RANGE retourne une liste de tuples [(timestamp, value), ...]
        price_data = r.execute_command('TS.RANGE', series_price, start_time_ms, end_time_ms)
        logger.debug(f"[sync_redis_to_influx_worker] TS.RANGE price: {len(price_data)} points")
        
        logger.debug(f"[sync_redis_to_influx_worker] Récupération TS.RANGE {series_volume}...")
        volume_data = r.execute_command('TS.RANGE', series_volume, start_time_ms, end_time_ms)
        logger.debug(f"[sync_redis_to_influx_worker] TS.RANGE volume: {len(volume_data)} points")
        
        if not price_data:
            logger.info(f"[sync_redis_to_influx_worker] Aucune donnée à synchroniser pour {exchange_id}/{symbol}")
            return {
                'success': True,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'points_written': 0,
                'message': 'Aucune donnée à synchroniser'
            }
        
        # Préparer les points InfluxDB
        # Créer un dict pour les volumes pour accès rapide
        logger.debug(f"[sync_redis_to_influx_worker] Préparation points InfluxDB...")
        volume_dict = {ts: vol for ts, vol in volume_data} if volume_data else {}
        
        points = []
        for ts, price in price_data:
            # Trouver le volume correspondant
            volume = volume_dict.get(ts, 0)
            
            point = {
                "measurement": "ticks",
                "tags": {
                    "exchange": exchange_id,
                    "symbol": symbol
                },
                "fields": {
                    "price": float(price),
                    "volume": float(volume)
                },
                "time": ts * 1000000  # Convertir en nanosecondes
            }
            points.append(point)
        
        logger.debug(f"[sync_redis_to_influx_worker] {len(points)} points préparés")
        
        # Écrire batch dans InfluxDB local
        if points:
            logger.debug(f"[sync_redis_to_influx_worker] Écriture dans InfluxDB...")
            influx.write_points(points)
            logger.info(f"[sync_redis_to_influx_worker] Succès: {exchange_id}/{symbol} - {len(points)} points écrits")
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'points_written': len(points)
        }
        
    except Exception as e:
        logger.error(f"[sync_redis_to_influx_worker] ERREUR {exchange_id}/{symbol}: {e}", exc_info=True)
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }


# Fonction wrapper autonome pour sync_redis_to_influx_worker
# Cette fonction appelle directement l'implémentation (même fichier, pas d'import nécessaire)
def sync_redis_to_influx_worker(exchange_id, symbol, start_time_ms, end_time_ms,
                                redis_host='localhost', redis_port=6379,
                                influx_host='localhost', influx_port=8086,
                                influx_database='crypto', **kwargs):
    """
    Version autonome: synchronise les données de RedisTimeSeries vers InfluxDB local.
    Ne dépend d'aucune autre fonction du module pour éviter les problèmes de sérialisation Dispy.
    """
    # Ajouter /opt/cryptocluster au PYTHONPATH si disponible
    import sys
    if '/opt/cryptocluster' not in sys.path:
        sys.path.insert(0, '/opt/cryptocluster')

    # Importer tous les modules nécessaires après avoir ajouté le chemin
    import redis
    import logging
    from influxdb import InfluxDBClient

    # Créer le logger dans la fonction (nécessaire car Dispy ne transfère pas les variables globales)
    logger = logging.getLogger('dispy_worker.storage')
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.storage] - %(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        logger.setLevel(logging.DEBUG)

    logger.info(f"[sync_redis_to_influx_worker] Début: {exchange_id}/{symbol} - Redis {redis_host}:{redis_port} -> InfluxDB {influx_host}:{influx_port}")
    try:
        # Connexion RedisTimeSeries distant (Pi 1)
        logger.debug(f"[sync_redis_to_influx_worker] Connexion Redis {redis_host}:{redis_port}...")
        r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True, socket_connect_timeout=5, socket_timeout=10)
        logger.debug(f"[sync_redis_to_influx_worker] Redis connecté")

        # Connexion InfluxDB local (même Pi que le worker)
        logger.debug(f"[sync_redis_to_influx_worker] Connexion InfluxDB {influx_host}:{influx_port}...")
        influx = InfluxDBClient(host=influx_host, port=influx_port, database=influx_database, timeout=10)
        logger.debug(f"[sync_redis_to_influx_worker] InfluxDB connecté")

        # Créer la base si elle n'existe pas
        try:
            logger.debug(f"[sync_redis_to_influx_worker] Création base {influx_database} si nécessaire...")
            influx.create_database(influx_database)
            logger.debug(f"[sync_redis_to_influx_worker] Base créée/vérifiée")
        except Exception as e:
            logger.debug(f"[sync_redis_to_influx_worker] Base existe déjà ou erreur: {e}")

        # Récupérer les ticks depuis RedisTimeSeries (TS.RANGE)
        series_price = f"tick:{exchange_id}:{symbol}:price"
        series_volume = f"tick:{exchange_id}:{symbol}:volume"

        logger.debug(f"[sync_redis_to_influx_worker] Récupération TS.RANGE {series_price} [{start_time_ms}..{end_time_ms}]...")
        price_data = r.execute_command('TS.RANGE', series_price, start_time_ms, end_time_ms)
        logger.debug(f"[sync_redis_to_influx_worker] TS.RANGE price: {len(price_data)} points")

        logger.debug(f"[sync_redis_to_influx_worker] Récupération TS.RANGE {series_volume}...")
        volume_data = r.execute_command('TS.RANGE', series_volume, start_time_ms, end_time_ms)
        logger.debug(f"[sync_redis_to_influx_worker] TS.RANGE volume: {len(volume_data)} points")

        if not price_data:
            logger.info(f"[sync_redis_to_influx_worker] Aucune donnée à synchroniser pour {exchange_id}/{symbol}")
            return {
                'success': True,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'points_written': 0,
                'message': 'Aucune donnée à synchroniser'
            }

        # Préparer les points InfluxDB
        volume_dict = {ts: vol for ts, vol in volume_data} if volume_data else {}
        points = []
        for ts, price in price_data:
            volume = volume_dict.get(ts, 0)
            point = {
                "measurement": "ticks",
                "tags": {
                    "exchange": exchange_id,
                    "symbol": symbol
                },
                "fields": {
                    "price": float(price),
                    "volume": float(volume)
                },
                "time": ts * 1000000
            }
            points.append(point)

        logger.debug(f"[sync_redis_to_influx_worker] {len(points)} points préparés")

        if points:
            logger.debug(f"[sync_redis_to_influx_worker] Écriture dans InfluxDB...")
            influx.write_points(points)
            logger.info(f"[sync_redis_to_influx_worker] Succès: {exchange_id}/{symbol} - {len(points)} points écrits")

        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'points_written': len(points)
        }

    except Exception as e:
        logger.error(f"[sync_redis_to_influx_worker] ERREUR {exchange_id}/{symbol}: {e}", exc_info=True)
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }


def _calculate_candles_worker_impl(exchange_id, symbol, timeframe, 
                                   redis_host='localhost', redis_port=6379,
                                   influx_host='localhost', influx_port=8086,
                                   influx_database='crypto',
                                   influx_histo_host=None, influx_histo_port=8086, influx_histo_database='crypto_histo'):
    """
    Calcule les bougies OHLCV depuis RedisTimeSeries et les stocke dans InfluxDB local.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        timeframe: Timeframe ('1s', '1m', '5m', '1h', '1d')
        redis_host: IP du Pi 1 (RedisTimeSeries)
        redis_port: Port Redis
        influx_host: Host InfluxDB local
        influx_port: Port InfluxDB
        influx_database: Nom de la base de données
    
    Returns:
        Dictionnaire avec success, candles_created
    """
    # Ajouter le répertoire racine du projet au PYTHONPATH si nécessaire
    # (nécessaire car Dispy transfère seulement le code de la fonction)
    import sys
    import os
    
    # Détecter le répertoire racine du projet
    # Quand Dispy transfère le code, __file__ n'est pas disponible
    # On doit chercher dans sys.path ou utiliser des chemins connus
    _project_root = None
    
    # Méthode 1: Chercher dans sys.path un répertoire qui contient exchanges/dispy_storage_workers.py
    for path in sys.path:
        if os.path.exists(os.path.join(path, 'exchanges', 'dispy_storage_workers.py')):
            _project_root = path
            break
    
    # Méthode 2: Utiliser les chemins connus (pour les nœuds distants)
    if _project_root is None:
        known_paths = ['/opt/cryptocluster', '/home/pi/Documents/CryptoCluster']
        for known_path in known_paths:
            if os.path.exists(os.path.join(known_path, 'exchanges', 'dispy_storage_workers.py')):
                _project_root = known_path
                break
    
    # Méthode 3: Utiliser le répertoire courant comme dernier recours
    if _project_root is None:
        _project_root = os.getcwd()
    
    # Ajouter au PYTHONPATH si trouvé et pas déjà présent
    if _project_root and _project_root not in sys.path:
        sys.path.insert(0, _project_root)
    
    # Pour compatibilité avec les nœuds distants (s'assurer que /opt/cryptocluster est toujours présent)
    if '/opt/cryptocluster' not in sys.path and os.path.exists('/opt/cryptocluster'):
        sys.path.insert(0, '/opt/cryptocluster')
    
    # Pour compatibilité avec /home/pi/Documents/CryptoCluster
    home_path = '/home/pi/Documents/CryptoCluster'
    if home_path not in sys.path and os.path.exists(home_path):
        sys.path.insert(0, home_path)
    
    # Importer tous les modules nécessaires après avoir ajouté le chemin
    import time
    import redis
    import logging
    from redis import Redis
    from influxdb import InfluxDBClient
    
    # Créer le logger dans la fonction (nécessaire car Dispy ne transfère pas les variables globales)
    logger = logging.getLogger('dispy_worker.storage')
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.storage] - %(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        logger.setLevel(logging.DEBUG)
    
    try:
        # Convertir timeframe en secondes
        timeframe_seconds = {
            '1s': 1,
            '1m': 60,
            '5m': 300,
            '15m': 900,
            '1h': 3600,
            '4h': 14400,
            '1d': 86400
        }.get(timeframe, 60)
        
        # Connexion RedisTimeSeries distant
        r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
        
        # Connexion InfluxDB local
        influx = InfluxDBClient(host=influx_host, port=influx_port, database=influx_database)
        
        # Fenêtre de temps (dernière période)
        end_time_ms = int(time.time() * 1000)
        start_time_ms = end_time_ms - (timeframe_seconds * 1000)
        
        # Récupérer les ticks depuis RedisTimeSeries (TS.RANGE)
        series_price = f"tick:{exchange_id}:{symbol}:price"
        series_volume = f"tick:{exchange_id}:{symbol}:volume"
        
        # TS.RANGE retourne une liste de tuples [(timestamp, value), ...]
        price_data = r.execute_command('TS.RANGE', series_price, start_time_ms, end_time_ms)
        volume_data = r.execute_command('TS.RANGE', series_volume, start_time_ms, end_time_ms)
        
        if not price_data:
            return {
                'success': True,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'candles_created': 0,
                'message': 'Aucune donnée disponible'
            }
        
        # Calculer OHLCV
        # price_data et volume_data sont des listes de tuples [(timestamp, value), ...]
        prices = [float(price) for _, price in price_data]
        volumes = [float(vol) for _, vol in volume_data] if volume_data else []
        
        if not prices:
            return {
                'success': True,
                'candles_created': 0
            }
        
        open_price = prices[0]
        close_price = prices[-1]
        high_price = max(prices)
        low_price = min(prices)
        total_volume = sum(volumes) if volumes else 0.0
        
        # Arrondir le timestamp au début de la période
        candle_timestamp = (start_time_ms // (timeframe_seconds * 1000)) * (timeframe_seconds * 1000)
        
        # Créer le point InfluxDB
        candle_point = {
            "measurement": "candles",
            "tags": {
                "exchange": exchange_id,
                "symbol": symbol,
                "timeframe": timeframe
            },
            "fields": {
                "open": open_price,
                "high": high_price,
                "low": low_price,
                "close": close_price,
                "volume": total_volume
            },
            "time": candle_timestamp * 1000000  # Nanosecondes
        }
        
        # Écrire dans InfluxDB local
        influx.write_points([candle_point])
        
        # Écrire aussi dans InfluxDB historique si configuré
        if influx_histo_host:
            try:
                influx_histo = InfluxDBClient(
                    host=influx_histo_host,
                    port=influx_histo_port,
                    database=influx_histo_database,
                    timeout=10
                )
                # Créer la base si elle n'existe pas
                try:
                    influx_histo.create_database(influx_histo_database)
                except Exception:
                    pass  # La base existe déjà
                
                # Écrire dans l'historique
                influx_histo.write_points([candle_point])
                influx_histo.close()
            except Exception as histo_error:
                # Ne pas faire echouer le processus si l'historique echoue
                pass
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'candles_created': candles_created,
            'historical': historical
        }
        
    except Exception as e:
        logger.error(f"Erreur calculate_candles_worker {exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }


# Fonction autonome pour calculate_candles_worker
# Version complète sans dépendance à _calculate_candles_worker_impl
# pour éviter les problèmes de sérialisation Dispy
def fetch_historical_ohlcv_worker(exchange_id, symbol, timeframe,
                                  start_timestamp_ms, end_timestamp_ms,
                                  limit_per_request=1000,
                                  influx_histo_host=None, influx_histo_port=8086, influx_histo_database='crypto_histo',
                                  config=None, **kwargs):
    """
    Worker Dispy pour récupérer l'historique OHLCV depuis un exchange et le stocker dans InfluxDB Historique.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        timeframe: Timeframe des bougies (ex: '1m', '5m', '1h')
        start_timestamp_ms: Timestamp de début en millisecondes
        end_timestamp_ms: Timestamp de fin en millisecondes
        limit_per_request: Nombre de bougies par requête (défaut: 1000)
        influx_histo_host: Host InfluxDB Historique
        influx_histo_port: Port InfluxDB Historique
        influx_histo_database: Base de données InfluxDB Historique
        config: Configuration de l'exchange
    
    Returns:
        Dictionnaire avec success, candles_fetched, candles_stored, errors
    """
    # Ajouter le répertoire racine au PYTHONPATH si nécessaire
    import sys
    import os
    import time
    import threading
    import logging
    from datetime import datetime, timedelta
    from influxdb import InfluxDBClient
    
    # Détecter le répertoire racine du projet
    _project_root = None
    for path in sys.path:
        if os.path.exists(os.path.join(path, 'exchanges', 'dispy_storage_workers.py')):
            _project_root = path
            break
    
    if _project_root is None:
        known_paths = ['/opt/cryptocluster', '/home/pi/Documents/CryptoCluster']
        for known_path in known_paths:
            if os.path.exists(os.path.join(known_path, 'exchanges', 'dispy_storage_workers.py')):
                _project_root = known_path
                break
    
    if _project_root is None:
        _project_root = os.getcwd()
    
    if _project_root and _project_root not in sys.path:
        sys.path.insert(0, _project_root)
    
    if '/opt/cryptocluster' not in sys.path and os.path.exists('/opt/cryptocluster'):
        sys.path.insert(0, '/opt/cryptocluster')
    
    home_path = '/home/pi/Documents/CryptoCluster'
    if home_path not in sys.path and os.path.exists(home_path):
        sys.path.insert(0, home_path)
    
    # Importer les modules nécessaires
    import ccxt
    
    # Créer le logger
    worker_logger = logging.getLogger('dispy_worker.historical')
    if not worker_logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.historical] - %(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        worker_logger.addHandler(console_handler)
        worker_logger.setLevel(logging.INFO)
    
    # Définir _prepare_config localement
    def _prepare_config_local(exchange_id, config=None):
        if config is None:
            try:
                from config.exchanges_config import get_exchange_config
                return get_exchange_config(exchange_id)
            except:
                return {}
        return config
    
    # Cache local pour les objets exchange (pas besoin de lock car Dispy exécute séquentiellement)
    if not hasattr(fetch_historical_ohlcv_worker, '_exchange_cache'):
        fetch_historical_ohlcv_worker._exchange_cache = {}
    
    try:
        # Normaliser le timeframe en minuscules (Binance et autres exchanges exigent des minuscules)
        timeframe = timeframe.lower()
        
        # Convertir timeframe en secondes
        timeframe_seconds = {
            '1s': 1,
            '1m': 60,
            '3m': 180,
            '5m': 300,
            '15m': 900,
            '30m': 1800,
            '1h': 3600,
            '2h': 7200,
            '4h': 14400,
            '6h': 21600,
            '8h': 28800,
            '12h': 43200,
            '1d': 86400,
            '3d': 259200,
            '1w': 604800
        }.get(timeframe, 60)
        
        # Utiliser le cache d'exchange
        cache_key = f"{exchange_id}:{hash(str(config))}"
        exchange = None
        
        if cache_key in fetch_historical_ohlcv_worker._exchange_cache:
            cached = fetch_historical_ohlcv_worker._exchange_cache[cache_key]
            markets_ttl = 3600
            if time.time() - cached['markets_loaded_at'] < markets_ttl:
                exchange = cached['exchange']
            else:
                try:
                    cached['exchange'].load_markets()
                    cached['markets_loaded_at'] = time.time()
                    exchange = cached['exchange']
                except Exception as e:
                    worker_logger.warning(f"[fetch_historical_ohlcv_worker] Erreur rechargement markets: {e}")
                    del fetch_historical_ohlcv_worker._exchange_cache[cache_key]
        
        if exchange is None:
            exchange_class = getattr(ccxt, exchange_id.lower())
            exchange_config_dict = _prepare_config_local(exchange_id, config)
            # Préparer la config pour CCXT
            ccxt_config = {
                'apiKey': exchange_config_dict.get('api_key'),
                'secret': exchange_config_dict.get('api_secret'),
                'enableRateLimit': True,
                'timeout': exchange_config_dict.get('timeout', 30000),
                'options': {}
            }
            if exchange_config_dict.get('sandbox', False):
                ccxt_config['sandbox'] = True
            exchange = exchange_class(ccxt_config)
            exchange.load_markets()
            
            fetch_historical_ohlcv_worker._exchange_cache[cache_key] = {
                'exchange': exchange,
                'markets_loaded_at': time.time()
            }
            
            if len(fetch_historical_ohlcv_worker._exchange_cache) > 10:
                oldest_key = min(fetch_historical_ohlcv_worker._exchange_cache.keys(),
                               key=lambda k: fetch_historical_ohlcv_worker._exchange_cache[k]['markets_loaded_at'])
                try:
                    old_exchange = fetch_historical_ohlcv_worker._exchange_cache[oldest_key]['exchange']
                    if hasattr(old_exchange, 'close'):
                        old_exchange.close()
                except:
                    pass
                del fetch_historical_ohlcv_worker._exchange_cache[oldest_key]
        
        # Vérifier que le symbole existe
        if symbol not in exchange.markets:
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'timeframe': timeframe,
                'error': f"Symbol {symbol} not found on {exchange_id}",
                'candles_fetched': 0,
                'candles_stored': 0
            }
        
        # Connexion InfluxDB Historique avec timeout plus long et retry
        # Le timeout est augmenté à 60 secondes pour gérer les connexions lentes
        influx_histo = None
        max_retries = 3
        retry_delay = 5
        
        for attempt in range(max_retries):
            try:
                influx_histo = InfluxDBClient(
                    host=influx_histo_host,
                    port=influx_histo_port,
                    database=influx_histo_database,
                    timeout=60  # Timeout augmenté à 60 secondes
                )
                
                # Tester la connexion en essayant de créer la base
                # Si la connexion échoue, cela lèvera une exception
                try:
                    influx_histo.create_database(influx_histo_database)
                except Exception:
                    pass  # La base existe déjà, c'est normal
                
                # Test de connexion : ping InfluxDB avec timeout explicite
                # Utiliser un thread avec timeout pour éviter que ping() reste bloqué
                ping_success = False
                ping_error = None
                
                def do_ping():
                    nonlocal ping_success, ping_error
                    try:
                        influx_histo.ping()
                        ping_success = True
                    except Exception as e:
                        ping_error = e
                
                ping_thread = threading.Thread(target=do_ping, daemon=True)
                ping_thread.start()
                ping_thread.join(timeout=30)  # Timeout de 30 secondes pour le ping
                
                if ping_thread.is_alive():
                    # Le ping n'a pas terminé dans les 30 secondes
                    raise Exception("Timeout lors du ping InfluxDB (30s)")
                elif not ping_success:
                    # Le ping a échoué
                    raise Exception(f"Ping InfluxDB échoué: {ping_error}")
                
                worker_logger.info(f"Connexion InfluxDB Historique réussie: {influx_histo_host}:{influx_histo_port}/{influx_histo_database}")
                break
                
            except Exception as conn_error:
                if attempt < max_retries - 1:
                    worker_logger.warning(f"Tentative de connexion InfluxDB échouée (tentative {attempt + 1}/{max_retries}): {conn_error}. Nouvelle tentative dans {retry_delay}s...")
                    time.sleep(retry_delay)
                else:
                    # Dernière tentative échouée
                    error_msg = f"Impossible de se connecter à InfluxDB Historique {influx_histo_host}:{influx_histo_port} après {max_retries} tentatives: {conn_error}"
                    worker_logger.error(error_msg)
                    return {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'error': error_msg,
                        'candles_fetched': 0,
                        'candles_stored': 0
                    }
        
        if influx_histo is None:
            error_msg = f"Impossible de créer la connexion InfluxDB Historique {influx_histo_host}:{influx_histo_port}"
            worker_logger.error(error_msg)
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'timeframe': timeframe,
                'error': error_msg,
                'candles_fetched': 0,
                'candles_stored': 0
            }
        
        candles_fetched = 0
        candles_stored = 0
        errors = []
        current_timestamp = start_timestamp_ms
        
        # Optimisation : augmenter la limite pour les timeframes longs (Binance supporte jusqu'à 5000)
        optimized_limit = limit_per_request
        if timeframe_seconds >= 3600:  # 1h ou plus
            optimized_limit = min(5000, limit_per_request * 2)
        elif timeframe_seconds >= 300:  # 5m ou plus
            optimized_limit = min(2000, limit_per_request)
        
        increment_ms = timeframe_seconds * 1000 * optimized_limit
        
        total_duration_seconds = (end_timestamp_ms - start_timestamp_ms) / 1000
        estimated_candles = int(total_duration_seconds / timeframe_seconds)
        estimated_requests = max(1, estimated_candles // optimized_limit)
        
        worker_logger.info(f"Récupération historique {exchange_id}/{symbol}/{timeframe} depuis {datetime.fromtimestamp(start_timestamp_ms/1000)} jusqu'à {datetime.fromtimestamp(end_timestamp_ms/1000)} (~{estimated_candles} bougies, ~{estimated_requests} requêtes)")
        
        request_count = 0
        while current_timestamp < end_timestamp_ms:
            try:
                # Récupérer un batch de bougies avec limite optimisée
                ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=current_timestamp, limit=optimized_limit)
                request_count += 1
                
                if not ohlcv:
                    worker_logger.info(f"Aucune donnée pour {exchange_id}/{symbol}/{timeframe} à partir de {datetime.fromtimestamp(current_timestamp/1000)}")
                    break
                
                # Convertir en points InfluxDB
                candle_points = []
                for candle in ohlcv:
                    timestamp_ms, open_price, high_price, low_price, close_price, volume = candle
                    
                    # Vérifier que la bougie est dans la plage demandée
                    if timestamp_ms > end_timestamp_ms:
                        break
                    
                    candle_point = {
                        "measurement": "candles",
                        "tags": {
                            "exchange": exchange_id,
                            "symbol": symbol,
                            "timeframe": timeframe
                        },
                        "fields": {
                            "open": float(open_price),
                            "high": float(high_price),
                            "low": float(low_price),
                            "close": float(close_price),
                            "volume": float(volume)
                        },
                        "time": timestamp_ms * 1000000  # Convertir en nanosecondes
                    }
                    candle_points.append(candle_point)
                
                # Enregistrer dans InfluxDB Historique par batch (batch plus grand pour optimiser)
                if candle_points:
                    # Batch plus grand pour InfluxDB (5000 au lieu de 1000)
                    batch_size = 5000
                    for i in range(0, len(candle_points), batch_size):
                        batch = candle_points[i:i + batch_size]
                        # Retry pour les erreurs de connexion/timeout
                        write_success = False
                        write_retries = 3
                        for write_attempt in range(write_retries):
                            try:
                                influx_histo.write_points(batch)
                                candles_stored += len(batch)
                                write_success = True
                                break
                            except Exception as e:
                                if write_attempt < write_retries - 1:
                                    # Retry avec délai progressif
                                    retry_delay = (write_attempt + 1) * 2
                                    worker_logger.warning(f"Erreur écriture InfluxDB (tentative {write_attempt + 1}/{write_retries}): {e}. Nouvelle tentative dans {retry_delay}s...")
                                    time.sleep(retry_delay)
                                else:
                                    # Dernière tentative échouée
                                    error_msg = f"Erreur écriture InfluxDB après {write_retries} tentatives: {e}"
                                    worker_logger.error(error_msg)
                                    errors.append(error_msg)
                        
                        if not write_success:
                            # Si l'écriture a échoué après tous les retries, on continue quand même
                            # pour ne pas bloquer la récupération des autres bougies
                            worker_logger.warning(f"Impossible d'écrire le batch {i//batch_size + 1}, continuation...")
                    
                    candles_fetched += len(candle_points)
                    
                    # Log progression tous les 10 requêtes
                    if request_count % 10 == 0:
                        progress_pct = ((current_timestamp - start_timestamp_ms) / (end_timestamp_ms - start_timestamp_ms)) * 100
                        worker_logger.info(f"Progression {exchange_id}/{symbol}/{timeframe}: {progress_pct:.1f}% ({candles_fetched} bougies récupérées, {candles_stored} stockées)")
                    
                    # Mettre à jour le timestamp pour la prochaine requête
                    last_timestamp = candle_points[-1]['time'] / 1000000
                    current_timestamp = int((last_timestamp * 1000) + (timeframe_seconds * 1000))
                else:
                    # Aucune bougie dans cette plage, avancer
                    current_timestamp += increment_ms
                
                # Délai réduit pour respecter les limites de rate (0.05s au lieu de 0.1s)
                # CCXT gère déjà le rate limiting automatiquement
                time.sleep(0.05)
                
            except ccxt.RateLimitExceeded:
                worker_logger.warning(f"Rate limit atteint pour {exchange_id}/{symbol}/{timeframe}, attente...")
                time.sleep(5)
            except Exception as e:
                error_msg = f"Exception lors de la récupération: {e}"
                worker_logger.error(error_msg)
                errors.append(error_msg)
                current_timestamp += increment_ms
                time.sleep(2)
        
        # Fermer les connexions
        try:
            exchange.close()
        except:
            pass
        influx_histo.close()
        
        return {
            'success': len(errors) == 0,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'candles_fetched': candles_fetched,
            'candles_stored': candles_stored,
            'errors': errors
        }
        
    except Exception as e:
        worker_logger.error(f"Erreur dans fetch_historical_ohlcv_worker: {e}", exc_info=True)
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'error': str(e),
            'candles_fetched': 0,
            'candles_stored': 0
        }


def calculate_candles_worker(exchange_id, symbol, timeframe, 
                             redis_host='localhost', redis_port=6379,
                             influx_host='localhost', influx_port=8086,
                             influx_database='crypto',
                             influx_histo_host=None, influx_histo_port=8086, influx_histo_database='crypto_histo',
                             historical=False, **kwargs):
    """
    Calcule les bougies OHLCV depuis RedisTimeSeries et les stocke dans InfluxDB local.
    
    Version autonome complète pour éviter les problèmes de sérialisation Dispy.
    Ne dépend d'aucune autre fonction du module.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        timeframe: Timeframe ('1s', '1m', '5m', '1h', '1d')
        redis_host: IP du Pi 1 (RedisTimeSeries)
        historical: Si True, calcule toutes les bougies historiques depuis le début.
                    Si False (défaut), calcule seulement la dernière bougie.
        redis_port: Port Redis
        influx_host: Host InfluxDB local
        influx_port: Port InfluxDB
        influx_database: Nom de la base de données
    
    Returns:
        Dictionnaire avec success, candles_created
    """
    # Ajouter le répertoire racine du projet au PYTHONPATH si nécessaire
    import sys
    import os
    
    # Détecter le répertoire racine du projet
    _project_root = None
    
    # Méthode 1: Chercher dans sys.path
    for path in sys.path:
        if os.path.exists(os.path.join(path, 'exchanges', 'dispy_storage_workers.py')):
            _project_root = path
            break
    
    # Méthode 2: Utiliser les chemins connus
    if _project_root is None:
        known_paths = ['/opt/cryptocluster', '/home/pi/Documents/CryptoCluster']
        for known_path in known_paths:
            if os.path.exists(os.path.join(known_path, 'exchanges', 'dispy_storage_workers.py')):
                _project_root = known_path
                break
    
    # Méthode 3: Utiliser le répertoire courant
    if _project_root is None:
        _project_root = os.getcwd()
    
    # Ajouter au PYTHONPATH
    if _project_root and _project_root not in sys.path:
        sys.path.insert(0, _project_root)
    
    if '/opt/cryptocluster' not in sys.path and os.path.exists('/opt/cryptocluster'):
        sys.path.insert(0, '/opt/cryptocluster')
    
    home_path = '/home/pi/Documents/CryptoCluster'
    if home_path not in sys.path and os.path.exists(home_path):
        sys.path.insert(0, home_path)
    
    # Importer tous les modules nécessaires
    import time
    import redis
    import logging
    from redis import Redis
    from influxdb import InfluxDBClient
    
    # Créer le logger
    logger = logging.getLogger('dispy_worker.storage')
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.storage] - %(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        logger.setLevel(logging.DEBUG)
    
    try:
        # Convertir timeframe en secondes
        timeframe_seconds = {
            '1s': 1,
            '1m': 60,
            '5m': 300,
            '15m': 900,
            '1h': 3600,
            '4h': 14400,
            '1d': 86400
        }.get(timeframe, 60)
        
        # Connexion RedisTimeSeries distant avec timeouts pour éviter les blocages
        r = redis.Redis(
            host=redis_host, 
            port=redis_port, 
            decode_responses=True,
            socket_connect_timeout=3,  # 3 secondes pour se connecter
            socket_timeout=5  # 5 secondes pour les opérations
        )
        
        # Connexion InfluxDB local avec timeout
        influx = InfluxDBClient(
            host=influx_host, 
            port=influx_port, 
            database=influx_database,
            timeout=5  # 5 secondes timeout
        )
        
        # Récupérer les ticks depuis RedisTimeSeries (TS.RANGE)
        # Utiliser un pipeline Redis pour exécuter les 2 requêtes en parallèle (plus rapide)
        series_price = f"tick:{exchange_id}:{symbol}:price"
        series_volume = f"tick:{exchange_id}:{symbol}:volume"
        
        if historical:
            # Mode historique : récupérer TOUS les ticks depuis le début
            logger.info(f"[calculate_candles_worker] Mode historique: récupération de tous les ticks pour {exchange_id}/{symbol}/{timeframe}")
            pipe = r.pipeline()
            pipe.execute_command('TS.RANGE', series_price, '-', '+')
            pipe.execute_command('TS.RANGE', series_volume, '-', '+')
            results = pipe.execute()
            
            price_data = results[0] if results[0] else []
            volume_data = results[1] if len(results) > 1 and results[1] else []
            
            if not price_data:
                try:
                    r.close()
                except:
                    pass
                try:
                    influx.close()
                except:
                    pass
                logger.warning(f"Aucune donnée RedisTimeSeries pour {exchange_id}/{symbol}")
                return {
                    'success': True,
                    'exchange_id': exchange_id,
                    'symbol': symbol,
                    'candles_created': 0,
                    'message': 'Aucune donnée disponible'
                }
            
            # Grouper les ticks par période et calculer les bougies
            logger.info(f"[calculate_candles_worker] {len(price_data)} ticks récupérés, calcul de toutes les bougies {timeframe}...")
            
            # Créer un dictionnaire pour grouper par période
            candles_dict = {}
            
            for i, (ts, price) in enumerate(price_data):
                # Arrondir le timestamp au début de la période
                candle_ts = (int(ts) // (timeframe_seconds * 1000)) * (timeframe_seconds * 1000)
                
                if candle_ts not in candles_dict:
                    candles_dict[candle_ts] = {
                        'prices': [],
                        'volumes': []
                    }
                
                candles_dict[candle_ts]['prices'].append(float(price))
                
                # Trouver le volume correspondant (même timestamp ou le plus proche)
                if volume_data:
                    # Chercher le volume avec le même timestamp ou le plus proche
                    vol_value = 0.0
                    for vol_ts, vol in volume_data:
                        if int(vol_ts) == int(ts):
                            vol_value = float(vol)
                            break
                        elif int(vol_ts) > int(ts):
                            break
                    candles_dict[candle_ts]['volumes'].append(vol_value)
            
            # Calculer OHLCV pour chaque période
            candle_points = []
            for candle_ts in sorted(candles_dict.keys()):
                period_data = candles_dict[candle_ts]
                prices = period_data['prices']
                volumes = period_data['volumes']
                
                if not prices:
                    continue
                
                open_price = prices[0]
                close_price = prices[-1]
                high_price = max(prices)
                low_price = min(prices)
                total_volume = sum(volumes) if volumes else 0.0
                
                candle_point = {
                    "measurement": "candles",
                    "tags": {
                        "exchange": exchange_id,
                        "symbol": symbol,
                        "timeframe": timeframe
                    },
                    "fields": {
                        "open": open_price,
                        "high": high_price,
                        "low": low_price,
                        "close": close_price,
                        "volume": total_volume
                    },
                    "time": candle_ts * 1000000  # Nanosecondes
                }
                candle_points.append(candle_point)
            
            # Écrire toutes les bougies en batch (plus efficace)
            if candle_points:
                # Écrire par batch de 1000 pour éviter de surcharger InfluxDB
                batch_size = 1000
                for i in range(0, len(candle_points), batch_size):
                    batch = candle_points[i:i + batch_size]
                    influx.write_points(batch)
                    
                    # Écrire aussi dans InfluxDB historique si configuré
                    if influx_histo_host:
                        try:
                            influx_histo = InfluxDBClient(
                                host=influx_histo_host,
                                port=influx_histo_port,
                                database=influx_histo_database,
                                timeout=10
                            )
                            # Créer la base si elle n'existe pas
                            try:
                                influx_histo.create_database(influx_histo_database)
                            except Exception:
                                pass  # La base existe déjà
                            
                            # Écrire le batch dans l'historique
                            influx_histo.write_points(batch)
                            influx_histo.close()
                            logger.debug(f"[calculate_candles_worker] {len(batch)} bougies ecrites dans historique")
                        except Exception as histo_error:
                            # Ne pas faire echouer le processus si l'historique echoue
                            logger.warning(f"[calculate_candles_worker] Erreur ecriture historique: {histo_error}")
                    
                    # Publier chaque bougie sur Redis Pub/Sub pour les WebSockets
                    try:
                        import json
                        channel = f"candle:{exchange_id}:{symbol}:{timeframe}"
                        for candle_point in batch:
                            # Convertir le timestamp de nanosecondes à millisecondes
                            candle_ts_ms = candle_point['time'] // 1000000
                            message = json.dumps({
                                'type': 'candle',
                                'exchange': exchange_id,
                                'symbol': symbol,
                                'timeframe': timeframe,
                                'timestamp': candle_ts_ms,
                                'open': candle_point['fields']['open'],
                                'high': candle_point['fields']['high'],
                                'low': candle_point['fields']['low'],
                                'close': candle_point['fields']['close'],
                                'volume': candle_point['fields'].get('volume', 0.0)
                            })
                            r.publish(channel, message)
                    except Exception as pub_error:
                        # Ne pas faire échouer le calcul si la publication échoue
                        logger.debug(f"[calculate_candles_worker] Erreur publication Pub/Sub: {pub_error}")
                
                logger.info(f"[calculate_candles_worker] {len(candle_points)} bougies {timeframe} créées pour {exchange_id}/{symbol}")
                
                candles_created = len(candle_points)
            else:
                candles_created = 0
        else:
            # Mode normal : seulement la dernière période
            end_time_ms = int(time.time() * 1000)
            start_time_ms = end_time_ms - (timeframe_seconds * 1000)
            
            # Pipeline pour exécuter les 2 requêtes en une seule fois (réduit la latence réseau)
            pipe = r.pipeline()
            pipe.execute_command('TS.RANGE', series_price, start_time_ms, end_time_ms)
            pipe.execute_command('TS.RANGE', series_volume, start_time_ms, end_time_ms)
            results = pipe.execute()
            
            # TS.RANGE retourne une liste de tuples [(timestamp, value), ...]
            price_data = results[0] if results[0] else []
            volume_data = results[1] if len(results) > 1 and results[1] else []
            
            if not price_data:
                # Fermer les connexions avant de retourner
                try:
                    r.close()
                except:
                    pass
                try:
                    influx.close()
                except:
                    pass
                logger.warning(f"Aucune donnée RedisTimeSeries pour {exchange_id}/{symbol} (série: tick:{exchange_id}:{symbol}:price)")
                return {
                    'success': True,
                    'exchange_id': exchange_id,
                    'symbol': symbol,
                    'candles_created': 0,
                    'message': 'Aucune donnée disponible'
                }
            
            # Calculer OHLCV
            prices = [float(price) for _, price in price_data]
            volumes = [float(vol) for _, vol in volume_data] if volume_data else []
            
            if not prices:
                # Fermer les connexions avant de retourner
                try:
                    r.close()
                except:
                    pass
                try:
                    influx.close()
                except:
                    pass
                return {
                    'success': True,
                    'candles_created': 0
                }
            
            open_price = prices[0]
            close_price = prices[-1]
            high_price = max(prices)
            low_price = min(prices)
            total_volume = sum(volumes) if volumes else 0.0
            
            # Arrondir le timestamp au début de la période
            candle_timestamp = (start_time_ms // (timeframe_seconds * 1000)) * (timeframe_seconds * 1000)
            
            # Créer le point InfluxDB
            candle_point = {
                "measurement": "candles",
                "tags": {
                    "exchange": exchange_id,
                    "symbol": symbol,
                    "timeframe": timeframe
                },
                "fields": {
                    "open": open_price,
                    "high": high_price,
                    "low": low_price,
                    "close": close_price,
                    "volume": total_volume
                },
                "time": candle_timestamp * 1000000  # Nanosecondes
            }
            
            # Écrire dans InfluxDB local
            influx.write_points([candle_point])
            
            # Publier sur Redis Pub/Sub pour les WebSockets
            try:
                import json
                channel = f"candle:{exchange_id}:{symbol}:{timeframe}"
                # Convertir le timestamp de nanosecondes à millisecondes
                candle_ts_ms = candle_point['time'] // 1000000
                message = json.dumps({
                    'type': 'candle',
                    'exchange': exchange_id,
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'timestamp': candle_ts_ms,
                    'open': candle_point['fields']['open'],
                    'high': candle_point['fields']['high'],
                    'low': candle_point['fields']['low'],
                    'close': candle_point['fields']['close'],
                    'volume': candle_point['fields'].get('volume', 0.0)
                })
                r.publish(channel, message)
            except Exception as pub_error:
                # Ne pas faire échouer le calcul si la publication échoue
                logger.debug(f"[calculate_candles_worker] Erreur publication Pub/Sub: {pub_error}")
            
            candles_created = 1
        
        # Fermer les connexions proprement pour libérer les ressources
        try:
            r.close()
        except:
            pass
        try:
            influx.close()
        except:
            pass
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'candles_created': candles_created,
            'historical': historical
        }
        
    except Exception as e:
        logger.error(f"Erreur calculate_candles_worker {exchange_id}/{symbol}: {e}", exc_info=True)
        # Fermer les connexions même en cas d'erreur
        try:
            if 'r' in locals():
                r.close()
        except:
            pass
        try:
            if 'influx' in locals():
                influx.close()
        except:
            pass
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }

