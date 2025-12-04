# Scripts de test des bases de donnees

Documentation des scripts de test pour Redis et InfluxDB avec connexions simultanees.

## Vue d'ensemble

Plusieurs scripts permettent de tester les performances des bases de donnees avec des connexions simultanees :

- **test_db_concurrent.py/ps1** : Test complet avec ecritures et lectures
- **test_connections_simple.py/ps1** : Test simple de connexions uniquement
- **test_db_concurrent_standalone.py** : Version standalone pour execution distante

## Scripts disponibles

### test_db_concurrent.py / test_db_concurrent.ps1

Test complet des bases de donnees avec operations d'ecriture et de lecture.

**Bases de donnees testees :**
- Redis sur node6.lan (storage_node)
- InfluxDB sur node8.lan (influx_node)
- InfluxDB Historique sur node6.lan (influx_histo_node)

**Usage :**

```powershell
# Avec parametres par defaut (100 connexions, 100 operations)
.\scripts\tools\test_db_concurrent.ps1

# Avec parametres personnalises
.\scripts\tools\test_db_concurrent.ps1 -Connections 50 -OpsPerConnection 200

# Directement en Python
python scripts\tools\test_db_concurrent.py
```

**Variables d'environnement :**
- `NUM_CONNECTIONS` : Nombre de connexions simultanees (default: 42)
- `OPS_PER_CONNECTION` : Nombre d'operations par connexion (default: 100)

**Resultats affiches :**
- Temps total d'execution
- Nombre d'operations reussies/echouees
- Temps moyen, min, max par operation
- Debit (operations par seconde)
- Nombre de connexions echouees

### test_connections_simple.py / test_connections.ps1

Test simple qui verifie uniquement les connexions (sans operations d'ecriture/lecture).

**Usage :**

```powershell
# Test avec 50 connexions (par defaut)
.\scripts\tools\test_connections.ps1

# Test avec 100 connexions
.\scripts\tools\test_connections.ps1 -Connections 100

# Directement en Python
python scripts\tools\test_connections_simple.py -n 100
```

**Avantages :**
- Plus rapide (pas d'operations d'ecriture/lecture)
- Utile pour verifier rapidement que les optimisations fonctionnent
- Affiche les temps de connexion

### test_db_concurrent_standalone.py

Version standalone qui peut etre executee sur n'importe quel serveur sans avoir besoin du module config.

**Usage :**

```bash
# Sur un serveur distant
NUM_CONNECTIONS=50 OPS_PER_CONNECTION=100 python3 test_db_concurrent_standalone.py
```

**Configuration via variables d'environnement :**
- `REDIS_HOST` : Host Redis (default: localhost)
- `REDIS_PORT` : Port Redis (default: 6379)
- `INFLUX_HOST` : Host InfluxDB (default: localhost)
- `INFLUX_PORT` : Port InfluxDB (default: 8086)
- `INFLUX_DATABASE` : Base de donnees InfluxDB (default: crypto)

## Optimisations appliquees

### Redis (node6.lan)

Les optimisations suivantes ont ete appliquees pour supporter beaucoup de connexions simultanees :

- `maxclients` : 10000 (au lieu de 100 par defaut)
- `timeout` : 0 (desactive pour eviter les deconnexions)
- `tcp-keepalive` : 300 secondes
- `protected-mode` : no (pour accepter les connexions reseau)
- Limites systeme : NOFILE=65535, NPROC=32768
- Firewall : Port 6379 ouvert

**Script d'optimisation :**
```powershell
.\scripts\redis\fix_redis_connections_simple.ps1
```

### InfluxDB (node8.lan)

Optimisations pour les requetes frequentes :

- `max-concurrent-queries` : 100 (au lieu de 10)
- `query-timeout` : 60s (au lieu de 10s)
- `max-select-point` : 100M points
- `max-select-series` : 50000

**Script d'optimisation :**
```powershell
.\scripts\influxdb\optimize_influxdb_node8_safe.ps1
```

### InfluxDB Historique (node6.lan)

Optimisations specifiques pour le stockage long terme :

- `max-concurrent-queries` : 20 (moins que node8, c'est pour l'historique)
- `query-timeout` : 300s (plus long pour requetes historiques)
- `max-select-point` : 500M points
- `max-select-series` : 100000
- `cache-max-memory-size` : 500MB (plus de cache)
- `compact-full-write-cold-duration` : 24h (compaction quotidienne)
- `max-concurrent-compactions` : 2

**Script d'optimisation :**
```powershell
.\scripts\influxdb\optimize_influxdb_histo_node6.ps1
```

## Interpretation des resultats

### Resultats normaux

Pour 50 connexions simultanees :
- **Redis** : 50/50 connexions reussies, temps moyen < 100ms
- **InfluxDB** : 50/50 connexions reussies, temps moyen < 300ms
- **InfluxDB Historique** : 50/50 connexions reussies, temps moyen < 500ms

### Signes de problemes

- **Connexions echouees** : Verifier les limites systeme et la configuration
- **Temps de connexion eleves** : Verifier la latence reseau ou la charge du serveur
- **Timeouts** : Augmenter les timeouts dans la configuration

## Depannage

### Erreurs de connexion Redis

1. Verifier que Redis est accessible :
   ```powershell
   Test-NetConnection -ComputerName node6.lan -Port 6379
   ```

2. Verifier le firewall :
   ```powershell
   ssh pi@node6.lan "sudo ufw status | grep 6379"
   ```

3. Relancer l'optimisation :
   ```powershell
   .\scripts\redis\fix_redis_connections_simple.ps1
   ```

### Erreurs de connexion InfluxDB

1. Verifier qu'InfluxDB est accessible :
   ```powershell
   Test-NetConnection -ComputerName node8.lan -Port 8086
   ```

2. Verifier les logs :
   ```powershell
   ssh pi@node8.lan "sudo journalctl -u influxdb -n 20"
   ```

3. Relancer l'optimisation :
   ```powershell
   .\scripts\influxdb\optimize_influxdb_node8_safe.ps1
   ```

## Exemples d'utilisation

### Test rapide de connexions

```powershell
# Test rapide avec 20 connexions
.\scripts\tools\test_connections.ps1 -Connections 20
```

### Test complet de performance

```powershell
# Test avec 100 connexions et 200 operations par connexion
.\scripts\tools\test_db_concurrent.ps1 -Connections 100 -OpsPerConnection 200
```

### Test sur serveur distant

```powershell
# Test sur node6.lan directement
.\scripts\tools\test_db_concurrent_remote.ps1 -Node node6.lan -Connections 50
```

