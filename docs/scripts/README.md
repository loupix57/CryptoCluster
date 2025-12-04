# Guides des Scripts

Documentation pour tous les scripts utilitaires du projet.

## Scripts Dispy

### Service Worker Dispy

**Fichier** : `scripts_dispy_worker.md`

Installation et gestion du service systemd pour exécuter le worker dispynode sur chaque nœud.

- Installation du service
- Configuration (IP locale, scheduler)
- Logs et monitoring
- Dépannage

### Scripts PowerShell Dispy

Voir `scripts/dispy/` pour les scripts PowerShell :
- `manage_dispy.ps1` : Script unifié (Deploy / Restart / UpdatePythonPath)
- `deploy_project_code.ps1` : Copier le code sous /opt/cryptocluster
- `deploy_dispy_worker.ps1` : Déployer/mettre à jour le worker systemd
- `update_dispy_worker_ips.ps1` : Mettre à jour les IPs dans le service
- `diagnose_dispy_nodes.ps1` : Diagnostiquer les nœuds qui ne se connectent pas

## Scripts SSH

### Authentification par Clés SSH

**Fichier** : `scripts_ssh_keys.md`

Guide pour configurer l'authentification SSH par clés sur tous les nœuds.

- Génération de clés
- Copie automatique sur tous les nœuds
- Configuration des permissions
- Dépannage

### Compatibilité Samba + SSH

**Fichier** : `scripts_samba_ssh.md`

Solutions pour utiliser Samba et SSH avec clés publiques simultanément.

- Désactiver StrictModes (solution simple)
- Utiliser ACLs pour Samba (plus sécurisé)
- Répertoire Samba séparé

## Scripts Disponibles

### Dispy

- `scripts/dispy/manage_dispy.ps1` : Gestion unifiée
- `scripts/dispy/deploy_project_code.ps1` : Déploiement du code
- `scripts/dispy/deploy_dispy_worker.ps1` : Déploiement du worker
- `scripts/dispy/update_dispy_worker_ips.ps1` : Mise à jour des IPs
- `scripts/dispy/diagnose_dispy_nodes.ps1` : Diagnostic
- `scripts/dispy/dispy_worker.py` : Script Python du worker
- `scripts/dispy/dispy_worker.service` : Unité systemd

### SSH

- `scripts/ssh/setup_ssh_keys.ps1` : Configuration automatique des clés SSH
- `scripts/ssh/fix_ssh_permissions.ps1` : Correction des permissions
- `scripts/ssh/replace_ssh_keys.ps1` : Remplacement des clés
- `scripts/ssh/fix_home_permissions.ps1` : Réparation des permissions home
- `scripts/ssh/configure_ssh_for_samba.ps1` : Configuration SSH pour Samba

### Monitoring

- `scripts/monitoring/check_redis.py` : Vérification Redis
- `scripts/monitoring/check_influxdb.py` : Vérification InfluxDB
- `scripts/monitoring/monitor_system.py` : Monitoring complet
- `scripts/monitoring/health_check.py` : Health checks rapides

### Tests Bases de Données

**Fichier** : `scripts_db_tests.md`

Scripts de test pour Redis et InfluxDB avec connexions simultanees.

- `scripts/tools/test_db_concurrent.py/ps1` : Test complet (ecritures/lectures)
- `scripts/tools/test_connections_simple.py/ps1` : Test simple de connexions
- `scripts/tools/test_db_concurrent_standalone.py` : Version standalone pour execution distante

### Optimisation Bases de Données

**Fichier** : `scripts_db_optimization.md`

Scripts d'optimisation pour Redis et InfluxDB.

**Redis :**
- `scripts/redis/fix_redis_connections_simple.ps1` : Optimisation Redis node6

**InfluxDB :**
- `scripts/influxdb/optimize_influxdb_node8_safe.ps1` : Optimisation InfluxDB node8
- `scripts/influxdb/optimize_influxdb_histo_node6.ps1` : Optimisation InfluxDB historique node6

### Tools

- `scripts/tools/discover_pairs.py` : Découverte des paires disponibles
- `scripts/checks/check_dispy_connection.py` : Vérification connexion Dispy
- `scripts/checks/check_dispy_workers.py` : Vérification des workers
- `scripts/checks/test_redis_connection.py` : Test connexion Redis

