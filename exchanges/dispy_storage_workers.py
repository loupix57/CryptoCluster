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

# Imports de base (pas de dépendances au projet)
# Les imports spécifiques au projet seront faits dans les fonctions
# pour éviter que Dispy essaie de les résoudre lors de la sérialisation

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
    
    # Importer tous les modules nécessaires après avoir ajouté le chemin
    import ccxt
    import time
    import redis
    import logging
    from redis import Redis
    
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
    
    # Logs réduits pour améliorer les performances (moins de I/O)
    logger.debug(f"[collect_ticker_worker] Début: {exchange_id}/{symbol}")
    exchange = None
    try:
        # Créer l'exchange CCXT avec timeout optimisé
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config_local(exchange_id, config)
        # Timeout plus court pour éviter les blocages (10 secondes max)
        exchange_config['timeout'] = min(exchange_config.get('timeout', 30000), 10000)
        exchange = exchange_class(exchange_config)
        exchange.load_markets()
        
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
        
        # Connexion à RedisTimeSeries avec timeouts optimisés
        # Gestion des timeouts avec retry et backoff exponentiel
        r = None
        max_redis_retries = 3  # Augmenté à 3 tentatives
        redis_connected = False
        for retry in range(max_redis_retries):
            try:
                r = redis.Redis(
                    host=redis_host, 
                    port=redis_port, 
                    decode_responses=True,
                    socket_connect_timeout=5,  # 5 secondes pour se connecter (augmenté)
                    socket_timeout=8,  # 8 secondes pour les opérations (augmenté)
                    socket_keepalive=True,  # Activer keepalive pour maintenir la connexion
                    socket_keepalive_options={}
                )
                # Tester la connexion avec un timeout court
                r.ping()
                redis_connected = True
                break
            except (redis.ConnectionError, redis.TimeoutError, OSError) as redis_err:
                if retry < max_redis_retries - 1:
                    # Backoff exponentiel : 0.3s, 0.6s, 1.2s
                    wait_time = 0.3 * (2 ** retry)
                    logger.debug(f"[collect_ticker_worker] Tentative connexion Redis {retry+1}/{max_redis_retries}: {redis_err}, attente {wait_time:.1f}s")
                    time.sleep(wait_time)
                else:
                    # Dernière tentative échouée
                    error_msg = f"Timeout connecting to server ({redis_host}:{redis_port})"
                    logger.debug(f"[collect_ticker_worker] {error_msg}")
                    return {
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'error': error_msg,
                        'error_type': 'redis_timeout'
                    }
        
        if not redis_connected or r is None:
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
                
                # Connexion InfluxDB (sur le storage_node, centralisé)
                influx = InfluxDBClient(
                    host=influx_host,
                    port=influx_port,
                    database=influx_database,
                    timeout=5
                )
                
                # Créer la base si elle n'existe pas
                try:
                    influx.create_database(influx_database)
                except Exception:
                    pass  # La base existe déjà
                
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
                
                # Mettre à jour chaque timeframe demandé
                for timeframe in candle_timeframes:
                    try:
                        timeframe_seconds = timeframe_seconds_map.get(timeframe, 60)
                        
                        # Fenêtre de temps pour la dernière période
                        end_time_ms = timestamp_ms
                        start_time_ms = end_time_ms - (timeframe_seconds * 1000)
                        
                        # Récupérer les ticks depuis RedisTimeSeries pour cette période
                        price_data = r.execute_command('TS.RANGE', series_price, start_time_ms, end_time_ms)
                        volume_data = r.execute_command('TS.RANGE', series_volume, start_time_ms, end_time_ms)
                        
                        if not price_data:
                            # Pas assez de données pour créer une bougie
                            continue
                        
                        # Calculer OHLCV
                        prices = [float(price) for _, price in price_data]
                        volumes = [float(vol) for _, vol in volume_data] if volume_data else []
                        
                        if not prices:
                            continue
                        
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
                        
                        # Écrire dans InfluxDB local (upsert automatique par InfluxDB si même timestamp)
                        influx.write_points([candle_point])
                        
                        # Écrire aussi dans InfluxDB historique si configuré
                        if influx_histo_host:
                            try:
                                influx_histo = InfluxDBClient(
                                    host=influx_histo_host,
                                    port=influx_histo_port,
                                    database=influx_histo_database,
                                    timeout=5
                                )
                                # Créer la base si elle n'existe pas
                                try:
                                    influx_histo.create_database(influx_histo_database)
                                except Exception:
                                    pass  # La base existe déjà
                                
                                # Écrire dans l'historique (pas d'upsert, on garde tout)
                                influx_histo.write_points([candle_point])
                                influx_histo.close()
                                logger.debug(f"[collect_ticker_worker] Bougie {timeframe} ecrite dans historique")
                            except Exception as histo_error:
                                # Ne pas faire echouer le processus si l'historique echoue
                                logger.warning(f"[collect_ticker_worker] Erreur ecriture historique: {histo_error}")
                        
                        candles_updated[timeframe] = {
                            'timestamp': candle_timestamp,
                            'open': open_price,
                            'high': high_price,
                            'low': low_price,
                            'close': close_price,
                            'volume': total_volume
                        }
                        
                        logger.debug(f"[collect_ticker_worker] Bougie {timeframe} mise à jour: {close_price}")
                        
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
                    
                    except Exception as candle_error:
                        # Ne pas faire échouer la collecte si le calcul de bougie échoue
                        logger.warning(f"[collect_ticker_worker] Erreur calcul bougie {timeframe} pour {exchange_id}/{symbol}: {candle_error}")
                
                # Fermer la connexion InfluxDB
                try:
                    influx.close()
                except Exception:
                    pass
                    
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
    
    exchange = None
    try:
        # Créer l'exchange
        exchange_class = getattr(ccxt, exchange_id.lower())
        exchange_config = _prepare_config_local(exchange_id, config)
        exchange = exchange_class(exchange_config)
        exchange.load_markets()
        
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

