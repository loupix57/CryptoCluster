"""
Client Dispy pour distribuer les tâches sur le cluster Raspberry Pi

Ce module fournit un client haut niveau pour distribuer les tâches de collecte
et stockage sur un cluster Dispy. Il gère la création du cluster, la soumission
des jobs, et la récupération des résultats.

Le client Dispy permet de distribuer des tâches (workers) sur plusieurs
Raspberry Pi en parallèle. Chaque worker est une fonction Python qui sera
exécutée sur un nœud du cluster.

Exemple d'utilisation:
    client = DispyExchangeClient(cluster_nodes=['node6.lan', 'node7.lan'])
    client.start()
    job = client._submit_job(ma_fonction_worker, arg1, arg2)
    result = job()  # Attendre le résultat
    client.stop()
"""

import dispy
import logging
import socket

# Import de la configuration Dispy (qui configure dispy automatiquement)
# La configuration Dispy définit les ports, timeouts, etc.
try:
    from config.dispy_config import LOCAL_IP
except ImportError:
    # Fallback si le module n'existe pas (ne devrait pas arriver en production)
    # On récupère l'IP locale en se connectant à une adresse externe
    def get_local_ip():
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except:
            return "127.0.0.1"
    LOCAL_IP = get_local_ip()

from inventory.nodes import get_master

logger = logging.getLogger(__name__)


