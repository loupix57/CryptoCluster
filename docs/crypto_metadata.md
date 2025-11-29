# Documentation - Module Crypto Metadata

## Vue d'ensemble

Le module `crypto_metadata` permet de collecter des métadonnées complètes sur les cryptomonnaies depuis différentes sources. Il utilise une architecture modulaire avec des design patterns pour faciliter l'extension et la maintenance.

## Fonctionnalités principales

### Collecte de données de marché

- **Market cap** : Capitalisation boursière en temps réel
- **Prix** : Prix actuel et historique
- **Volume** : Volume de trading 24h
- **Variations** : Changement de prix sur 24h

### Contrats blockchain

- **Smart contracts Solidity** : Récupération des contrats déployés sur Ethereum
- **Adresses** : Adresses des contrats sur différentes blockchains
- **Créateurs** : Informations sur les créateurs des contrats
- **Dates de création** : Timestamps et blocs de création
- **Code source** : Code source vérifié (si disponible)

### Relations entre cryptos

- **Wrapped tokens** : Détection des versions "emballées" (WBTC, WETH, etc.)
- **Bridges multi-blockchain** : Tokens présents sur plusieurs blockchains
- **Forks** : Détection des forks (BCH, BSV, ETC, etc.)
- **Paires de trading** : Paires populaires pour le trading
- **Blockchain native** : Identification de la blockchain d'origine

### Propriété intellectuelle

- **Brevets** : Structure pour récupérer les brevets liés (à compléter)

## Architecture

Le module utilise plusieurs design patterns :

### Strategy Pattern

Chaque provider implémente l'interface `BaseProvider` :

```python
class BaseProvider(ABC):
    @abstractmethod
    def fetch_metadata(self, symbol):
        pass
```

### Factory Pattern

`MetadataFactory` centralise la création des providers :

```python
provider = MetadataFactory.create_provider("coingecko", config)
```

### Repository Pattern

`MetadataRepository` abstrait la couche de stockage :

```python
repository.save(symbol, metadata)
metadata = repository.get(symbol)
```

### Service Pattern

`MetadataService` orchestre la collecte et l'agrégation :

```python
service = MetadataService(providers_config=config)
metadata = service.collect_metadata("BTC")
```

## Configuration

### Variables d'environnement

```bash
export COINGECKO_API_KEY="ton_api_key"
export ETHERSCAN_API_KEY="ton_api_key"
```

### Configuration Python

```python
from crypto_metadata.config.metadata_config import MetadataConfig

config = MetadataConfig.get_providers_config()
```

## Utilisation

### Exemple basique

```python
from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig

config = MetadataConfig.get_providers_config()
service = MetadataService(providers_config=config)

# Collecter les métadonnées
metadata = service.collect_metadata("BTC", save=True)

print(f"Nom: {metadata.get('name')}")
print(f"Market Cap: ${metadata.get('market_cap'):,.2f}")
print(f"Prix: ${metadata.get('current_price'):,.2f}")

service.close()
```

### Collecte multiple

```python
symbols = ["BTC", "ETH", "BNB", "SOL"]
all_metadata = service.collect_multiple(symbols, save=True)
```

### Détection des bridges

```python
# USDT est présent sur plusieurs blockchains
usdt_metadata = service.collect_metadata("USDT")

bridges = usdt_metadata.get("bridges", [])
print(f"USDT est présent sur {len(bridges)} blockchains:")
for bridge in bridges:
    print(f"  - {bridge.get('platform_name')}: {bridge.get('address')}")
```

## Providers détaillés

### CoinGecko Provider

**Source** : https://www.coingecko.com/api

**Données récupérées** :
- Market cap, prix, volume
- Informations générales
- Dates (genesis, ICO)
- Données techniques
- Réseaux sociaux
- Plateformes blockchain

**Limites** :
- Rate limit : ~50 requêtes/minute (gratuit)
- Avec clé API : limites plus élevées

### Etherscan Provider

**Source** : https://etherscan.io/apis

**Données récupérées** :
- Contrats smart contracts
- Adresses des contrats
- Créateur et date de création
- Code source (si vérifié)
- ABI

**Limites** :
- Nécessite une clé API pour les détails complets
- 5 requêtes/seconde (gratuit)

### Relationships Provider

**Source** : CoinGecko API + logique interne

**Détections** :
- Wrapped tokens (WBTC, WETH, etc.)
- Bridges multi-blockchain
- Forks (BCH, BSV, ETC)
- Paires de trading populaires
- Blockchain native

## Extension

### Ajouter un nouveau provider

1. Créer une classe héritant de `BaseProvider`
2. Implémenter les méthodes abstraites
3. Enregistrer dans `MetadataFactory`

Exemple :

```python
from crypto_metadata.core.base_provider import BaseProvider

class MonProvider(BaseProvider):
    def _do_initialize(self):
        return True
    
    def fetch_metadata(self, symbol):
        # Récupération des données
        return {}
    
    def get_supported_fields(self):
        return ["champ1", "champ2"]

# Enregistrer
from crypto_metadata.core.metadata_factory import MetadataFactory
MetadataFactory.register_provider("mon_provider", MonProvider)
```

### Ajouter un nouveau backend de stockage

Modifier `MetadataRepository` pour implémenter les méthodes `_save_to_backend`, `_get_from_backend`, etc.

## Intégration avec l'API

Le module peut être intégré dans l'API FastAPI pour exposer les métadonnées :

```python
from fastapi import APIRouter
from crypto_metadata.core.metadata_service import MetadataService

router = APIRouter()

@router.get("/metadata/{symbol}")
async def get_metadata(symbol: str):
    service = MetadataService()
    metadata = service.collect_metadata(symbol)
    return metadata
```

## Performance

- **Rate limiting** : Les providers gèrent automatiquement les limites d'API
- **Cache** : Le repository peut utiliser un cache en mémoire
- **Parallélisation** : Possible d'implémenter une collecte parallèle si nécessaire

## Troubleshooting

### Rate limit CoinGecko

Si tu reçois des erreurs 429 (Too Many Requests) :
- Ajoute des délais entre les requêtes
- Utilise une clé API CoinGecko
- Réduis le nombre de requêtes simultanées

### Etherscan sans clé API

Sans clé API Etherscan :
- Les adresses de contrats sont récupérées
- Les détails complets (créateur, date, code source) ne sont pas disponibles

### Erreurs de mapping de symboles

Si un symbole n'est pas trouvé :
- Vérifie le mapping dans `_normalize_symbol()`
- Utilise directement l'ID CoinGecko (ex: "bitcoin" au lieu de "BTC")

## Références

- [CoinGecko API](https://www.coingecko.com/api/documentations/v3)
- [Etherscan API](https://docs.etherscan.io/)
- [Architecture du module](crypto_metadata/ARCHITECTURE.md)

