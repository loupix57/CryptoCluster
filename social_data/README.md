# Module Social Data - CryptoCluster

Module de collecte de données depuis les réseaux sociaux et articles pour le projet CryptoCluster.

## Fonctionnalités

Ce module permet de récupérer des informations depuis :

- **Twitter/X** : Tweets, mentions, hashtags avec métadonnées (likes, retweets, etc.)
- **Reddit** : Posts et commentaires depuis tous les subreddits
- **Reddit Crypto** : Posts depuis les subreddits crypto spécialisés (r/CryptoCurrency, r/Bitcoin, etc.)
- **Articles** : Articles crypto depuis NewsAPI
- **CryptoPanic** : News crypto agrégées depuis de nombreuses sources (CoinDesk, CoinTelegraph, etc.)
- **CoinGecko News** : Actualités crypto (non disponible dans API v3, à venir)

## Installation

Les dépendances nécessaires sont déjà dans `requirements.txt`. Si besoin :

```bash
conda activate cryptocluster
pip install requests
```

## Configuration

Ajouter les clés API dans le fichier `.env` (voir `env_example.txt`) :

```bash
# Twitter/X
TWITTER_BEARER_TOKEN=ton_bearer_token

# Reddit (optionnel, pour plus de requêtes)
REDDIT_CLIENT_ID=ton_client_id
REDDIT_CLIENT_SECRET=ton_client_secret

# NewsAPI
NEWSAPI_KEY=ta_cle_api
```

### Obtenir les clés API

- **Twitter/X** : https://developer.twitter.com/
  - Créer un compte développeur
  - Créer une app et générer un Bearer Token
  
- **Reddit** : https://www.reddit.com/prefs/apps
  - Créer une application
  - Noter le Client ID et Secret
  
- **NewsAPI** : https://newsapi.org/
  - S'inscrire pour obtenir une clé gratuite (100 requêtes/jour)

## Utilisation

### Exemple basique

```python
from social_data.core.social_service import SocialService
import os

# Configuration
providers_config = {
    "twitter": {
        "bearer_token": os.getenv("TWITTER_BEARER_TOKEN")
    },
    "reddit": {
        "client_id": os.getenv("REDDIT_CLIENT_ID"),
        "client_secret": os.getenv("REDDIT_CLIENT_SECRET")
    },
    "articles": {
        "newsapi_key": os.getenv("NEWSAPI_KEY")
    }
}

# Créer le service
service = SocialService(providers_config)

# Rechercher pour un symbole crypto
results = service.search_by_symbol("BTC", limit=20)

# Parcourir les résultats
for source, data in results["sources"].items():
    print(f"{source}: {data['count']} résultats")
    for item in data["data"]:
        print(f"  - {item}")
```

### Recherche avec dates

```python
from datetime import datetime, timedelta

# Recherche sur les 7 derniers jours
since = datetime.utcnow() - timedelta(days=7)
results = service.search_by_symbol("ETH", limit=50, since=since)
```

### Recherche sur un provider spécifique

```python
# Twitter uniquement
results = service.search("bitcoin", providers=["twitter"], limit=10)

# Reddit uniquement
results = service.search("ethereum", providers=["reddit"], limit=10)
```

### Exemple complet

Voir `social_data/examples/basic_usage.py` pour un exemple complet.

```bash
conda activate cryptocluster
python social_data/examples/basic_usage.py
```

## Structure

```
social_data/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── base_provider.py      # Interface de base pour les providers
│   ├── social_factory.py     # Factory pour créer les providers
│   └── social_service.py     # Service principal
├── providers/
│   ├── __init__.py
│   ├── twitter_provider.py   # Provider Twitter/X
│   ├── reddit_provider.py    # Provider Reddit
│   └── articles_provider.py  # Provider Articles
├── examples/
│   └── basic_usage.py        # Exemples d'utilisation
└── README.md
```

## Format des données

### Twitter

