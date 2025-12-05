# Changelog - Module Social Data

## Version 0.1.0 - Feature/Social Data Collection

### Ajouté

- **Module social_data** : Module complet pour collecter des données depuis les réseaux sociaux et articles
  - Structure modulaire avec pattern Provider/Factory/Service
  - Support de Twitter/X, Reddit et Articles (NewsAPI)
  
- **Providers** :
  - `TwitterProvider` : Récupération de tweets via API Twitter v2
  - `RedditProvider` : Récupération de posts Reddit (avec support authentification optionnelle)
  - `ArticlesProvider` : Récupération d'articles crypto via NewsAPI
  
- **Service principal** :
  - `SocialService` : Orchestration de la collecte depuis tous les providers
  - Recherche par symbole crypto avec mapping automatique
  - Filtrage par dates
  - Agrégation des résultats
  
- **Intégration API** :
  - Router FastAPI `/api/social` avec endpoints :
    - `GET /api/social/search` : Recherche générale
    - `GET /api/social/symbol/{symbol}` : Recherche par symbole crypto
    - `GET /api/social/providers` : Liste des providers disponibles
  
- **Exemples** :
  - `basic_usage.py` : Exemple basique d'utilisation
  - `collect_for_symbols.py` : Collecte en batch pour plusieurs symboles
  - `test_imports.py` : Script de test des imports
  
- **Configuration** :
  - Ajout des variables d'environnement dans `env_example.txt`
  - Support Twitter Bearer Token
  - Support Reddit OAuth2 (optionnel)
  - Support NewsAPI

### Structure créée

```
social_data/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── base_provider.py
│   ├── social_factory.py
│   └── social_service.py
├── providers/
│   ├── __init__.py
│   ├── twitter_provider.py
│   ├── reddit_provider.py
│   └── articles_provider.py
├── examples/
│   ├── __init__.py
│   ├── basic_usage.py
│   ├── collect_for_symbols.py
│   └── test_imports.py
├── README.md
└── CHANGELOG.md
```

### Notes

- Compatible Python 3.9 (pas de type hints)
- Gestion automatique des erreurs et rate limiting
- Normalisation des données pour format cohérent
- Documentation complète dans README.md

