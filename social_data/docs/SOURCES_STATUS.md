# Statut des sources d'informations crypto

## Sources opérationnelles

### ✅ NewsAPI (Articles)
- **Statut** : Fonctionnel
- **Clé API** : Requise (gratuite, 100 req/jour)
- **Résultats** : Articles généraux sur crypto
- **Qualité** : Bonne

### ✅ Reddit (Standard)
- **Statut** : Fonctionnel
- **Clé API** : Optionnelle (plus de requêtes avec auth)
- **Résultats** : Posts depuis tous les subreddits
- **Qualité** : Variable

### ✅ Reddit Crypto (Spécialisé)
- **Statut** : Fonctionnel
- **Clé API** : Optionnelle
- **Résultats** : Posts depuis subreddits crypto (r/CryptoCurrency, r/Bitcoin, etc.)
- **Qualité** : Meilleure pertinence

## Sources nécessitant une clé API

### ⚠️ CryptoPanic
- **Statut** : Nécessite une clé API
- **Clé API** : Requise (gratuite disponible)
- **Obtenir** : https://cryptopanic.com/developers/api/
- **Avantages** : Agrège de nombreuses sources crypto
- **Note** : L'API nécessite un `auth_token` même pour l'usage de base

### ⚠️ Twitter/X
- **Statut** : Nécessite Bearer Token
- **Clé API** : Bearer Token requis
- **Obtenir** : https://developer.twitter.com/
- **Note** : OAuth 2.0 Client ID/Secret ne fonctionne pas (erreur 403)

### ❌ CoinGecko News
- **Statut** : Non disponible
- **Raison** : L'API CoinGecko v3 n'a pas d'endpoint news
- **Alternative** : Utiliser CryptoPanic ou NewsAPI

## Sources à implémenter (futures)

### 📋 CoinDesk
- **Type** : Site d'actualités crypto
- **API** : Pas d'API publique facile
- **Méthode** : Scraping (nécessite respect robots.txt)

### 📋 CoinTelegraph
- **Type** : Site d'actualités crypto
- **API** : Pas d'API publique facile
- **Méthode** : Scraping

### 📋 The Block
- **Type** : Site d'actualités blockchain
- **API** : Pas d'API publique
- **Méthode** : Scraping

### 📋 Messari
- **Type** : Données et analyses crypto
- **API** : Payante (nécessite abonnement)
- **Note** : Focus sur données plutôt que news

### 📋 Glassnode
- **Type** : Données on-chain
- **API** : Payante
- **Note** : Focus sur données on-chain, pas news

### 📋 CryptoCompare
- **Type** : Données de marché et actualités
- **API** : Disponible (peut nécessiter clé)
- **Note** : À explorer

### 📋 YouTube
- **Type** : Vidéos crypto
- **API** : YouTube Data API v3 (quota limité)
- **Note** : Utile pour suivre les chaînes crypto

### 📋 GitHub
- **Type** : Repositories et activités projets
- **API** : GitHub API (gratuite avec limites)
- **Note** : Utile pour suivre le développement technique

## Recommandations actuelles

Pour une couverture complète **sans clés API supplémentaires** :
1. **NewsAPI** : Articles généraux (clé gratuite)
2. **Reddit** : Discussions communautaires (sans auth)
3. **Reddit Crypto** : Focus crypto (sans auth)

Pour une couverture **optimale** :
1. **NewsAPI** : Articles généraux
2. **CryptoPanic** : News crypto agrégées (clé gratuite)
3. **Reddit Crypto** : Discussions communautaires
4. **Twitter** : Tweets et mentions (Bearer Token)

## Obtenir les clés API manquantes

### CryptoPanic
1. Va sur https://cryptopanic.com/developers/api/
2. Crée un compte
3. Génère une clé API (gratuite)
4. Ajoute dans `.env` : `CRYPTOPANIC_API_KEY=ta_cle`

### Twitter Bearer Token
1. Va sur https://developer.twitter.com/
2. Crée une app
3. Génère un Bearer Token
4. Ajoute dans `.env` : `TWITTER_BEARER_TOKEN=ton_token`

