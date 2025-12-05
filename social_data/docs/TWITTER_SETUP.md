# Configuration Twitter/X API

## Problème avec OAuth 2.0 Client ID/Secret

Les identifiants OAuth 2.0 que tu as fournis retournent une erreur 403. Cela peut être dû à :
- Permissions insuffisantes sur l'app Twitter
- Format d'authentification incorrect
- App Twitter non configurée correctement

## Solution recommandée : Bearer Token direct

Pour Twitter API v2, la méthode la plus simple est d'utiliser un **Bearer Token** directement.

### Étapes pour obtenir un Bearer Token

1. Va sur https://developer.twitter.com/
2. Connecte-toi avec ton compte
3. Va dans "Projects & Apps" → Ton app
4. Dans l'onglet "Keys and tokens"
5. Sous "Bearer Token", clique sur "Generate" ou "Regenerate"
6. Copie le Bearer Token

### Configuration dans .env

```bash
TWITTER_BEARER_TOKEN=ton_bearer_token_ici
```

### Alternative : Utiliser OAuth 2.0 (si Bearer Token ne fonctionne pas)

Si tu veux vraiment utiliser OAuth 2.0, il faut :

1. Vérifier que ton app Twitter a les bonnes permissions
2. Utiliser l'endpoint correct pour obtenir le Bearer Token
3. Vérifier que les clés sont au bon format

Le code actuel supporte OAuth 2.0 mais nécessite que les clés soient valides et que l'app ait les bonnes permissions.

## Test

Une fois le Bearer Token configuré :

```bash
python social_data/examples/basic_usage.py
```

Le provider Twitter devrait s'initialiser correctement.