class DispyExchangeClient:
    """
    Client pour distribuer les tâches sur le cluster Dispy.
    
    Cette classe encapsule la logique de distribution des tâches sur le cluster.
    Elle permet de répartir les requêtes sur plusieurs nœuds Raspberry Pi
    pour améliorer les performances et la tolérance aux pannes.
    
    Le client gère:
    - La création et la gestion du cluster Dispy
    - La soumission de jobs (tâches) aux nœuds workers
    - La récupération des résultats
    - L'arrêt propre du cluster
    
    Le cluster Dispy fonctionne avec un scheduler (master) qui distribue
    les jobs aux workers disponibles. Les workers exécutent les fonctions
    et retournent les résultats.
    """
    
    def __init__(self, cluster_nodes=None, workers=None, use_remote_scheduler=False):
        """
        Initialise le client Dispy.
        
        Args:
            cluster_nodes: Liste des nœuds du cluster (ex: ['node6.lan', 'node7.lan'])
                          Si None, les nœuds seront chargés depuis inventory/nodes.yaml
            workers: Liste des fonctions worker à distribuer
                    Si None, un cluster vide sera créé (workers ajoutés dynamiquement)
            use_remote_scheduler: Si True, utilise SharedJobCluster pour se connecter
                                 à un scheduler distant (sur le master)
                                 Si False, utilise JobCluster qui démarre un scheduler local
        
        Les workers sont des fonctions Python qui seront exécutées sur les nœuds.
        Elles doivent être sérialisables (picklable) pour être envoyées sur le réseau.
        """
        # Liste des nœuds du cluster (adresses IP ou hostnames)
        self.cluster_nodes = cluster_nodes or []
        
        # Liste des fonctions worker à distribuer
        # Ces fonctions seront exécutées sur les nœuds du cluster
        self.workers = workers or []
        
        # Cluster Dispy (sera créé lors de start())
        # None tant que le cluster n'est pas démarré
        self.cluster = None
        
        # IP locale de cette machine (utilisée par Dispy pour la communication)
        self._local_ip = LOCAL_IP
        
        # Utiliser un scheduler distant ou local
        self.use_remote_scheduler = use_remote_scheduler
        
    def start(self, nodes=None):
        """
        Démarre le cluster Dispy.
        
        Cette méthode crée et démarre le cluster Dispy qui va se connecter
        aux nœuds workers et au scheduler (master).
        
        Args:
            nodes: Liste des nœuds à utiliser (ex: ['node6.lan', 'node7.lan'])
                   Si None, utilise self.cluster_nodes ou charge depuis inventory/nodes.yaml
        
        Le cluster Dispy fonctionne ainsi:
        1. Un scheduler (master) distribue les jobs aux workers
        2. Les workers exécutent les fonctions et retournent les résultats
        3. Le client récupère les résultats via les objets job
        
        Important: Les nœuds workers doivent avoir le scheduler Dispy démarré
        pour que la connexion fonctionne.
        """
        # Vérifier que le cluster n'est pas déjà démarré
        if self.cluster is not None:
            logger.warning("Le cluster est déjà démarré")
            return
        
        # Déterminer quels nœuds utiliser
        # Priorité: nodes fourni > self.cluster_nodes > inventory/nodes.yaml
        nodes_to_use = nodes or self.cluster_nodes
        
        # Si toujours pas de nœuds, charger depuis inventory
        if not nodes_to_use:
            from inventory.nodes import get_workers
            nodes_to_use = get_workers()
            self.cluster_nodes = nodes_to_use
        
        # Vérifier qu'on a au moins un nœud
        if not nodes_to_use:
            logger.error("Aucun nœud disponible pour démarrer le cluster")
            logger.error("Vérifie inventory/nodes.yaml ou fournis des nœuds à __init__()")
            return
        
        # Récupérer le nœud master (scheduler) depuis inventory
        # Le master est le nœud qui coordonne la distribution des jobs
        master = get_master()
        
        # Résoudre l'IP du master si c'est un hostname
        # Dispy a besoin de l'IP, pas du hostname
        try:
            import socket
            master_ip = socket.gethostbyname(master)
        except:
            # Si la résolution échoue, utiliser le hostname tel quel
            master_ip = master
        
        logger.info(f"Démarrage du cluster Dispy avec {len(nodes_to_use)} nœuds")
        logger.info(f"Master (scheduler): {master} ({master_ip})")
        logger.info(f"Nœuds workers: {nodes_to_use}")
        
        # Créer le cluster Dispy
        # Il y a deux options:
        # 1. JobCluster: démarre un scheduler local sur cette machine
        #    - Le scheduler tourne sur self._local_ip:9700
        #    - Les workers doivent pointer vers self._local_ip
        # 2. SharedJobCluster: se connecte à un scheduler distant existant
        #    - Le scheduler tourne déjà sur master_ip:9700
        #    - Les workers doivent pointer vers master_ip
        #    - Plusieurs clients peuvent utiliser le même scheduler
        
        # Dispy n'accepte qu'une seule fonction comme premier argument
        # Pour plusieurs fonctions, on utilise la première comme fonction principale
        # et on passe les autres via le paramètre depends
        if self.workers:
            # Utiliser la première fonction comme fonction principale
            main_worker = self.workers[0]
            # Les autres fonctions seront passées comme dépendances
            other_workers = self.workers[1:] if len(self.workers) > 1 else []
            
            if other_workers:
                logger.info(f"Utilisation de {main_worker.__name__} comme fonction principale")
                logger.info(f"Passage de {len(other_workers)} autres fonctions via depends")
        else:
            # Aucun worker fourni, créer une fonction dummy
            def dummy_worker():
                """Fonction dummy pour initialiser le cluster"""
                pass
            main_worker = dummy_worker
            other_workers = []
            logger.info("Aucun worker fourni, utilisation d'une fonction dummy")
        
        if self.use_remote_scheduler:
            # Utiliser un scheduler distant (sur le master)
            # Les workers doivent avoir DISPY_SCHEDULER_IP=master_ip configuré
            logger.info(f"Utilisation du scheduler distant sur {master} ({master_ip}:9700)")
            
            # Créer le cluster dans un thread avec timeout pour éviter le blocage
            import threading
            import time
            cluster_created = threading.Event()
            cluster_error = [None]
            
            def create_cluster():
                try:
                    logger.info(f"[Thread] Début création SharedJobCluster (scheduler: {master_ip}:9700)")
                    if self.workers:
                        # SharedJobCluster avec workers prédéfinis
                        logger.info(f"[Thread] Création du SharedJobCluster avec {len(self.workers)} workers prédéfinis")
                        self.cluster = dispy.SharedJobCluster(
                            main_worker,  # Fonction principale (une seule)
                            nodes=nodes_to_use,
                            scheduler_host=master_ip,  # IP du scheduler distant
                            depends=other_workers if other_workers else [],  # Autres fonctions via depends
                            reentrant=True,  # Permet d'exécuter plusieurs jobs en parallèle
                            loglevel=logging.INFO
                        )
                        logger.info(f"[Thread] SharedJobCluster créé avec succès")
                    else:
                        # SharedJobCluster vide (workers ajoutés dynamiquement)
                        logger.info("[Thread] Création du SharedJobCluster vide (workers ajoutés dynamiquement)")
                        self.cluster = dispy.SharedJobCluster(
                            main_worker,  # Fonction dummy
                            nodes=nodes_to_use,
                            scheduler_host=master_ip,
                            reentrant=True,
                            loglevel=logging.INFO
                        )
                        logger.info(f"[Thread] SharedJobCluster vide créé avec succès")
                    cluster_created.set()
                except Exception as e:
                    logger.error(f"[Thread] Erreur lors de la création du SharedJobCluster: {e}", exc_info=True)
                    cluster_error[0] = e
                    cluster_created.set()
            
            # Lancer la création dans un thread
            thread = threading.Thread(target=create_cluster, daemon=True)
            thread.start()
            logger.info(f"Thread de création du cluster démarré (ID: {thread.ident})")
            
            # Attendre avec timeout (30 secondes - SharedJobCluster peut prendre du temps)
            # Si un autre client (ex: --only-tickers) est déjà connecté, ça peut prendre plus de temps
            logger.info("⚠️  Si un autre client Dispy est déjà connecté (ex: --only-tickers), la création peut prendre plus de temps")
            logger.info("⏳ Attente de la création du cluster (timeout: 30s)...")
            
            start_wait = time.time()
            if cluster_created.wait(timeout=30):
                elapsed = time.time() - start_wait
                logger.info(f"✅ Cluster créé après {elapsed:.1f}s")
                if cluster_error[0]:
                    logger.error(f"Erreur lors de la création du SharedJobCluster: {cluster_error[0]}")
                    raise cluster_error[0]
                logger.info("✅ SharedJobCluster créé avec succès")
            else:
                elapsed = time.time() - start_wait
                logger.warning(f"⏱️  Timeout après {elapsed:.1f}s - vérification de l'état du thread...")
                
                # Vérifier l'état du thread
                if thread.is_alive():
                    logger.warning(f"⚠️  Le thread de création est toujours actif (ID: {thread.ident})")
                    logger.warning("💡 Le SharedJobCluster est probablement en train de se connecter au scheduler...")
                    logger.warning("💡 Le thread continuera en arrière-plan, mais on ne peut pas attendre indéfiniment")
                else:
                    logger.warning("⚠️  Le thread de création s'est terminé mais le cluster n'a pas été créé")
                    if cluster_error[0]:
                        logger.error(f"❌ Erreur dans le thread: {cluster_error[0]}")
                
                # Vérifier si le cluster a été créé quand même (peut être asynchrone)
                if hasattr(self, 'cluster') and self.cluster is not None:
                    logger.info("✅ SharedJobCluster créé (vérification après timeout)")
                else:
                    # Le cluster n'est pas encore créé
                    logger.error("❌ Le SharedJobCluster n'a pas pu être créé dans les 30 secondes")
                    logger.error("💡 Causes possibles:")
                    logger.error("   - Le scheduler sur node9.lan n'est pas démarré")
                    logger.error("   - Les workers ne sont pas démarrés ou ne pointent pas vers node9.lan")
                    logger.error("   - Un autre client Dispy est actif et bloque la connexion")
                    logger.error("   - Problème de réseau entre le client et le scheduler")
                    # Ne pas lever d'exception, mais le cluster sera None
                    # Le code appelant devra vérifier
        else:
            # Utiliser un scheduler local (sur cette machine)
            # Le scheduler sera démarré automatiquement par JobCluster
            logger.info(f"Utilisation du scheduler local sur {self._local_ip}:9700")
            logger.info("Les workers doivent pointer vers cette IP (DISPY_SCHEDULER_IP)")
            
            if self.workers:
                # JobCluster avec workers prédéfinis
                logger.info(f"Création du JobCluster avec {len(self.workers)} workers prédéfinis")
                self.cluster = dispy.JobCluster(
                    main_worker,  # Fonction principale (une seule)
                    nodes=nodes_to_use,  # Nœuds workers
                    ip_addr=self._local_ip,  # IP de cette machine (où le scheduler tournera)
                    depends=other_workers if other_workers else [],  # Autres fonctions via depends
                    loglevel=logging.INFO  # Niveau de log
                )
            else:
                # JobCluster vide (workers ajoutés dynamiquement)
                logger.info("Création du JobCluster vide (workers ajoutés dynamiquement)")
                self.cluster = dispy.JobCluster(
                    main_worker,  # Fonction dummy
                    nodes=nodes_to_use,
                    ip_addr=self._local_ip,  # IP de cette machine (où le scheduler tournera)
                    loglevel=logging.INFO
                )
        
        logger.info("Cluster Dispy démarré avec succès")
    
    def stop(self, timeout=5):
        """
        Arrête le cluster Dispy proprement.
        
        Cette méthode ferme toutes les connexions aux nœuds et nettoie
        les ressources utilisées par le cluster.
        
        Args:
            timeout: Timeout en secondes pour arrêter le cluster
                    Si les nœuds ne répondent pas dans ce délai, on force l'arrêt
        
        Important: Appelle cette méthode avant de quitter le programme pour
        éviter que des connexions restent ouvertes.
        """
        if self.cluster is None:
            logger.warning("Le cluster n'est pas démarré, rien à arrêter")
            return
        
        logger.info(f"Arrêt du cluster Dispy (timeout: {timeout}s)...")
        
        # Fermer le cluster (déconnecte tous les nœuds)
        self.cluster.close(timeout=timeout)
        
        # Réinitialiser la référence
        self.cluster = None
        
        logger.info("Cluster Dispy arrêté proprement")
    
    def _submit_job(self, worker_func, *args, timeout=None, **kwargs):
        """
        Soumet un job (tâche) au cluster Dispy pour exécution sur un nœud worker.
        
        Cette méthode envoie une fonction worker avec ses arguments à un nœud
        disponible du cluster. Le nœud exécute la fonction et retourne le résultat.
        
        Args:
            worker_func: Fonction Python à exécuter sur le nœud worker
                        Cette fonction doit être sérialisable (picklable)
            *args: Arguments positionnels à passer à worker_func
                   Tous les arguments doivent être sérialisables
            timeout: Timeout en secondes pour l'exécution du job (stocké pour référence)
                    Note: Ne pas passer timeout à cluster.submit() car Dispy le passe
                    directement à la fonction worker, ce qui cause une erreur.
                    Le timeout doit être géré lors de l'appel à job(timeout=...).
            **kwargs: Arguments nommés à passer à worker_func
                     Tous les arguments doivent être sérialisables
                     Le paramètre 'timeout' sera automatiquement retiré de kwargs
        
        Returns:
            Objet job Dispy qui peut être appelé pour obtenir le résultat
            Exemple: result = job(timeout=10)  # Attend le résultat avec timeout
            Retourne None si le cluster n'est pas démarré ou en cas d'erreur
        
        Comment ça fonctionne:
        1. La fonction worker_func est envoyée au nœud via dep=[worker_func]
        2. Les arguments *args et **kwargs (sans timeout) sont envoyés avec
        3. Un nœud disponible exécute worker_func(*args, **kwargs)
        4. Le résultat est retourné via l'objet job
        
        Exemple:
            def ma_fonction(a, b):
                return a + b
            
            job = client._submit_job(ma_fonction, 1, 2, timeout=10)
            result = job(timeout=10)  # result = 3 (timeout géré lors de l'appel)
        """
        # Vérifier que le cluster est démarré
        if self.cluster is None:
            logger.error("Le cluster n'est pas démarré. Appelle start() avant de soumettre des jobs.")
            return None
        
        try:
            # Soumettre le job au cluster
            # Si la fonction worker est déjà passée via depends lors de la création du cluster,
            # elle est déjà disponible sur les nœuds, pas besoin de dep
            # Sinon, on la passe via dep (pour les fonctions ajoutées dynamiquement)
            
            # IMPORTANT: Ne PAS passer timeout à cluster.submit() car Dispy le passe directement
            # à la fonction worker comme argument nommé, ce qui cause une erreur TypeError.
            # Le timeout doit être géré lors de l'appel à job() (voir la documentation Dispy).
            # Retirer timeout et dep de kwargs s'ils y sont (pour éviter qu'ils soient passés à la fonction worker)
            worker_kwargs = {k: v for k, v in kwargs.items() if k not in ('timeout', 'dep')}
            
            # Vérifier si la fonction est dans les workers prédéfinis
            if self.workers:
                main_worker = self.workers[0]
                other_workers = self.workers[1:] if len(self.workers) > 1 else []
                
                # IMPORTANT: Dans Dispy, même si une fonction est dans depends,
                # il faut la passer via dep pour l'appeler. Seule la fonction principale
                # peut être appelée directement sans dep.
                if worker_func == main_worker:
                    # C'est la fonction principale, on peut l'appeler directement
                    # Ne pas passer timeout à submit() - il sera géré lors de l'appel à job()
                    job = self.cluster.submit(*args, **worker_kwargs)
                else:
                    # Même si la fonction est dans depends, il faut la passer via dep
                    # pour que Dispy sache quelle fonction exécuter
                    # Ne pas passer timeout à submit() - il sera géré lors de l'appel à job()
                    job = self.cluster.submit(*args, dep=[worker_func], **worker_kwargs)
            else:
                # Aucun worker prédéfini, toujours passer via dep
                # Ne pas passer timeout à submit() - il sera géré lors de l'appel à job()
                job = self.cluster.submit(*args, dep=[worker_func], **worker_kwargs)
            
            # Stocker le timeout dans l'objet job pour référence future
            # (même si on ne l'utilise pas directement ici, c'est utile pour le debug)
            if timeout is not None and hasattr(job, '__dict__'):
                job._timeout = timeout
            
            # Log du job soumis (niveau debug pour ne pas polluer les logs)
            if job and hasattr(job, 'node'):
                logger.debug(f"Job soumis: {worker_func.__name__} → {job.node}")
            
            return job
            
        except Exception as e:
            # En cas d'erreur (nœud indisponible, problème réseau, etc.)
            logger.error(f"Erreur lors de la soumission du job: {e}")
            logger.error(f"  Fonction: {worker_func.__name__ if hasattr(worker_func, '__name__') else str(worker_func)}")
            logger.error(f"  Args: {args}")
            return None
    
    def get_cluster_status(self):
        """
        Récupère le statut actuel du cluster Dispy.
        
        Cette méthode permet de vérifier quels nœuds sont connectés
        et disponibles pour exécuter des jobs.
        
        Returns:
            Dictionnaire avec les informations du cluster:
            {
                'status': 'running' ou 'not_started',
                'nodes': Liste des statuts des nœuds (si running),
                'num_nodes': Nombre de nœuds connectés (si running)
            }
        
        Exemple d'utilisation:
            status = client.get_cluster_status()
            if status['status'] == 'running':
                print(f"{status['num_nodes']} nœuds connectés")
        """
        # Si le cluster n'est pas démarré
        if self.cluster is None:
            return {
                'status': 'not_started',
                'nodes': []
            }
        
        # Récupérer le statut des nœuds
        # cluster.status() retourne un objet ClusterStatus avec un attribut nodes (liste)
        cluster_status_obj = self.cluster.status()
        
        # Extraire les informations des nœuds
        nodes_list = []
        if hasattr(cluster_status_obj, 'nodes') and cluster_status_obj.nodes:
            for node_obj in cluster_status_obj.nodes:
                node_info = {
                    'name': getattr(node_obj, 'name', 'Unknown'),
                    'ip_addr': getattr(node_obj, 'ip_addr', 'Unknown'),
                    'port': getattr(node_obj, 'port', 'Unknown'),
                    'avail_cpus': getattr(node_obj, 'avail_cpus', 'Unknown'),
                    'status': getattr(node_obj, 'status', 'Unknown')
                }
                nodes_list.append(node_info)
        
        return {
            'status': 'running',
            'nodes': nodes_list,  # Liste des infos de chaque nœud
            'num_nodes': len(nodes_list)  # Nombre de nœuds connectés
        }

