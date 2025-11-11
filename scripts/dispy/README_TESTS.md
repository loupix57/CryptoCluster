# Scripts de test Dispy

Ces scripts de test peuvent être exécutés depuis n'importe quel nœud (node8.lan, node13.lan, etc.) pour vérifier la configuration et le fonctionnement de Dispy. Ils détectent automatiquement le master depuis `nodes.yaml`.

## Prérequis

- Accès SSH aux nœuds du cluster
- Python 3 avec le module `dispy` installé
- Les workers doivent être configurés et accessibles via SSH
- Le fichier `nodes.yaml` doit être présent dans `/home/pi/Documents/CryptoCluster/inventory/`

## Scripts disponibles

### 1. `test_dispy_scheduler.sh`

Teste le scheduler Dispy (sur le master détecté depuis `nodes.yaml`).

**Vérifications :**
- Processus scheduler actif (local ou distant via SSH)
- Port 9700 en écoute
- Connexion vers le scheduler réussie
- Logs du scheduler
- Service systemd

**Usage :**
```bash
# Depuis n'importe quel nœud (node8.lan, node13.lan, etc.)
cd /home/pi/Documents/CryptoCluster/scripts/dispy
./test_dispy_scheduler.sh
```

### 2. `test_dispy_workers.sh`

Teste les workers Dispy (depuis n'importe quel nœud).

**Vérifications :**
- Processus dispynode actif sur chaque worker
- Configuration DISPY_SCHEDULER_IP
- Connectivité worker -> scheduler
- Logs du worker
- Service systemd

**Usage :**
```bash
# Tester tous les workers depuis nodes.yaml
./test_dispy_workers.sh

# Tester un worker spécifique
./test_dispy_workers.sh node6.lan

# Tester plusieurs workers
./test_dispy_workers.sh node6.lan node7.lan node8.lan
```

### 3. `test_dispy_connectivity.sh`

Teste la connectivité réseau pour Dispy.

**Vérifications :**
- Configuration du firewall (ufw/firewalld)
- Connexion localhost
- Connexion depuis l'IP locale
- Accessibilité du port depuis l'extérieur
- Connectivité depuis tous les workers

**Usage :**
```bash
./test_dispy_connectivity.sh
```

### 4. `test_dispy_job.sh`

Teste l'exécution d'un job Dispy simple.

**Fonctionnalités :**
- Crée un cluster Dispy (utilise le scheduler distant si détecté)
- Attend la connexion du worker
- Soumet un job simple
- Vérifie l'exécution et le résultat

**Usage :**
```bash
# Tester avec node6.lan (par défaut)
./test_dispy_job.sh

# Tester avec un worker spécifique
./test_dispy_job.sh node7.lan
```

### 5. `test_dispy_full.sh`

Exécute tous les tests dans l'ordre.

**Tests exécutés :**
1. Test du scheduler
2. Test de connectivité
3. Test des workers

**Usage :**
```bash
./test_dispy_full.sh
```

## Exécution depuis Windows

Pour exécuter ces scripts depuis Windows, utilisez SSH :

```powershell
# Exécuter un test spécifique depuis node8.lan
ssh pi@node8.lan "cd /home/pi/Documents/CryptoCluster/scripts/dispy && ./test_dispy_scheduler.sh"

# Exécuter tous les tests depuis node8.lan
ssh pi@node8.lan "cd /home/pi/Documents/CryptoCluster/scripts/dispy && ./test_dispy_full.sh"
```

## Codes de sortie

- `0` : Tous les tests sont passés avec succès
- `1` : Au moins un test a échoué

## Dépannage

### Le scheduler ne démarre pas

Vérifiez les logs :
```bash
tail -f /tmp/dispy_scheduler.log
```

Vérifiez le service systemd :
```bash
sudo systemctl status dispy-master.service
```

### Les workers ne se connectent pas

Vérifiez la configuration :
```bash
grep DISPY_SCHEDULER_IP /etc/systemd/system/dispy_worker.service
```

Vérifiez les logs :
```bash
tail -f /tmp/dispy_worker.log
```

Testez la connectivité :
```bash
nc -zv <scheduler_ip> 9700
```

### Les jobs timeout

Vérifiez que :
- Le scheduler tourne
- Les workers sont connectés
- Le firewall autorise les ports 9700-9701
- La connectivité réseau est OK

## Notes

- Les scripts utilisent `nodes.yaml` pour détecter automatiquement les workers et le master
- Les scripts peuvent être exécutés depuis n'importe quel nœud (node8.lan, node13.lan, etc.)
- Le scheduler est testé sur le master détecté depuis `nodes.yaml` (même si le script est exécuté depuis un autre nœud)
- Les tests de connectivité nécessitent que les workers soient accessibles via SSH

