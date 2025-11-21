"""
Configuration pour le module crypto_metadata
"""

import os


class MetadataConfig:
    """
    Configuration pour les providers de métadonnées.
    
    Les valeurs peuvent être surchargées via des variables d'environnement.
    """
    
    # CoinGecko
    COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "")
    COINGECKO_TIMEOUT = int(os.getenv("COINGECKO_TIMEOUT", "30"))
    
    # Etherscan
    ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY", "")
    ETHERSCAN_TIMEOUT = int(os.getenv("ETHERSCAN_TIMEOUT", "30"))
    
    # Patent (si API disponible)
    PATENT_API_KEY = os.getenv("PATENT_API_KEY", "")
    PATENT_TIMEOUT = int(os.getenv("PATENT_TIMEOUT", "30"))
    
    @classmethod
    def get_providers_config(cls):
        """
        Retourne la configuration pour tous les providers.
        
        Returns:
            Dictionnaire avec la configuration par provider
        """
        return {
            "coingecko": {
                "api_key": cls.COINGECKO_API_KEY,
                "timeout": cls.COINGECKO_TIMEOUT,
            },
            "etherscan": {
                "api_key": cls.ETHERSCAN_API_KEY,
                "timeout": cls.ETHERSCAN_TIMEOUT,
            },
            "patent": {
                "api_key": cls.PATENT_API_KEY,
                "timeout": cls.PATENT_TIMEOUT,
            },
        }

