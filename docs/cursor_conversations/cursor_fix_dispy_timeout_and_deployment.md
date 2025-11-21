# Fix Dispy Timeout et Déploiement
_Exported on 2025-11-16 from Cursor_

## Contexte

Correction des erreurs de distribution Dispy sur le cluster Raspberry Pi :
- Erreur `TypeError: collect_ticker_worker() got an unexpected keyword argument 'timeout'`
- Erreur `ModuleNotFoundError: No module named 'exchanges.dispy_strategy_workers'`
- Configuration SSH pour déploiement sans mot de passe

## Problèmes identifiés

### 1. Timeout passé à la fonction worker

**Erreur** :
```
TypeError: collect_ticker_worker() got an unexpected keyword argument 'timeout'
```

**Cause** : Le paramètre `timeout` était passé à la fonction worker via `**kwargs` au lieu d'être uniquement passé à `cluster.submit()`.

**Solution** : Dans `exchanges/orchestration/dispy_client.py`, filtrer `timeout` de `**kwargs` avant de passer les arguments à la fonction worker :

```python
# IMPORTANT: Le timeout doit être passé à cluster.submit() mais PAS comme argument à la fonction worker
# Dispy gère le timeout automatiquement, il ne doit pas être dans **kwargs
# Retirer timeout de kwargs s'il y est (pour éviter qu'il soit passé à la fonction worker)
worker_kwargs = {k: v for k, v in kwargs.items() if k != 'timeout'}

# Puis utiliser worker_kwargs au lieu de kwargs lors de cluster.submit()
if timeout is not None:
    job = self.cluster.submit(*args, timeout=timeout, **worker_kwargs)
else:
    job = self.cluster.submit(*args, **worker_kwargs)
```

### 2. Imports obsolètes

**Erreur** :
```
ModuleNotFoundError: No module named 'exchanges.dispy_strategy_workers'
```

**Cause** : Le code importait encore directement `exchanges.dispy_strategy_workers` au lieu d'utiliser les nouveaux modules réorganisés dans `exchanges.workers.*`.

**Solution** : Mise à jour de `exchanges/strategies/strategy_factory.py` pour utiliser les nouveaux imports :

```python
# Note: Les workers de stratégies sont maintenant dans exchanges.workers.strategy_workers
try:
    from exchanges.workers.strategy_workers import backtest_strategy_worker as _execute_strategy
except ImportError:
    # Fallback vers l'ancien module si le nouveau n'existe pas
    try:
        from exchanges.dispy_strategy_workers import _execute_strategy
    except ImportError:
        pass
```

### 3. Configuration SSH pour déploiement

**Problème** : Le déploiement demandait un mot de passe pour chaque nœud.

**Solution** : Mise à jour de `scripts/ssh/setup_ssh_keys.ps1` pour lire les nœuds depuis `inventory/nodes.yaml` au lieu d'une liste codée en dur. Le script configure automatiquement l'authentification SSH par clé sur tous les nœuds (workers + storage_node + master).

## Fichiers modifiés

1. **`exchanges/orchestration/dispy_client.py`**
   - Filtrage du paramètre `timeout` de `**kwargs` avant de passer à la fonction worker
   - Ajout de commentaires explicatifs

2. **`exchanges/strategies/strategy_factory.py`**
   - Mise à jour des imports pour utiliser `exchanges.workers.strategy_workers`
   - Ajout d'un fallback vers l'ancien module pour compatibilité

3. **`scripts/ssh/setup_ssh_keys.ps1`**
   - Lecture des nœuds depuis `inventory/nodes.yaml`
   - Inclusion automatique de `storage_node` et `master` dans la liste des nœuds à configurer

## Déploiement

Après les corrections, redéployer le code sur tous les nœuds :

```powershell
# Depuis la racine du projet
.\scripts\dispy\manage_dispy.ps1 -Action All
```

Cette commande :
1. Copie le code corrigé sur tous les workers
2. Met à jour le PYTHONPATH dans le service
3. Redémarre les services dispy_worker

## Notes importantes

- Le `timeout` dans Dispy est un paramètre de `cluster.submit()`, pas un argument de la fonction worker
- Dispy gère automatiquement le timeout d'exécution des jobs
- Les workers doivent être sérialisables (picklable) pour être envoyés sur le réseau
- Le PYTHONPATH doit être correctement configuré sur les nœuds distants pour que les imports fonctionnent

## Amélioration de la gestion d'erreurs

Pour mieux diagnostiquer les erreurs de distribution, la gestion d'erreurs a été améliorée dans `distributed_collector.py` :

- Affichage détaillé des informations du job en cas d'échec :
  - Statut du job (status)
  - Exception si disponible
  - ID du job
  - Nœud sur lequel le job a été exécuté
  - Temps d'exécution (start_time, end_time)

Cela permet de mieux comprendre pourquoi les jobs échouent (timeout, erreur dans le worker, problème réseau, etc.).

## Erreurs restantes à investiguer

Après le déploiement, certaines erreurs peuvent persister :
- Jobs qui retournent `None` avec statut 9 (timeout ou erreur)
- Sync jobs qui échouent
- Problèmes de connexion réseau entre les nœuds

**Diagnostic** :
1. Vérifier les logs détaillés avec les nouvelles informations d'erreur
2. Vérifier les logs sur les nœuds distants : `journalctl -u dispy_worker -f`
3. Vérifier que les dépendances sont installées sur tous les nœuds
4. Vérifier la connectivité réseau entre les nœuds
5. Vérifier que Redis et InfluxDB sont accessibles depuis les workers

**Statut 9 dans Dispy** signifie généralement :
- Timeout d'exécution (le worker prend trop de temps)
- Exception non gérée dans le worker
- Problème de sérialisation/désérialisation des données
- Problème de connexion réseau entre le scheduler et le worker

