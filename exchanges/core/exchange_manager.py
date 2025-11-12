"""
Gestionnaire centralisé des exchanges
Pattern Singleton pour une instance unique partagée

Ce module implémente un gestionnaire centralisé qui maintient une seule instance
de tous les exchanges utilisés dans l'application. Cela permet d'éviter de créer
plusieurs connexions au même exchange.
"""

import logging
from .exchange_factory import ExchangeFactory
from .base_exchange import BaseExchange

# Logger pour tracer les opérations
logger = logging.getLogger(__name__)


class ExchangeManager:
    """
    Gestionnaire centralisé pour les exchanges CCXT.
    
    Cette classe utilise le pattern Singleton pour garantir qu'il n'y a qu'une
    seule instance du gestionnaire dans toute l'application. Elle maintient
    un registre de tous les exchanges créés.
    """
    
    # Variable de classe pour stocker l'instance unique (pattern Singleton)
    _instance = None
    # Flag pour savoir si l'instance a été initialisée
    _initialized = False
    
    def __new__(cls):
        """
        Pattern Singleton - garantit une seule instance.
        
        Cette méthode est appelée avant __init__ et permet de retourner
        toujours la même instance si elle existe déjà.
        """
        if cls._instance is None:
            # Créer une nouvelle instance si elle n'existe pas
            cls._instance = super(ExchangeManager, cls).__new__(cls)
        # Retourner toujours la même instance
        return cls._instance
    
    def __init__(self):
        """
        Initialise le gestionnaire.
        
        Ne s'exécute qu'une seule fois grâce au flag _initialized.
        Initialise les structures de données pour stocker les exchanges.
        """
        if not ExchangeManager._initialized:
            # Dictionnaire pour stocker les exchanges: {exchange_id: exchange_instance}
            self.exchanges = {}
            # Liste des exchanges qui sont initialisés avec succès
            self._active_exchanges = []
            # Marquer comme initialisé
            ExchangeManager._initialized = True
            logger.info("ExchangeManager initialisé")
    
    def register_exchange(self, exchange_id, config=None, auto_init=True):
        """
        Enregistre un nouvel exchange.
        
        Cette méthode crée et enregistre un exchange. Si l'exchange existe déjà,
        retourne l'instance existante. Peut initialiser automatiquement l'exchange.
        
        Args:
            exchange_id: Identifiant de l'exchange (ex: 'binance')
            config: Configuration optionnelle (dictionnaire). Si None, charge depuis .env
            auto_init: Si True, initialise automatiquement l'exchange après création
        
        Returns:
            Instance de BaseExchange (l'exchange créé ou existant)
        """
        # Vérifier si l'exchange est déjà enregistré
        if exchange_id in self.exchanges:
            logger.warning(f"Exchange {exchange_id} déjà enregistré, réutilisation de l'instance")
            # Retourner l'instance existante
            return self.exchanges[exchange_id]
        
        # Créer une nouvelle instance via la factory
        exchange = ExchangeFactory.create(exchange_id, config)
        # L'enregistrer dans le dictionnaire
        self.exchanges[exchange_id] = exchange
        
        # Initialiser automatiquement si demandé
        if auto_init:
            # Tenter l'initialisation
            if exchange.initialize():
                # Ajouter à la liste des exchanges actifs si succès
                self._active_exchanges.append(exchange_id)
                logger.info(f"Exchange {exchange_id} enregistré et initialisé")
            else:
                # Logger un avertissement si échec
                logger.warning(f"Exchange {exchange_id} enregistré mais échec de l'initialisation")
        
        return exchange
    
    def register_multiple(self, exchange_ids, configs=None, auto_init=True):
        """
        Enregistre plusieurs exchanges en une fois.
        
        Utile quand on veut gérer plusieurs exchanges simultanément.
        Continue même si un exchange échoue (logger l'erreur).
        
        Args:
            exchange_ids: Liste des identifiants d'exchanges (ex: ['binance', 'kraken'])
            configs: Dictionnaire optionnel {exchange_id: config} pour configurer chaque exchange
            auto_init: Si True, initialise automatiquement les exchanges
        
        Returns:
            Dictionnaire {exchange_id: BaseExchange} avec les exchanges enregistrés
        """
        registered = {}
        
        # Enregistrer chaque exchange un par un
        for exchange_id in exchange_ids:
            try:
                # Récupérer la config spécifique si fournie
                config = configs.get(exchange_id) if configs else None
                # Enregistrer l'exchange
                exchange = self.register_exchange(exchange_id, config, auto_init)
                # L'ajouter au résultat
                registered[exchange_id] = exchange
            except Exception as e:
                # Logger l'erreur mais continuer avec les autres
                logger.error(f"Erreur lors de l'enregistrement de {exchange_id}: {e}")
        
        return registered
    
    def get_exchange(self, exchange_id):
        """
        Récupère un exchange enregistré.
        
        Args:
            exchange_id: Identifiant de l'exchange
        
        Returns:
            Instance de BaseExchange ou None si non trouvé
        """
        # Utiliser .get() pour retourner None si l'exchange n'existe pas
        return self.exchanges.get(exchange_id)
    
    def get_active_exchanges(self):
        """
        Retourne la liste des exchanges actifs (initialisés avec succès).
        
        Returns:
            Liste des identifiants d'exchanges actifs
        """
        # Retourner une copie pour éviter que la liste originale soit modifiée
        return self._active_exchanges.copy()
    
    def initialize_exchange(self, exchange_id):
        """
        Initialise un exchange enregistré qui ne l'était pas encore.
        
        Utile pour initialiser un exchange qui a été créé avec auto_init=False.
        
        Args:
            exchange_id: Identifiant de l'exchange
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        # Récupérer l'exchange
        exchange = self.get_exchange(exchange_id)
        if exchange is None:
            logger.error(f"Exchange {exchange_id} non trouvé")
            return False
        
        # Vérifier si déjà initialisé
        if exchange.is_initialized:
            logger.info(f"Exchange {exchange_id} déjà initialisé")
            return True
        
        # Tenter l'initialisation
        if exchange.initialize():
            # Ajouter à la liste des actifs si pas déjà dedans
            if exchange_id not in self._active_exchanges:
                self._active_exchanges.append(exchange_id)
            logger.info(f"Exchange {exchange_id} initialisé avec succès")
            return True
        else:
            logger.error(f"Échec de l'initialisation de {exchange_id}")
            return False
    
    def close_exchange(self, exchange_id):
        """
        Ferme la connexion d'un exchange.
        
        Nettoie les ressources et retire l'exchange de la liste des actifs.
        
        Args:
            exchange_id: Identifiant de l'exchange à fermer
        """
        # Récupérer l'exchange
        exchange = self.get_exchange(exchange_id)
        if exchange:
            # Fermer la connexion
            exchange.close()
            # Retirer de la liste des actifs
            if exchange_id in self._active_exchanges:
                self._active_exchanges.remove(exchange_id)
            logger.info(f"Exchange {exchange_id} fermé")
    
    def close_all(self):
        """
        Ferme toutes les connexions de tous les exchanges.
        
        Utile pour nettoyer proprement à la fin de l'application.
        """
        # Parcourir tous les exchanges enregistrés
        # Utiliser list() pour créer une copie de la liste des clés
        # (car on ne peut pas modifier un dict pendant qu'on itère dessus)
        for exchange_id in list(self.exchanges.keys()):
            self.close_exchange(exchange_id)
        logger.info("Tous les exchanges fermés")
    
    def list_exchanges(self):
        """
        Retourne la liste de tous les exchanges enregistrés.
        
        Returns:
            Liste des identifiants d'exchanges enregistrés (même non initialisés)
        """
        return list(self.exchanges.keys())
    
    def is_available(self, exchange_id):
        """
        Vérifie si un exchange est disponible et initialisé.
        
        Un exchange est disponible s'il est enregistré ET initialisé avec succès.
        
        Args:
            exchange_id: Identifiant de l'exchange à vérifier
        
        Returns:
            True si l'exchange est disponible, False sinon
        """
        # Récupérer l'exchange
        exchange = self.get_exchange(exchange_id)
        # Vérifier qu'il existe et qu'il est initialisé
        return exchange is not None and exchange.is_initialized
