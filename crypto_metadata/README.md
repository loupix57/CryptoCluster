# Module Crypto Metadata

Module pour collecter des métadonnées sur les cryptomonnaies : market cap, contrats blockchain, brevets, informations sur les créateurs, etc.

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
│   ├── etherscan_provider.py    # Contrats blockchain Ethereum
│   └── patent_provider.py        # Brevets (à implémenter)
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
- Contrats blockchain (si disponibles)

### Etherscan

Récupère :
- Informations sur les contrats smart contracts
- Adresses des contrats
- Créateur et date de création
- Code source (si vérifié)

### Patent

Récupère :
- Brevets liés aux cryptos
- Informations sur les inventeurs
- Dates de dépôt

Note : L'implémentation des brevets nécessite une API complète (à développer).

## Exécution des exemples

```bash
conda activate cryptocluster
python crypto_metadata/examples/basic_usage.py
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

