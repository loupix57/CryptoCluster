# Correction du mode protégé Redis

## Problème

Redis refuse les connexions depuis les workers distants avec l'erreur :
```
DENIED Redis is running in protected mode because protected mode is enabled 
and no password is set for the default user.
```

## Solution

Il faut désactiver le mode protégé de Redis sur `node6.lan` pour permettre les connexions depuis le réseau local.

### Option 1 : Désactiver via la ligne de commande (temporaire)

```bash
# Se connecter à node6.lan
ssh pi@node6.lan

# Se connecter à Redis
redis-cli

# Désactiver le mode protégé
CONFIG SET protected-mode no

# Sauvegarder la configuration
CONFIG REWRITE
```

### Option 2 : Modifier le fichier de configuration (permanent)

```bash
# Se connecter à node6.lan
ssh pi@node6.lan

# Éditer le fichier de configuration Redis
sudo nano /etc/redis/redis.conf

# Trouver la ligne :
# protected-mode yes

# La changer en :
protected-mode no

# Redémarrer Redis
sudo systemctl restart redis
```

### Option 3 : Script PowerShell pour le faire automatiquement

```powershell
# Depuis le PC Windows
ssh pi@node6.lan "redis-cli CONFIG SET protected-mode no && redis-cli CONFIG REWRITE && sudo systemctl restart redis"
```

## Vérification

Après avoir désactivé le mode protégé, vérifier que Redis accepte les connexions :

```bash
# Depuis un autre nœud (ex: node7.lan)
ssh pi@node7.lan "redis-cli -h node6.lan PING"
# Devrait répondre : PONG
```

## Sécurité

⚠️ **Important** : Désactiver le mode protégé n'est sûr que si :
- Redis n'est accessible que depuis le réseau local (192.168.1.x)
- Le réseau local est sécurisé (pas d'accès depuis Internet)
- Un firewall bloque l'accès Redis depuis l'extérieur

Si Redis doit être accessible depuis Internet, utilisez plutôt un mot de passe :
```bash
redis-cli CONFIG SET requirepass "ton_mot_de_passe"
```

