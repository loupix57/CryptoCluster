#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Corrige les problemes de connexions Redis sur node6
    
.DESCRIPTION
    Verifie et modifie la configuration Redis pour supporter beaucoup de connexions simultanees.
    Ajuste aussi les limites systeme si necessaire.
#>

param(
    [string]$Node = "node6.lan",
    [string]$User = "pi"
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Correction des connexions Redis sur $Node" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Etape 1: Verifier l'etat actuel
Write-Host "1. Verification de l'etat actuel de Redis..." -ForegroundColor Yellow
$statusCmd = "sudo systemctl status redis-server --no-pager | head -5"
ssh "${User}@${Node}" $statusCmd

Write-Host "`n2. Configuration actuelle:" -ForegroundColor Yellow
$currentConfigCmd = @"
redis-cli CONFIG GET maxclients
redis-cli CONFIG GET timeout
redis-cli CONFIG GET tcp-keepalive
redis-cli INFO stats | grep -E 'total_connections_received|rejected_connections'
redis-cli INFO clients | grep -E 'connected_clients|blocked_clients'
"@
ssh "${User}@${Node}" $currentConfigCmd

# Etape 2: Verifier les limites systeme
Write-Host "`n3. Verification des limites systeme:" -ForegroundColor Yellow
$ulimitCmd = @"
echo 'Limite de fichiers ouverts:'
ulimit -n
echo ''
echo 'Limite de processus:'
ulimit -u
echo ''
echo 'Limites pour redis:'
sudo systemctl show redis-server | grep -E 'LimitNOFILE|LimitNPROC'
"@
ssh "${User}@${Node}" $ulimitCmd

# Etape 3: Modifier la configuration Redis (a chaud d'abord)
Write-Host "`n4. Modification de la configuration Redis (a chaud)..." -ForegroundColor Yellow

# Modifier les parametres a chaud avec CONFIG SET
$modifyHotCmd = @"
redis-cli CONFIG SET maxclients 10000 2>&1
redis-cli CONFIG SET timeout 0 2>&1
redis-cli CONFIG SET tcp-keepalive 300 2>&1
redis-cli CONFIG SET protected-mode no 2>&1
redis-cli CONFIG REWRITE 2>&1
echo 'Configuration modifiee a chaud et sauvegardee'
"@

$hotResult = ssh "${User}@${Node}" $modifyHotCmd
Write-Host $hotResult

# Etape 3b: Modifier aussi le fichier de configuration pour la persistence
Write-Host "`n4b. Modification du fichier de configuration..." -ForegroundColor Yellow

# Sauvegarder la config actuelle
$backupCmd = "sudo cp /etc/redis/redis.conf /etc/redis/redis.conf.backup.`$(date +%Y%m%d_%H%M%S) && echo 'Backup cree'"
$backupResult = ssh "${User}@${Node}" $backupCmd
Write-Host $backupResult

# Modifier le fichier de configuration avec Python pour etre plus robuste
$modifyFileCmd = @"
sudo python3 << 'PYEOF'
import re

config_file = '/etc/redis/redis.conf'

# Lire le fichier
with open(config_file, 'r') as f:
    content = f.read()

# Modifications a appliquer
modifications = {
    'maxclients': 'maxclients 10000',
    'timeout': 'timeout 0',
    'tcp-keepalive': 'tcp-keepalive 300',
    'protected-mode': 'protected-mode no',
    'bind': 'bind 0.0.0.0'
}

# Appliquer les modifications
for key, value in modifications.items():
    # Chercher la ligne (commente ou non)
    pattern = r'^#?\s*' + re.escape(key) + r'\s+.*$'
    replacement = value
    
    if re.search(pattern, content, re.MULTILINE):
        # Remplacer la ligne existante
        content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
    else:
        # Ajouter la ligne si elle n'existe pas
        content += '\n' + value + '\n'

# Ecrire le fichier
with open(config_file, 'w') as f:
    f.write(content)

print('Configuration modifiee dans le fichier')
PYEOF
sudo chown redis:redis /etc/redis/redis.conf
"@

$fileResult = ssh "${User}@${Node}" $modifyFileCmd
Write-Host $fileResult

if ($LASTEXITCODE -ne 0) {
    Write-Host "Erreur lors de la modification de la configuration" -ForegroundColor Red
    exit 1
}

# Etape 4: Modifier les limites systeme pour le service Redis
Write-Host "`n5. Modification des limites systeme pour Redis..." -ForegroundColor Yellow

$modifyLimitsCmd = @"
# Creer un override pour le service Redis
sudo mkdir -p /etc/systemd/system/redis-server.service.d

# Creer le fichier de configuration des limites
sudo bash -c 'cat > /etc/systemd/system/redis-server.service.d/limits.conf << EOF
[Service]
LimitNOFILE=65535
LimitNPROC=32768
EOF
'

# Recharger systemd
sudo systemctl daemon-reload

echo 'Limites systeme modifiees'
"@

ssh "${User}@${Node}" $modifyLimitsCmd

# Etape 5: Redemarrer Redis
Write-Host "`n6. Redemarrage de Redis..." -ForegroundColor Yellow
$restartCmd = "sudo systemctl restart redis-server"
ssh "${User}@${Node}" $restartCmd

if ($LASTEXITCODE -ne 0) {
    Write-Host "Erreur lors du redemarrage de Redis" -ForegroundColor Red
    Write-Host "Verification des logs..." -ForegroundColor Yellow
    ssh "${User}@${Node}" "sudo journalctl -u redis-server -n 20 --no-pager"
    exit 1
}

# Attendre que Redis demarre
Start-Sleep -Seconds 3

# Etape 6: Verifier que Redis fonctionne
Write-Host "`n7. Verification que Redis fonctionne..." -ForegroundColor Yellow
$testCmd = "redis-cli ping"
$testResult = ssh "${User}@${Node}" $testCmd

if ($testResult -eq "PONG") {
    Write-Host "Redis fonctionne correctement!" -ForegroundColor Green
} else {
    Write-Host "Redis ne repond pas correctement" -ForegroundColor Red
    ssh "${User}@${Node}" "sudo journalctl -u redis-server -n 20 --no-pager"
    exit 1
}

# Etape 7: Afficher la nouvelle configuration
Write-Host "`n8. Nouvelle configuration:" -ForegroundColor Cyan
$newConfigCmd = @"
echo '=== Configuration Redis ==='
redis-cli CONFIG GET maxclients
redis-cli CONFIG GET timeout
redis-cli CONFIG GET tcp-keepalive
redis-cli CONFIG GET protected-mode
redis-cli CONFIG GET bind
echo ''
echo '=== Statistiques ==='
redis-cli INFO stats | grep -E 'total_connections_received|rejected_connections'
redis-cli INFO clients | grep -E 'connected_clients|blocked_clients'
echo ''
echo '=== Limites systeme ==='
sudo systemctl show redis-server | grep -E 'LimitNOFILE|LimitNPROC'
"@

ssh "${User}@${Node}" $newConfigCmd

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Correction terminee!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Les modifications appliquees:" -ForegroundColor Yellow
Write-Host "  - maxclients: 10000" -ForegroundColor Gray
Write-Host "  - timeout: 0 (desactive)" -ForegroundColor Gray
Write-Host "  - tcp-keepalive: 300" -ForegroundColor Gray
Write-Host "  - protected-mode: no" -ForegroundColor Gray
Write-Host "  - bind: 0.0.0.0" -ForegroundColor Gray
Write-Host "  - Limites systeme: NOFILE=65535, NPROC=32768" -ForegroundColor Gray
Write-Host ""

