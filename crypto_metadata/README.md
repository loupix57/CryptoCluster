# Module Crypto Metadata

Module pour collecter des métadonnées sur les cryptomonnaies : market cap, contrats blockchain Solidity, liens entre cryptos, brevets, informations sur les créateurs, etc.

## Architecture

Le module utilise plusieurs design patterns pour une architecture propre et extensible :

- **Strategy Pattern** : Chaque provider (CoinGecko, Etherscan, etc.) implémente l'interface `BaseProvider`
- **Factory Pattern** : `MetadataFactory` centralise la création des providers
- **Repository Pattern** : `MetadataRepository` abstrait la couche de stockage
- **Service Pattern** : `MetadataService` orchestre la collecte et l'agrégation

## Structure

```
crypto_metadata/
├── core/                    # Couche core
│   ├── base_provider.py    # Interface abstraite pour les providers
│   ├── metadata_factory.py # Factory pour créer les providers
│   └── metadata_service.py  # Service principal
├── providers/               # Providers de données
│   ├── coingecko_provider.py    # Market cap, prix, infos générales
│   ├── etherscan_provider.py    # Contrats blockchain Solidity (Ethereum)
│   ├── relationships_provider.py # Liens entre cryptos (wrapped, bridges, forks)
│   └── patent_provider.py        # Brevets (structure prête)
├── repository/             # Gestion du stockage
│   └── metadata_repository.py
├── models/                 # Modèles de données
│   └── schemas.py
├── config/                 # Configuration
│   └── metadata_config.py
└── examples/               # Exemples d'utilisation
    └── basic_usage.py
```

## Installation

Le module utilise les dépendances du projet principal. Assure-toi d'avoir :

```bash
conda activate cryptocluster
pip install requests pydantic
```

## Configuration

Les clés API peuvent être configurées via des variables d'environnement :

```bash
export COINGECKO_API_KEY="ton_api_key"
export ETHERSCAN_API_KEY="ton_api_key"
```

Ou directement dans le code :

```python
from crypto_metadata.config.metadata_config import MetadataConfig

config = {
    "coingecko": {"api_key": "ton_api_key"},
    "etherscan": {"api_key": "ton_api_key"},
}
```

## Utilisation

### Exemple basique

```python
from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig

# Créer le service
config = MetadataConfig.get_providers_config()
service = MetadataService(providers_config=config)

# Collecter les métadonnées pour Bitcoin
metadata = service.collect_metadata("BTC", save=True)

print(f"Nom: {metadata.get('name')}")
print(f"Market Cap: ${metadata.get('market_cap'):,.2f}")
print(f"Prix: ${metadata.get('current_price'):,.2f}")
print(f"Contrats: {metadata.get('contract_count', 0)}")
print(f"Bridges: {metadata.get('bridge_count', 0)}")
print(f"Wrapped tokens: {len(metadata.get('wrapped_tokens', []))}")
print(f"Brevets: {metadata.get('patent_count', 0)}")

# Fermer le service
service.close()
```

### Collecte multiple

```python
# Collecter pour plusieurs cryptos
symbols = ["BTC", "ETH", "BNB", "SOL"]
all_metadata = service.collect_multiple(symbols, save=True)

for symbol, metadata in all_metadata.items():
    print(f"{symbol}: {metadata.get('name')}")
```

### Récupération depuis le repository

```python
# Récupérer les métadonnées sauvegardées
saved_metadata = service.get_metadata("BTC")
if saved_metadata:
    print(f"BTC: {saved_metadata.get('name')}")
```

## Providers disponibles

### CoinGecko

Récupère :
- Market cap, prix, volume
- Informations générales (description, homepage, etc.)
- Dates (genesis date, ICO date)
- Données techniques (hashing algorithm, consensus, etc.)
- Réseaux sociaux (Twitter, GitHub)
- Plateformes blockchain (pour détecter les bridges)

### Etherscan

Récupère :
- Informations sur les contrats smart contracts Solidity
- Adresses des contrats
- Créateur et date de création
- Code source (si vérifié)
- ABI (Application Binary Interface)

Note : Nécessite une clé API Etherscan pour les détails complets.

### Relationships

Détecte les liens entre cryptomonnaies :
- **Wrapped tokens** : WBTC (Bitcoin), WETH (Ethereum), etc.
- **Bridges multi-blockchain** : Tokens présents sur plusieurs blockchains (ex: USDT sur 11 blockchains)
- **Forks** : BCH, BSV (forks de Bitcoin), ETC (fork d'Ethereum)
- **Paires de trading** : Paires populaires (BTC/USDT, ETH/BTC, etc.)
- **Blockchain native** : Identification de la blockchain d'origine

### Patent

Structure prête pour :
- Brevets liés aux cryptos
- Informations sur les inventeurs
- Dates de dépôt

Note : L'implémentation complète nécessite une API de brevets (USPTO, Google Patents, etc.).

## Exécution des exemples

```bash
conda activate cryptocluster

# Exemple basique
python crypto_metadata/examples/basic_usage.py

# Test de base
python crypto_metadata/examples/test_basic.py

# Test des contrats ERC-20
python crypto_metadata/examples/test_contracts.py

# Test des relations et bridges
python crypto_metadata/examples/test_relationships.py

# Test spécifique USDT (bridges multi-blockchain)
python crypto_metadata/examples/test_usdt_bridge.py
```

## Exemples d'utilisation

### Détecter les bridges multi-blockchain

```python
from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig

config = MetadataConfig.get_providers_config()
service = MetadataService(providers_config=config)

# USDT est présent sur plusieurs blockchains
usdt_metadata = service.collect_metadata("USDT", save=False)

bridges = usdt_metadata.get("bridges", [])
print(f"USDT est présent sur {len(bridges)} blockchains:")
for bridge in bridges:
    print(f"  - {bridge.get('platform_name')}: {bridge.get('address')[:20]}...")

service.close()
```

### Détecter les wrapped tokens et forks

```python
# Bitcoin a des wrapped tokens et des forks
btc_metadata = service.collect_metadata("BTC", save=False)

# Wrapped tokens
wrapped = btc_metadata.get("wrapped_tokens", [])
for wt in wrapped:
    print(f"{wt.get('symbol')}: {wt.get('name')}")

# Forks
related = btc_metadata.get("related_tokens", [])
for rel in related:
    print(f"{rel.get('symbol')}: {rel.get('name')} ({rel.get('relation')})")
```

## Extension

Pour ajouter un nouveau provider :

1. Créer une classe héritant de `BaseProvider`
2. Implémenter les méthodes abstraites
3. Enregistrer le provider dans `MetadataFactory`

Exemple :

```python
from crypto_metadata.core.base_provider import BaseProvider

class MonProvider(BaseProvider):
    def _do_initialize(self):
        # Initialisation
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

