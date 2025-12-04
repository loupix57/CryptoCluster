# Scripts d'optimisation des bases de donnees

Documentation des scripts d'optimisation pour Redis et InfluxDB.

## Vue d'ensemble

Les scripts d'optimisation permettent de configurer automatiquement Redis et InfluxDB pour supporter beaucoup de connexions simultanees et optimiser les performances.

## Scripts Redis

### fix_redis_connections_simple.ps1

Script principal pour optimiser Redis sur node6.lan.

**Modifications appliquees :**
- `maxclients` : 10000
- `timeout` : 0 (desactive)
- `tcp-keepalive` : 300
- `protected-mode` : no
- `bind` : 0.0.0.0
- Limites systeme : NOFILE=65535, NPROC=32768

**Usage :**

```powershell
# Optimisation par defaut (node6.lan)
.\scripts\redis\fix_redis_connections_simple.ps1

# Sur un autre serveur
.\scripts\redis\fix_redis_connections_simple.ps1 -Node node7.lan
```

**Ce que fait le script :**
1. Verifie l'etat actuel de Redis
2. Sauvegarde la configuration actuelle
3. Modifie les parametres critiques
4. Configure les limites systeme
5. Redemarre Redis
6. Verifie que Redis fonctionne

### fix_redis_connections.ps1

Version alternative avec plus de details (peut avoir des problemes d'encodage).

## Scripts InfluxDB

### optimize_influxdb_node8_safe.ps1

Optimise InfluxDB sur node8.lan pour les requetes frequentes.

**Modifications appliquees :**
- `max-concurrent-queries` : 100
- `query-timeout` : 60s
- `max-select-point` : 100M
- `max-select-series` : 50000

**Usage :**

```powershell
# Optimisation par defaut (node8.lan)
.\scripts\influxdb\optimize_influxdb_node8_safe.ps1

# Sur un autre serveur
.\scripts\influxdb\optimize_influxdb_node8_safe.ps1 -Node node7.lan
```

### optimize_influxdb_histo_node6.ps1

Optimise InfluxDB sur node6.lan pour l'historique long terme.

**Modifications appliquees :**
- `max-concurrent-queries` : 20 (moins que node8)
- `query-timeout` : 300s (plus long)
- `max-select-point` : 500M
- `max-select-series` : 100000
- `cache-max-memory-size` : 500MB
- `compact-full-write-cold-duration` : 24h
- `max-concurrent-compactions` : 2

**Usage :**

```powershell
# Optimisation par defaut (node6.lan)
.\scripts\influxdb\optimize_influxdb_histo_node6.ps1

# Sur un autre serveur
.\scripts\influxdb\optimize_influxdb_histo_node6.ps1 -Node node7.lan
```

## Configuration avant optimisation

### Redis

Avant optimisation :
- `maxclients` : 100 (par defaut)
- `timeout` : 300 secondes
- Limites systeme : Faibles

Apres optimisation :
- `maxclients` : 10000
- `timeout` : 0 (desactive)
- Limites systeme : NOFILE=65535, NPROC=32768

### InfluxDB (node8)

Avant optimisation :
- `max-concurrent-queries` : 10
- `query-timeout` : 10s
- `max-select-point` : 10M

Apres optimisation :
- `max-concurrent-queries` : 100
- `query-timeout` : 60s
- `max-select-point` : 100M

### InfluxDB Historique (node6)

Avant optimisation :
- `max-concurrent-queries` : 10
- `query-timeout` : 10s
- Cache limite

Apres optimisation :
- `max-concurrent-queries` : 20
- `query-timeout` : 300s
- Cache : 500MB
- Compaction quotidienne

## Verification apres optimisation

### Verifier Redis

```powershell
ssh pi@node6.lan "redis-cli CONFIG GET maxclients"
ssh pi@node6.lan "redis-cli CONFIG GET timeout"
ssh pi@node6.lan "redis-cli INFO clients"
```

### Verifier InfluxDB

```powershell
ssh pi@node8.lan "grep max-concurrent-queries /etc/influxdb/influxdb.conf"
ssh pi@node8.lan "curl -s http://localhost:8086/ping"
```

### Verifier InfluxDB Historique

```powershell
ssh pi@node6.lan "grep max-concurrent-queries /etc/influxdb/influxdb.conf"
ssh pi@node6.lan "grep cache-max-memory-size /etc/influxdb/influxdb.conf"
```

## Restauration de la configuration

Tous les scripts creent une sauvegarde avant modification :

```bash
# Redis
sudo cp /etc/redis/redis.conf.backup.* /etc/redis/redis.conf
sudo systemctl restart redis-server

# InfluxDB
sudo cp /etc/influxdb/influxdb.conf.backup.* /etc/influxdb/influxdb.conf
sudo systemctl restart influxdb
```

## Depannage

### Redis ne demarre pas apres optimisation

1. Verifier les logs :
   ```bash
   sudo journalctl -u redis-server -n 50
   ```

2. Restaurer la sauvegarde :
   ```bash
   sudo cp /etc/redis/redis.conf.backup.* /etc/redis/redis.conf
   sudo systemctl restart redis-server
   ```

### InfluxDB ne demarre pas apres optimisation

1. Verifier la syntaxe :
   ```bash
   sudo influxd config -config /etc/influxdb/influxdb.conf
   ```

2. Verifier les logs :
   ```bash
   sudo journalctl -u influxdb -n 50
   ```

3. Restaurer la sauvegarde :
   ```bash
   sudo cp /etc/influxdb/influxdb.conf.backup.* /etc/influxdb/influxdb.conf
   sudo systemctl restart influxdb
   ```

## Ordre d'execution recommande

1. Optimiser Redis sur node6 :
   ```powershell
   .\scripts\redis\fix_redis_connections_simple.ps1
   ```

2. Optimiser InfluxDB sur node8 :
   ```powershell
   .\scripts\influxdb\optimize_influxdb_node8_safe.ps1
   ```

3. Optimiser InfluxDB Historique sur node6 :
   ```powershell
   .\scripts\influxdb\optimize_influxdb_histo_node6.ps1
   ```

4. Tester les connexions :
   ```powershell
   .\scripts\tools\test_connections.ps1 -Connections 50
   ```

5. Tester les performances :
   ```powershell
   .\scripts\tools\test_db_concurrent.ps1 -Connections 50
   ```

