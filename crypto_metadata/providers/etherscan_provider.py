"""
Provider Etherscan pour récupérer les informations sur les contrats blockchain Ethereum
"""

import requests
import logging
from crypto_metadata.core.base_provider import BaseProvider

logger = logging.getLogger(__name__)


class EtherscanProvider(BaseProvider):
    """
    Provider pour récupérer les données depuis Etherscan API.
    
    Etherscan fournit :
    - Informations sur les contrats smart contracts
    - Adresses des contrats
    - Transactions et historique
    - Code source des contrats (si vérifié)
    - Créateur et date de création des contrats
    """
    
    BASE_URL = "https://api.etherscan.io/api"
    
    def __init__(self, config=None):
        super().__init__("etherscan", config)
        self.api_key = self.config.get("api_key")
        if not self.api_key:
            logger.warning("Etherscan API key non fournie, certaines fonctionnalités seront limitées")
        self.timeout = self.config.get("timeout", 30)
        self.session = None
    
    def _do_initialize(self):
        """Initialise la session HTTP."""
        try:
            self.session = requests.Session()
            return True
        except Exception as e:
            logger.error(f"Erreur initialisation Etherscan: {e}")
            return False
    
    def fetch_metadata(self, symbol):
        """
        Récupère les métadonnées depuis Etherscan.
        
        Note: Etherscan fonctionne avec des adresses de contrats, pas des symboles.
        Cette méthode cherche les contrats associés à un token.
        
        Args:
            symbol: Symbole du token (ex: 'ETH', 'USDT', 'USDC')
        
        Returns:
            Dictionnaire avec les métadonnées des contrats
        """
        if not self.is_initialized:
            raise RuntimeError(f"Provider {self.name} n'est pas initialisé")
        
        try:
            # Mapping des symboles vers les adresses de contrats connus
            contract_addresses = self._get_contract_addresses(symbol)
            
            if not contract_addresses:
                logger.warning(f"Aucune adresse de contrat trouvée pour {symbol}")
                return {}
            
            metadata = {
                "symbol": symbol.upper(),
                "contracts": []
            }
            
            # Récupérer les informations pour chaque contrat
            for address in contract_addresses:
                contract_info = self._fetch_contract_info(address)
                if contract_info:
                    metadata["contracts"].append(contract_info)
            
            return metadata
            
        except Exception as e:
            logger.error(f"Erreur traitement Etherscan pour {symbol}: {e}")
            return {}
    
    def _get_contract_addresses(self, symbol):
        """
        Retourne les adresses de contrats connues pour un symbole.
        
        Args:
            symbol: Symbole du token
        
        Returns:
            Liste des adresses de contrats
        """
        # Mapping des tokens ERC-20 populaires
        known_contracts = {
            "USDT": ["0xdac17f958d2ee523a2206206994597c13d831ec7"],
            "USDC": ["0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"],
            "DAI": ["0x6b175474e89094c44da98b954eedeac495271d0f"],
            "WBTC": ["0x2260fac5e5542a773aa44fbcfedf7c193bc2c599"],
            "UNI": ["0x1f9840a85d5af5bf1d1762f925bdaddc4201f984"],
            "LINK": ["0x514910771af9ca656af840dff83e8264ecf986ca"],
            "AAVE": ["0x7fc66500c84a76ad7e9c93437bfc5ac33e2ddae9"],
            "MKR": ["0x9f8f72aa9304c8b593d555f12ef6589cc3a579a2"],
            "COMP": ["0xc00e94cb662c3520282e6f5717214004a7f26888"],
            "SNX": ["0xc011a73ee8576fb46f5e1c5751ca3b9fe0af2a6f6"],
        }
        
        symbol_upper = symbol.upper()
        return known_contracts.get(symbol_upper, [])
    
    def _fetch_contract_info(self, address):
        """
        Récupère les informations sur un contrat spécifique.
        
        Args:
            address: Adresse du contrat
        
        Returns:
            Dictionnaire avec les informations du contrat
        """
        if not self.api_key:
            logger.warning("API key Etherscan manquante, impossible de récupérer les détails du contrat")
            return {
                "address": address,
                "verified": None,
                "source_code": None,
            }
        
        try:
            # Récupérer le code source du contrat
            params = {
                "module": "contract",
                "action": "getsourcecode",
                "address": address,
                "apikey": self.api_key
            }
            
            response = self.session.get(self.BASE_URL, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == "1" and data.get("result"):
                result = data["result"][0]
                
                contract_info = {
                    "address": address,
                    "contract_name": result.get("ContractName", ""),
                    "compiler_version": result.get("CompilerVersion", ""),
                    "optimization_used": result.get("OptimizationUsed", ""),
                    "verified": result.get("SourceCode") is not None and result.get("SourceCode") != "",
                    "source_code": result.get("SourceCode") if result.get("SourceCode") else None,
                    "creation_tx": result.get("ConstructorArguments", ""),
                    "abi": result.get("ABI", ""),
                }
                
                # Essayer de récupérer la transaction de création pour obtenir la date
                if result.get("ContractName"):
                    creation_info = self._get_contract_creation_info(address)
                    if creation_info:
                        contract_info.update(creation_info)
                
                return contract_info
            
            return None
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur requête Etherscan pour {address}: {e}")
            return None
        except Exception as e:
            logger.error(f"Erreur traitement Etherscan pour {address}: {e}")
            return None
    
    def _get_contract_creation_info(self, address):
        """
        Récupère les informations sur la création du contrat.
        
        Args:
            address: Adresse du contrat
        
        Returns:
            Dictionnaire avec les informations de création
        """
        if not self.api_key:
            return None
        
        try:
            # Récupérer la première transaction (création du contrat)
            params = {
                "module": "account",
                "action": "txlist",
                "address": address,
                "startblock": 0,
                "endblock": 99999999,
                "page": 1,
                "offset": 1,
                "sort": "asc",
                "apikey": self.api_key
            }
            
            response = self.session.get(self.BASE_URL, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == "1" and data.get("result"):
                tx = data["result"][0]
                return {
                    "creator": tx.get("from", ""),
                    "creation_timestamp": int(tx.get("timeStamp", 0)),
                    "creation_block": int(tx.get("blockNumber", 0)),
                    "creation_tx_hash": tx.get("hash", ""),
                }
            
            return None
            
        except Exception as e:
            logger.debug(f"Impossible de récupérer les infos de création pour {address}: {e}")
            return None
    
    def get_supported_fields(self) -> list:
        """Retourne les champs supportés par Etherscan."""
        return [
            "contracts",
            "contract_address",
            "contract_name",
            "verified",
            "creator",
            "creation_timestamp",
            "source_code",
        ]
    
    def close(self):
        """Ferme la session HTTP."""
        if self.session:
            self.session.close()
        super().close()

