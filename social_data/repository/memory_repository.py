"""
Repository en mémoire (implémentation simple)
Peut être étendu avec Redis ou une base de données
"""

import logging
from social_data.repository.social_repository import SocialRepository

logger = logging.getLogger(__name__)


class MemoryRepository(SocialRepository):
    """
    Implémentation simple du repository en mémoire.
    
    Stocke les données dans un dictionnaire Python.
    Peut être remplacé par RedisRepository ou DatabaseRepository.
    """
    
    def __init__(self):
        """Initialise le repository en mémoire."""
        self._storage = {}
        logger.info("MemoryRepository initialisé")
    
    def save(self, key, data):
        """Sauvegarde des données en mémoire."""
        self._storage[key] = data
        logger.debug(f"Données sauvegardées avec la clé: {key}")
    
    def get(self, key):
        """Récupère des données depuis la mémoire."""
        return self._storage.get(key)
    
    def delete(self, key):
        """Supprime des données de la mémoire."""
        if key in self._storage:
            del self._storage[key]
            logger.debug(f"Données supprimées avec la clé: {key}")
    
    def exists(self, key):
        """Vérifie si des données existent."""
        return key in self._storage
    
    def list_keys(self, pattern=None):
        """
        Liste les clés disponibles.
        
        Args:
            pattern: Pattern simple (contient) pour filtrer les clés
        
        Returns:
            Liste des clés correspondantes
        """
        keys = list(self._storage.keys())
        
        if pattern:
            keys = [k for k in keys if pattern in k]
        
        return keys
    
    def clear(self):
        """Vide tout le repository."""
        self._storage.clear()
        logger.info("MemoryRepository vidé")

