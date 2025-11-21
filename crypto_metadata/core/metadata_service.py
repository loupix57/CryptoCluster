"""
Service principal pour la collecte de métadonnées crypto
Orchestre les différents providers et le repository
"""

import logging
from crypto_metadata.core.metadata_factory import MetadataFactory
from crypto_metadata.repository.metadata_repository import MetadataRepository

logger = logging.getLogger(__name__)


class MetadataService:
    """
    Service principal pour collecter et gérer les métadonnées crypto.
    
    Ce service orchestre :
    - Les différents providers de données
    - Le repository pour le stockage
    - L'agrégation des données de différentes sources
    """
    
    def __init__(self, providers_config=None, repository=None):
        """
        Initialise le service de métadonnées.
        
        Args:
            providers_config: Configuration des providers
                            Ex: {"coingecko": {"api_key": "..."}, "etherscan": {"api_key": "..."}}
            repository: Repository pour le stockage (optionnel, utilise un cache mémoire par défaut)
        """
        self.providers = MetadataFactory.create_all_providers(providers_config)
        self.repository = repository or MetadataRepository()
        
        logger.info(f"MetadataService initialisé avec {len(self.providers)} providers")
    
    def collect_metadata(self, symbol, save=True):
        """
        Collecte les métadonnées pour un symbole depuis tous les providers.
        
        Args:
            symbol: Symbole de la crypto (ex: 'BTC', 'ETH')
            save: Si True, sauvegarde les métadonnées dans le repository
        
        Returns:
            Dictionnaire agrégé avec toutes les métadonnées
        """
        logger.info(f"Collecte des métadonnées pour {symbol}")
        
        aggregated_metadata = {
            "symbol": symbol.upper(),
            "sources": {},
            "collected_at": None,
        }
        
        # Collecter depuis chaque provider
        for provider_name, provider in self.providers.items():
            try:
                logger.debug(f"Collecte depuis {provider_name} pour {symbol}")
                metadata = provider.fetch_metadata(symbol)
                
                if metadata:
                    aggregated_metadata["sources"][provider_name] = metadata
                    
            except Exception as e:
                logger.error(f"Erreur collecte depuis {provider_name} pour {symbol}: {e}")
                aggregated_metadata["sources"][provider_name] = {"error": str(e)}
        
        # Fusionner les données de manière intelligente
        merged_metadata = self._merge_metadata(aggregated_metadata)
        
        # Ajouter un timestamp
        from datetime import datetime
        merged_metadata["collected_at"] = datetime.utcnow().isoformat()
        
        # Sauvegarder si demandé
        if save:
            self.repository.save(symbol, merged_metadata)
        
        return merged_metadata
    
    def _merge_metadata(self, aggregated):
        """
        Fusionne les métadonnées de différentes sources.
        
        Args:
            aggregated: Dictionnaire avec les métadonnées par source
        
        Returns:
            Dictionnaire fusionné avec toutes les métadonnées
        """
        merged = {
            "symbol": aggregated.get("symbol", ""),
            "collected_at": aggregated.get("collected_at"),
        }
        
        sources = aggregated.get("sources", {})
        
        # Fusionner les données de CoinGecko (source principale)
        if "coingecko" in sources:
            cg_data = sources["coingecko"]
            merged.update({
                "name": cg_data.get("name"),
                "symbol": cg_data.get("symbol") or merged.get("symbol"),
                "coingecko_id": cg_data.get("coingecko_id"),
                
                # Market data
                "market_cap": cg_data.get("market_cap"),
                "current_price": cg_data.get("current_price"),
                "total_volume": cg_data.get("total_volume"),
                "price_change_24h": cg_data.get("price_change_24h"),
                
                # Informations générales
                "description": cg_data.get("description"),
                "homepage": cg_data.get("homepage"),
                "genesis_date": cg_data.get("genesis_date"),
                "categories": cg_data.get("categories", []),
                
                # Données techniques
                "hashing_algorithm": cg_data.get("hashing_algorithm"),
                "consensus_algorithm": cg_data.get("consensus_algorithm"),
                "proof_type": cg_data.get("proof_type"),
                
                # Réseaux sociaux
                "twitter_handle": cg_data.get("twitter_handle"),
                "github_repo": cg_data.get("github_repo"),
                
                # Contrats blockchain
                "platforms": cg_data.get("platforms", {}),
            })
        
        # Ajouter les contrats depuis Etherscan
        if "etherscan" in sources:
            es_data = sources["etherscan"]
            merged["contracts"] = es_data.get("contracts", [])
            merged["contract_count"] = len(es_data.get("contracts", []))
        
        # Ajouter les brevets
        if "patent" in sources:
            patent_data = sources["patent"]
            merged["patents"] = patent_data.get("patents", [])
            merged["patent_count"] = patent_data.get("patent_count", 0)
        
        # Ajouter les relations entre cryptos
        if "relationships" in sources:
            rel_data = sources["relationships"]
            merged["wrapped_tokens"] = rel_data.get("wrapped_tokens", [])
            merged["bridges"] = rel_data.get("bridges", [])
            merged["bridge_count"] = rel_data.get("bridge_count", 0)
            merged["native_chain"] = rel_data.get("native_chain")
            merged["related_tokens"] = rel_data.get("related_tokens", [])
            merged["trading_pairs"] = rel_data.get("trading_pairs", [])
            # Merger les plateformes (priorité aux données relationships si plus complètes)
            rel_platforms = rel_data.get("platforms", {})
            if rel_platforms:
                merged["platforms"] = rel_platforms
        
        # Conserver les données brutes par source
        merged["_raw_sources"] = sources
        # Conserver aussi sources pour compatibilité
        merged["sources"] = sources
        
        return merged
    
    def get_metadata(self, symbol):
        """
        Récupère les métadonnées depuis le repository.
        
        Args:
            symbol: Symbole de la crypto
        
        Returns:
            Dictionnaire avec les métadonnées ou None si non trouvé
        """
        return self.repository.get(symbol)
    
    def collect_multiple(self, symbols, save=True):
        """
        Collecte les métadonnées pour plusieurs symboles.
        
        Args:
            symbols: Liste des symboles
            save: Si True, sauvegarde les métadonnées
        
        Returns:
            Dictionnaire avec les métadonnées par symbole
        """
        results = {}
        
        for symbol in symbols:
            try:
                metadata = self.collect_metadata(symbol, save=save)
                results[symbol.upper()] = metadata
            except Exception as e:
                logger.error(f"Erreur collecte pour {symbol}: {e}")
                results[symbol.upper()] = {"error": str(e)}
        
        return results
    
    def get_all_metadata(self):
        """
        Récupère toutes les métadonnées sauvegardées.
        
        Returns:
            Liste de dictionnaires avec les métadonnées
        """
        return self.repository.get_all()
    
    def close(self):
        """Ferme tous les providers."""
        for provider in self.providers.values():
            try:
                provider.close()
            except Exception as e:
                logger.error(f"Erreur fermeture provider: {e}")

