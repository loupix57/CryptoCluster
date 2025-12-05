"""
Builder pour construire des requêtes de recherche complexes
Pattern Builder pour une construction fluide et lisible
"""

from datetime import datetime
from typing import List, Optional


class SearchBuilder:
    """
    Builder pour construire des requêtes de recherche de manière fluide.
    
    Permet de construire des requêtes complexes étape par étape
    avec une syntaxe claire et lisible.
    
    Exemple:
        builder = SearchBuilder()
        query = (builder
            .query("bitcoin")
            .or_query("BTC")
            .providers(["twitter", "reddit"])
            .limit(100)
            .since(datetime.now() - timedelta(days=7))
            .build())
    """
    
    def __init__(self):
        """Initialise le builder avec des valeurs par défaut."""
        self._query = None
        self._providers = None
        self._limit = 50
        self._since = None
        self._until = None
        self._filters = []
    
    def query(self, query: str):
        """
        Définit la requête principale.
        
        Args:
            query: Terme de recherche
        
        Returns:
            Self pour chaînage
        """
        self._query = query
        return self
    
    def or_query(self, additional_query: str):
        """
        Ajoute une requête alternative avec OR.
        
        Args:
            additional_query: Terme de recherche supplémentaire
        
        Returns:
            Self pour chaînage
        """
        if self._query:
            self._query = f"{self._query} OR {additional_query}"
        else:
            self._query = additional_query
        return self
    
    def and_query(self, additional_query: str):
        """
        Ajoute une requête avec AND.
        
        Args:
            additional_query: Terme de recherche supplémentaire
        
        Returns:
            Self pour chaînage
        """
        if self._query:
            self._query = f"{self._query} AND {additional_query}"
        else:
            self._query = additional_query
        return self
    
    def providers(self, providers: List[str]):
        """
        Définit les providers à utiliser.
        
        Args:
            providers: Liste des noms de providers
        
        Returns:
            Self pour chaînage
        """
        self._providers = providers
        return self
    
    def limit(self, limit: int):
        """
        Définit le nombre maximum de résultats.
        
        Args:
            limit: Nombre maximum de résultats par provider
        
        Returns:
            Self pour chaînage
        """
        self._limit = limit
        return self
    
    def since(self, since: datetime):
        """
        Définit la date de début.
        
        Args:
            since: Date de début (datetime)
        
        Returns:
            Self pour chaînage
        """
        self._since = since
        return self
    
    def until(self, until: datetime):
        """
        Définit la date de fin.
        
        Args:
            until: Date de fin (datetime)
        
        Returns:
            Self pour chaînage
        """
        self._until = until
        return self
    
    def filter(self, filter_func):
        """
        Ajoute un filtre personnalisé.
        
        Args:
            filter_func: Fonction qui prend un item et retourne True/False
        
        Returns:
            Self pour chaînage
        """
        self._filters.append(filter_func)
        return self
    
    def build(self):
        """
        Construit le dictionnaire de requête final.
        
        Returns:
            Dictionnaire avec tous les paramètres de recherche
        """
        if not self._query:
            raise ValueError("La requête (query) est obligatoire")
        
        result = {
            "query": self._query,
            "limit": self._limit
        }
        
        if self._providers:
            result["providers"] = self._providers
        
        if self._since:
            result["since"] = self._since
        
        if self._until:
            result["until"] = self._until
        
        if self._filters:
            result["filters"] = self._filters
        
        return result
    
    def reset(self):
        """Réinitialise le builder."""
        self._query = None
        self._providers = None
        self._limit = 50
        self._since = None
        self._until = None
        self._filters = []
        return self

