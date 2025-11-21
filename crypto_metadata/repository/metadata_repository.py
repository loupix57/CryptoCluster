"""
Repository pour la gestion des métadonnées crypto
Pattern Repository pour abstraire la couche de stockage
"""

import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class MetadataRepository:
    """
    Repository pour gérer le stockage et la récupération des métadonnées.
    
    Cette classe abstrait la couche de stockage, permettant de changer
    facilement de backend (Redis, InfluxDB, base de données, fichiers, etc.)
    """
    
    def __init__(self, storage_backend=None):
        """
        Initialise le repository.
        
        Args:
            storage_backend: Backend de stockage (Redis, InfluxDB, etc.)
                            Si None, utilise un stockage en mémoire
        """
        self.storage = storage_backend
        self._memory_cache = {}  # Cache en mémoire par défaut
    
    def save(self, symbol, metadata):
        """
        Sauvegarde les métadonnées pour un symbole.
        
        Args:
            symbol: Symbole de la crypto
            metadata: Dictionnaire avec les métadonnées
        
        Returns:
            True si la sauvegarde réussit, False sinon
        """
        try:
            # Ajouter un timestamp
            metadata["_saved_at"] = datetime.utcnow().isoformat()
            metadata["_symbol"] = symbol.upper()
            
            if self.storage:
                # Utiliser le backend de stockage
                return self._save_to_backend(symbol, metadata)
            else:
                # Utiliser le cache en mémoire
                self._memory_cache[symbol.upper()] = metadata
                return True
                
        except Exception as e:
            logger.error(f"Erreur sauvegarde métadonnées pour {symbol}: {e}")
            return False
    
    def get(self, symbol):
        """
        Récupère les métadonnées pour un symbole.
        
        Args:
            symbol: Symbole de la crypto
        
        Returns:
            Dictionnaire avec les métadonnées ou None si non trouvé
        """
        try:
            if self.storage:
                return self._get_from_backend(symbol)
            else:
                return self._memory_cache.get(symbol.upper())
                
        except Exception as e:
            logger.error(f"Erreur récupération métadonnées pour {symbol}: {e}")
            return None
    
    def get_all(self):
        """
        Récupère toutes les métadonnées sauvegardées.
        
        Returns:
            Liste de dictionnaires avec les métadonnées
        """
        try:
            if self.storage:
                return self._get_all_from_backend()
            else:
                return list(self._memory_cache.values())
                
        except Exception as e:
            logger.error(f"Erreur récupération toutes métadonnées: {e}")
            return []
    
    def exists(self, symbol):
        """
        Vérifie si des métadonnées existent pour un symbole.
        
        Args:
            symbol: Symbole de la crypto
        
        Returns:
            True si des métadonnées existent, False sinon
        """
        return self.get(symbol) is not None
    
    def delete(self, symbol):
        """
        Supprime les métadonnées pour un symbole.
        
        Args:
            symbol: Symbole de la crypto
        
        Returns:
            True si la suppression réussit, False sinon
        """
        try:
            if self.storage:
                return self._delete_from_backend(symbol)
            else:
                if symbol.upper() in self._memory_cache:
                    del self._memory_cache[symbol.upper()]
                    return True
                return False
                
        except Exception as e:
            logger.error(f"Erreur suppression métadonnées pour {symbol}: {e}")
            return False
    
    def _save_to_backend(self, symbol, metadata):
        """
        Sauvegarde dans le backend de stockage.
        
        À implémenter selon le backend utilisé (Redis, InfluxDB, etc.)
        """
        # Placeholder - à implémenter selon le backend
        logger.debug(f"Sauvegarde dans backend pour {symbol}")
        return True
    
    def _get_from_backend(self, symbol):
        """
        Récupère depuis le backend de stockage.
        
        À implémenter selon le backend utilisé.
        """
        # Placeholder - à implémenter selon le backend
        logger.debug(f"Récupération depuis backend pour {symbol}")
        return None
    
    def _get_all_from_backend(self):
        """Récupère toutes les métadonnées depuis le backend."""
        # Placeholder - à implémenter selon le backend
        return []
    
    def _delete_from_backend(self, symbol):
        """Supprime depuis le backend."""
        # Placeholder - à implémenter selon le backend
        return True

