# Scripts de Monitoring

Scripts pour surveiller et diagnostiquer le système CryptoCluster.

## monitor_worker_logs.ps1

Surveille les logs des workers Dispy sur tous les nœuds du cluster.

### Usage

```powershell
# Voir les logs récents (5 dernières minutes) de tous les nœuds
.\scripts\monitoring\monitor_worker_logs.ps1

# Voir uniquement les erreurs
.\scripts\monitoring\monitor_worker_logs.ps1 -Filter "ERROR|Exception|Traceback"

# Voir les logs des 10 dernières minutes
.\scripts\monitoring\monitor_worker_logs.ps1 -Since "10 minutes ago"

# Suivre les logs en temps réel (un seul nœud)
.\scripts\monitoring\monitor_worker_logs.ps1 -Follow

# Suivre les logs avec filtre d'erreurs
.\scripts\monitoring\monitor_worker_logs.ps1 -Follow -Filter "ERROR|Exception"
```

### Paramètres

- `-Filter` : Expression régulière pour filtrer les logs (ex: "ERROR|Exception")
- `-Since` : Période à consulter (ex: "10 minutes ago", "1 hour ago")
- `-Follow` : Suivre les logs en temps réel (mode `journalctl -f`)

### Exemples

```powershell
# Voir toutes les erreurs des 15 dernières minutes
.\scripts\monitoring\monitor_worker_logs.ps1 -Since "15 minutes ago" -Filter "ERROR|Exception|Traceback"

# Surveiller en temps réel les erreurs sur node6
.\scripts\monitoring\monitor_worker_logs.ps1 -Follow -Filter "ERROR"
```

## Autres scripts

- `check_redis.py` : Vérifie Redis et RedisTimeSeries
- `check_influxdb.py` : Vérifie InfluxDB
- `monitor_system.py` : Vue d'ensemble du système
- `health_check.py` : Health checks rapides




































