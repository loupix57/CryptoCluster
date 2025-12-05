"""
Service amélioré avec tous les design patterns intégrés
"""

import logging
from datetime import datetime
from social_data.core.social_factory import SocialFactory
from social_data.decorators import CacheDecorator, RateLimitDecorator, RetryDecorator, LoggingDecorator
from social_data.repository import MemoryRepository
from social_data.observers import SocialSubject
from social_data.processors import FilterProcessor, NormalizeProcessor, SentimentProcessor

logger = logging.getLogger(__name__)


class EnhancedSocialService:
    """
    Service amélioré qui utilise tous les design patterns.
    
    Intègre :
    - Decorators (cache, rate limiting, retry, logging)
    - Repository (stockage)
    - Observer (notifications)
    - Processors (traitement des données)
    """
    
    def __init__(self, providers_config=None, use_decorators=True, repository=None, processors=None):
        """
        Initialise le service amélioré.
        
        Args:
            providers_config: Configuration des providers
            use_decorators: Si True, applique les decorators aux providers
            repository: Repository pour le stockage (None = MemoryRepository)
            processors: Liste de processors pour le traitement (None = défaut)
        """
        self.providers_config = providers_config or {}
        self.use_decorators = use_decorators
        self.repository = repository or MemoryRepository()
        self.subject = SocialSubject()
        
        # Créer les providers avec decorators si demandé
        self.providers = self._create_providers()
        
        # Configurer les processors
        if processors is None:
            # Chaîne par défaut : Normalize -> Filter -> Sentiment
            normalize = NormalizeProcessor()
            filter_proc = FilterProcessor(min_score=0)
            sentiment = SentimentProcessor()
            
            normalize.set_next(filter_proc)
            filter_proc.set_next(sentiment)
            self.processors = normalize
        else:
            self.processors = processors
        
        logger.info(f"EnhancedSocialService initialisé avec {len(self.providers)} providers")
    
    def _create_providers(self):
        """Crée les providers avec decorators si activé."""
        providers = SocialFactory.create_all_providers(self.providers_config)
        
        if not self.use_decorators:
            return providers
        
        # Appliquer les decorators à chaque provider
        decorated_providers = {}
        
        for name, provider in providers.items():
            # Créer la chaîne de decorators
            # Ordre : Retry -> RateLimit -> Cache -> Logging
            decorated = provider
            
            # Retry (le plus interne)
            retry_config = self.providers_config.get(name, {}).get("retry", {})
            decorated = RetryDecorator(decorated, retry_config)
            
            # Rate Limit
            rate_limit_config = self.providers_config.get(name, {}).get("rate_limit", {})
            decorated = RateLimitDecorator(decorated, rate_limit_config)
            
            # Cache (le plus externe)
            cache_config = self.providers_config.get(name, {}).get("cache", {})
            decorated = CacheDecorator(decorated, cache_config)
            
            # Logging
            logging_config = self.providers_config.get(name, {}).get("logging", {})
            decorated = LoggingDecorator(decorated, logging_config)
            
            decorated_providers[name] = decorated
        
        return decorated_providers
    
    def search(self, query, providers=None, limit=50, since=None, until=None, process=True, save=False):
        """
        Recherche avec tous les patterns intégrés.
        
        Args:
            query: Terme de recherche
            providers: Liste de providers (None = tous)
            limit: Nombre maximum de résultats
            since: Date de début
            until: Date de fin
            process: Si True, applique les processors
            save: Si True, sauvegarde dans le repository
        
        Returns:
            Dictionnaire avec les résultats
        """
        logger.info(f"Recherche '{query}' avec EnhancedSocialService")
        
        results = {
            "query": query,
            "sources": {},
            "collected_at": datetime.utcnow().isoformat(),
        }
        
        providers_to_use = providers or list(self.providers.keys())
        
        for provider_name in providers_to_use:
            if provider_name not in self.providers:
                logger.warning(f"Provider '{provider_name}' non disponible")
                continue
            
            provider = self.providers[provider_name]
            
            try:
                # Rechercher
                data = provider.search(query, limit=limit, since=since, until=until)
                
                # Traiter avec les processors
                if process and data:
                    data = self.processors.process(data)
                
                # Sauvegarder si demandé
                if save and data:
                    cache_key = f"{provider_name}:{query}:{limit}"
                    self.repository.save(cache_key, data)
                
                # Notifier les observers
                if data:
                    self.subject.notify_data_collected(provider_name, query, data)
                
                results["sources"][provider_name] = {
                    "count": len(data) if data else 0,
                    "data": data or []
                }
                
            except Exception as e:
                logger.error(f"Erreur recherche depuis {provider_name}: {e}")
                self.subject.notify_error(provider_name, query, str(e))
                
                results["sources"][provider_name] = {
                    "error": str(e),
                    "count": 0,
                    "data": []
                }
        
        return results
    
    def search_by_symbol(self, symbol, **kwargs):
        """Recherche par symbole crypto."""
        # Construire la requête optimisée
        query = symbol.upper()
        
        symbol_mapping = {
            "BTC": "bitcoin",
            "ETH": "ethereum",
            "BNB": "binance coin",
            "SOL": "solana",
            "XRP": "ripple",
            "ADA": "cardano",
            "DOT": "polkadot",
            "MATIC": "polygon",
            "LINK": "chainlink",
            "AVAX": "avalanche",
            "UNI": "uniswap",
            "LTC": "litecoin",
            "ATOM": "cosmos"
        }
        
        if symbol.upper() in symbol_mapping:
            query = f"{query} OR {symbol_mapping[symbol.upper()]}"
        
        return self.search(query, **kwargs)
    
    def attach_observer(self, observer):
        """Attache un observer."""
        self.subject.attach(observer)
    
    def detach_observer(self, observer):
        """Détache un observer."""
        self.subject.detach(observer)
    
    def get_providers(self):
        """Retourne la liste des providers."""
        return list(self.providers.keys())
    
    def close(self):
        """Ferme toutes les connexions."""
        for provider in self.providers.values():
            provider.close()
        self.providers = {}