```python
{
    "id": "tweet_id",
    "text": "Contenu du tweet",
    "author": {
        "id": "user_id",
        "username": "username",
        "name": "Display Name",
        "verified": false
    },
    "created_at": "2024-01-01T12:00:00Z",
    "metrics": {
        "like_count": 10,
        "retweet_count": 5,
        "reply_count": 2
    },
    "lang": "en",
    "source": "twitter"
}
```

### Reddit

```python
{
    "id": "post_id",
    "title": "Titre du post",
    "text": "Contenu du post",
    "author": "username",
    "subreddit": "CryptoCurrency",
    "created_at": "2024-01-01T12:00:00",
    "score": 100,
    "upvote_ratio": 0.95,
    "num_comments": 50,
    "url": "https://...",
    "permalink": "https://reddit.com/...",
    "source": "reddit"
}
```

### Articles

```python
{
    "id": "article_url",
    "title": "Titre de l'article",
    "description": "Description",
    "content": "Contenu complet",
    "author": "Author Name",
    "source_name": "CoinDesk",
    "url": "https://...",
    "image_url": "https://...",
    "published_at": "2024-01-01T12:00:00",
    "provider": "newsapi"
}
```

## Limitations

- **Twitter/X** : Limites de rate selon le type de compte développeur
- **Reddit** : Sans authentification : ~60 requêtes/minute. Avec authentification : plus de requêtes
- **NewsAPI** : Plan gratuit : 100 requêtes/jour, articles jusqu'à 1 mois

## Extension

### Ajouter un nouveau provider

1. Créer une classe héritant de `BaseSocialProvider`
2. Implémenter les méthodes abstraites
3. Enregistrer dans `SocialFactory`

Exemple :

```python
from social_data.core.base_provider import BaseSocialProvider
from social_data.core.social_factory import SocialFactory

class MonProvider(BaseSocialProvider):
    def _do_initialize(self):
        # Initialisation
        return True
    
    def search(self, query, limit=50, since=None, until=None):
        # Recherche
        return []
    
    def get_supported_fields(self):
        return ["champ1", "champ2"]

# Enregistrer
SocialFactory.register_provider("mon_provider", MonProvider)
```

## Intégration avec l'API

Le module peut être intégré dans l'API FastAPI pour exposer les données sociales :

```python
from fastapi import APIRouter
from social_data.core.social_service import SocialService

router = APIRouter()

@router.get("/social/{symbol}")
async def get_social_data(symbol: str):
    service = SocialService()
    results = service.search_by_symbol(symbol, limit=50)
    return results
```

## Stockage en base de données

Pour stocker les données collectées, **PostgreSQL est recommandé** (voir `docs/DATABASE_RECOMMENDATION.md`).

### Pourquoi PostgreSQL ?

- **Déjà intégré** dans le projet (SQLAlchemy configuré)
- **Full-text search excellent** avec tsvector/tsquery
- **Production-ready** et performant
- **Compatibilité** avec l'infrastructure existante

### Utilisation

```python
from social_data.repository.sqlalchemy_repository import SQLAlchemyRepository
from social_data.core.enhanced_social_service import EnhancedSocialService

# Créer le repository (utilise DATABASE_URL ou sqlite par défaut)
repository = SQLAlchemyRepository()

# Utiliser avec le service
service = EnhancedSocialService(
    providers_config=providers_config,
    repository=repository
)

# Rechercher et sauvegarder automatiquement
results = service.search_by_symbol("BTC", limit=50, save=True)

# Rechercher dans la base
posts = repository.search_fulltext("bitcoin price", symbol="BTC", limit=10)
```

Voir `examples/database_usage.py` pour un exemple complet.

## Notes

- Les providers gèrent automatiquement les erreurs et rate limiting
- Les données sont normalisées pour un format cohérent
- Les timestamps sont convertis en format ISO
- Les recherches peuvent être filtrées par date
- **Design patterns** : Decorator, Builder, Repository, Observer, Chain of Responsibility (voir `examples/advanced_usage.py`)

