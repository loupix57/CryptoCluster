"""
Orchestrateur pour la collecte et stockage distribué avec Dispy
Simplifié pour 1 seul nœud de stockage (node6.lan)
"""

import logging
import time
from exchanges.orchestration.dispy_client import DispyExchangeClient
# Importer directement depuis dispy_storage_workers pour éviter les problèmes d'import
from exchanges.dispy_storage_workers import (
    collect_ticker_worker,
    collect_trades_worker,
    sync_redis_to_influx_worker,
    calculate_candles_worker
)
# Importer directement depuis dispy_strategy_workers pour éviter les problèmes d'import
from exchanges.dispy_strategy_workers import (
    calculate_indicator_worker,
    backtest_strategy_worker
)
from config.exchanges_config import get_exchange_config, PRIORITY_SYMBOLS
from config.storage_config import (
    REDIS_HOST, REDIS_PORT, INFLUX_HOST, INFLUX_PORT, INFLUX_DATABASE,
    INFLUX_HISTO_HOST, INFLUX_HISTO_PORT, INFLUX_HISTO_DATABASE,
    get_candle_timeframes
)
# Import conditionnel pour éviter de charger ccxt si on n'en a pas besoin
# (utile pour --only-candles où on peut utiliser directement PRIORITY_SYMBOLS)

logger = logging.getLogger(__name__)


