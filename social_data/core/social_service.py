"""
Service principal pour collecter et gérer les données sociales.
"""

import logging
from datetime import datetime
from social_data.core.social_factory import SocialFactory

logger = logging.getLogger(__name__)


class SocialService:
    """
    Service principal pour collecter et gérer les données sociales.
    
    Ce service orchestre :
    - Les différents providers de données sociales
    - L'agrégation des données de différentes sources
    - Le filtrage et la normalisation des résultats
    """
    
    def __init__(self, providers_config=None):
        """
        Initialise le service avec les providers configurés.
        
        Args:
            providers_config: Dictionnaire avec les configurations par provider
        """
        self.providers_config = providers_config or {}
        self.providers = SocialFactory.create_all_providers(self.providers_config)
        
        logger.info(f"SocialService initialisé avec {len(self.providers)} providers")
    
    def search(self, query, providers=None, limit=50, since=None, until=None):
        """
        Recherche des contenus liés à une requête sur tous les providers.
        
        Args:
            query: Terme de recherche (ex: 'bitcoin', 'BTC', 'ethereum')
            providers: Liste de providers à utiliser (None = tous)
            limit: Nombre maximum de résultats par provider
            since: Date de début (datetime ou string ISO)
            until: Date de fin (datetime ou string ISO)
        
        Returns:
            Dictionnaire avec les résultats par provider
        """
        logger.info(f"Recherche '{query}' sur les réseaux sociaux")
        
        results = {
            "query": query,
            "sources": {},
            "collected_at": datetime.utcnow().isoformat(),
        }
        
        # Si aucun provider spécifié, utiliser tous les providers disponibles
        providers_to_use = providers or list(self.providers.keys())
        
        # Collecter depuis chaque provider
        for provider_name in providers_to_use:
            if provider_name not in self.providers:
                logger.warning(f"Provider '{provider_name}' non disponible")
                continue
            
            provider = self.providers[provider_name]
            try:
                logger.debug(f"Recherche depuis {provider_name} pour '{query}'")
                data = provider.search(query, limit=limit, since=since, until=until)
                
                if data:
                    results["sources"][provider_name] = {
                        "count": len(data),
                        "data": data
                    }
                else:
                    results["sources"][provider_name] = {
                        "count": 0,
                        "data": []
                    }
                    
            except Exception as e:
                logger.error(f"Erreur recherche depuis {provider_name} pour '{query}': {e}")
                results["sources"][provider_name] = {
                    "error": str(e),
                    "count": 0,
                    "data": []
                }
        
        return results
    
    def search_by_symbol(self, symbol, providers=None, limit=50, since=None, until=None):
        """
        Recherche des contenus pour un symbole crypto spécifique.
        
        Args:
            symbol: Symbole de la crypto (ex: 'BTC', 'ETH', 'bitcoin')
            providers: Liste de providers à utiliser (None = tous)
            limit: Nombre maximum de résultats par provider
            since: Date de début (datetime ou string ISO)
            until: Date de fin (datetime ou string ISO)
        
        Returns:
            Dictionnaire avec les résultats par provider
        """
        # Construire une requête optimisée pour le symbole
        query = symbol.upper()
        
        # Si c'est un symbole court, ajouter aussi le nom complet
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
        
        return self.search(query, providers=providers, limit=limit, since=since, until=until)
    
    def get_providers(self):
        """Retourne la liste des providers disponibles."""
        return list(self.providers.keys())
    
    def close(self):
        """Ferme toutes les connexions aux providers."""
        for provider in self.providers.values():
            provider.close()
        self.providers = {}

