# Tests des endpoints API

Ce dossier contient les scripts de test pour les endpoints de l'API CryptoCluster.

## Scripts disponibles

### test_api_endpoints.ps1

Script PowerShell pour tester tous les endpoints de l'API avec curl (via Invoke-WebRequest).

## Utilisation

### Prérequis

1. L'API doit être démarrée (sur le port 8000 par défaut)
2. Les services Redis et InfluxDB doivent être accessibles
3. PowerShell 5.1 ou supérieur (ou PowerShell Core 7+)

### Lancer les tests

```powershell
# Depuis le répertoire racine du projet
.\scripts\api\test_api_endpoints.ps1

# Avec une URL personnalisée
.\scripts\api\test_api_endpoints.ps1 -BaseUrl "http://localhost:8000"

# Avec affichage détaillé des réponses
.\scripts\api\test_api_endpoints.ps1 -Verbose
```

### Tests effectués

Le script teste les endpoints suivants :

1. **Health Check**
   - `GET /api/health` - Vérification de l'état de l'API et des services

2. **Root Endpoint**
   - `GET /` - Point d'entrée de l'API

3. **Candles Endpoints**
   - `GET /api/exchanges` - Liste des exchanges disponibles
   - `GET /api/symbols?exchange=binance` - Liste des symboles pour un exchange
   - `GET /api/candles?exchange=binance&symbol=BTC/USDT&timeframe=1h&limit=10` - Récupération de bougies
   - `GET /api/candles/latest?exchange=binance&symbol=BTC/USDT&timeframe=1h` - Dernière bougie

4. **Strategies Endpoints**
   - `GET /api/strategies` - Liste des stratégies disponibles
   - `GET /api/strategies/{strategy_name}` - Détails d'une stratégie spécifique

5. **Signals Endpoints**
   - `GET /api/signals` - Liste des signaux (avec filtres optionnels)
   - `GET /api/signals/latest` - Dernier signal

6. **Tests d'erreurs**
   - Endpoints inexistants
   - Paramètres manquants
   - Paramètres invalides

## Résultats

Le script affiche :
- Le statut de chaque test (OK ou FAIL)
- Le code de statut HTTP
- Un résumé final avec le nombre de tests réussis/échoués
- Le taux de réussite

## Notes

- Les tests WebSocket ne sont pas inclus dans ce script (nécessitent un client WebSocket spécialisé)
- Certains tests peuvent échouer si les données ne sont pas encore présentes dans InfluxDB
- Les tests d'erreurs vérifient que l'API retourne bien des erreurs appropriées pour les requêtes invalides