class DistributedCollector:
    """
    Orchestrateur pour collecte et stockage distribué.
    
    Utilise Dispy pour distribuer les tâches de collecte, synchronisation
    et calculs sur plusieurs Raspberry Pi.
    """
    
    def __init__(self, cluster_nodes=None, redis_host=None, redis_port=None,
                 influx_host=None, influx_port=None, influx_database=None,
                 job_timeout_seconds=30, wait_timeout_seconds=60, mode='full_pipeline',
                 no_logs=False):
        """
        Initialise l'orchestrateur.
        
        Args:
            cluster_nodes (list, optional): Liste des nœuds workers (par défaut depuis inventory)
            redis_host (str, optional): IP du nœud avec RedisTimeSeries (par défaut depuis config)
            redis_port (int, optional): Port Redis (par défaut depuis config)
            influx_host (str, optional): IP du nœud avec InfluxDB (par défaut depuis config)
            influx_port (int, optional): Port InfluxDB (par défaut depuis config)
            influx_database (str, optional): Base de données InfluxDB (par défaut depuis config)
            mode (str, optional): Mode d'exécution ('full_pipeline', 'only_candles', 'only_tickers', 'only_strategies')
        """
        # Utiliser les valeurs par défaut depuis la config si non fournies
        # Si cluster_nodes n'est pas fourni, charger depuis inventory/nodes.py
        if cluster_nodes is None:
            from inventory.nodes import get_workers
            cluster_nodes = get_workers()
        self.cluster_nodes = cluster_nodes
        self.redis_host = redis_host or REDIS_HOST
        self.redis_port = redis_port or REDIS_PORT
        self.influx_host = influx_host or INFLUX_HOST
        self.influx_port = influx_port or INFLUX_PORT
        self.influx_database = influx_database or INFLUX_DATABASE
        # Configuration InfluxDB historique
        self.influx_histo_host = INFLUX_HISTO_HOST
        self.influx_histo_port = INFLUX_HISTO_PORT
        self.influx_histo_database = INFLUX_HISTO_DATABASE
        
        # Timeouts configurables (pour éviter les abandons trop agressifs)
        self.job_timeout_seconds = job_timeout_seconds
        self.wait_timeout_seconds = wait_timeout_seconds
        self.mode = mode
        self.no_logs = no_logs  # Si True, ne pas afficher les logs individuels à l'écran
        
        # Client Dispy avec les workers de stockage
        # IMPORTANT: Dispy ne peut pas appeler directement les fonctions dans depends
        # sans passer dep, mais dep est passé comme argument à la fonction principale
        # Solution: mettre la fonction la plus utilisée en premier comme fonction principale
        # La fonction principale dépend du mode
        if self.mode == 'only_candles':
            main_worker = calculate_candles_worker
            other_workers = [collect_ticker_worker, collect_trades_worker, sync_redis_to_influx_worker]
        elif self.mode == 'only_tickers':
            main_worker = collect_ticker_worker
            other_workers = [calculate_candles_worker, collect_trades_worker, sync_redis_to_influx_worker]
        elif self.mode == 'only_strategies':
            main_worker = calculate_indicator_worker
            other_workers = [collect_ticker_worker, calculate_candles_worker, collect_trades_worker, sync_redis_to_influx_worker]
        else:  # full_pipeline ou autres modes
            main_worker = collect_ticker_worker  # Par défaut, la collecte est la principale
            other_workers = [calculate_candles_worker, collect_trades_worker, sync_redis_to_influx_worker]
        
        # Ajouter les workers de stratégie si nécessaire
        strategy_workers = [calculate_indicator_worker, backtest_strategy_worker]
        all_workers = [main_worker] + other_workers + strategy_workers
        
        # Utiliser un scheduler LOCAL sur chaque PC
        # Cela permet à plusieurs PCs de tourner en parallèle sans conflit
        # Le scheduler local démarre automatiquement sur l'IP locale:9700
        # Les workers doivent pointer vers l'IP locale de chaque PC (DISPY_SCHEDULER_IP)
        use_remote = False  # Utiliser un scheduler local par défaut
        logger.info("Utilisation du scheduler LOCAL (chaque PC a son propre scheduler)")
        logger.info("Les workers doivent pointer vers l'IP locale de ce PC")
        
        self.client = DispyExchangeClient(
            cluster_nodes=self.cluster_nodes,
            workers=all_workers,
            use_remote_scheduler=use_remote
        )
        
        # Détecteur d'arbitrage pour trouver les paires disponibles
        self.arbitrage_detector = None
        
        # Configuration de répartition (détectée automatiquement)
        self.exchange_assignments = {}
        
    def _detect_available_pairs(self, skip_arbitrage=False):
        """
        Détecte les paires disponibles sur l'exchange et trouve les cycles d'arbitrage.
        
        Args:
            skip_arbitrage (bool): Si True, ne cherche pas les cycles d'arbitrage (utile pour les bougies/stratégies uniquement)
                                  En mode skip_arbitrage=True, détecte depuis RedisTimeSeries (bougies) ou InfluxDB (stratégies)
        
        Cette méthode :
        1. Se connecte à l'exchange (binance) - sauf si skip_arbitrage=True
        2. Récupère toutes les paires disponibles - sauf si skip_arbitrage=True
        3. Filtre les paires désirées (PRIORITY_SYMBOLS)
        4. Trouve les cycles d'arbitrage possibles (si skip_arbitrage=False)
        5. Répartit les paires sur les workers
        """
        exchange_id = 'binance'  # Pour le moment, 1 seul exchange
        
        if skip_arbitrage:
            # Mode bougies, stratégies ou tickers uniquement : détecter les paires depuis RedisTimeSeries ou InfluxDB
            if self.mode == 'only_tickers':
                # Mode tickers uniquement : utiliser directement PRIORITY_SYMBOLS
                logger.info("Détection des paires disponibles (mode tickers uniquement)...")
                logger.info("Utilisation des paires PRIORITY_SYMBOLS")
                available_pairs = PRIORITY_SYMBOLS
                
                logger.info("Recherche d'arbitrage ignorée (mode tickers uniquement)")
                
                # Répartir les paires disponibles sur les workers
                self.exchange_assignments = self._distribute_pairs(available_pairs, exchange_id)
                
                # Afficher la répartition
                total_pairs = sum(len(a['symbols']) for a in self.exchange_assignments.values())
                logger.info(f"Répartition : {total_pairs} paires sur {len(self.exchange_assignments)} workers")
                return
            
            if self.mode == 'only_strategies':
                # Mode stratégies uniquement : détecter depuis InfluxDB (les stratégies utilisent les bougies)
                logger.info("Détection des paires disponibles (mode stratégies uniquement)...")
                logger.info("Détection des paires depuis InfluxDB (bougies disponibles)...")
                
                try:
                    from influxdb import InfluxDBClient
                    influx = InfluxDBClient(
                        host=self.influx_host,
                        port=self.influx_port,
                        database=self.influx_database,
                        timeout=5
                    )
                    
                    # Requête pour lister les symboles disponibles
                    query = f"SHOW TAG VALUES FROM candles WITH KEY = symbol WHERE exchange = '{exchange_id}'"
                    result = influx.query(query)
                    
                    if not result:
                        logger.warning("⚠️ Aucune bougie trouvée dans InfluxDB")
                        logger.warning("Utilisation du fallback avec PRIORITY_SYMBOLS")
                        available_pairs = PRIORITY_SYMBOLS
                    else:
                        available_pairs = []
                        for series in result:
                            for point in series:
                                if 'value' in point:
                                    symbol = point['value']
                                    available_pairs.append(symbol)
                        
                        if not available_pairs:
                            logger.warning("⚠️ Aucune paire trouvée dans InfluxDB")
                            logger.warning("Utilisation du fallback avec PRIORITY_SYMBOLS")
                            available_pairs = PRIORITY_SYMBOLS
                        else:
                            logger.info(f"✅ {len(available_pairs)} paires avec bougies trouvées dans InfluxDB")
                            logger.info(f"Exemples: {', '.join(available_pairs[:5])}")
                    
                    influx.close()
                    
                except Exception as e:
                    logger.warning(f"⚠️ Erreur lors de la détection depuis InfluxDB: {e}")
                    logger.warning("Utilisation du fallback avec PRIORITY_SYMBOLS")
                    available_pairs = PRIORITY_SYMBOLS
                
                logger.info("Recherche d'arbitrage ignorée (mode stratégies uniquement)")
                
                # Répartir les paires disponibles sur les workers
                self.exchange_assignments = self._distribute_pairs(available_pairs, exchange_id)
                
                # Afficher la répartition
                total_pairs = sum(len(a['symbols']) for a in self.exchange_assignments.values())
                logger.info(f"Répartition : {total_pairs} paires sur {len(self.exchange_assignments)} workers")
                return
            
            # Mode bougies uniquement : détecter les paires depuis RedisTimeSeries
            # Mode bougies uniquement : détecter les paires depuis RedisTimeSeries
            logger.info("Détection des paires disponibles (sans recherche d'arbitrage)...")
            logger.info("Détection des paires depuis RedisTimeSeries (tickers collectés)...")
            
            # Se connecter à Redis pour lister les clés de tickers
            try:
                import redis
                r = redis.Redis(host=self.redis_host, port=self.redis_port, decode_responses=True, socket_timeout=5)
                r.ping()  # Test de connexion
                
                # Lister toutes les clés de prix (format: tick:{exchange_id}:{symbol}:price)
                price_keys = r.keys('tick:*:price')
                
                if not price_keys:
                    logger.warning("⚠️ Aucune clé tick:*:price trouvée dans RedisTimeSeries")
                    logger.warning("Utilisation du fallback avec PRIORITY_SYMBOLS")
                    available_pairs = PRIORITY_SYMBOLS
                else:
                    # Extraire les paires depuis les clés
                    # Format: tick:{exchange_id}:{symbol}:price
                    available_pairs = []
                    seen_pairs = set()
                    
                    for key in price_keys:
                        # Parser la clé: tick:binance:BTC/USDT:price
                        parts = key.split(':')
                        if len(parts) >= 3:
                            # parts[0] = 'tick', parts[1] = exchange_id, parts[2] = symbol
                            symbol = parts[2]
                            # Vérifier qu'il y a bien des données (au moins un point)
                            try:
                                # TS.GET retourne None si pas de données
                                last_value = r.execute_command('TS.GET', key)
                                if last_value is not None:
                                    if symbol not in seen_pairs:
                                        available_pairs.append(symbol)
                                        seen_pairs.add(symbol)
                            except Exception as e:
                                logger.debug(f"Impossible de vérifier {key}: {e}")
                                # On l'ajoute quand même, le worker vérifiera
                                if symbol not in seen_pairs:
                                    available_pairs.append(symbol)
                                    seen_pairs.add(symbol)
                    
                    if not available_pairs:
                        logger.warning("⚠️ Aucune paire avec données trouvée dans RedisTimeSeries")
                        logger.warning("Utilisation du fallback avec PRIORITY_SYMBOLS")
                        available_pairs = PRIORITY_SYMBOLS
                    else:
                        logger.info(f"✅ {len(available_pairs)} paires avec données trouvées dans RedisTimeSeries")
                        logger.info(f"Exemples: {', '.join(available_pairs[:5])}")
                
            except Exception as e:
                logger.warning(f"⚠️ Erreur lors de la détection depuis Redis: {e}")
                logger.warning("Utilisation du fallback avec PRIORITY_SYMBOLS")
                available_pairs = PRIORITY_SYMBOLS
            
            logger.info("Recherche d'arbitrage ignorée (mode bougies uniquement)")
            
            # Répartir les paires disponibles sur les workers
            self.exchange_assignments = self._distribute_pairs(available_pairs, exchange_id)
            
            # Afficher la répartition
            total_pairs = sum(len(a['symbols']) for a in self.exchange_assignments.values())
            logger.info(f"Répartition : {total_pairs} paires sur {len(self.exchange_assignments)} workers")
            return
        
        # Mode normal : charger ArbitrageDetector pour vérifier les paires disponibles
            logger.info("Détection des paires disponibles et des cycles d'arbitrage...")
        
        # Import conditionnel pour éviter de charger ccxt si on n'en a pas besoin
        try:
            from exchanges.analysis.arbitrage_detector import ArbitrageDetector
        except ImportError as e:
            logger.warning(f"Impossible d'importer ArbitrageDetector: {e}")
            logger.warning("Utilisation du fallback avec paires par défaut")
            self.exchange_assignments = self._default_assignments_fallback()
            return
        
        # Initialiser le détecteur d'arbitrage
        config = get_exchange_config(exchange_id)
        
        self.arbitrage_detector = ArbitrageDetector(exchange_id, config)
        
        if not self.arbitrage_detector.initialize():
            logger.error("❌ Impossible d'initialiser l'exchange pour détecter les paires")
            logger.error("Vérifie que tu peux te connecter à Binance et que CCXT est installé")
            # Fallback : utiliser les paires par défaut
            logger.info("Utilisation du fallback avec paires par défaut")
            self.exchange_assignments = self._default_assignments_fallback()
            return
        
        # Récupérer les paires disponibles (filtre celles de PRIORITY_SYMBOLS)
        desired_pairs = PRIORITY_SYMBOLS
        available_pairs = self.arbitrage_detector.filter_desired_pairs(desired_pairs)
        
        if not available_pairs:
            logger.warning("⚠️ Aucune paire désirée n'est disponible, utilisation du fallback")
            logger.warning(f"Paires désirées: {len(desired_pairs)}, disponibles: 0")
            self.exchange_assignments = self._default_assignments_fallback()
            return
        
        logger.info(f"Paires disponibles trouvées : {len(available_pairs)}/{len(desired_pairs)}")
        
        # Trouver les cycles d'arbitrage
        cycles_eur = self.arbitrage_detector.find_arbitrage_cycles(start_asset='EUR', min_cycle_length=3, max_cycle_length=4)
        cycles_usdt = self.arbitrage_detector.find_arbitrage_cycles(start_asset='USDT', min_cycle_length=3, max_cycle_length=4)
        
        logger.info(f"Cycles d'arbitrage trouvés : {len(cycles_eur)} avec EUR, {len(cycles_usdt)} avec USDT")
        
        if cycles_eur:
            logger.info("Exemples de cycles EUR :")
            for cycle in cycles_eur[:5]:  # Afficher les 5 premiers
                logger.info(f"  {' → '.join(cycle)}")
        
        if cycles_usdt:
            logger.info("Exemples de cycles USDT :")
            for cycle in cycles_usdt[:5]:  # Afficher les 5 premiers
                logger.info(f"  {' → '.join(cycle)}")
        
        # Répartir les paires disponibles sur les workers
        self.exchange_assignments = self._distribute_pairs(available_pairs, exchange_id)
        
        # Afficher la répartition
        total_pairs = sum(len(a['symbols']) for a in self.exchange_assignments.values())
        logger.info(f"Répartition : {total_pairs} paires sur {len(self.exchange_assignments)} workers")
    
    def _distribute_pairs(self, pairs, exchange_id):
        """
        Répartit les paires disponibles sur les workers.
        
        Args:
            pairs (list): Liste des paires disponibles
            exchange_id (str): Identifiant de l'exchange
        
        Returns:
            dict: Dictionnaire {node: {'exchanges': [...], 'symbols': [...]}}
        """
        if not self.cluster_nodes or not pairs:
            return {}
        
        assignments = {}
        num_workers = len(self.cluster_nodes)
        
        for i, pair in enumerate(pairs):
            # Assigner chaque paire à un worker (round-robin)
            worker_idx = i % num_workers
            node = self.cluster_nodes[worker_idx]
            
            # Si le nœud n'existe pas encore dans assignments, l'ajouter
            if node not in assignments:
                assignments[node] = {
                    'exchanges': [exchange_id],
                    'symbols': []
                }
            
            # Ajouter la paire à ce nœud
            assignments[node]['symbols'].append(pair)
        
        return assignments
    
    def _default_assignments_fallback(self):
        """
        Répartition par défaut si la détection échoue.
        
        Utilise les paires de PRIORITY_SYMBOLS sans vérifier si elles existent.
        
        Returns:
            dict: Dictionnaire {node: {'exchanges': [...], 'symbols': [...]}}
        """
        if not self.cluster_nodes:
            logger.warning("Aucun nœud worker disponible")
            return {}
        
        exchange = 'binance'
        # Utiliser les premières paires de PRIORITY_SYMBOLS (limiter à 10 pour commencer)
        symbols = PRIORITY_SYMBOLS[:10]
        
        logger.info(f"Fallback : utilisation de {len(symbols)} paires par défaut")
        
        assignments = {}
        num_workers = len(self.cluster_nodes)
        
        for i, symbol in enumerate(symbols):
            worker_idx = i % num_workers
            node = self.cluster_nodes[worker_idx]
            
            if node not in assignments:
                assignments[node] = {
                    'exchanges': [exchange],
                    'symbols': []
                }
            
            assignments[node]['symbols'].append(symbol)
        
        logger.info(f"Fallback : {len(symbols)} paires réparties sur {len(assignments)} workers")
        return assignments
    
    def get_arbitrage_cycles(self, start_asset='EUR'):
        """
        Récupère les cycles d'arbitrage détectés.
        
        Args:
            start_asset (str): Asset de départ ('EUR', 'USDT', etc.)
        
        Returns:
            list: Liste des cycles d'arbitrage
        """
        if not self.arbitrage_detector:
            return []
        
        return self.arbitrage_detector.find_arbitrage_cycles(
            start_asset=start_asset,
            min_cycle_length=3,
            max_cycle_length=4
        )
    
    def get_available_pairs(self):
        """
        Récupère la liste des paires disponibles sur l'exchange.
        
        Returns:
            list: Liste des paires disponibles
        """
        if not self.arbitrage_detector:
            return []
        
        return list(self.arbitrage_detector.available_pairs)
    
    def start(self, skip_arbitrage=False):
        """
        Démarre le client Dispy et détecte les paires disponibles.
        
        Args:
            skip_arbitrage (bool): Si True, ne cherche pas les cycles d'arbitrage (utile pour les bougies uniquement)
        """
        self.client.start()
        
        # Vérifier que le cluster a été créé
        # Si le cluster n'est pas créé immédiatement, attendre un peu plus
        if self.client.cluster is None:
            logger.warning("⚠️  Le cluster Dispy n'est pas encore créé, attente supplémentaire...")
            logger.warning("💡 Si un autre client Dispy est actif (ex: --only-tickers), il peut bloquer la connexion")
            logger.warning("💡 Attente de 20 secondes supplémentaires...")
            
            import time
            max_wait = 20
            waited = 0
            check_interval = 2
            
            while self.client.cluster is None and waited < max_wait:
                time.sleep(check_interval)
                waited += check_interval
                logger.info(f"⏳ Attente... ({waited}/{max_wait}s)")
            
            if self.client.cluster is None:
                logger.error("❌ Le cluster Dispy n'a pas pu être créé après l'attente supplémentaire")
                logger.error("💡 Causes possibles:")
                logger.error("   - Un autre client Dispy est actif et bloque la connexion")
                logger.error("   - Le scheduler sur node9.lan n'est pas démarré")
                logger.error("   - Les workers ne sont pas démarrés ou ne pointent pas vers node9.lan")
                logger.error("   - Problème de réseau entre le client et le scheduler")
                logger.error("💡 Solution: Arrête l'autre client Dispy d'abord, puis relance ce script")
                raise RuntimeError("Le cluster Dispy n'a pas pu être créé")
            else:
                logger.info("✅ Cluster Dispy créé après attente supplémentaire")
        
        logger.info(f"Orchestrateur démarré avec {len(self.cluster_nodes)} nœuds")
        
        # Afficher le statut du cluster (nœuds connectés)
        cluster_status = self.client.get_cluster_status()
        if cluster_status['status'] == 'running':
            logger.info(f"✅ Cluster Dispy actif: {cluster_status['num_nodes']} nœud(s) connecté(s)")
            for node_info in cluster_status['nodes']:
                node_name = node_info.get('name', 'Unknown')
                node_ip = node_info.get('ip_addr', 'Unknown')
                node_cpus = node_info.get('avail_cpus', 'Unknown')
                logger.info(f"  - {node_name} ({node_ip}) - CPUs: {node_cpus}")
        else:
            logger.warning("⚠️ Cluster Dispy non démarré")
        
        # Détecter les paires disponibles et les cycles d'arbitrage
        self._detect_available_pairs(skip_arbitrage=skip_arbitrage)
        
        # Vérifier que des paires ont été trouvées
        if not self.exchange_assignments:
            logger.warning("⚠️ Aucune paire assignée ! La collecte ne fonctionnera pas.")
            logger.warning("Vérifie que la détection des paires a fonctionné.")
        else:
            total_pairs = sum(len(a['symbols']) for a in self.exchange_assignments.values())
            logger.info(f"✅ {total_pairs} paires prêtes pour la collecte")
    
    def stop(self, timeout=5):
        """
        Arrête le client Dispy.
        
        Args:
            timeout (int): Timeout en secondes pour arrêter le client (défaut: 5)
        """
        self.client.stop(timeout=timeout)
        logger.info("Orchestrateur arrêté")
    
    def _collect_once(self):
        """
        Effectue une collecte unique de tous les tickers.
        Méthode interne pour faciliter l'arrêt propre.
        """
        # Vérifier qu'on a des paires à collecter
        if not self.exchange_assignments:
            logger.error("❌ Aucune paire assignée ! Impossible de collecter.")
            return
        
        jobs = []
        
        # Vérifier qu'on a des paires avant de créer des jobs
        if not self.exchange_assignments:
            logger.error("❌ exchange_assignments est vide ! Aucun job ne sera créé.")
            return
        
        # Créer un job pour chaque paire exchange/symbol selon la répartition
        for node_ip, assignment in self.exchange_assignments.items():
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                break
            for exchange_id in assignment['exchanges']:
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    break
                for symbol in assignment['symbols']:
                    if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                        break
                    config = get_exchange_config(exchange_id)
                    
                    # Soumettre le job au cluster avec timeout configurable et mise à jour automatique des bougies
                    # InfluxDB est sur le storage_node (centralisé), pas local sur le worker
                    # Récupérer les timeframes depuis la config
                    candle_timeframes = get_candle_timeframes()
                    job = self.client._submit_job(
                        collect_ticker_worker,
                        exchange_id,
                        symbol,
                        config,
                        self.redis_host,
                        self.redis_port,
                        self.influx_host,  # InfluxDB sur storage_node (centralisé)
                        self.influx_port,
                        self.influx_database,
                        self.influx_histo_host,  # InfluxDB historique
                        self.influx_histo_port,
                        self.influx_histo_database,
                        True,  # update_candles=True : mettre à jour les bougies automatiquement
                        candle_timeframes,  # candle_timeframes : depuis la config
                        timeout=self.job_timeout_seconds
                    )
                    jobs.append((job, exchange_id, symbol, node_ip))
        
        # Vérifier qu'on a créé des jobs
        if not jobs:
            logger.warning("⚠️ Aucun job créé ! Vérifie exchange_assignments.")
            return
        
        # Attendre les résultats avec threading pour éviter les blocages
        results = []
        logger.info(f"📊 Collecte de {len(jobs)} jobs en cours...")
        import threading
        import sys
        # Importer time localement pour éviter les problèmes de scope dans les closures
        import time as time_module
        
        # Enregistrer le temps de début de la collecte
        collect_start_time = time_module.time()
        
        # Compteur global pour la progression (défini avant show_progress)
        completed_count = {'value': 0}
        completed_lock = threading.Lock()
        progress_stop = threading.Event()
        
        # Thread pour afficher la barre de progression (sur stdout, pas dans les logs)
        def show_progress():
            """Affiche une barre de progression sur une seule ligne avec \r"""
            bar_length = 50  # Longueur de la barre
            
            while not progress_stop.is_set():
                time_module.sleep(0.5)  # Mise à jour toutes les 0.5 secondes
                
                with completed_lock:
                    completed = completed_count['value']
                
                if completed >= len(jobs):
                    break
                
                # Calculer le pourcentage
                percent = (completed / len(jobs)) * 100
                filled = int(bar_length * completed / len(jobs))
                
                # Créer la barre de progression
                bar = '█' * filled + '░' * (bar_length - filled)
                
                # Afficher sur stdout avec \r pour réécrire la même ligne
                progress_line = f"\r⏳ [{bar}] {completed}/{len(jobs)} ({percent:.1f}%)"
                sys.stdout.write(progress_line)
                sys.stdout.flush()
            
            # Afficher la ligne finale et passer à la ligne suivante
            sys.stdout.write("\r" + " " * (len(progress_line) + 10) + "\r")  # Effacer la ligne
            sys.stdout.flush()
        
        progress_thread = threading.Thread(target=show_progress, daemon=True)
        progress_thread.start()
        
        def wait_job(job, exchange_id, symbol, node_ip, result_list, index):
            """Attendre un job dans un thread séparé"""
            try:
                # Ne plus logger chaque début individuellement (trop verbeux)
                start_time = time_module.time()
                
                # Vérifier le statut du job avant d'attendre
                if hasattr(job, 'status'):
                    logger.debug(f"[COLLECT] Statut job avant exécution: {job.status}")
                
                # Dans Dispy, on appelle job() sans timeout
                # Le timeout passé lors de la soumission gère automatiquement le timeout
                try:
                    if hasattr(job, '__call__'):
                        # Appeler job() - le timeout est géré par Dispy selon le timeout de soumission
                        result = job()
                    else:
                        result = None
                except Exception as job_error:
                    logger.error(f"[COLLECT] Exception lors de l'appel job(): {job_error}", exc_info=True)
                    result = None
                
                elapsed = time_module.time() - start_time
                
                # Vérifier le statut du job après l'appel
                if hasattr(job, 'status'):
                    logger.debug(f"[COLLECT] Statut job après exécution: {job.status}")
                
                if result is None:
                    # Vérifier si le job a un résultat mais qu'il n'est pas sérialisé
                    error_details = []
                    if hasattr(job, 'result'):
                        logger.debug(f"[COLLECT] job.result existe: {job.result}")
                        if job.result is not None:
                            error_details.append(f"job.result={job.result}")
                    if hasattr(job, 'exception'):
                        exception_str = str(job.exception) if job.exception else None
                        logger.debug(f"[COLLECT] job.exception: {exception_str}")
                        if exception_str:
                            error_details.append(f"exception={exception_str}")
                    if hasattr(job, 'status'):
                        status_str = str(job.status) if job.status else None
                        if status_str:
                            error_details.append(f"status={status_str}")
                    # Vérifier aussi les attributs supplémentaires de Dispy
                    if hasattr(job, 'id'):
                        error_details.append(f"job_id={job.id}")
                    if hasattr(job, 'node'):
                        error_details.append(f"node={job.node}")
                    if hasattr(job, 'start_time'):
                        error_details.append(f"start_time={job.start_time}")
                    if hasattr(job, 'end_time'):
                        error_details.append(f"end_time={job.end_time}")
                    
                    error_msg = f"[COLLECT] {index+1}/{len(jobs)}: {exchange_id}/{symbol} sur {node_ip} en {elapsed:.2f}s - job retourné None (timeout ou erreur)"
                    if error_details:
                        error_msg += f" - {'; '.join(error_details)}"
                    logger.warning(error_msg)
                    result_list[index] = {'success': False, 'error': 'Job returned None'}
                else:
                    # Ne plus logger chaque fin individuellement (trop verbeux)
                    result_list[index] = result
                
                # Incrémenter le compteur de progression
                with completed_lock:
                    completed_count['value'] += 1
            except KeyboardInterrupt:
                # Ne pas propager KeyboardInterrupt dans les threads
                elapsed = time_module.time() - start_time if 'start_time' in locals() else 0
                logger.warning(f"[COLLECT] Interrompu {index+1}/{len(jobs)}: {exchange_id}/{symbol} sur {node_ip} après {elapsed:.2f}s")
                result_list[index] = {'success': False, 'error': 'Interrupted'}
            except Exception as e:
                elapsed = time_module.time() - start_time if 'start_time' in locals() else 0
                logger.error(f"[COLLECT] ERREUR {index+1}/{len(jobs)}: {exchange_id}/{symbol} sur {node_ip} après {elapsed:.2f}s: {e}", exc_info=True)
                result_list[index] = {'success': False, 'error': str(e)}
        
        # Créer les threads pour attendre les jobs
        result_list = [None] * len(jobs)
        threads = []
        for i, (job, exchange_id, symbol, node_ip) in enumerate(jobs):
            # Vérifier si on doit s'arrêter
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, annulation des jobs restants...")
                break
            
            thread = threading.Thread(
                target=wait_job,
                args=(job, exchange_id, symbol, node_ip, result_list, i),
                daemon=True
            )
            thread.start()
            threads.append(thread)
        
        # Attendre que tous les threads se terminent ou timeout
        # Utiliser un timeout global pour éviter d'attendre trop longtemps
        logger.info(f"Attente des résultats des jobs (timeout global: {self.wait_timeout_seconds} secondes)...")
        for i, thread in enumerate(threads):
            # Vérifier si on doit s'arrêter avant d'attendre chaque thread
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, abandon des jobs restants...")
                break
            
            # Calculer le temps restant global
            elapsed_wait = time_module.time() - collect_start_time
            remaining_global_time = max(0, self.wait_timeout_seconds - elapsed_wait)
            
            if remaining_global_time <= 0:
                logger.warning(f"Timeout global atteint ({self.wait_timeout_seconds}s), abandon des jobs restants...")
                break
            
            # Timeout court par thread (max 2s) pour ne pas bloquer sur un seul job lent
            thread_timeout = min(2, remaining_global_time)
            thread.join(timeout=thread_timeout)
            
            if thread.is_alive() and not (hasattr(self, '_stop_flag') and self._stop_flag.is_set()):
                # Si le thread est toujours vivant, on continue avec les autres
                # On ne bloque pas sur un seul thread lent
                logger.debug(f"Job {i+1}/{len(threads)} toujours en cours, passage au suivant...")
            elif thread.is_alive():
                # Si on a demandé l'arrêt, ne pas attendre les threads restants
                break
        
        # Récupérer les résultats
        for i, result in enumerate(result_list):
            if result:
                if result.get('success'):
                    price = result.get('data', {}).get('price', 0)
                    logger.debug(f"✓ {result.get('exchange_id')}/{result.get('symbol')}: {price:.2f}")
                else:
                    error = result.get('error', 'Unknown error')
                    logger.warning(f"✗ {result.get('exchange_id')}/{result.get('symbol')}: {error}")
                results.append(result)
            else:
                results.append({'success': False, 'error': 'Timeout'})
        
        # Arrêter la barre de progression
        progress_stop.set()
        progress_thread.join(timeout=1)
        
        success_count = len([r for r in results if r and r.get('success')])
        error_count = len(results) - success_count
        success_rate = (success_count / max(len(results), 1)) * 100
        
        # Calculer la durée de la collecte
        collect_duration = time_module.time() - collect_start_time
        
        # Formater la durée de manière lisible
        if collect_duration < 60:
            duration_str = f"{collect_duration:.2f}s"
        else:
            minutes = int(collect_duration // 60)
            seconds = collect_duration % 60
            duration_str = f"{minutes}m {seconds:.2f}s"
        
        # Afficher les stats finales dans un tableau (en dehors des logs)
        import sys
        import time
        
        # Effacer la barre de progression
        sys.stdout.write("\r" + " " * 150 + "\r")
        sys.stdout.flush()
        
        # Tableau final
        table_lines = []
        table_lines.append("=" * 80)
        table_lines.append(f"✅ COLLECTE TERMINÉE - {time.strftime('%H:%M:%S')}")
        table_lines.append("=" * 80)
        table_lines.append(f"Total:        {len(results)} jobs")
        table_lines.append(f"Résultats:    ✓ {success_count:>4} succès  |  ✗ {error_count:>4} erreurs  |  Taux: {success_rate:>5.1f}%")
        table_lines.append(f"Durée:        {duration_str}")
        table_lines.append("=" * 80)
        
        # Afficher le tableau
        for line in table_lines:
            sys.stdout.write(line + "\n")
        sys.stdout.flush()
        
        # Aussi dans les logs pour l'historique
        logger.info(f"✅ Collecte terminée: {len(results)} jobs | ✓{success_count} ✗{error_count} ({success_rate:.1f}% succès) | Durée: {duration_str}")
    
    def collect_tickers_continuous(self, interval_seconds=1):
        """
        Collecte les tickers en continu et les stocke dans RedisTimeSeries.
        
        Version optimisée : soumet les jobs de manière asynchrone sans attendre leur fin.
        Un thread séparé récupère les résultats au fur et à mesure.
        
        Args:
            interval_seconds (int): Intervalle entre chaque collecte (secondes)
        """
        import queue
        import threading
        
        logger.info("Démarrage collecte continue de tickers (mode asynchrone)")
        
        # Initialiser _stop_flag si nécessaire
        if not hasattr(self, '_stop_flag'):
            self._stop_flag = threading.Event()
        
        # Vérifier qu'on a des paires à collecter
        if not self.exchange_assignments:
            logger.error("❌ Aucune paire assignée ! Impossible de collecter.")
            logger.error("Vérifie que la détection des paires a fonctionné au démarrage.")
            return
        
        total_pairs = sum(len(a['symbols']) for a in self.exchange_assignments.values())
        logger.info(f"📊 Collecte de {total_pairs} paires sur {len(self.exchange_assignments)} workers")
        
        # Queue pour stocker les jobs en cours
        # Format: (job, exchange_id, symbol, node_ip, submit_time)
        pending_jobs = queue.Queue()
        
        # Statistiques
        stats = {
            'submitted': 0,
            'completed': 0,
            'success': 0,
            'errors': 0,
            'error_types': {
                'invalid_symbol': 0,
                'redis_timeout': 0,
                'network_error': 0,
                'unknown_error': 0
            },
            'error_samples': {
                'invalid_symbol': [],
                'redis_timeout': [],
                'network_error': [],
                'unknown_error': []
            }
        }
        stats_lock = threading.Lock()
        last_table_display = time.time()
        
        def process_results():
            """
            Thread qui récupère les résultats des jobs au fur et à mesure.
            Ne bloque pas la soumission de nouveaux jobs.
            """
            while True:
                # Vérifier si on doit s'arrêter
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    break
                
                try:
                    # Récupérer un job de la queue (timeout pour pouvoir vérifier le flag)
                    job, exchange_id, symbol, node_ip, submit_time = pending_jobs.get(timeout=1)
                    
                    try:
                        # Récupérer le résultat (le timeout est géré par Dispy selon le timeout de soumission)
                        result = job()
                        
                        elapsed = time.time() - submit_time
                        
                        with stats_lock:
                            stats['completed'] += 1
                        
                        if result is None:
                            # Vérifier le statut du job
                            error_details = []
                            if hasattr(job, 'status'):
                                error_details.append(f"statut={job.status}")
                            if hasattr(job, 'exception'):
                                exception_str = str(job.exception) if job.exception else None
                                if exception_str:
                                    error_details.append(f"exception={exception_str}")
                            
                            error_msg = f"✗ {exchange_id}/{symbol}: job retourné None (timeout ou erreur sur {node_ip})"
                            if error_details:
                                error_msg += f" - {'; '.join(error_details)}"
                            # Logger seulement si no_logs est False
                            if not self.no_logs:
                                logger.warning(f"[COLLECT] {error_msg}")
                            else:
                                logger.debug(f"[COLLECT] {error_msg}")  # Toujours logger en debug pour les fichiers
                            
                            with stats_lock:
                                stats['errors'] += 1
                        elif result.get('success'):
                            price = result.get('data', {}).get('price', 0)
                            logger.debug(f"[COLLECT] ✓ {exchange_id}/{symbol}: {price:.2f} (node: {node_ip}, {elapsed:.2f}s)")
                            
                            with stats_lock:
                                stats['success'] += 1
                        else:
                            error = result.get('error', 'Unknown error')
                            error_type = result.get('error_type', 'unknown')
                            
                            # Logger les erreurs selon no_logs
                            # Les logs sont toujours écrits dans les fichiers (debug), mais l'affichage dépend de no_logs
                            if error_type == 'invalid_symbol':
                                if not self.no_logs:
                                    logger.debug(f"[COLLECT] Symbole invalide {exchange_id}/{symbol}: {error}")
                                else:
                                    logger.debug(f"[COLLECT] Symbole invalide {exchange_id}/{symbol}: {error}")  # Toujours en debug pour fichiers
                            elif error_type == 'redis_timeout':
                                if not self.no_logs:
                                    logger.warning(f"[COLLECT] Timeout Redis {exchange_id}/{symbol}: {error}")
                                else:
                                    logger.debug(f"[COLLECT] Timeout Redis {exchange_id}/{symbol}: {error}")  # En debug si no_logs
                            else:
                                if not self.no_logs:
                                    logger.warning(f"[COLLECT] ✗ {exchange_id}/{symbol}: {error}")
                                else:
                                    logger.debug(f"[COLLECT] ✗ {exchange_id}/{symbol}: {error}")  # En debug si no_logs
                            
                            with stats_lock:
                                stats['errors'] += 1
                                # Compter les types d'erreurs pour les stats
                                if error_type in stats['error_types']:
                                    stats['error_types'][error_type] += 1
                                    # Garder quelques exemples d'erreurs (max 3 par type)
                                    if len(stats['error_samples'][error_type]) < 3:
                                        stats['error_samples'][error_type].append(f"{exchange_id}/{symbol}")
                                else:
                                    stats['error_types']['unknown_error'] += 1
                                    if len(stats['error_samples']['unknown_error']) < 3:
                                        stats['error_samples']['unknown_error'].append(f"{exchange_id}/{symbol}")
                    except Exception as e:
                        logger.error(f"[COLLECT] Erreur job {exchange_id}/{symbol} sur {node_ip}: {e}", exc_info=True)
                        with stats_lock:
                            stats['errors'] += 1
                            stats['completed'] += 1
                    
                    # Marquer la tâche comme terminée
                    pending_jobs.task_done()
                    
                except queue.Empty:
                    # Pas de job dans la queue, continuer
                    continue
                except Exception as e:
                    logger.error(f"Erreur dans process_results: {e}", exc_info=True)
        
        # Démarrer le thread de traitement des résultats
        result_thread = threading.Thread(target=process_results, daemon=True)
        result_thread.start()
        
        # Boucle principale : soumet les jobs sans attendre
        last_stats_log = time.time()
        while True:
            # Vérifier si on doit s'arrêter
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, arrêt de la collecte...")
                break
            
            # Vérifier qu'on a des paires
            if not self.exchange_assignments:
                logger.error("❌ exchange_assignments est vide ! Aucun job ne sera créé.")
                time.sleep(interval_seconds)
                continue
            
            # Soumettre tous les jobs sans attendre
            cycle_start = time.time()
            submitted_this_cycle = 0
            
            for node_ip, assignment in self.exchange_assignments.items():
                # Vérifier si on doit s'arrêter
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    break
                
                for exchange_id in assignment['exchanges']:
                    # Vérifier si on doit s'arrêter
                    if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                        break
                    
                    for symbol in assignment['symbols']:
                        # Vérifier si on doit s'arrêter
                        if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                            break
                        
                        try:
                            config = get_exchange_config(exchange_id)
                            
                            # Soumettre le job au cluster avec mise à jour automatique des bougies
                            # InfluxDB est sur le storage_node (centralisé), pas local sur le worker
                            # Récupérer les timeframes depuis la config
                            candle_timeframes = get_candle_timeframes()
                            job = self.client._submit_job(
                                collect_ticker_worker,
                                exchange_id,
                                symbol,
                                config,
                                self.redis_host,
                                self.redis_port,
                                self.influx_host,  # InfluxDB sur storage_node (centralisé)
                                self.influx_port,
                                self.influx_database,
                                self.influx_histo_host,  # InfluxDB historique
                                self.influx_histo_port,
                                self.influx_histo_database,
                                True,  # update_candles=True : mettre à jour les bougies automatiquement
                                candle_timeframes,  # candle_timeframes : depuis la config
                                timeout=self.job_timeout_seconds
                            )
                            
                            # Ajouter à la queue pour traitement asynchrone
                            pending_jobs.put((job, exchange_id, symbol, node_ip, time.time()))
                            
                            with stats_lock:
                                stats['submitted'] += 1
                            submitted_this_cycle += 1
                            
                        except Exception as e:
                            logger.error(f"Erreur soumission job {exchange_id}/{symbol}: {e}", exc_info=True)
            
            cycle_time = time.time() - cycle_start
            
            # Afficher un tableau de stats toutes les 5 secondes sur stdout (en dehors des logs)
            if time.time() - last_stats_log >= 5:
                with stats_lock:
                    pending_count = pending_jobs.qsize()
                    success_rate = (stats['success'] / max(stats['completed'], 1)) * 100 if stats['completed'] > 0 else 0
                    
                    # Barre de progression pour les jobs terminés
                    bar_length = 30
                    completed = stats['completed']
                    total = stats['submitted']
                    filled = int(bar_length * completed / max(total, 1))
                    bar = '█' * filled + '░' * (bar_length - filled)
                    percent = (completed / max(total, 1)) * 100
                    
                    # Afficher le tableau sur stdout (en dehors des logs)
                    import sys
                    import os
                    
                    # Effacer l'écran précédent (remonter de quelques lignes)
                    # On va afficher un tableau qui prend environ 12 lignes
                    lines_to_clear = 12
                    sys.stdout.write("\033[F" * lines_to_clear)  # Remonter de N lignes
                    sys.stdout.write("\033[K" * lines_to_clear)  # Effacer ces lignes
                    
                    # Tableau de stats
                    table_lines = []
                    table_lines.append("=" * 80)
                    table_lines.append(f"📊 STATS COLLECTE - {time.strftime('%H:%M:%S')}")
                    table_lines.append("=" * 80)
                    table_lines.append(f"Progression: [{bar}] {completed}/{total} ({percent:.1f}%)")
                    table_lines.append(f"Résultats:   ✓ {stats['success']:>4} succès  |  ✗ {stats['errors']:>4} erreurs  |  Taux: {success_rate:>5.1f}%")
                    table_lines.append(f"En attente:  ⏳ {pending_count:>4} jobs")
                    table_lines.append("-" * 80)
                    
                    # Détails des erreurs par type
                    if stats['errors'] > 0:
                        table_lines.append("Erreurs par type:")
                        for error_type, count in stats['error_types'].items():
                            if count > 0:
                                error_name = {
                                    'invalid_symbol': 'Symboles invalides',
                                    'redis_timeout': 'Timeouts Redis',
                                    'network_error': 'Erreurs réseau',
                                    'unknown_error': 'Autres erreurs'
                                }.get(error_type, error_type)
                                
                                samples = stats['error_samples'].get(error_type, [])
                                samples_str = ', '.join(samples) if samples else '...'
                                table_lines.append(f"  • {error_name:20s}: {count:>3}  ({samples_str})")
                    else:
                        table_lines.append("Aucune erreur ✓")
                    
                    table_lines.append("=" * 80)
                    
                    # Afficher le tableau
                    for line in table_lines:
                        sys.stdout.write(line + "\n")
                    sys.stdout.flush()
                    
                last_stats_log = time.time()
                last_table_display = time.time()
            
            # Attendre avant le prochain cycle
            # On attend l'intervalle moins le temps de soumission (minimum 0.1s)
            wait_time = max(0.1, interval_seconds - cycle_time)
            time.sleep(wait_time)
        
        # Attendre que tous les jobs en cours se terminent (avec timeout)
        logger.info("Attente de la fin des jobs en cours...")
        try:
            pending_jobs.join(timeout=30)  # Timeout de 30 secondes
            if not pending_jobs.empty():
                logger.warning(f"Il reste {pending_jobs.qsize()} jobs non terminés")
        except Exception as e:
            logger.error(f"Erreur lors de l'attente des jobs: {e}")
        
        # Afficher les stats finales dans un tableau
        import sys
        import os
        
        # Effacer le tableau précédent
        lines_to_clear = 12
        sys.stdout.write("\033[F" * lines_to_clear)
        sys.stdout.write("\033[K" * lines_to_clear)
        
        with stats_lock:
            success_rate = (stats['success'] / max(stats['completed'], 1)) * 100 if stats['completed'] > 0 else 0
            
            # Tableau final
            table_lines = []
            table_lines.append("=" * 80)
            table_lines.append(f"✅ COLLECTE TERMINÉE - {time.strftime('%H:%M:%S')}")
            table_lines.append("=" * 80)
            table_lines.append(f"Total:        {stats['completed']}/{stats['submitted']} jobs terminés")
            table_lines.append(f"Résultats:    ✓ {stats['success']:>4} succès  |  ✗ {stats['errors']:>4} erreurs  |  Taux: {success_rate:>5.1f}%")
            table_lines.append("-" * 80)
            
            # Détails des erreurs si > 0
            if stats['errors'] > 0:
                table_lines.append("Détails des erreurs:")
                for error_type, count in stats['error_types'].items():
                    if count > 0:
                        error_name = {
                            'invalid_symbol': 'Symboles invalides',
                            'redis_timeout': 'Timeouts Redis',
                            'network_error': 'Erreurs réseau',
                            'unknown_error': 'Autres erreurs'
                        }.get(error_type, error_type)
                        
                        samples = stats['error_samples'].get(error_type, [])
                        samples_str = ', '.join(samples) if samples else '...'
                        table_lines.append(f"  • {error_name:20s}: {count:>3}  ({samples_str})")
            else:
                table_lines.append("Aucune erreur ✓")
            
            table_lines.append("=" * 80)
            
            # Afficher le tableau final
            for line in table_lines:
                sys.stdout.write(line + "\n")
            sys.stdout.flush()
            
            # Aussi dans les logs pour l'historique
            logger.info(f"✅ Collecte terminée: {stats['completed']}/{stats['submitted']} | ✓{stats['success']} ✗{stats['errors']} ({success_rate:.1f}% succès)")
    
    def sync_to_influxdb(self, lookback_minutes=5):
        """
        Synchronise les données de RedisTimeSeries vers InfluxDB sur chaque worker.
        
        Chaque worker écrit dans son InfluxDB local.
        
        Args:
            lookback_minutes (int): Nombre de minutes à synchroniser en arrière
        
        Returns:
            list: Liste des résultats de synchronisation
        """
        # Vérifier le flag d'arrêt avant de commencer
        if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
            logger.info("Arrêt demandé, annulation de la synchronisation avant de commencer")
            return []
        
        logger.info(f"Synchronisation RedisTimeSeries → InfluxDB (dernières {lookback_minutes} minutes)")
        
        end_time_ms = int(time.time() * 1000)
        start_time_ms = end_time_ms - (lookback_minutes * 60 * 1000)
        
        jobs = []
        
        # Créer un job de sync pour chaque paire selon la répartition
        for node_ip, assignment in self.exchange_assignments.items():
            # Vérifier le flag avant chaque création de job
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, annulation de la création des jobs")
                break
            
            for exchange_id in assignment['exchanges']:
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    break
                for symbol in assignment['symbols']:
                    if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                        break
                    job = self.client._submit_job(
                        sync_redis_to_influx_worker,
                        exchange_id,
                        symbol,
                        start_time_ms,
                        end_time_ms,
                        self.redis_host,
                        self.redis_port,
                        self.influx_host,  # InfluxDB sur node6.lan
                        self.influx_port,
                        self.influx_database,
                        timeout=180
                    )
                    jobs.append((job, exchange_id, symbol, node_ip))
        
        # Attendre les résultats avec timeout pour éviter les blocages
        results = []
        logger.info(f"Synchronisation de {len(jobs)} paires...")
        import threading
        
        # Utiliser threading pour éviter les blocages
        def wait_sync_job(job, exchange_id, symbol, node_ip, result_list, index):
            """Attendre un job de sync dans un thread séparé"""
            try:
                logger.info(f"[SYNC] Début {index+1}/{len(jobs)}: {exchange_id}/{symbol} sur {node_ip}")
                start_time = time.time()
                
                # Vérifier le statut du job avant d'attendre
                if hasattr(job, 'status'):
                    logger.debug(f"[SYNC] Statut job avant exécution: {job.status}")
                
                # Récupérer le résultat du job (le timeout est déjà géré lors de la soumission)
                result = job()
                
                elapsed = time.time() - start_time
                if result is None:
                    # Vérifier le statut et l'exception du job pour comprendre pourquoi
                    error_details = []
                    if hasattr(job, 'status'):
                        status_str = str(job.status) if job.status else None
                        if status_str:
                            error_details.append(f"statut={status_str}")
                    if hasattr(job, 'exception'):
                        exception_str = str(job.exception) if job.exception else None
                        if exception_str:
                            error_details.append(f"exception={exception_str}")
                    if hasattr(job, 'id'):
                        error_details.append(f"job_id={job.id}")
                    if hasattr(job, 'node'):
                        error_details.append(f"node={job.node}")
                    
                    error_msg = f"[SYNC] {index+1}/{len(jobs)}: {exchange_id}/{symbol} sur {node_ip} en {elapsed:.2f}s - job retourné None (timeout ou erreur)"
                    if error_details:
                        error_msg += f" - {'; '.join(error_details)}"
                    logger.warning(error_msg)
                    result_list[index] = {'success': False, 'error': 'Job returned None'}
                else:
                    logger.info(f"[SYNC] Terminé {index+1}/{len(jobs)}: {exchange_id}/{symbol} sur {node_ip} en {elapsed:.2f}s - success={result.get('success', False)}")
                    result_list[index] = result
            except Exception as e:
                elapsed = time.time() - start_time if 'start_time' in locals() else 0
                logger.error(f"[SYNC] ERREUR {index+1}/{len(jobs)}: {exchange_id}/{symbol} sur {node_ip} après {elapsed:.2f}s: {e}", exc_info=True)
                result_list[index] = {'success': False, 'error': str(e)}
        
        # Créer les threads pour attendre les jobs
        result_list = [None] * len(jobs)
        threads = []
        for i, (job, exchange_id, symbol, node_ip) in enumerate(jobs):
            # Vérifier si on doit s'arrêter
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, annulation de la synchronisation...")
                break
            
            thread = threading.Thread(
                target=wait_sync_job,
                args=(job, exchange_id, symbol, node_ip, result_list, i),
                daemon=True
            )
            thread.start()
            threads.append(thread)
        
        # Attendre que tous les threads se terminent ou timeout
        logger.info("Attente des résultats de synchronisation (timeout: 35 secondes par job)...")
        for i, thread in enumerate(threads):
            # Vérifier si on doit s'arrêter avant d'attendre chaque thread
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, abandon de la synchronisation...")
                # Arrêter immédiatement, ne pas attendre les autres threads
                break
            # Attendre avec un timeout plus court pour pouvoir réagir plus vite au flag
            thread.join(timeout=1)
            if thread.is_alive() and not (hasattr(self, '_stop_flag') and self._stop_flag.is_set()):
                # Si le thread est toujours vivant et qu'on n'a pas demandé l'arrêt, continuer
                # On va attendre jusqu'à 200 secondes au total
                remaining_time = 200 - 1
                if remaining_time > 0:
                    thread.join(timeout=remaining_time)
                    if thread.is_alive():
                        logger.warning(f"Job de sync {i+1}/{len(threads)} n'a pas terminé dans les 200 secondes, abandon...")
            elif thread.is_alive():
                # Si on a demandé l'arrêt, ne pas attendre les threads restants
                break
        
        # Récupérer les résultats
        for i, result in enumerate(result_list):
            if result:
                if result.get('success'):
                    points = result.get('points_written', 0)
                    logger.info(f"✓ Sync {result.get('exchange_id')}/{result.get('symbol')}: {points} points")
                else:
                    error = result.get('error', 'Unknown error')
                    logger.warning(f"✗ Sync {result.get('exchange_id')}/{result.get('symbol')}: {error}")
                results.append(result)
            else:
                results.append({'success': False, 'error': 'Timeout'})
        
        total_points = sum([r.get('points_written', 0) for r in results if r.get('success')])
        logger.info(f"Synchronisation terminée: {total_points} points écrits au total")
        
        return results
    
    def calculate_multiple_timeframes_distributed(self, timeframes=['1m', '5m', '15m', '1h'], historical=False):
        """
        Calcule plusieurs timeframes en parallèle de manière optimisée.
        
        Cette méthode soumet tous les jobs pour tous les timeframes en une seule passe,
        puis attend les résultats en parallèle. Plus efficace que d'appeler calculate_candles_distributed
        plusieurs fois car elle évite de parcourir les paires plusieurs fois.
        
        Args:
            timeframes (list): Liste des timeframes à calculer (ex: ['1m', '5m', '15m', '1h'])
            historical (bool): Si True, calcule toutes les bougies historiques depuis le début.
                              Si False (défaut), calcule seulement la dernière bougie.
        
        Returns:
            dict: Dictionnaire {timeframe: [résultats]} pour chaque timeframe
        """
        # Vérifier le flag d'arrêt avant de commencer
        if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
            logger.info("Arrêt demandé, annulation du calcul de bougies")
            return {}
        
        mode_str = "historique" if historical else "dernière période"
        logger.info(f"Calcul de bougies multiples distribué ({mode_str}): {', '.join(timeframes)}")
        
        # Attendre que les workers se connectent (max 30 secondes)
        logger.info("Attente de la connexion des workers...")
        import time
        max_wait = 30
        wait_interval = 2
        waited = 0
        while waited < max_wait:
            cluster_status = self.client.get_cluster_status()
            num_nodes = cluster_status.get('num_nodes', 0)
            if num_nodes > 0:
                logger.info(f"✅ {num_nodes} worker(s) connecté(s)")
                break
            logger.info(f"⏳ Aucun worker connecté, attente... ({waited}/{max_wait}s)")
            time.sleep(wait_interval)
            waited += wait_interval
        
        # Vérifier une dernière fois
        cluster_status = self.client.get_cluster_status()
        num_nodes = cluster_status.get('num_nodes', 0)
        if num_nodes == 0:
            logger.error("❌ Aucun worker connecté après 30 secondes !")
            logger.error("Vérifie que les workers Dispy sont démarrés sur les nœuds.")
            logger.error("Les workers doivent pointer vers le scheduler sur 192.168.43.11:9700")
            return {}
        
        # Afficher la répartition des paires par nœud
        logger.info("Répartition des jobs par nœud:")
        for node_ip, assignment in self.exchange_assignments.items():
            total_symbols = len(assignment['symbols'])
            logger.info(f"  - {node_ip}: {total_symbols} paires ({', '.join(assignment['symbols'][:5])}{'...' if total_symbols > 5 else ''})")
        
        # Soumettre tous les jobs pour tous les timeframes en une seule passe
        jobs = []
        job_count_by_node = {}
        total_jobs = 0
        
        for node_ip, assignment in self.exchange_assignments.items():
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                break
            job_count_by_node[node_ip] = 0
            for exchange_id in assignment['exchanges']:
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    break
                for symbol in assignment['symbols']:
                    if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                        break
                    # Pour chaque timeframe, créer un job
                    for timeframe in timeframes:
                        if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                            break
                        job = self.client._submit_job(
                            calculate_candles_worker,
                            exchange_id,
                            symbol,
                            timeframe,
                            self.redis_host,
                            self.redis_port,
                            self.influx_host,
                            self.influx_port,
                            self.influx_database,
                            self.influx_histo_host,  # InfluxDB historique
                            self.influx_histo_port,
                            self.influx_histo_database,
                            historical,  # Passer le paramètre historical
                            timeout=300 if historical else 30  # Timeout plus long pour le mode historique
                        )
                        if job:
                            jobs.append((job, exchange_id, symbol, timeframe, node_ip))
                            job_count_by_node[node_ip] = job_count_by_node.get(node_ip, 0) + 1
                            total_jobs += 1
                        else:
                            logger.warning(f"[CANDLES] Échec soumission job: {exchange_id}/{symbol}/{timeframe} sur {node_ip}")
        
        # Afficher le résumé des jobs soumis
        logger.info(f"✅ {total_jobs} jobs soumis au cluster ({len(timeframes)} timeframes × {total_jobs // len(timeframes)} paires):")
        for node_ip, count in job_count_by_node.items():
            logger.info(f"  - {node_ip}: {count} job(s)")
        
        # Attendre les résultats avec threading pour éviter les blocages
        results_by_timeframe = {tf: [] for tf in timeframes}
        logger.info(f"En attente de {total_jobs} jobs de calcul de bougies...")
        import threading
        
        # Utiliser threading pour éviter les blocages
        def wait_candle_job(job, exchange_id, symbol, tf, node_ip, result_dict, index, total):
            """Attendre un job de calcul de bougie dans un thread séparé"""
            try:
                actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                job_id = getattr(job, 'id', f"job_{index}") if hasattr(job, 'id') else f"job_{index}"
                
                logger.debug(f"[CANDLES] Début {index+1}/{total}: {exchange_id}/{symbol}/{tf} sur {actual_node}")
                start_time = time.time()
                
                try:
                    if hasattr(job, '__call__'):
                        result = job()
                    else:
                        result = None
                except Exception as job_error:
                    logger.error(f"[CANDLES] Exception job {exchange_id}/{symbol}/{tf}: {job_error}")
                    result = None
                
                elapsed = time.time() - start_time
                
                if result is None:
                    logger.warning(f"[CANDLES] ✗ {exchange_id}/{symbol}/{tf}: timeout ou erreur ({elapsed:.2f}s)")
                    with threading.Lock():
                        result_dict[tf].append({
                            'success': False,
                            'exchange_id': exchange_id,
                            'symbol': symbol,
                            'timeframe': tf,
                            'error': 'Timeout ou erreur'
                        })
                elif result.get('success'):
                    logger.debug(f"[CANDLES] ✓ {exchange_id}/{symbol}/{tf}: {result.get('candles_created', 0)} bougie(s) ({elapsed:.2f}s)")
                    with threading.Lock():
                        result_dict[tf].append(result)
                else:
                    error = result.get('error', 'Unknown error')
                    logger.warning(f"[CANDLES] ✗ {exchange_id}/{symbol}/{tf}: {error}")
                    with threading.Lock():
                        result_dict[tf].append(result)
                        
            except Exception as e:
                logger.error(f"[CANDLES] Erreur thread {exchange_id}/{symbol}/{tf}: {e}", exc_info=True)
                with threading.Lock():
                    result_dict[tf].append({
                        'success': False,
                        'exchange_id': exchange_id,
                        'symbol': symbol,
                        'timeframe': tf,
                        'error': str(e)
                    })
        
        # Lancer tous les threads en parallèle
        threads = []
        for i, (job, exchange_id, symbol, timeframe, node_ip) in enumerate(jobs):
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                break
            thread = threading.Thread(
                target=wait_candle_job,
                args=(job, exchange_id, symbol, timeframe, node_ip, results_by_timeframe, i, total_jobs),
                daemon=True
            )
            thread.start()
            threads.append(thread)
        
        # Attendre que tous les threads se terminent
        for thread in threads:
            thread.join()
        
        # Afficher les statistiques par timeframe
        logger.info("Résultats par timeframe:")
        for tf in timeframes:
            tf_results = results_by_timeframe[tf]
            success_count = sum(1 for r in tf_results if r.get('success'))
            total_count = len(tf_results)
            candles_count = sum(r.get('candles_created', 0) for r in tf_results if r.get('success'))
            logger.info(f"  {tf}: {success_count}/{total_count} succès, {candles_count} bougie(s) créée(s)")
        
        return results_by_timeframe
    
    def calculate_candles_distributed(self, timeframe='1m', historical=False):
        """
        Calcule les bougies sur tous les workers en parallèle.
        
        Args:
            timeframe (str): Timeframe des bougies ('1s', '1m', '5m', '1h', etc.)
            historical (bool): Si True, calcule toutes les bougies historiques depuis le début.
                              Si False (défaut), calcule seulement la dernière bougie.
        
        Returns:
            list: Liste des résultats de calcul de bougies
        """
        # Vérifier le flag d'arrêt avant de commencer
        if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
            logger.info("Arrêt demandé, annulation du calcul de bougies")
            return []
        
        mode_str = "historique" if historical else "dernière période"
        logger.info(f"Calcul de bougies {timeframe} distribué ({mode_str})")
        
        # Afficher la répartition des paires par nœud
        logger.info("Répartition des jobs par nœud:")
        for node_ip, assignment in self.exchange_assignments.items():
            total_symbols = len(assignment['symbols'])
            logger.info(f"  - {node_ip}: {total_symbols} paires ({', '.join(assignment['symbols'][:5])}{'...' if total_symbols > 5 else ''})")
        
        jobs = []
        job_count_by_node = {}
        
        for node_ip, assignment in self.exchange_assignments.items():
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                break
            job_count_by_node[node_ip] = 0
            for exchange_id in assignment['exchanges']:
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    break
                for symbol in assignment['symbols']:
                    if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                        break
                    job = self.client._submit_job(
                        calculate_candles_worker,
                        exchange_id,
                        symbol,
                        timeframe,
                        self.redis_host,
                        self.redis_port,
                        self.influx_host,  # InfluxDB sur node6.lan
                        self.influx_port,
                        self.influx_database,
                        self.influx_histo_host,  # InfluxDB historique
                        self.influx_histo_port,
                        self.influx_histo_database,
                        historical,  # Passer le paramètre historical
                        timeout=300 if historical else 60  # Timeout plus long pour le mode historique
                    )
                    if job:
                        jobs.append((job, exchange_id, symbol, timeframe, node_ip))
                        job_count_by_node[node_ip] = job_count_by_node.get(node_ip, 0) + 1
                        # Afficher le job soumis avec le nœud assigné
                        actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                        logger.debug(f"[CANDLES] Job soumis: {exchange_id}/{symbol}/{timeframe} → {actual_node}")
                    else:
                        logger.warning(f"[CANDLES] Échec soumission job: {exchange_id}/{symbol}/{timeframe} sur {node_ip}")
        
        # Afficher le résumé des jobs soumis
        logger.info(f"✅ {len(jobs)} jobs soumis au cluster:")
        for node_ip, count in job_count_by_node.items():
            logger.info(f"  - {node_ip}: {count} job(s)")
        
        # Attendre les résultats avec threading pour éviter les blocages
        results = []
        logger.info(f"En attente de {len(jobs)} jobs de calcul de bougies...")
        import threading
        
        # Utiliser threading pour éviter les blocages
        def wait_candle_job(job, exchange_id, symbol, tf, node_ip, result_list, index):
            """Attendre un job de calcul de bougie dans un thread séparé"""
            try:
                # Récupérer le nœud réel du job (peut différer de node_ip si Dispy a réassigné)
                actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                job_id = getattr(job, 'id', f"job_{index}") if hasattr(job, 'id') else f"job_{index}"
                
                logger.info(f"[CANDLES] Début {index+1}/{len(jobs)}: {exchange_id}/{symbol}/{tf} sur {actual_node} (job_id: {job_id})")
                start_time = time.time()
                
                # Vérifier le statut du job avant d'attendre
                if hasattr(job, 'status'):
                    logger.debug(f"[CANDLES] Statut job avant exécution: {job.status}")
                
                # Dans Dispy, on appelle job() sans timeout (le timeout est géré lors de la soumission)
                try:
                    if hasattr(job, '__call__'):
                        # Appeler job() - le timeout est géré par Dispy selon le timeout de soumission
                        result = job()
                    else:
                        result = None
                except Exception as job_error:
                    logger.error(f"[CANDLES] Exception lors de l'appel job(): {job_error}", exc_info=True)
                    result = None
                
                elapsed = time.time() - start_time
                
                # Vérifier le statut du job après l'appel
                if hasattr(job, 'status'):
                    logger.debug(f"[CANDLES] Statut job après exécution: {job.status}")
                
                if result is None:
                    # Vérifier le statut et l'exception du job
                    error_details = []
                    if hasattr(job, 'status'):
                        status_str = str(job.status) if job.status else None
                        if status_str:
                            error_details.append(f"statut={status_str}")
                    if hasattr(job, 'exception'):
                        exception_str = str(job.exception) if job.exception else None
                        if exception_str:
                            error_details.append(f"exception={exception_str}")
                    if hasattr(job, 'id'):
                        error_details.append(f"job_id={job.id}")
                    if hasattr(job, 'node'):
                        error_details.append(f"node={job.node}")
                    
                    error_msg = f"✗ Bougie {exchange_id}/{symbol}/{tf}: job retourné None (timeout ou erreur sur {actual_node})"
                    if error_details:
                        error_msg += f" - {'; '.join(error_details)}"
                    logger.error(error_msg)
                    result_list[index] = {'success': False, 'error': 'Job returned None'}
                elif result.get('success'):
                    candles_count = result.get('candles_created', 0)
                    if candles_count > 0:
                        logger.info(f"[CANDLES] ✓ {exchange_id}/{symbol}/{tf} créée (node: {actual_node}, {elapsed:.2f}s)")
                    else:
                        message = result.get('message', 'Aucune donnée')
                        logger.warning(f"[CANDLES] ⚠ {exchange_id}/{symbol}/{tf}: {message} (node: {actual_node}, {elapsed:.2f}s)")
                    result_list[index] = result
                else:
                    error = result.get('error', 'Unknown error')
                    logger.warning(f"[CANDLES] ✗ {exchange_id}/{symbol}/{tf}: {error} (node: {actual_node})")
                    result_list[index] = result
            except KeyboardInterrupt:
                # Ne pas propager KeyboardInterrupt dans les threads
                elapsed = time.time() - start_time if 'start_time' in locals() else 0
                actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                logger.warning(f"[CANDLES] Interrompu {index+1}/{len(jobs)}: {exchange_id}/{symbol}/{tf} sur {actual_node} après {elapsed:.2f}s")
                result_list[index] = {'success': False, 'error': 'Interrupted'}
            except Exception as e:
                elapsed = time.time() - start_time if 'start_time' in locals() else 0
                actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                logger.error(f"[CANDLES] ERREUR {index+1}/{len(jobs)}: {exchange_id}/{symbol}/{tf} sur {actual_node} après {elapsed:.2f}s: {e}", exc_info=True)
                result_list[index] = {'success': False, 'error': str(e)}
        
        # Créer les threads pour attendre les jobs
        result_list = [None] * len(jobs)
        threads = []
        for i, (job, exchange_id, symbol, tf, node_ip) in enumerate(jobs):
            # Vérifier si on doit s'arrêter
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, annulation des jobs restants...")
                break
            
            thread = threading.Thread(
                target=wait_candle_job,
                args=(job, exchange_id, symbol, tf, node_ip, result_list, i),
                daemon=True
            )
            thread.start()
            threads.append(thread)
        
        # Attendre que tous les threads se terminent ou timeout
        # Timeout pour les bougies (60s par job, donc max 65s d'attente par thread)
        # L'écriture InfluxDB peut prendre 2-4 secondes selon les workers
        job_timeout = 60  # Timeout par job (cohérent avec timeout=60 dans _submit_job)
        logger.info(f"Attente des résultats des jobs (timeout: {job_timeout + 5} secondes par job)...")
        for i, thread in enumerate(threads):
            # Vérifier si on doit s'arrêter avant d'attendre chaque thread
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, abandon des jobs restants...")
                break
            # Attendre avec le timeout du job + marge
            thread.join(timeout=job_timeout + 5)  # +5 secondes de marge
            if thread.is_alive():
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    # Si on a demandé l'arrêt, ne pas attendre les threads restants
                    break
                else:
                    logger.warning(f"Job {i+1}/{len(threads)} n'a pas terminé dans les {job_timeout + 5} secondes, abandon...")
        
        # Récupérer les résultats
        for i, result in enumerate(result_list):
            if result:
                results.append(result)
            else:
                results.append({'success': False, 'error': 'Timeout'})
        
        # Compter les bougies réellement créées (success ET candles_created > 0)
        candles_created = sum([r.get('candles_created', 0) for r in results if r.get('success')])
        success_count = len([r for r in results if r.get('success')])
        failed_count = len([r for r in results if not r.get('success')])
        no_data_count = len([r for r in results if r.get('success') and r.get('candles_created', 0) == 0])
        
        logger.info(f"Calcul terminé: {candles_created} bougies créées sur {len(results)} jobs")
        logger.info(f"  - Succès: {success_count}")
        logger.info(f"  - Échecs: {failed_count}")
        if no_data_count > 0:
            logger.warning(f"  - Pas de données: {no_data_count} jobs (vérifie RedisTimeSeries)")
        
        # Afficher les détails des échecs
        if failed_count > 0:
            logger.warning("Détails des échecs:")
            for i, r in enumerate(results):
                if not r.get('success'):
                    exchange_id = r.get('exchange_id', 'unknown')
                    symbol = r.get('symbol', 'unknown')
                    error = r.get('error', 'unknown')
                    logger.warning(f"  - {exchange_id}/{symbol}: {error}")
        
        return results
    
    def calculate_strategies_distributed(self, indicator_type='RSI', 
                                        timeframe='1m', lookback=14):
        """
        Calcule les indicateurs/stratégies sur tous les workers en parallèle.
        
        Args:
            indicator_type (str): Type d'indicateur ('RSI', 'MACD', 'BB', 'SMA', 'EMA')
            timeframe (str): Timeframe des bougies
            lookback (int): Nombre de périodes pour le calcul
        
        Returns:
            dict: Dictionnaire {symbol: {indicator: {signal, value, price, node}}}
        """
        # Vérifier le flag d'arrêt avant de commencer
        if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
            logger.info("Arrêt demandé, annulation du calcul de stratégies")
            return {}
        
        logger.info(f"Calcul de stratégies {indicator_type} distribué")
        
        # Afficher la répartition des paires par nœud
        logger.info("Répartition des jobs par nœud:")
        for node_ip, assignment in self.exchange_assignments.items():
            total_symbols = len(assignment['symbols'])
            logger.info(f"  - {node_ip}: {total_symbols} paires ({', '.join(assignment['symbols'][:5])}{'...' if total_symbols > 5 else ''})")
        
        jobs = []
        job_count_by_node = {}
        
        for node_ip, assignment in self.exchange_assignments.items():
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                break
            job_count_by_node[node_ip] = 0
            for exchange_id in assignment['exchanges']:
                if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                    break
                for symbol in assignment['symbols']:
                    if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                        break
                    job = self.client._submit_job(
                        calculate_indicator_worker,
                        exchange_id,
                        symbol,
                        indicator_type,
                        timeframe,
                        lookback,
                        self.influx_host,  # InfluxDB sur node6.lan
                        self.influx_port,
                        self.influx_database,
                        self.redis_host,  # Redis pour le cache
                        self.redis_port,
                        timeout=180
                    )
                    if job:
                        jobs.append((job, exchange_id, symbol, indicator_type, node_ip))
                        job_count_by_node[node_ip] = job_count_by_node.get(node_ip, 0) + 1
                        # Afficher le job soumis avec le nœud assigné
                        actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                        logger.debug(f"[STRATEGY] Job soumis: {exchange_id}/{symbol}/{indicator_type} → {actual_node}")
                    else:
                        logger.warning(f"[STRATEGY] Échec soumission job: {exchange_id}/{symbol}/{indicator_type} sur {node_ip}")
        
        # Afficher le résumé des jobs soumis
        logger.info(f"✅ {len(jobs)} jobs soumis au cluster:")
        for node_ip, count in job_count_by_node.items():
            logger.info(f"  - {node_ip}: {count} job(s)")
        
        # Collecter les résultats avec threading pour éviter les blocages
        signals = {}
        logger.info(f"En attente de {len(jobs)} jobs de calcul de stratégies...")
        import threading
        
        # Utiliser threading pour éviter les blocages
        def wait_strategy_job(job, exchange_id, symbol, indicator, node_ip, signals_dict, signals_lock, index, total_jobs):
            """Attendre un job de calcul de stratégie dans un thread séparé"""
            try:
                # Récupérer le nœud réel du job (peut différer de node_ip si Dispy a réassigné)
                actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                job_id = getattr(job, 'id', f"job_{index}") if hasattr(job, 'id') else f"job_{index}"
                
                logger.info(f"[STRATEGY] Début {index+1}/{total_jobs}: {exchange_id}/{symbol}/{indicator} sur {actual_node} (job_id: {job_id})")
                start_time = time.time()
                
                # Vérifier le statut du job avant d'attendre
                if hasattr(job, 'status'):
                    logger.debug(f"[STRATEGY] Statut job avant exécution: {job.status}")
                
                # Dans Dispy, on appelle job() sans timeout (le timeout est géré lors de la soumission)
                try:
                    if hasattr(job, '__call__'):
                        # Appeler job() - le timeout est géré par Dispy selon le timeout de soumission
                        result = job()
                    else:
                        result = None
                except Exception as job_error:
                    logger.error(f"[STRATEGY] Exception lors de l'appel job(): {job_error}", exc_info=True)
                    result = None
                
                elapsed = time.time() - start_time
                
                # Vérifier le statut du job après l'appel
                if hasattr(job, 'status'):
                    logger.debug(f"[STRATEGY] Statut job après exécution: {job.status}")
                
                if result is None:
                    # Vérifier le statut et l'exception du job
                    error_details = []
                    if hasattr(job, 'status'):
                        status_str = str(job.status) if job.status else None
                        if status_str:
                            error_details.append(f"statut={status_str}")
                    if hasattr(job, 'exception'):
                        exception_str = str(job.exception) if job.exception else None
                        if exception_str:
                            error_details.append(f"exception={exception_str}")
                    if hasattr(job, 'id'):
                        error_details.append(f"job_id={job.id}")
                    if hasattr(job, 'node'):
                        error_details.append(f"node={job.node}")
                    
                    error_msg = f"✗ {exchange_id}/{symbol}/{indicator}: job retourné None (timeout ou erreur sur {actual_node})"
                    if error_details:
                        error_msg += f" - {'; '.join(error_details)}"
                    logger.error(error_msg)
                elif result.get('success'):
                    signal = result.get('signal', 'HOLD')
                    # Stocker le signal dans le dictionnaire avec lock
                    with signals_lock:
                        if symbol not in signals_dict:
                            signals_dict[symbol] = {}
                        signals_dict[symbol][indicator] = {
                            'signal': signal,
                            'value': result.get('indicator'),
                            'price': result.get('last_price'),
                            'node': actual_node
                        }
                    logger.info(f"[STRATEGY] ✓ {exchange_id}/{symbol}: {signal} ({indicator}, node: {actual_node}, {elapsed:.2f}s)")
                else:
                    error = result.get('error', 'Unknown error')
                    logger.warning(f"[STRATEGY] ✗ {exchange_id}/{symbol}/{indicator}: {error} (node: {actual_node})")
            except KeyboardInterrupt:
                # Ne pas propager KeyboardInterrupt dans les threads
                elapsed = time.time() - start_time if 'start_time' in locals() else 0
                actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                logger.warning(f"[STRATEGY] Interrompu {index+1}/{total_jobs}: {exchange_id}/{symbol}/{indicator} sur {actual_node} après {elapsed:.2f}s")
            except Exception as e:
                elapsed = time.time() - start_time if 'start_time' in locals() else 0
                actual_node = getattr(job, 'node', node_ip) if hasattr(job, 'node') else node_ip
                logger.error(f"[STRATEGY] ERREUR {index+1}/{total_jobs}: {exchange_id}/{symbol}/{indicator} sur {actual_node} après {elapsed:.2f}s: {e}", exc_info=True)
        
        # Créer les threads pour attendre les jobs
        signals_lock = threading.Lock()
        threads = []
        for i, (job, exchange_id, symbol, indicator, node_ip) in enumerate(jobs):
            # Vérifier si on doit s'arrêter
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, annulation des jobs restants...")
                break
            
            thread = threading.Thread(
                target=wait_strategy_job,
                args=(job, exchange_id, symbol, indicator, node_ip, signals, signals_lock, i, len(jobs)),
                daemon=True
            )
            thread.start()
            threads.append(thread)
        
        # Attendre que tous les threads se terminent ou timeout
        logger.info(f"Attente des résultats des jobs (timeout: {self.wait_timeout_seconds} secondes par job)...")
        for i, thread in enumerate(threads):
            # Vérifier si on doit s'arrêter avant d'attendre chaque thread
            if hasattr(self, '_stop_flag') and self._stop_flag.is_set():
                logger.info("Arrêt demandé, abandon des jobs restants...")
                break
            # Attendre avec un timeout plus court pour réagir plus vite au flag
            thread.join(timeout=1)
            if thread.is_alive() and not (hasattr(self, '_stop_flag') and self._stop_flag.is_set()):
                # Si le thread est toujours vivant et qu'on n'a pas demandé l'arrêt, continuer
                # On va attendre jusqu'à wait_timeout_seconds au total
                remaining_time = self.wait_timeout_seconds - 1
                if remaining_time > 0:
                    thread.join(timeout=remaining_time)
                    if thread.is_alive():
                        logger.warning(f"Job {i+1}/{len(threads)} n'a pas terminé dans les {self.wait_timeout_seconds} secondes, abandon...")
            elif thread.is_alive():
                # Si on a demandé l'arrêt, ne pas attendre les threads restants
                break
        
        logger.info(f"Calcul terminé: {len(signals)} symboles analysés")
        return signals
    
    def run_full_pipeline(self, collect_interval=1, sync_interval=60,
                         enable_collect=True, enable_sync=True, 
                         enable_candles=True, enable_strategies=True):
        """
        Exécute le pipeline avec sélection des étapes à activer.
        
        Args:
            collect_interval (int): Intervalle de collecte (secondes)
            sync_interval (int): Intervalle de synchronisation (secondes)
            enable_collect (bool): Activer la collecte des tickers (défaut: True)
            enable_sync (bool): Activer la sync Redis → InfluxDB (défaut: True)
            enable_candles (bool): Activer le calcul des bougies (défaut: True)
            enable_strategies (bool): Activer le calcul des stratégies (défaut: True)
        """
        logger.info("Démarrage pipeline complet distribué")
        
        # Vérifier que le client est démarré
        if not self.client.cluster:
            logger.error("❌ Le client Dispy n'est pas démarré ! Appelle start() avant run_full_pipeline().")
            return
        
        import threading
        
        # Flag pour arrêter proprement
        self._stop_flag = threading.Event()
        
        # Thread pour la collecte continue (si activée)
        collect_thread = None
        if enable_collect:
            def collect_loop():
                try:
                    while not self._stop_flag.is_set():
                        self._collect_once()
                        # Attendre l'intervalle ou l'arrêt
                        if self._stop_flag.wait(collect_interval):
                            break
                except KeyboardInterrupt:
                    logger.info("Collecte interrompue par l'utilisateur")
                    self._stop_flag.set()
            
            collect_thread = threading.Thread(target=collect_loop, daemon=False)
            collect_thread.start()
            logger.info("Collecte activée (intervalle: {}s)".format(collect_interval))
        else:
            logger.info("Collecte désactivée")
        
        # Boucle principale : sync → bougies → stratégies
        last_sync = 0
        try:
            while not self._stop_flag.is_set():
                current_time = time.time()
                
                # Synchronisation périodique
                if current_time - last_sync >= sync_interval:
                    # Vérifier le flag avant de commencer le cycle
                    if self._stop_flag.is_set():
                        break
                    
                    # Compter les étapes actives pour l'affichage
                    active_steps = []
                    if enable_sync:
                        active_steps.append("sync")
                    if enable_candles:
                        active_steps.append("bougies")
                    if enable_strategies:
                        active_steps.append("stratégies")
                    
                    if active_steps:
                        logger.info("=== Début cycle ({}) ===".format(" → ".join(active_steps)))
                    
                    try:
                        step_num = 1
                        total_steps = len(active_steps)
                        
                        # 1. Synchroniser Redis → InfluxDB
                        if enable_sync:
                            if self._stop_flag.is_set():
                                break
                            logger.info("Étape {}/{}: Synchronisation Redis → InfluxDB...".format(step_num, total_steps))
                            self.sync_to_influxdb(lookback_minutes=5)
                            if self._stop_flag.is_set():
                                break
                            logger.info("Étape {}/{} terminée (sync)".format(step_num, total_steps))
                            step_num += 1
                        
                        # 2. Calculer les bougies
                        if enable_candles:
                            if self._stop_flag.is_set():
                                break
                            logger.info("Étape {}/{}: Calcul des bougies...".format(step_num, total_steps))
                            self.calculate_candles_distributed(timeframe='1m')
                            if self._stop_flag.is_set():
                                break
                            logger.info("Étape {}/{} terminée (bougies)".format(step_num, total_steps))
                            step_num += 1
                        
                        # 3. Calculer les stratégies
                        if enable_strategies:
                            if self._stop_flag.is_set():
                                break
                            logger.info("Étape {}/{}: Calcul des stratégies...".format(step_num, total_steps))
                            signals = self.calculate_strategies_distributed(indicator_type='RSI')
                            if self._stop_flag.is_set():
                                break
                            logger.info("Étape {}/{} terminée (stratégies)".format(step_num, total_steps))
                            
                            # Afficher les signaux
                            if not self._stop_flag.is_set():
                                for symbol, indicators in signals.items():
                                    for indicator, data in indicators.items():
                                        if data['signal'] != 'HOLD':
                                            logger.info(f"🚨 SIGNAL {data['signal']} pour {symbol} ({indicator})")
                    except Exception as e:
                        if not self._stop_flag.is_set():
                            logger.error(f"Erreur lors du cycle: {e}", exc_info=True)
                    
                    if not self._stop_flag.is_set() and active_steps:
                        last_sync = current_time
                        logger.info("=== Fin cycle ===")
                
                # Attendre un peu avant de vérifier à nouveau (ou jusqu'à l'arrêt)
                if self._stop_flag.wait(10):
                    break
                    
        except KeyboardInterrupt:
            logger.info("Pipeline interrompu par l'utilisateur (Ctrl+C)")
            self._stop_flag.set()
        finally:
            # Arrêter proprement
            logger.info("Arrêt du pipeline en cours...")
            self._stop_flag.set()
            
            # Attendre que le thread de collecte se termine (max 5 secondes)
            if collect_thread and collect_thread.is_alive():
                logger.info("Attente de la fin du thread de collecte...")
                collect_thread.join(timeout=5)
                if collect_thread.is_alive():
                    logger.warning("Le thread de collecte n'a pas terminé dans les 5 secondes")
                else:
                    logger.info("Thread de collecte arrêté proprement")
            
            logger.info("Pipeline arrêté")
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()

