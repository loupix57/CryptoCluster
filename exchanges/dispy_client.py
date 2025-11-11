"""
Client Dispy pour orchestrer les tâches d'exchanges
Répartit les requêtes sur les nœuds du cluster Raspberry Pi

Ce module fournit un client haut niveau pour distribuer les tâches d'exchanges
sur un cluster Dispy. Il gère la création du cluster, la soumission des jobs,
et la récupération des résultats.
"""

import dispy
import logging
import socket
from config.dispy_config import LOCAL_IP
from config.exchanges_config import DISPY_EXCHANGE_JOBS, get_exchange_config
from inventory.nodes import get_master
from exchanges.dispy_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker,
    fetch_multiple_tickers_worker
)

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """
    Client pour distribuer les tâches d'exchanges sur le cluster Dispy.
    
    Cette classe encapsule la logique de distribution des tâches sur le cluster.
    Elle permet de répartir les requêtes API sur plusieurs nœuds Raspberry Pi
    pour améliorer les performances et la tolérance aux pannes.
    """
    
    def __init__(self, cluster_nodes=None, workers=None):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (ex: ['node6.lan', 'node7.lan'])
                          Si None, utilisera la configuration par défaut
            workers: Liste des fonctions workers à utiliser (si None, utilise les workers par défaut)
        """
        # Stocker la liste des nœuds du cluster
        self.cluster_nodes = cluster_nodes
        # Instance du cluster Dispy (sera créée lors du start())
        self.cluster = None
        
        # Si workers est fourni, l'utiliser, sinon utiliser les workers par défaut
        if workers is not None:
            # Si c'est une liste, créer un dict avec les fonctions
            if isinstance(workers, list):
                self._workers = {f'worker_{i}': w for i, w in enumerate(workers)}
            elif isinstance(workers, dict):
                self._workers = workers
            else:
                # Si c'est une seule fonction, créer un dict avec une seule entrée
                self._workers = {'worker_0': workers}
        else:
            # Dictionnaire des workers disponibles par défaut
            # Format: {'nom_worker': fonction_worker}
            self._workers = {
                'fetch_ticker': fetch_ticker_worker,
                'fetch_ohlcv': fetch_ohlcv_worker,
                'fetch_orderbook': fetch_orderbook_worker,
                'fetch_trades': fetch_trades_worker,
                'fetch_multiple_tickers': fetch_multiple_tickers_worker
            }

        # Clusters secondaires (JobCluster) par worker pour exécuter des fonctions
        # différentes de la fonction principale du SharedJobCluster
        self._secondary_clusters = {}
    
    def start(self, nodes=None, scheduler_host=None):
        """
        Démarre le cluster Dispy.
        
        Crée le cluster Dispy avec tous les workers disponibles.
        Le cluster se connecte au scheduler distant et distribue les tâches.
        
        Args:
            nodes: Liste des nœuds (surcharge cluster_nodes si fourni)
            scheduler_host: Hostname ou IP du scheduler distant (si None, lit depuis nodes.yaml)
        """
        # Vérifier si le cluster est déjà démarré
        if self.cluster is not None:
            logger.warning("Cluster déjà démarré")
            return
        
        # Utiliser les nœuds fournis ou ceux de l'initialisation
        nodes = nodes or self.cluster_nodes
        
        # Récupérer l'IP du scheduler distant
        if scheduler_host is None:
            scheduler_host = get_master()
        
        try:
            # Résoudre l'IP du scheduler
            scheduler_ip = socket.gethostbyname(scheduler_host)
        except Exception as e:
            logger.error(f"Impossible de résoudre {scheduler_host}: {e}")
            raise
        
        try:
            # Créer le cluster Dispy
            # Dispy ne peut pas accepter une liste directement, donc on utilise la première fonction
            # Les autres fonctions seront passées comme dépendances lors de la création du cluster
            workers_list = list(self._workers.values())
            if not workers_list:
                raise ValueError("Aucun worker défini")
            
            # Utiliser la première fonction comme fonction principale du cluster
            main_worker = workers_list[0]
            # Les autres fonctions seront passées comme dépendances
            other_workers = workers_list[1:] if len(workers_list) > 1 else []
            
            # Pour que Dispy puisse importer les modules, on doit aussi passer le module complet
            # en plus des fonctions. Cela permet à Dispy de résoudre les imports.
            depends_list = list(other_workers) if other_workers else []
            
            # Ajouter le module complet pour que Dispy puisse l'importer
            # Cela résout le problème ModuleNotFoundError
            try:
                import exchanges.dispy_storage_workers as storage_workers_module
                # Passer le module en plus des fonctions pour que Dispy puisse l'importer
                if storage_workers_module not in depends_list:
                    depends_list.append(storage_workers_module)
            except ImportError as e:
                logger.warning(f"Impossible d'importer exchanges.dispy_storage_workers: {e}")
                logger.warning("Les fonctions seront passées sans le module, cela peut causer des erreurs d'import")
            
            # Créer le SharedJobCluster avec le scheduler distant
            # reentrant=True permet à plusieurs jobs d'utiliser la même fonction worker
            # depends=depends_list : passer les fonctions ET le module comme dépendances
            # Cela permet à Dispy de les transférer une fois au démarrage plutôt qu'à chaque soumission
            logger.info(f"Création du SharedJobCluster avec scheduler distant sur {scheduler_host} ({scheduler_ip}:9700)")
            logger.info(f"Tentative de connexion aux workers: {nodes}")
            logger.info(f"Fonction principale: {main_worker.__name__ if hasattr(main_worker, '__name__') else 'N/A'}")
            if other_workers:
                logger.info(f"Fonctions dépendances: {[w.__name__ if hasattr(w, '__name__') else 'N/A' for w in other_workers]}")
            logger.info(f"Module dépendance: exchanges.dispy_storage_workers")
            
            self.cluster = dispy.SharedJobCluster(
                main_worker,  # Fonction principale
                nodes=nodes,  # Nœuds du cluster
                scheduler_host=scheduler_ip,  # IP du scheduler distant
                depends=depends_list,  # Passer les fonctions ET le module comme dépendances
                reentrant=True,  # Permettre plusieurs jobs simultanés
                loglevel=logging.DEBUG  # Mode DEBUG pour voir les erreurs
            )
            
            # Attendre que les workers se connectent et soient prêts
            import time
            max_wait = 10  # Attendre jusqu'à 10 secondes
            waited = 0
            while waited < max_wait:
                time.sleep(1)
                waited += 1
                if hasattr(self.cluster, 'nodes') and len(self.cluster.nodes) > 0:
                    break
            
            # Vérifier les workers connectés
            # Dispy peut utiliser cluster.status() pour obtenir les nodes
            try:
                cluster_status = self.cluster.status()
                connected_nodes = len(cluster_status.nodes) if hasattr(cluster_status, 'nodes') else 0
                
                # Vérifier aussi cluster.nodes si disponible
                if hasattr(self.cluster, 'nodes'):
                    connected_nodes = len(self.cluster.nodes)
                
                logger.info(f"✅ Cluster Dispy démarré: {connected_nodes} workers connectés sur {len(nodes) if nodes else 'tous'} nœuds")
                if connected_nodes == 0:
                    logger.error("❌ Aucun worker connecté ! Vérifie que dispynode tourne sur les nœuds.")
                    logger.error(f"   Les workers doivent se connecter au scheduler sur {scheduler_host} ({scheduler_ip}:9700)")
                    logger.error(f"   Vérifie avec: sudo journalctl -u dispy_worker -f sur chaque nœud")
                    logger.error(f"   Vérifie aussi que le scheduler tourne: sudo journalctl -u dispy_scheduler -f sur {scheduler_host}")
                else:
                    # Afficher les nœuds connectés
                    if hasattr(self.cluster, 'nodes'):
                        node_ips = [node.ip_addr if hasattr(node, 'ip_addr') else str(node) for node in self.cluster.nodes]
                        logger.info(f"   Nœuds connectés: {node_ips}")
            except Exception as e:
                logger.warning(f"⚠️  Impossible de vérifier les nœuds connectés: {e}")
                logger.info(f"Cluster Dispy démarré sur {len(nodes) if nodes else 'tous les nœuds'} nœuds")
            
        except Exception as e:
            logger.error(f"Erreur lors du démarrage du cluster Dispy: {e}")
            raise
    
    def stop(self, timeout=5):
        """
        Arrête le cluster Dispy.
        
        Ferme toutes les connexions et nettoie les ressources.
        À appeler à la fin de l'utilisation du client.
        
        Args:
            timeout (int): Timeout en secondes pour fermer le cluster (défaut: 5)
        """
        if self.cluster:
            try:
                # Essayer d'annuler les jobs en cours si possible
                # Dispy ne permet pas d'annuler directement, mais on peut réduire le timeout
                logger.debug(f"Fermeture du cluster Dispy (timeout: {timeout}s)...")
                
                # Fermer le cluster avec un timeout réduit pour un arrêt plus rapide
                self.cluster.close(timeout=timeout)
            except Exception as e:
                logger.warning(f"Erreur lors de la fermeture du cluster: {e}")
            finally:
                self.cluster = None
        # Fermer les clusters secondaires
        if self._secondary_clusters:
            for func, sec_cluster in list(self._secondary_clusters.items()):
                try:
                    sec_cluster.close()
                except Exception:
                    pass
            self._secondary_clusters.clear()
        logger.info("Cluster Dispy arrêté")
    
    def _submit_job(self, worker_func, *args, timeout=30):
        """
        Soumet un job au cluster.
        
        Cette méthode interne crée un job Dispy et le soumet au cluster.
        Le job sera exécuté sur un nœud disponible.
        
        Args:
            worker_func: Fonction worker à exécuter (ex: fetch_ticker_worker)
            *args: Arguments à passer à la fonction worker
            timeout: Timeout en secondes pour ce job
        
        Returns:
            Job Dispy qui peut être appelé pour obtenir le résultat
        """
        # Vérifier que le cluster est démarré
        if self.cluster is None:
            raise RuntimeError("Cluster non démarré, appeler start() d'abord")
        
        # Vérifier que des workers sont disponibles
        # Dans Dispy, cluster.nodes peut être vide même si des nodes sont connectés
        # On vérifie d'abord cluster.status().nodes qui liste tous les nodes connectés
        available_nodes = 0
        nodes_connected = 0
        
        try:
            cluster_status = self.cluster.status()
            if hasattr(cluster_status, 'nodes'):
                nodes_connected = len(cluster_status.nodes)
        except:
            pass
        
        # cluster.nodes contient seulement les nodes qui peuvent exécuter la fonction principale
        # Mais on peut quand même soumettre des jobs avec dep=[worker_func]
        if hasattr(self.cluster, 'nodes'):
            available_nodes = len(self.cluster.nodes)
        
        # Si cluster.nodes est vide mais qu'il y a des nodes connectés, on peut quand même essayer
        # Dispy va transférer le code via dep=[worker_func]
        if available_nodes == 0 and nodes_connected == 0:
            error_msg = "Aucun worker disponible pour exécuter le job. Vérifie que dispynode tourne sur les nœuds."
            logger.error(f"[JOB] {error_msg}")
            try:
                status = self.cluster.status()
                logger.error(f"   Cluster status: {status}")
            except Exception as e:
                logger.debug(f"   Impossible de récupérer le status: {e}")
            raise RuntimeError(error_msg)
        
        # Si cluster.nodes est vide mais qu'il y a des nodes connectés, c'est peut-être OK
        # On va essayer de soumettre quand même (Dispy va transférer le code)
        if available_nodes == 0 and nodes_connected > 0:
            # Logger seulement en debug pour éviter le spam
            logger.debug(f"[JOB] cluster.nodes est vide mais {nodes_connected} nodes sont connectés")
            logger.debug(f"[JOB] Tentative de soumission avec dep=[worker_func] - Dispy va transférer le code")
            available_nodes = nodes_connected  # Utiliser le nombre de nodes connectés pour l'affichage
        
        # Soumettre le job au cluster avec le timeout
        # On passe toujours la fonction via dep car SharedJobCluster n'a qu'une fonction principale
        # Le problème d'import sera résolu en s'assurant que le PYTHONPATH est configuré
        try:
            worker_name = worker_func.__name__ if hasattr(worker_func, '__name__') else str(worker_func)
            logger.info(f"[JOB] Soumission: {worker_name} (timeout: {timeout}s, workers: {available_nodes})")
            
            # Pour les fonctions secondaires, utiliser dispy_job_depends avec la fonction ET le module
            # Cela permet à Dispy d'importer correctement le module même si le PYTHONPATH n'est pas configuré
            main_worker = list(self._workers.values())[0]
            other_workers = list(self._workers.values())[1:] if len(self._workers) > 1 else []
            
            if worker_func == main_worker:
                # Utiliser le SharedJobCluster pour la fonction principale
                job = self.cluster.submit(*args)
            else:
                # Utiliser (ou créer) un JobCluster dédié à cette fonction worker
                if worker_func not in self._secondary_clusters:
                    # Créer un JobCluster pour ce worker
                    sec_cluster = dispy.JobCluster(
                        worker_func,
                        nodes=self.cluster_nodes,
                        host=LOCAL_IP,
                        reentrant=True,
                        loglevel=logging.DEBUG
                    )
                    self._secondary_clusters[worker_func] = sec_cluster
                else:
                    sec_cluster = self._secondary_clusters[worker_func]

                # Soumettre via le JobCluster dédié
                job = sec_cluster.submit(*args)
            job_id = job.id if hasattr(job, 'id') else 'N/A'
            logger.info(f"[JOB] Job soumis: ID={job_id}, worker={worker_name}")
            return job
        except Exception as e:
            available_nodes = len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0
            logger.error(f"[JOB] ERREUR soumission: {e}", exc_info=True)
            logger.error(f"   Workers disponibles: {available_nodes}")
            raise
    
    def fetch_ticker(self, exchange_id, symbol, config=None, timeout=30):
        """
        Récupère un ticker via le cluster.
        
        Cette méthode distribue la tâche sur le cluster et attend le résultat.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            symbol: Symbole à récupérer (ex: 'BTC/USDT')
            config: Configuration optionnelle (si None, charge depuis config)
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, data (ticker) ou error
        """
        # Charger la config depuis la config centralisée si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer la config de timeout depuis la config des jobs Dispy
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ticker', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        # Soumettre le job au cluster
        job = self._submit_job(fetch_ticker_worker, exchange_id, symbol, config, timeout=timeout)
        
        try:
            # Attendre le résultat du job (bloquant jusqu'à timeout)
            # Le timeout est géré automatiquement par Dispy selon le timeout de soumission
            result = job()
            return result
        except Exception as e:
            # En cas d'erreur (timeout, réseau, etc.), retourner un résultat d'erreur
            logger.error(f"Erreur lors de l'exécution de fetch_ticker: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_ohlcv(self, exchange_id, symbol, timeframe='1m', limit=100, config=None, timeout=60):
        """
        Récupère des données OHLCV (bougies) via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            timeframe: Période (ex: '1m', '1h', '1d')
            limit: Nombre de bougies à récupérer
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, timeframe, data (ohlcv) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer le timeout configuré
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_ohlcv', {})
        timeout = timeout or job_config.get('timeout', 60)
        
        # Soumettre le job
        job = self._submit_job(fetch_ohlcv_worker, exchange_id, symbol, timeframe, limit, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_ohlcv: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_orderbook(self, exchange_id, symbol, limit=20, config=None, timeout=30):
        """
        Récupère le carnet d'ordres via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre d'ordres
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, data (orderbook) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer le timeout configuré
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_orderbook', {})
        timeout = timeout or job_config.get('timeout', 30)
        
        # Soumettre le job
        job = self._submit_job(fetch_orderbook_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_orderbook: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_trades(self, exchange_id, symbol, limit=50, config=None, timeout=45):
        """
        Récupère les trades récents via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbol: Symbole à récupérer
            limit: Nombre de trades
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, symbol, data (trades) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Récupérer le timeout configuré
        job_config = DISPY_EXCHANGE_JOBS.get('fetch_trades', {})
        timeout = timeout or job_config.get('timeout', 45)
        
        # Soumettre le job
        job = self._submit_job(fetch_trades_worker, exchange_id, symbol, limit, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_trades: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': str(e)
            }
    
    def fetch_multiple_tickers(self, exchange_id, symbols, config=None, timeout=60):
        """
        Récupère plusieurs tickers en parallèle via le cluster.
        
        Args:
            exchange_id: Identifiant de l'exchange
            symbols: Liste des symboles (ex: ['BTC/USDT', 'ETH/USDT'])
            config: Configuration optionnelle
            timeout: Timeout en secondes
        
        Returns:
            Dictionnaire avec success, exchange_id, results (dict par symbole) ou error
        """
        # Charger la config si non fournie
        if config is None:
            config = get_exchange_config(exchange_id)
        
        # Soumettre le job
        job = self._submit_job(fetch_multiple_tickers_worker, exchange_id, symbols, config, timeout=timeout)
        
        try:
            # Attendre le résultat
            result = job(timeout=timeout)
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de fetch_multiple_tickers: {e}")
            return {
                'success': False,
                'exchange_id': exchange_id,
                'error': str(e)
            }
    
    def get_cluster_status(self):
        """
        Retourne le statut du cluster.
        
        Utile pour monitorer l'état du cluster et vérifier la disponibilité des nœuds.
        
        Returns:
            Dictionnaire avec le statut du cluster (status, nodes, jobs)
        """
        # Vérifier si le cluster est démarré
        if self.cluster is None:
            return {'status': 'not_started'}
        
        # Retourner le statut du cluster
        return {
            'status': 'running',
            'nodes': len(self.cluster.nodes) if hasattr(self.cluster, 'nodes') else 0,
            'jobs': len(self.cluster.status())  # Nombre de jobs en cours/terminés
        }
    
    def __enter__(self):
        """
        Context manager entry.
        
        Permet d'utiliser le client avec 'with':
        with DispyExchangeClient() as client:
            result = client.fetch_ticker(...)
        """
        # Démarrer le cluster automatiquement
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Context manager exit.
        
        Nettoie automatiquement les ressources quand on sort du bloc 'with'.
        """
        # Arrêter le cluster automatiquement
        self.stop()
