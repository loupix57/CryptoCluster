# Résumé des sources d'informations crypto

## Sources actuellement disponibles

### 1. NewsAPI ✅
- **Type** : Articles généraux
- **Clé API** : Requise (gratuite, 100 req/jour)
- **Statut** : Fonctionnel
- **Résultats** : Articles depuis de nombreux sites

### 2. Reddit ✅
- **Type** : Posts communautaires
- **Clé API** : Optionnelle
- **Statut** : Fonctionnel
- **Résultats** : Posts depuis tous les subreddits

### 3. Reddit Crypto ✅
- **Type** : Posts communautaires crypto
- **Clé API** : Optionnelle
- **Statut** : Fonctionnel
- **Résultats** : Posts depuis subreddits crypto spécialisés
- **Subreddits** : r/CryptoCurrency, r/Bitcoin, r/ethereum, r/CryptoMarkets, r/defi, etc.

### 4. CryptoPanic ⚠️
- **Type** : News crypto agrégées
- **Clé API** : Requise (gratuite disponible)
- **Statut** : Nécessite clé API
- **Sources agrégées** : CoinDesk, CoinTelegraph, The Block, Reddit, Twitter, blogs crypto
- **Obtenir clé** : https://cryptopanic.com/developers/api/

### 5. Twitter/X ⚠️
- **Type** : Tweets et mentions
- **Clé API** : Bearer Token requis
- **Statut** : Nécessite Bearer Token (OAuth 2.0 ne fonctionne pas)
- **Obtenir** : https://developer.twitter.com/

### 6. CoinGecko News ❌
- **Type** : Actualités crypto
- **Statut** : Non disponible (API v3 n'a pas d'endpoint news)
- **Note** : Provider créé mais désactivé en attendant une mise à jour de l'API

## Total : 6 providers (4 fonctionnels, 2 nécessitent clés API)

## Utilisation recommandée

### Configuration minimale (sans clés API supplémentaires)
```python
providers_config = {
    "reddit": {},  # Fonctionne sans auth
    "reddit_crypto": {},  # Fonctionne sans auth
    "articles": {
        "newsapi_key": os.getenv("NEWSAPI_KEY")  # Clé gratuite
    }
}
```

### Configuration optimale (avec toutes les clés)
```python
providers_config = {
    "twitter": {
        "bearer_token": os.getenv("TWITTER_BEARER_TOKEN")
    },
    "reddit": {
        "client_id": os.getenv("REDDIT_CLIENT_ID"),
        "client_secret": os.getenv("REDDIT_CLIENT_SECRET")
    },
    "reddit_crypto": {
        "client_id": os.getenv("REDDIT_CLIENT_ID"),
        "client_secret": os.getenv("REDDIT_CLIENT_SECRET")
    },
    "articles": {
        "newsapi_key": os.getenv("NEWSAPI_KEY")
    },
    "cryptopanic": {
        "api_key": os.getenv("CRYPTOPANIC_API_KEY")
    }
}
```

## Sources futures à implémenter

Voir `ADDITIONAL_SOURCES.md` pour la liste complète des sources possibles.

