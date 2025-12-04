#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Optimise la configuration InfluxDB sur node8 (version securisee)
#>

param(
    [string]$Node = "node8.lan",
    [string]$User = "pi"
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Optimisation InfluxDB sur $Node" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Etape 1: Verifier l'etat actuel
Write-Host "1. Verification de l'etat actuel..." -ForegroundColor Yellow
ssh "${User}@${Node}" "sudo systemctl status influxdb --no-pager | head -5"

Write-Host "`n2. Configuration actuelle:" -ForegroundColor Yellow
$currentConfigCmd = @"
grep -E 'max-concurrent-queries|query-timeout|max-select-point|max-select-series' /etc/influxdb/influxdb.conf 2>/dev/null | head -10 || echo 'Parametres non trouves'
"@
ssh "${User}@${Node}" $currentConfigCmd

# Etape 2: Sauvegarder la configuration
Write-Host "`n3. Sauvegarde de la configuration..." -ForegroundColor Yellow
$backupCmd = "sudo cp /etc/influxdb/influxdb.conf /etc/influxdb/influxdb.conf.backup.`$(date +%Y%m%d_%H%M%S) && echo 'Backup cree'"
$backupResult = ssh "${User}@${Node}" $backupCmd
Write-Host $backupResult

# Etape 3: Modifier la configuration avec Python (plus securise)
Write-Host "`n4. Modification de la configuration..." -ForegroundColor Yellow

$modifyConfigCmd = @"
sudo python3 << 'PYEOF'
import re
import shutil

config_file = '/etc/influxdb/influxdb.conf'

# Lire le fichier
with open(config_file, 'r') as f:
    lines = f.readlines()

# Modifications a appliquer dans la section [coordinator]
modifications = {
    'max-concurrent-queries': 'max-concurrent-queries = 100',
    'query-timeout': 'query-timeout = \"60s\"',
    'max-select-point': 'max-select-point = 100000000',
    'max-select-series': 'max-select-series = 50000'
}

# Trouver la section [coordinator]
in_coordinator = False
coordinator_start = -1
coordinator_end = -1

for i, line in enumerate(lines):
    if line.strip() == '[coordinator]':
        in_coordinator = True
        coordinator_start = i
    elif in_coordinator and line.strip().startswith('[') and line.strip().endswith(']'):
        coordinator_end = i
        break

# Si pas de section [coordinator], la creer
if coordinator_start == -1:
    # Chercher ou inserer (apres [data] ou a la fin)
    insert_pos = len(lines)
    for i, line in enumerate(lines):
        if line.strip() == '[data]':
            # Inserer apres la section [data]
            insert_pos = i + 1
            while insert_pos < len(lines) and not lines[insert_pos].strip().startswith('['):
                insert_pos += 1
            break
    
    # Ajouter la section [coordinator]
    lines.insert(insert_pos, '\n')
    lines.insert(insert_pos + 1, '[coordinator]\n')
    for key, value in modifications.items():
        lines.insert(insert_pos + 2, value + '\n')
else:
    # Modifier dans la section existante
    end_pos = coordinator_end if coordinator_end > 0 else len(lines)
    
    for key, value in modifications.items():
        # Chercher si le parametre existe deja
        found = False
        for i in range(coordinator_start + 1, end_pos):
            if lines[i].strip().startswith(key):
                # Remplacer la ligne
                lines[i] = value + '\n'
                found = True
                break
        
        # Si pas trouve, ajouter apres le debut de [coordinator]
        if not found:
            insert_pos = coordinator_start + 1
            # Trouver la premiere ligne non vide apres [coordinator]
            while insert_pos < end_pos and lines[insert_pos].strip() == '':
                insert_pos += 1
            lines.insert(insert_pos, value + '\n')
            end_pos += 1

# Ecrire le fichier
with open(config_file, 'w') as f:
    f.writelines(lines)

print('Configuration modifiee avec succes')
PYEOF
sudo chown influxdb:influxdb /etc/influxdb/influxdb.conf
"@

$modifyResult = ssh "${User}@${Node}" $modifyConfigCmd
Write-Host $modifyResult

# Etape 4: Verifier la syntaxe
Write-Host "`n5. Verification de la syntaxe..." -ForegroundColor Yellow
$syntaxCheck = ssh "${User}@${Node}" "sudo influxd config -config /etc/influxdb/influxdb.conf 2>&1 | head -3"
if ($LASTEXITCODE -eq 0) {
    Write-Host "Syntaxe OK" -ForegroundColor Green
} else {
    Write-Host "Erreur de syntaxe detectee!" -ForegroundColor Red
    Write-Host $syntaxCheck
    Write-Host "Restauration de la sauvegarde..." -ForegroundColor Yellow
    ssh "${User}@${Node}" "sudo cp /etc/influxdb/influxdb.conf.backup.* /etc/influxdb/influxdb.conf"
    exit 1
}

# Etape 5: Redemarrer InfluxDB
Write-Host "`n6. Redemarrage d'InfluxDB..." -ForegroundColor Yellow
ssh "${User}@${Node}" "sudo systemctl restart influxdb"

if ($LASTEXITCODE -ne 0) {
    Write-Host "Erreur lors du redemarrage" -ForegroundColor Red
    ssh "${User}@${Node}" "sudo journalctl -u influxdb -n 10 --no-pager"
    exit 1
}

# Attendre qu'InfluxDB demarre
Start-Sleep -Seconds 5

# Etape 6: Verifier qu'InfluxDB fonctionne
Write-Host "`n7. Verification qu'InfluxDB fonctionne..." -ForegroundColor Yellow
$pingResult = ssh "${User}@${Node}" "curl -s -o /dev/null -w '%{http_code}' http://localhost:8086/ping"
if ($pingResult -eq "204") {
    Write-Host "InfluxDB fonctionne!" -ForegroundColor Green
} else {
    Write-Host "Erreur: InfluxDB ne repond pas (code: $pingResult)" -ForegroundColor Red
    ssh "${User}@${Node}" "sudo journalctl -u influxdb -n 10 --no-pager"
    exit 1
}

# Etape 7: Afficher la nouvelle configuration
Write-Host "`n8. Nouvelle configuration:" -ForegroundColor Cyan
$newConfigCmd = @"
echo '=== Section [coordinator] ==='
sed -n '/^\[coordinator\]/,/^\[/p' /etc/influxdb/influxdb.conf | grep -E 'max-concurrent-queries|query-timeout|max-select-point|max-select-series'
echo ''
echo '=== Statut du service ==='
sudo systemctl status influxdb --no-pager | head -3
"@

ssh "${User}@${Node}" $newConfigCmd

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Optimisation terminee!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Les modifications appliquees:" -ForegroundColor Yellow
Write-Host "  - max-concurrent-queries: 100" -ForegroundColor Gray
Write-Host "  - query-timeout: 60s" -ForegroundColor Gray
Write-Host "  - max-select-point: 100000000 (100M)" -ForegroundColor Gray
Write-Host "  - max-select-series: 50000" -ForegroundColor Gray
Write-Host ""

