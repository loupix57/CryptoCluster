"""
Decorator pour ajouter un système de cache aux providers
Utilise un cache en mémoire simple (peut être étendu avec Redis)
"""

import hashlib
import json
import logging
from datetime import datetime, timedelta
from social_data.decorators.base_decorator import BaseProviderDecorator

logger = logging.getLogger(__name__)


class CacheDecorator(BaseProviderDecorator):
    """
    Decorator qui ajoute un système de cache aux providers.
    
    Cache les résultats des recherches pour éviter les appels API répétés.
    Le cache est basé sur la requête, les paramètres et le provider.
    """
    
    def __init__(self, provider, config=None):
        """
        Initialise le decorator de cache.
        
        Args:
            provider: Provider à envelopper
            config: Configuration avec 'ttl' (time to live en secondes, défaut 300)
        """
        super().__init__(provider, config)
        self.ttl = self._provider_config.get("ttl", 300)  # 5 minutes par défaut
        self._cache = {}  # Cache en mémoire simple
    
    def _generate_cache_key(self, query, limit, since, until):
        """
        Génère une clé de cache unique pour une requête.
        
        Args:
            query: Terme de recherche
            limit: Nombre de résultats
            since: Date de début
            until: Date de fin
        
        Returns:
            String hash de la clé
        """
        # Créer un dictionnaire avec tous les paramètres
        cache_data = {
            "provider": self._provider.name,
            "query": query,
            "limit": limit,
            "since": since.isoformat() if isinstance(since, datetime) else since,
            "until": until.isoformat() if isinstance(until, datetime) else until
        }
        
        # Convertir en JSON et hasher
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def _is_cache_valid(self, cache_entry):
        """
        Vérifie si une entrée de cache est encore valide.
        
        Args:
            cache_entry: Dictionnaire avec 'data' et 'timestamp'
        
        Returns:
            True si le cache est valide, False sinon
        """
        if not cache_entry:
            return False
        
        timestamp = cache_entry.get("timestamp")
        if not timestamp:
            return False
        
        # Convertir le timestamp en datetime si c'est une string
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp)
            except:
                return False
        
        # Vérifier si le cache n'a pas expiré
        age = (datetime.utcnow() - timestamp).total_seconds()
        return age < self.ttl
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche avec cache.
        
        Vérifie d'abord le cache, sinon appelle le provider
        et met en cache le résultat.
        """
        # Générer la clé de cache
        cache_key = self._generate_cache_key(query, limit, since, until)
        
        # Vérifier le cache
        cache_entry = self._cache.get(cache_key)
        if self._is_cache_valid(cache_entry):
            logger.debug(f"Cache hit pour '{query}' sur {self._provider.name}")
            return cache_entry["data"]
        
        # Cache miss ou expiré, appeler le provider
        logger.debug(f"Cache miss pour '{query}' sur {self._provider.name}")
        data = self._provider.search(query, limit=limit, since=since, until=until)
        
        # Mettre en cache
        self._cache[cache_key] = {
            "data": data,
            "timestamp": datetime.utcnow()
        }
        
        return data
    
    def clear_cache(self):
        """Vide le cache."""
        self._cache.clear()
        logger.info(f"Cache vidé pour {self._provider.name}")
    
    def get_cache_stats(self):
        """
        Retourne des statistiques sur le cache.
        
        Returns:
            Dictionnaire avec le nombre d'entrées et la taille
        """
        valid_entries = sum(1 for entry in self._cache.values() if self._is_cache_valid(entry))
        return {
            "total_entries": len(self._cache),
            "valid_entries": valid_entries,
            "expired_entries": len(self._cache) - valid_entries
        }

