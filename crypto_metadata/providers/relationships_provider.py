"""
Provider pour détecter les liens et relations entre cryptomonnaies
"""

import logging
import requests
from crypto_metadata.core.base_provider import BaseProvider

logger = logging.getLogger(__name__)


class RelationshipsProvider(BaseProvider):
    """
    Provider pour détecter les liens entre cryptomonnaies.
    
    Types de liens détectés :
    - Wrapped tokens (WBTC, WETH, etc.)
    - Bridges (tokens sur plusieurs blockchains)
    - Protocoles DeFi qui connectent plusieurs tokens
    - Paires de trading populaires
    - Tokens liés (fork, airdrop, etc.)
    """
    
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    def __init__(self, config=None):
        super().__init__("relationships", config)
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
            logger.error(f"Erreur initialisation Relationships: {e}")
            return False
    
    def fetch_metadata(self, symbol):
        """
        Récupère les liens et relations pour un symbole.
        
        Args:
            symbol: Symbole de la crypto (ex: 'BTC', 'ETH')
        
        Returns:
            Dictionnaire avec les relations détectées
        """
        if not self.is_initialized:
            raise RuntimeError(f"Provider {self.name} n'est pas initialisé")
        
        try:
            coin_id = self._normalize_symbol(symbol)
            
            # Récupérer les données depuis CoinGecko
            url = f"{self.BASE_URL}/coins/{coin_id}"
            params = {
                "localization": False,
                "tickers": False,
                "market_data": False,
                "community_data": False,
                "developer_data": False,
                "sparkline": False
            }
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == 429:
                logger.warning(f"Rate limit CoinGecko atteint pour {symbol}")
                return {}
            
            response.raise_for_status()
            data = response.json()
            
            relationships = {
                "symbol": symbol.upper(),
                "wrapped_tokens": [],
                "bridges": [],
                "related_tokens": [],
                "trading_pairs": [],
                "platforms": {},
            }
            
            # Détecter les wrapped tokens
            # Exemple : BTC -> WBTC, ETH -> WETH
            wrapped = self._detect_wrapped_tokens(symbol, data)
            if wrapped:
                relationships["wrapped_tokens"] = wrapped
            
            # Détecter les bridges (tokens sur plusieurs blockchains)
            platforms = data.get("platforms", {})
            if platforms:
                relationships["platforms"] = platforms
                bridges = self._detect_bridges(platforms, symbol, data)
                if bridges:
                    relationships["bridges"] = bridges
                    relationships["bridge_count"] = len(bridges)
                    # Identifier la blockchain native si possible
                    native_bridge = next((b for b in bridges if b.get("is_native")), None)
                    if native_bridge:
                        relationships["native_chain"] = native_bridge.get("platform_name")
            
            # Détecter les tokens liés (fork, airdrop, etc.)
            related = self._detect_related_tokens(symbol, data)
            if related:
                relationships["related_tokens"] = related
            
            # Détecter les paires de trading populaires
            # On peut utiliser les données de CoinGecko ou des exchanges
            trading_pairs = self._detect_trading_pairs(symbol)
            if trading_pairs:
                relationships["trading_pairs"] = trading_pairs
            
            return relationships
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur requête Relationships pour {symbol}: {e}")
            return {}
        except Exception as e:
            logger.error(f"Erreur traitement Relationships pour {symbol}: {e}")
            return {}
    
    def _normalize_symbol(self, symbol):
        """Normalise un symbole vers l'ID CoinGecko."""
        symbol_lower = symbol.lower()
        
        symbol_map = {
            "btc": "bitcoin",
            "eth": "ethereum",
            "wbtc": "wrapped-bitcoin",
            "weth": "wrapped-ether",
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
        }
        
        if symbol_lower in symbol_map:
            return symbol_map[symbol_lower]
        
        return symbol_lower
    
    def _detect_wrapped_tokens(self, symbol, data):
        """
        Détecte les wrapped tokens associés.
        
        Exemples :
        - BTC -> WBTC (Wrapped Bitcoin)
        - ETH -> WETH (Wrapped Ether)
        """
        wrapped_map = {
            "BTC": [
                {"symbol": "WBTC", "name": "Wrapped Bitcoin", "type": "wrapped"},
                {"symbol": "BTCB", "name": "Bitcoin BEP2", "type": "bridge"},
            ],
            "ETH": [
                {"symbol": "WETH", "name": "Wrapped Ether", "type": "wrapped"},
            ],
            "BNB": [
                {"symbol": "WBNB", "name": "Wrapped BNB", "type": "wrapped"},
            ],
        }
        
        symbol_upper = symbol.upper()
        return wrapped_map.get(symbol_upper, [])
    
    def _detect_bridges(self, platforms, symbol, data):
        """
        Détecte les bridges (tokens sur plusieurs blockchains).
        
        Args:
            platforms: Dictionnaire des plateformes depuis CoinGecko
                     Ex: {"ethereum": "0x...", "binance-smart-chain": "0x..."}
            symbol: Symbole de la crypto
            data: Données complètes depuis CoinGecko
        
        Returns:
            Liste des bridges détectés avec détails
        """
        bridges = []
        
        # Mapping des noms de plateformes vers des noms plus lisibles
        platform_names = {
            "ethereum": "Ethereum",
            "binance-smart-chain": "Binance Smart Chain",
            "polygon-pos": "Polygon",
            "avalanche": "Avalanche",
            "fantom": "Fantom",
            "arbitrum-one": "Arbitrum",
            "optimistic-ethereum": "Optimism",
            "solana": "Solana",
            "tron": "Tron",
            "polkadot": "Polkadot",
            "cosmos": "Cosmos",
            "terra": "Terra",
            "near-protocol": "NEAR",
            "cardano": "Cardano",
        }
        
        # Si le token existe sur plusieurs blockchains, c'est un bridge
        valid_platforms = {k: v for k, v in platforms.items() if v and v.strip()}
        
        if len(valid_platforms) > 1:
            # C'est un token multi-blockchain (bridge)
            for platform_id, address in valid_platforms.items():
                platform_name = platform_names.get(platform_id, platform_id.replace("-", " ").title())
                
                bridge_info = {
                    "platform_id": platform_id,
                    "platform_name": platform_name,
                    "address": address,
                    "type": "bridge",
                    "is_native": False,
                }
                
                # Détecter si c'est la blockchain native
                # Pour certains tokens, on peut déterminer la blockchain d'origine
                if self._is_native_platform(symbol, platform_id):
                    bridge_info["is_native"] = True
                
                bridges.append(bridge_info)
        elif len(valid_platforms) == 1:
            # Token sur une seule blockchain, mais peut être un wrapped token
            platform_id, address = list(valid_platforms.items())[0]
            platform_name = platform_names.get(platform_id, platform_id.replace("-", " ").title())
            
            # Vérifier si c'est un wrapped token d'une autre blockchain
            wrapped_info = self._detect_wrapped_bridge(symbol, platform_id, data)
            if wrapped_info:
                bridges.append({
                    "platform_id": platform_id,
                    "platform_name": platform_name,
                    "address": address,
                    "type": "wrapped",
                    "original_chain": wrapped_info.get("original_chain"),
                    "is_native": False,
                })
        
        return bridges
    
    def _is_native_platform(self, symbol, platform_id):
        """
        Détermine si une plateforme est la blockchain native d'un token.
        
        Args:
            symbol: Symbole de la crypto
            platform_id: ID de la plateforme CoinGecko
        
        Returns:
            True si c'est la blockchain native
        """
        native_map = {
            "BTC": ["bitcoin"],
            "ETH": ["ethereum"],
            "BNB": ["binance-smart-chain", "binancecoin"],
            "SOL": ["solana"],
            "XRP": ["ripple"],
            "ADA": ["cardano"],
            "DOT": ["polkadot"],
            "MATIC": ["polygon-pos", "polygon"],
            "AVAX": ["avalanche"],
            "ATOM": ["cosmos"],
            "TRX": ["tron"],
            "NEAR": ["near-protocol"],
        }
        
        symbol_upper = symbol.upper()
        native_platforms = native_map.get(symbol_upper, [])
        
        return platform_id in native_platforms or platform_id == symbol_upper.lower()
    
    def _detect_wrapped_bridge(self, symbol, platform_id, data):
        """
        Détecte si un token est un wrapped token d'une autre blockchain.
        
        Args:
            symbol: Symbole de la crypto
            platform_id: ID de la plateforme actuelle
            data: Données depuis CoinGecko
        
        Returns:
            Dictionnaire avec les infos du wrapped token ou None
        """
        # Exemples de wrapped tokens connus
        wrapped_tokens = {
            "WBTC": {"original_chain": "bitcoin", "current_chain": "ethereum"},
            "WETH": {"original_chain": "ethereum", "current_chain": "ethereum"},
            "BTCB": {"original_chain": "bitcoin", "current_chain": "binance-smart-chain"},
            "WBNB": {"original_chain": "binance-smart-chain", "current_chain": "binance-smart-chain"},
        }
        
        symbol_upper = symbol.upper()
        if symbol_upper in wrapped_tokens:
            return wrapped_tokens[symbol_upper]
        
        # Vérifier dans les catégories ou la description
        description = data.get("description", {}).get("en", "").lower()
        if "wrapped" in description and "bitcoin" in description:
            return {"original_chain": "bitcoin", "current_chain": platform_id}
        
        return None
    
    def _detect_related_tokens(self, symbol, data):
        """
        Détecte les tokens liés (fork, airdrop, etc.).
        
        Args:
            symbol: Symbole de la crypto
            data: Données depuis CoinGecko
        
        Returns:
            Liste des tokens liés
        """
        related = []
        
        # Catégories peuvent indiquer des relations
        categories = data.get("categories", [])
        
        # Mapping des relations connues
        known_relations = {
            "BTC": [
                {"symbol": "BCH", "name": "Bitcoin Cash", "relation": "fork"},
                {"symbol": "BSV", "name": "Bitcoin SV", "relation": "fork"},
                {"symbol": "BTG", "name": "Bitcoin Gold", "relation": "fork"},
            ],
            "ETH": [
                {"symbol": "ETC", "name": "Ethereum Classic", "relation": "fork"},
            ],
        }
        
        symbol_upper = symbol.upper()
        if symbol_upper in known_relations:
            related.extend(known_relations[symbol_upper])
        
        return related
    
    def _detect_trading_pairs(self, symbol):
        """
        Détecte les paires de trading populaires.
        
        Args:
            symbol: Symbole de la crypto
        
        Returns:
            Liste des paires de trading populaires
        """
        # Paires de trading les plus courantes
        common_quotes = ["USDT", "USDC", "BTC", "ETH", "BNB", "EUR", "USD"]
        
        pairs = []
        symbol_upper = symbol.upper()
        
        for quote in common_quotes:
            if quote != symbol_upper:
                pairs.append({
                    "pair": f"{symbol_upper}/{quote}",
                    "base": symbol_upper,
                    "quote": quote,
                    "popularity": "high" if quote in ["USDT", "BTC", "ETH"] else "medium"
                })
        
        return pairs
    
    def get_supported_fields(self):
        """Retourne les champs supportés par Relationships."""
        return [
            "wrapped_tokens",
            "bridges",
            "related_tokens",
            "trading_pairs",
            "platforms",
        ]
    
    def close(self):
        """Ferme la session HTTP."""
        if self.session:
            self.session.close()
        super().close()

