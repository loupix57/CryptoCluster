# Authentification SSH par clé - Guide rapide

Même si les hôtes sont dans known_hosts, il faut une clé privée côté client et la clé publique dans ~/.ssh/authorized_keys sur chaque nœud.

## Automatique (recommandé)

```powershell
.\scripts\ssh\setup_ssh_keys.ps1
```

Ce script:
1. Génère une clé si besoin
2. Copie la clé publique sur tous les nœuds
3. Fixe les permissions
4. Teste la connexion sans mot de passe

## Manuel

1) Générer une clé (si nécessaire)

```powershell
ssh-keygen -t rsa -b 4096
```

2) Copier la clé sur un nœud

```powershell
# Si ssh-copy-id est dispo
ssh-copy-id pi@node8.lan

# Sinon
$type $env:USERPROFILE\.ssh\id_rsa.pub | ssh pi@node8.lan "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys"
```

3) Tester

```powershell
ssh pi@node8.lan
```

## Tous les nœuds en une fois (exemple)

```powershell
$workers = @('node6','node7','node8','node9','node10','node11','node12','node13','node14')
$pubKey = Get-Content $env:USERPROFILE\.ssh\id_rsa.pub
foreach ($n in $workers) {
    ssh pi@${n}.lan "mkdir -p ~/.ssh && echo '$pubKey' >> ~/.ssh/authorized_keys && chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys"
}
```

## Dépannage

- Vérifier permissions serveur:

```bash
ls -la ~/.ssh/
# .ssh en 700, authorized_keys en 600
```

- Vérifier la présence de la clé:

```bash
cat ~/.ssh/authorized_keys
```

- Logs SSH serveur:

```bash
sudo tail -f /var/log/auth.log
```

- Permission denied (publickey):
  - Clé absente de authorized_keys
  - Mauvaises permissions
  - Serveur qui n'accepte pas les clés publiques
