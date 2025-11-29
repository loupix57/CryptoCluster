# Dépannage de l'API - Erreurs de connexion InfluxDB

## Problème observé

Les endpoints `/api/candles` et `/api/symbols` retournent des erreurs avec `Status: 0` (timeout de connexion).

## Causes possibles

### 1. Connexion impossible à InfluxDB (le plus probable)

**Symptômes :**
- Erreurs avec `Status: 0` (timeout)
- Temps de réponse très courts (1-10ms) = échec immédiat
- Message d'erreur : `Failed to establish a new connection`

**Cause :**
L'API tourne sur Windows et essaie de se connecter à `node6.lan:8086` (InfluxDB sur Raspberry Pi), mais :
- Le Raspberry Pi n'est pas accessible depuis Windows
- Le firewall bloque la connexion
- Le service InfluxDB n'est pas démarré sur node6.lan

**Solutions :**

1. **Vérifier l'accessibilité du Raspberry Pi :**
   ```powershell
   # Depuis Windows PowerShell
   ping node6.lan
   Test-NetConnection -ComputerName node6.lan -Port 8086
   ```

2. **Vérifier que InfluxDB est démarré sur node6.lan :**
   ```bash
   # Sur le Raspberry Pi
   ssh pi@node6.lan
   sudo systemctl status influxdb
   # ou
   curl http://localhost:8086/ping
   ```

3. **Vérifier la configuration réseau :**
   - Le Raspberry Pi doit être sur le même réseau que Windows
   - Le port 8086 doit être ouvert (pas de firewall)

### 2. Pas de données dans InfluxDB

**Symptômes :**
- Connexion réussie (pas de timeout)
- Endpoints retournent des listes vides `[]`
- `/api/exchanges` retourne `[]`

**Cause :**
Le collector n'a pas été lancé ou n'a pas collecté de données.

**Solution :**

1. **Lancer le collector pour remplir InfluxDB :**
   ```bash
   # Sur le Raspberry Pi ou depuis Windows (si Python est installé)
   python start_collector.py
   ```

2. **Vérifier que le collector fonctionne :**
   - Le collector collecte les données toutes les secondes
   - Il synchronise vers InfluxDB toutes les 60 secondes
   - Vérifier les logs pour voir si des erreurs apparaissent

3. **Vérifier les données dans InfluxDB :**
   ```bash
   # Sur node6.lan
   influx -database crypto -execute "SHOW MEASUREMENTS"
   influx -database crypto -execute "SELECT * FROM candles LIMIT 10"
   ```

## Flux de données

```
1. Collector (start_collector.py)
   ↓
2. Collecte depuis exchanges (CCXT) → RedisTimeSeries (node6.lan:6379)
   ↓
3. Synchronisation périodique → InfluxDB (node6.lan:8086)
   ↓
4. Calcul des bougies → InfluxDB
   ↓
5. API FastAPI lit depuis InfluxDB
```

## Configuration

Les hôtes sont configurés dans :
- `api/config.py` : Configuration de l'API
- `config/storage_config.py` : Configuration globale
- `env_example.txt` : Variables d'environnement (copier vers `.env`)

**Valeurs par défaut :**
- `REDIS_HOST=node6.lan`
- `INFLUX_HOST=node6.lan`
- `REDIS_PORT=6379`
- `INFLUX_PORT=8086`

## Tests de diagnostic

### Test 1 : Vérifier la connexion depuis Windows

```powershell
# Test de connexion TCP
Test-NetConnection -ComputerName node6.lan -Port 8086

# Test avec curl (si disponible)
curl http://node6.lan:8086/ping
```

### Test 2 : Vérifier depuis le Raspberry Pi

```bash
# Sur node6.lan
curl http://localhost:8086/ping
# Devrait retourner : {"version":"..."}

# Vérifier les données
influx -database crypto -execute "SHOW TAG VALUES FROM candles WITH KEY = exchange"
```

### Test 3 : Tester l'API avec des données mockées

Pour tester l'API sans InfluxDB, tu peux modifier temporairement `api/services/influx_service.py` pour retourner des données de test.

## Endpoints qui nécessitent InfluxDB

Ces endpoints échoueront si InfluxDB n'est pas accessible :
- `GET /api/exchanges` - Liste des exchanges (retourne `[]` si pas de données)
- `GET /api/symbols?exchange=binance` - Liste des symboles
- `GET /api/candles?exchange=...&symbol=...` - Bougies OHLCV
- `GET /api/candles/latest?exchange=...&symbol=...` - Dernière bougie

Ces endpoints fonctionnent sans InfluxDB :
- `GET /api/health` - Health check (vérifie la connexion)
- `GET /api/strategies` - Liste des stratégies
- `GET /api/signals` - Signaux (utilise un cache en mémoire)

## Solutions de contournement

### Option 1 : Lancer l'API sur le Raspberry Pi

Au lieu de lancer l'API sur Windows, lance-la directement sur node6.lan :

```bash
ssh pi@node6.lan
cd /path/to/CryptoCluster
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Puis accède à l'API depuis Windows : `http://node6.lan:8000`

### Option 2 : Tunnel SSH

Créer un tunnel SSH pour accéder à InfluxDB :

```powershell
# Depuis Windows
ssh -L 8086:localhost:8086 pi@node6.lan
```

Puis dans `.env` :
```
INFLUX_HOST=localhost
INFLUX_PORT=8086
```

### Option 3 : Mode développement avec données mockées

Pour développer sans InfluxDB, créer un service mock qui retourne des données de test.

## Commandes utiles

```bash
# Vérifier les services sur node6.lan
ssh pi@node6.lan "sudo systemctl status influxdb redis"

# Voir les logs InfluxDB
ssh pi@node6.lan "sudo journalctl -u influxdb -f"

# Vérifier les données dans InfluxDB
ssh pi@node6.lan "influx -database crypto -execute 'SHOW MEASUREMENTS'"

# Lancer le collector
python start_collector.py
```

