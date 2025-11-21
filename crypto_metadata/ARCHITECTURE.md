# Architecture du Module Crypto Metadata

## Vue d'Ensemble

Le module `crypto_metadata` permet de collecter des métadonnées sur les cryptomonnaies depuis différentes sources :
- Market cap, prix, volume (CoinGecko)
- Contrats blockchain (Etherscan)
- Brevets et propriété intellectuelle
- Informations sur les créateurs et dates de création
- Données techniques et fondamentales

## Design Patterns Utilisés

### 1. Strategy Pattern

Chaque provider de données implémente l'interface `BaseProvider`, permettant d'interchanger facilement les sources de données.

```python
class BaseProvider(ABC):
    @abstractmethod
    def fetch_metadata(self, symbol: str) -> Dict[str, Any]:
        pass
```

Avantages :
- Facilite l'ajout de nouveaux providers
- Permet de tester facilement avec des mocks
- Découple le code client des implémentations concrètes

### 2. Factory Pattern

`MetadataFactory` centralise la création des providers, simplifiant leur instanciation et configuration.

```python
provider = MetadataFactory.create_provider("coingecko", config)
```

Avantages :
- Encapsule la logique de création
- Permet d'enregistrer dynamiquement de nouveaux providers
- Centralise la configuration

### 3. Repository Pattern

`MetadataRepository` abstrait la couche de stockage, permettant de changer facilement de backend (Redis, InfluxDB, base de données, fichiers).

```python
repository.save(symbol, metadata)
metadata = repository.get(symbol)
```

Avantages :
- Découple le code métier du stockage
- Facilite les tests (mock du repository)
- Permet de changer de backend sans modifier le code métier

### 4. Service Pattern

`MetadataService` orchestre la collecte depuis plusieurs providers et l'agrégation des données.

Avantages :
- Point d'entrée unique pour le client
- Gère la logique de fusion des données
- Coordonne les providers et le repository

## Structure des Dossiers

```
crypto_metadata/
├── core/                    # Couche core
│   ├── base_provider.py    # Interface abstraite (Strategy)
│   ├── metadata_factory.py # Factory pour créer les providers
│   └── metadata_service.py  # Service principal (orchestration)
│
├── providers/               # Implémentations concrètes (Strategy)
│   ├── coingecko_provider.py    # Market data
│   ├── etherscan_provider.py    # Contrats blockchain
│   └── patent_provider.py        # Brevets
│
├── repository/             # Gestion du stockage (Repository)
│   └── metadata_repository.py
│
├── models/                 # Modèles de données
│   └── schemas.py          # Schémas Pydantic
│
├── config/                 # Configuration
│   └── metadata_config.py
│
└── examples/               # Exemples d'utilisation
    └── basic_usage.py
```

## Flux de Données

```
Client
  ↓
MetadataService
  ↓
MetadataFactory → Providers (CoinGecko, Etherscan, Patent)
  ↓
MetadataRepository → Stockage (mémoire, Redis, InfluxDB, etc.)
```

## Détails des Providers

### CoinGeckoProvider

**Source** : CoinGecko API (https://www.coingecko.com/api)

**Données récupérées** :
- Market cap, prix actuel, volume
- Informations générales (description, homepage)
- Dates (genesis date, ICO date)
- Données techniques (hashing algorithm, consensus)
- Réseaux sociaux (Twitter, GitHub)
- Contrats blockchain (si disponibles)

**Configuration** :
```python
{
    "api_key": "ton_api_key",  # Optionnel (gratuit sans clé)
    "timeout": 30
}
```

### EtherscanProvider

**Source** : Etherscan API (https://etherscan.io/apis)

**Données récupérées** :
- Informations sur les contrats smart contracts
- Adresses des contrats
- Créateur et date de création
- Code source (si vérifié)

**Configuration** :
```python
{
    "api_key": "ton_api_key",  # Requis pour certaines fonctionnalités
    "timeout": 30
}
```

### PatentProvider

**Source** : USPTO API (à implémenter complètement)

**Données récupérées** :
- Brevets liés aux cryptos
- Informations sur les inventeurs
- Dates de dépôt

**Note** : L'implémentation actuelle est un placeholder. Une implémentation complète nécessiterait une API de brevets (Google Patents, USPTO, etc.).

## Extension du Module

### Ajouter un Nouveau Provider

1. Créer une classe héritant de `BaseProvider` :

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
```

2. Enregistrer le provider dans la factory :

```python
from crypto_metadata.core.metadata_factory import MetadataFactory
MetadataFactory.register_provider("mon_provider", MonProvider)
```

3. Utiliser le provider :

```python
config = {"mon_provider": {"api_key": "..."}}
service = MetadataService(providers_config=config)
```

### Ajouter un Nouveau Backend de Stockage

1. Créer une classe héritant de `MetadataRepository` ou modifier `_save_to_backend`, `_get_from_backend`, etc.

2. Passer le backend au repository :

```python
backend = MonBackend()
repository = MetadataRepository(storage_backend=backend)
service = MetadataService(repository=repository)
```

## Exemples d'Utilisation

### Collecte Simple

```python
from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig

config = MetadataConfig.get_providers_config()
service = MetadataService(providers_config=config)

metadata = service.collect_metadata("BTC", save=True)
print(f"Market Cap: ${metadata.get('market_cap'):,.2f}")

service.close()
```

### Collecte Multiple

```python
symbols = ["BTC", "ETH", "BNB", "SOL"]
all_metadata = service.collect_multiple(symbols, save=True)
```

### Récupération depuis le Repository

```python
saved_metadata = service.get_metadata("BTC")
```

## Configuration

Les clés API peuvent être configurées via :

1. Variables d'environnement :
```bash
export COINGECKO_API_KEY="ton_api_key"
export ETHERSCAN_API_KEY="ton_api_key"
```

2. Configuration directe :
```python
config = {
    "coingecko": {"api_key": "ton_api_key"},
    "etherscan": {"api_key": "ton_api_key"},
}
```

## Gestion des Erreurs

Le module gère les erreurs de manière gracieuse :
- Si un provider échoue, les autres continuent
- Les erreurs sont loggées mais n'interrompent pas la collecte
- Les métadonnées partielles sont retournées

## Performance

- Les providers utilisent des sessions HTTP réutilisables
- Le repository peut utiliser un cache en mémoire
- La collecte peut être parallélisée (à implémenter si nécessaire)

## Tests

Pour tester le module :

```python
# Test unitaire d'un provider
from crypto_metadata.providers.coingecko_provider import CoinGeckoProvider

provider = CoinGeckoProvider()
provider.initialize()
metadata = provider.fetch_metadata("BTC")
assert "market_cap" in metadata
```

## Intégration Future

Le module peut être intégré avec :
- Le module `exchanges` pour enrichir les données de trading
- L'API FastAPI pour exposer les métadonnées
- Le module `ai` pour l'analyse des métadonnées

