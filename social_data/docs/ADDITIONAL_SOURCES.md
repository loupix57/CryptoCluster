# Sources d'informations crypto supplémentaires

## Providers ajoutés

### 1. CryptoPanic

**Source** : https://cryptopanic.com/

**Description** : Agrégateur de news crypto qui collecte les actualités depuis de nombreuses sources :
- CoinDesk, CoinTelegraph, The Block
- Reddit, Twitter
- Blogs crypto spécialisés
- Et bien d'autres

**Avantages** :
- API gratuite disponible
- Agrégation de nombreuses sources
- Filtrage par crypto
- Votes de la communauté

**Configuration** :
```bash
CRYPTOPANIC_API_KEY=ta_cle_api  # Optionnel, fonctionne sans clé avec limites
```

**API** : https://cryptopanic.com/developers/api/

### 2. CoinGecko News

**Source** : https://www.coingecko.com/

**Description** : Actualités crypto depuis CoinGecko (déjà utilisé pour les métadonnées).

**Avantages** :
- Même API que les métadonnées
- Pas besoin de nouvelle clé API
- Sources fiables

**Configuration** :
```bash
COINGECKO_API_KEY=ta_cle_api  # Optionnel, fonctionne sans clé avec limites
```

### 3. Reddit Crypto (amélioré)

**Source** : Reddit

**Description** : Version spécialisée du provider Reddit qui se concentre sur les subreddits crypto populaires :
- r/CryptoCurrency
- r/Bitcoin
- r/ethereum
- r/CryptoMarkets
- r/defi
- etc.

**Avantages** :
- Focus sur les communautés crypto
- Meilleure pertinence des résultats
- Recherche dans plusieurs subreddits simultanément

**Configuration** : Même que Reddit standard
```bash
REDDIT_CLIENT_ID=ton_client_id  # Optionnel
REDDIT_CLIENT_SECRET=ton_secret  # Optionnel
```

## Autres sources possibles (à implémenter)

### 4. The Block

**Source** : https://www.theblock.co/

**Description** : Site d'actualités blockchain et crypto.

**Note** : Pas d'API publique facilement accessible, nécessiterait du scraping.

### 5. Messari

**Source** : https://messari.io/

**Description** : Plateforme de données et analyses crypto.

**Note** : API payante, nécessite un abonnement.

### 6. Glassnode

**Source** : https://glassnode.com/

**Description** : Données on-chain et analyses quantitatives.

**Note** : API payante, focus sur les données on-chain plutôt que les news.

### 7. CryptoCompare

**Source** : https://www.cryptocompare.com/

**Description** : Données de marché et actualités.

**Note** : API disponible mais peut nécessiter une clé API.

### 8. YouTube

**Source** : YouTube API

**Description** : Vidéos crypto depuis YouTube.

**Note** : Nécessite YouTube Data API v3, quota limité.

### 9. GitHub

**Source** : GitHub API

**Description** : Repositories et activités des projets crypto.

**Note** : Utile pour suivre le développement technique des projets.

## Utilisation

```python
from social_data.core.social_service import SocialService
import os

providers_config = {
    "cryptopanic": {
        "api_key": os.getenv("CRYPTOPANIC_API_KEY")  # Optionnel
    },
    "coingecko_news": {
        "api_key": os.getenv("COINGECKO_API_KEY")  # Optionnel
    },
    "reddit_crypto": {
        "client_id": os.getenv("REDDIT_CLIENT_ID"),  # Optionnel
        "client_secret": os.getenv("REDDIT_CLIENT_SECRET")  # Optionnel
    }
}

service = SocialService(providers_config)
results = service.search_by_symbol("BTC", limit=20)
```

## Comparaison des sources

| Source | Type | Gratuit | Limites | Qualité |
|--------|------|---------|---------|---------|
| NewsAPI | Articles généraux | Oui (100 req/jour) | Limité | Bonne |
| CryptoPanic | News crypto agrégées | Oui (sans clé) | Modéré | Excellente |
| CoinGecko News | News crypto | Oui (sans clé) | Modéré | Bonne |
| Reddit Crypto | Posts communautaires | Oui | Modéré | Variable |
| Twitter | Tweets | Oui (avec clé) | Limité | Variable |
| Reddit | Posts généraux | Oui | Modéré | Variable |

## Recommandations

Pour une couverture complète, utilise :
1. **CryptoPanic** : Pour les news agrégées (excellent)
2. **CoinGecko News** : Pour les actualités officielles
3. **Reddit Crypto** : Pour les discussions communautaires
4. **NewsAPI** : Pour les articles généraux
5. **Twitter** : Pour les tweets et mentions (si Bearer Token disponible)

