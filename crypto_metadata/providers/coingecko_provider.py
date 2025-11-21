"""
Provider CoinGecko pour récupérer les données de marché
Market cap, prix, volume, informations générales
"""

import requests
import logging
from crypto_metadata.core.base_provider import BaseProvider

logger = logging.getLogger(__name__)


class CoinGeckoProvider(BaseProvider):
    """
    Provider pour récupérer les données depuis CoinGecko API.
    
    CoinGecko fournit :
    - Market cap
    - Prix actuel et historique
    - Volume de trading
    - Informations générales (créateur, date de création, etc.)
    - Données techniques
    """
    
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    def __init__(self, config=None):
        super().__init__("coingecko", config)
        self.api_key = self.config.get("api_key")
        self.timeout = self.config.get("timeout", 30)
        self.session = None
    
    def _do_initialize(self):
        """Initialise la session HTTP."""
        try:
            self.session = requests.Session()
            if self.api_key:
                self.session.headers.update({"x-cg-demo-api-key": self.api_key})
            return True
        except Exception as e:
            logger.error(f"Erreur initialisation CoinGecko: {e}")
            return False
    
    def fetch_metadata(self, symbol):
        """
        Récupère les métadonnées depuis CoinGecko.
        
        Args:
            symbol: ID CoinGecko (ex: 'bitcoin', 'ethereum') ou symbole (ex: 'btc', 'eth')
        
        Returns:
            Dictionnaire avec les métadonnées
        """
        if not self.is_initialized:
            raise RuntimeError(f"Provider {self.name} n'est pas initialisé")
        
        try:
            # Essayer d'abord avec l'ID CoinGecko (plus fiable)
            coin_id = self._normalize_symbol(symbol)
            
            # Récupérer les données complètes
            url = f"{self.BASE_URL}/coins/{coin_id}"
            params = {
                "localization": False,
                "tickers": False,
                "market_data": True,
                "community_data": True,
                "developer_data": True,
                "sparkline": False
            }
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            
            # Gérer le rate limiting
            if response.status_code == 429:
                logger.warning(f"Rate limit CoinGecko atteint pour {symbol}, attente recommandée")
                return {}
            
            response.raise_for_status()
            data = response.json()
            
            # Extraire les informations pertinentes
            metadata = {
                "symbol": data.get("symbol", "").upper(),
                "name": data.get("name", ""),
                "coingecko_id": data.get("id", ""),
                
                # Market data
                "market_cap": data.get("market_data", {}).get("market_cap", {}).get("usd"),
                "current_price": data.get("market_data", {}).get("current_price", {}).get("usd"),
                "total_volume": data.get("market_data", {}).get("total_volume", {}).get("usd"),
                "price_change_24h": data.get("market_data", {}).get("price_change_percentage_24h"),
                
                # Informations générales
                "description": data.get("description", {}).get("en", "") if isinstance(data.get("description"), dict) else "",
                "homepage": (data.get("links", {}).get("homepage") or [None])[0] if isinstance(data.get("links", {}).get("homepage"), list) else data.get("links", {}).get("homepage"),
                "blockchain_site": data.get("links", {}).get("blockchain_site", []) if isinstance(data.get("links", {}).get("blockchain_site"), list) else [],
                "official_forum": data.get("links", {}).get("official_forum_url", []) if isinstance(data.get("links", {}).get("official_forum_url"), list) else [],
                
                # Dates
                "genesis_date": data.get("genesis_date"),
                "ico_date": data.get("ico", {}).get("start_date") if data.get("ico") else None,
                
                # Créateur / Fondateur
                "categories": data.get("categories", []),
                
                # Données techniques
                "hashing_algorithm": data.get("hashing_algorithm"),
                "consensus_algorithm": data.get("consensus_algorithm"),
                "proof_type": data.get("proof_type"),
                
                # Réseaux sociaux
                "twitter_handle": data.get("links", {}).get("twitter_screen_name"),
                "github_repo": None,
                
                # Contrats blockchain (si disponible)
                "platforms": data.get("platforms", {}),
                
                # Données communautaires
                "reddit_subscribers": data.get("community_data", {}).get("reddit_subscribers"),
                "twitter_followers": data.get("community_data", {}).get("twitter_followers"),
                
                # Données développeur
                "github_stars": data.get("developer_data", {}).get("stars"),
                "github_forks": data.get("developer_data", {}).get("forks"),
                "github_contributors": data.get("developer_data", {}).get("contributors"),
            }
            
            return metadata
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur requête CoinGecko pour {symbol}: {e}")
            return {}
        except Exception as e:
            logger.error(f"Erreur traitement CoinGecko pour {symbol}: {e}")
            return {}
    
    def _normalize_symbol(self, symbol):
        """
        Normalise un symbole vers l'ID CoinGecko.
        
        Args:
            symbol: Symbole ou ID (ex: 'BTC', 'bitcoin', 'ETH', 'ethereum')
        
        Returns:
            ID CoinGecko normalisé
        """
        symbol_lower = symbol.lower()
        
        # Mapping des symboles courants vers les IDs CoinGecko
        symbol_map = {
            "btc": "bitcoin",
            "eth": "ethereum",
            "bnb": "binancecoin",
            "sol": "solana",
            "xrp": "ripple",
            "ada": "cardano",
            "dot": "polkadot",
            "matic": "matic-network",
            "link": "chainlink",
            "avax": "avalanche-2",
            "uni": "uniswap",
            "ltc": "litecoin",
            "atom": "cosmos",
            "usdt": "tether",
            "usdc": "usd-coin",
            "dai": "dai",
            "wbtc": "wrapped-bitcoin",
            "aave": "aave",
            "mkr": "maker",
            "comp": "compound-governance-token",
            "snx": "havven",
        }
        
        if symbol_lower in symbol_map:
            return symbol_map[symbol_lower]
        
        # Si c'est déjà un ID CoinGecko valide, le retourner tel quel
        return symbol_lower
    
    def get_supported_fields(self) -> list:
        """Retourne les champs supportés par CoinGecko."""
        return [
            "symbol",
            "name",
            "market_cap",
            "current_price",
            "total_volume",
            "price_change_24h",
            "description",
            "homepage",
            "genesis_date",
            "categories",
            "hashing_algorithm",
            "platforms",
            "twitter_handle",
            "github_repo",
        ]
    
    def close(self):
        """Ferme la session HTTP."""
        if self.session:
            self.session.close()
        super().close()

