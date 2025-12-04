# Optimisation Redis pour CryptoCluster

Ce dossier contient les scripts et configurations pour optimiser Redis sur node6 (le nœud de stockage).

## Fichiers

- `redis_optimized.conf` : Configuration Redis optimisée pour les performances
- `optimize_redis_node6.ps1` : Script PowerShell pour appliquer la configuration sur node6

## Optimisations appliquées

### Performance réseau
- `maxclients 10000` : Supporte jusqu'à 10000 connexions simultanées
- `timeout 0` : Pas de déconnexion automatique des clients inactifs
- `tcp-keepalive 300` : Détecte les connexions mortes
- `io-threads 4` : Threading I/O pour améliorer les performances (Redis 6+)

### Mémoire
- `maxmemory 2gb` : Limite de mémoire (ajuster selon la RAM disponible)
- `maxmemory-policy allkeys-lru` : Éviction LRU quand la mémoire est pleine

### Persistence
- `save ""` : Désactive les snapshots RDB (améliore les performances)
- `appendonly no` : Désactive AOF (les données sont dans InfluxDB)

### Sécurité
- `protected-mode no` : Permet les connexions depuis le réseau local
- Désactivation des commandes dangereuses (FLUSHDB, FLUSHALL, CONFIG)

## Utilisation

### Appliquer la configuration optimisée

Depuis Windows, dans PowerShell :

```powershell
cd C:\Users\loicDaniel\Documents\CryptoCluster\scripts\redis
.\optimize_redis_node6.ps1
```

Le script va :
1. Sauvegarder la configuration actuelle
2. Copier la nouvelle configuration sur node6
3. Installer la configuration
4. Redémarrer Redis
5. Vérifier que Redis fonctionne

### Vérifier la configuration

Sur node6, tu peux vérifier les paramètres :

```bash
redis-cli CONFIG GET maxmemory
redis-cli CONFIG GET maxclients
redis-cli CONFIG GET timeout
redis-cli INFO stats
```

### Restaurer l'ancienne configuration

Si tu veux restaurer l'ancienne configuration :

```bash
ssh pi@node6.lan "sudo cp /etc/redis/redis.conf.backup.* /etc/redis/redis.conf && sudo systemctl restart redis-server"
```

## Ajustements selon ton matériel

### Si node6 a moins de RAM

Modifie `maxmemory` dans `redis_optimized.conf` :

```conf
# Pour 4 Go de RAM total, mettre 1-2 Go max
maxmemory 1gb
```

### Si node6 a plus de RAM

Tu peux augmenter :

```conf
# Pour 8 Go de RAM, mettre 4 Go max
maxmemory 4gb
```

### Si tu as beaucoup de workers

Tu peux augmenter `maxclients` :

```conf
# Pour 20+ workers
maxclients 20000
```

## Monitoring

Pour surveiller les performances Redis :

```bash
# Statistiques en temps réel
redis-cli --stat

# Informations détaillées
redis-cli INFO

# Nombre de connexions
redis-cli INFO clients

# Utilisation mémoire
redis-cli INFO memory
```

## Dépannage

### Redis ne démarre pas

Vérifie les logs :

```bash
sudo journalctl -u redis-server -n 50
```

### Erreurs de connexion

Vérifie que Redis écoute bien sur toutes les interfaces :

```bash
redis-cli CONFIG GET bind
# Doit retourner: 1) "bind"
#                 2) "0.0.0.0"
```

### Timeouts fréquents

Si tu as encore des timeouts après l'optimisation :
1. Vérifie la charge réseau entre les workers et node6
2. Augmente `maxclients` si nécessaire
3. Vérifie que Redis n'est pas en mode protégé

