"""
Provider pour récupérer les informations sur les brevets liés aux cryptos
Utilise l'API USPTO (United States Patent and Trademark Office)
"""

import requests
import logging
from crypto_metadata.core.base_provider import BaseProvider

logger = logging.getLogger(__name__)


class PatentProvider(BaseProvider):
    """
    Provider pour récupérer les informations sur les brevets.
    
    Ce provider cherche les brevets liés aux cryptomonnaies et blockchain.
    Note: L'API USPTO est publique mais limitée en termes de recherche.
    """
    
    BASE_URL = "https://ped.uspto.gov/api"
    
    def __init__(self, config=None):
        super().__init__("patent", config)
        self.timeout = self.config.get("timeout", 30)
        self.session = None
    
    def _do_initialize(self):
        """Initialise la session HTTP."""
        try:
            self.session = requests.Session()
            return True
        except Exception as e:
            logger.error(f"Erreur initialisation Patent: {e}")
            return False
    
    def fetch_metadata(self, symbol):
        """
        Récupère les métadonnées sur les brevets.
        
        Args:
            symbol: Symbole de la crypto (ex: 'BTC', 'ETH')
        
        Returns:
            Dictionnaire avec les informations sur les brevets
        """
        if not self.is_initialized:
            raise RuntimeError(f"Provider {self.name} n'est pas initialisé")
        
        try:
            # Rechercher les brevets liés à cette crypto
            # Note: L'API USPTO est complexe, on fait une recherche basique
            crypto_name = self._get_crypto_name(symbol)
            
            patents = []
            
            # Recherche par nom de la crypto
            search_terms = [
                crypto_name,
                f"{crypto_name} blockchain",
                f"{crypto_name} cryptocurrency",
            ]
            
            for term in search_terms:
                results = self._search_patents(term)
                if results:
                    patents.extend(results)
            
            # Dédupliquer les brevets
            unique_patents = self._deduplicate_patents(patents)
            
            return {
                "symbol": symbol.upper(),
                "patents": unique_patents,
                "patent_count": len(unique_patents),
            }
            
        except Exception as e:
            logger.error(f"Erreur traitement Patent pour {symbol}: {e}")
            return {"symbol": symbol.upper(), "patents": [], "patent_count": 0}
    
    def _get_crypto_name(self, symbol):
        """Convertit un symbole en nom complet."""
        name_map = {
            "BTC": "Bitcoin",
            "ETH": "Ethereum",
            "BNB": "Binance",
            "SOL": "Solana",
            "XRP": "Ripple",
            "ADA": "Cardano",
            "DOT": "Polkadot",
            "MATIC": "Polygon",
            "LINK": "Chainlink",
            "AVAX": "Avalanche",
            "UNI": "Uniswap",
        }
        return name_map.get(symbol.upper(), symbol)
    
    def _search_patents(self, search_term):
        """
        Recherche des brevets avec un terme donné.
        
        Note: L'API USPTO publique est limitée. Cette implémentation
        est basique et peut nécessiter une clé API pour des recherches avancées.
        
        Args:
            search_term: Terme de recherche
        
        Returns:
            Liste des brevets trouvés
        """
        # Note: L'API USPTO publique nécessite une recherche complexe
        # Pour l'instant, on retourne une structure vide
        # Une implémentation complète nécessiterait :
        # - Parsing de l'API USPTO Patent Application Information Retrieval (PAIR)
        # - Ou utilisation d'une API tierce (Google Patents, etc.)
        
        logger.debug(f"Recherche de brevets pour: {search_term}")
        
        # Placeholder - à implémenter avec une vraie API de brevets
        return []
    
    def _deduplicate_patents(self, patents):
        """Déduplique les brevets par numéro."""
        seen = set()
        unique = []
        
        for patent in patents:
            patent_number = patent.get("patent_number") or patent.get("application_number")
            if patent_number and patent_number not in seen:
                seen.add(patent_number)
                unique.append(patent)
        
        return unique
    
    def get_supported_fields(self):
        """Retourne les champs supportés par Patent."""
        return [
            "patents",
            "patent_count",
            "patent_number",
            "patent_title",
            "inventor",
            "filing_date",
        ]
    
    def close(self):
        """Ferme la session HTTP."""
        if self.session:
            self.session.close()
        super().close()

