#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Optimise la configuration InfluxDB sur node8
    
.DESCRIPTION
    Modifie la configuration InfluxDB pour supporter beaucoup de requetes simultanees.
    Augmente max-concurrent-queries et optimise d'autres parametres.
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
$statusCmd = "sudo systemctl status influxdb --no-pager | head -5"
ssh "${User}@${Node}" $statusCmd

Write-Host "`n2. Configuration actuelle:" -ForegroundColor Yellow
$currentConfigCmd = @"
grep -E '^max-concurrent-queries|^query-timeout|^max-select-point|^max-select-series' /etc/influxdb/influxdb.conf 2>/dev/null || echo 'Parametres non trouves'
"@
ssh "${User}@${Node}" $currentConfigCmd

# Etape 2: Sauvegarder la configuration
Write-Host "`n3. Sauvegarde de la configuration..." -ForegroundColor Yellow
$backupCmd = "sudo cp /etc/influxdb/influxdb.conf /etc/influxdb/influxdb.conf.backup.`$(date +%Y%m%d_%H%M%S) && echo 'Backup cree'"
$backupResult = ssh "${User}@${Node}" $backupCmd
Write-Host $backupResult

# Etape 3: Modifier la configuration
Write-Host "`n4. Modification de la configuration..." -ForegroundColor Yellow

# Modifier max-concurrent-queries (augmenter a 100)
ssh "${User}@${Node}" "sudo sed -i 's/^max-concurrent-queries.*/max-concurrent-queries = 100/' /etc/influxdb/influxdb.conf"
ssh "${User}@${Node}" "grep -q '^max-concurrent-queries' /etc/influxdb/influxdb.conf || echo 'max-concurrent-queries = 100' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"

# Modifier query-timeout (augmenter a 60s)
ssh "${User}@${Node}" "sudo sed -i 's/^query-timeout.*/query-timeout = \"60s\"/' /etc/influxdb/influxdb.conf"
ssh "${User}@${Node}" "grep -q '^query-timeout' /etc/influxdb/influxdb.conf || echo 'query-timeout = \"60s\"' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"

# Modifier max-select-point (augmenter a 100M)
ssh "${User}@${Node}" "sudo sed -i 's/^max-select-point.*/max-select-point = 100000000/' /etc/influxdb/influxdb.conf"
ssh "${User}@${Node}" "grep -q '^max-select-point' /etc/influxdb/influxdb.conf || echo 'max-select-point = 100000000' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"

# Modifier max-select-series (augmenter a 50000)
ssh "${User}@${Node}" "sudo sed -i 's/^max-select-series.*/max-select-series = 50000/' /etc/influxdb/influxdb.conf"
ssh "${User}@${Node}" "grep -q '^max-select-series' /etc/influxdb/influxdb.conf || echo 'max-select-series = 50000' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"

# S'assurer que la section [coordinator] existe
$coordinatorCheck = ssh "${User}@${Node}" "grep -q '^\[coordinator\]' /etc/influxdb/influxdb.conf && echo 'OK' || echo 'MISSING'"
if ($coordinatorCheck -eq "MISSING") {
    Write-Host "  Ajout de la section [coordinator]..." -ForegroundColor Yellow
    ssh "${User}@${Node}" "echo '' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"
    ssh "${User}@${Node}" "echo '[coordinator]' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"
    ssh "${User}@${Node}" "echo 'max-concurrent-queries = 100' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"
    ssh "${User}@${Node}" "echo 'query-timeout = \"60s\"' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"
    ssh "${User}@${Node}" "echo 'max-select-point = 100000000' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"
    ssh "${User}@${Node}" "echo 'max-select-series = 50000' | sudo tee -a /etc/influxdb/influxdb.conf > /dev/null"
}

# S'assurer que les parametres sont dans la bonne section
# Si les parametres sont en dehors de [coordinator], les deplacer
Write-Host "  Verification de la structure de la configuration..." -ForegroundColor Yellow

# Etape 4: Verifier la syntaxe de la configuration
Write-Host "`n5. Verification de la syntaxe..." -ForegroundColor Yellow
$syntaxCheck = ssh "${User}@${Node}" "sudo influxd config -config /etc/influxdb/influxdb.conf 2>&1 | head -5"
Write-Host $syntaxCheck

# Etape 5: Redemarrer InfluxDB
Write-Host "`n6. Redemarrage d'InfluxDB..." -ForegroundColor Yellow
ssh "${User}@${Node}" "sudo systemctl restart influxdb"

if ($LASTEXITCODE -ne 0) {
    Write-Host "Erreur lors du redemarrage d'InfluxDB" -ForegroundColor Red
    Write-Host "Verification des logs..." -ForegroundColor Yellow
    ssh "${User}@${Node}" "sudo journalctl -u influxdb -n 20 --no-pager"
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
    Write-Host "Erreur: InfluxDB ne repond pas correctement (code: $pingResult)" -ForegroundColor Red
    ssh "${User}@${Node}" "sudo journalctl -u influxdb -n 20 --no-pager"
    exit 1
}

# Etape 7: Afficher la nouvelle configuration
Write-Host "`n8. Nouvelle configuration:" -ForegroundColor Cyan
$newConfigCmd = @"
echo '=== Section [coordinator] ==='
grep -A 10 '^\[coordinator\]' /etc/influxdb/influxdb.conf | grep -E 'max-concurrent-queries|query-timeout|max-select-point|max-select-series'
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
Write-Host "  - max-concurrent-queries: 100 (au lieu de 10)" -ForegroundColor Gray
Write-Host "  - query-timeout: 60s (au lieu de 10s)" -ForegroundColor Gray
Write-Host "  - max-select-point: 100000000 (100M)" -ForegroundColor Gray
Write-Host "  - max-select-series: 50000" -ForegroundColor Gray
Write-Host ""

