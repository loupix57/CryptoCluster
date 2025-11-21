"""
Module de collecte de métadonnées sur les cryptomonnaies

Ce module permet de récupérer des informations sur les cryptos :
- Market cap, prix, volume
- Contrats blockchain (Ethereum, BSC, etc.)
- Brevets et propriété intellectuelle
- Informations sur les créateurs et dates de création
- Données techniques et fondamentales
"""

from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.core.metadata_factory import MetadataFactory

__all__ = ['MetadataService', 'MetadataFactory']

