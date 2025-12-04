#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Optimise la configuration InfluxDB sur node6 pour l'historique long terme
    
.DESCRIPTION
    Modifie la configuration InfluxDB pour optimiser le stockage d'historique long terme.
    Priorise la compression, la retention et les compactions plutot que les requetes simultanees.
#>

param(
    [string]$Node = "node6.lan",
    [string]$User = "pi"
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Optimisation InfluxDB historique sur $Node" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Etape 1: Verifier l'etat actuel
Write-Host "1. Verification de l'etat actuel..." -ForegroundColor Yellow
ssh "${User}@${Node}" "sudo systemctl status influxdb --no-pager | head -5"

Write-Host "`n2. Configuration actuelle:" -ForegroundColor Yellow
$currentConfigCmd = @"
grep -E 'max-concurrent-queries|query-timeout|max-select-point|max-select-series|retention|compaction' /etc/influxdb/influxdb.conf 2>/dev/null | head -15 || echo 'Parametres non trouves'
"@
ssh "${User}@${Node}" $currentConfigCmd

# Etape 2: Sauvegarder la configuration
Write-Host "`n3. Sauvegarde de la configuration..." -ForegroundColor Yellow
$backupCmd = "sudo cp /etc/influxdb/influxdb.conf /etc/influxdb/influxdb.conf.backup.`$(date +%Y%m%d_%H%M%S) && echo 'Backup cree'"
$backupResult = ssh "${User}@${Node}" $backupCmd
Write-Host $backupResult

# Etape 3: Modifier la configuration avec Python (optimise pour historique)
Write-Host "`n4. Modification de la configuration pour l'historique..." -ForegroundColor Yellow

$modifyConfigCmd = @"
sudo python3 << 'PYEOF'
import re

config_file = '/etc/influxdb/influxdb.conf'

# Lire le fichier
with open(config_file, 'r') as f:
    lines = f.readlines()

# Modifications pour l'historique long terme
# Section [coordinator] - plus de requetes simultanees pour supporter les tests et requetes frequentes
coordinator_mods = {
    'max-concurrent-queries': 'max-concurrent-queries = 100',  # Augmente a 100 pour supporter les connexions simultanees
    'query-timeout': 'query-timeout = \"300s\"',  # Timeout plus long pour les requetes historiques
    'max-select-point': 'max-select-point = 500000000',  # Plus de points pour l'historique (500M)
    'max-select-series': 'max-select-series = 100000'  # Plus de series pour l'historique
}

# Section [data] - optimisations pour compression et retention
data_mods = {
    'cache-max-memory-size': 'cache-max-memory-size = 524288000',  # 500MB de cache (plus pour historique)
    'cache-snapshot-memory-size': 'cache-snapshot-memory-size = 52428800',  # 50MB
    'cache-snapshot-write-cold-duration': 'cache-snapshot-write-cold-duration = \"1h\"',  # Plus long pour historique
    'compact-full-write-cold-duration': 'compact-full-write-cold-duration = \"24h\"',  # Compaction quotidienne
    'max-concurrent-compactions': 'max-concurrent-compactions = 2',  # Compactions en parallele
    'compact-throughput': 'compact-throughput = 50331648',  # 48MB/s
    'compact-throughput-burst': 'compact-throughput-burst = 50331648'
}

# Section [retention] - politique de retention
retention_mods = {
    'check-interval': 'check-interval = \"1h\"'  # Verifier la retention toutes les heures
}

# Fonction pour trouver ou creer une section
def find_or_create_section(section_name, lines):
    section_start = -1
    section_end = -1
    
    for i, line in enumerate(lines):
        if line.strip() == f'[{section_name}]':
            section_start = i
            # Trouver la fin de la section (prochaine section ou fin du fichier)
            for j in range(i + 1, len(lines)):
                if lines[j].strip().startswith('[') and lines[j].strip().endswith(']'):
                    section_end = j
                    break
            if section_end == -1:
                section_end = len(lines)
            break
    
    return section_start, section_end

# Traiter la section [coordinator]
coord_start, coord_end = find_or_create_section('coordinator', lines)
if coord_start == -1:
    # Creer la section [coordinator]
    insert_pos = len(lines)
    for i, line in enumerate(lines):
        if line.strip() == '[data]':
            insert_pos = i + 1
            while insert_pos < len(lines) and not lines[insert_pos].strip().startswith('['):
                insert_pos += 1
            break
    
    lines.insert(insert_pos, '\n')
    lines.insert(insert_pos + 1, '[coordinator]\n')
    for key, value in coordinator_mods.items():
        lines.insert(insert_pos + 2, value + '\n')
else:
    # Modifier dans la section existante
    for key, value in coordinator_mods.items():
        found = False
        for i in range(coord_start + 1, coord_end):
            if lines[i].strip().startswith(key):
                lines[i] = value + '\n'
                found = True
                break
        if not found:
            insert_pos = coord_start + 1
            while insert_pos < coord_end and lines[insert_pos].strip() == '':
                insert_pos += 1
            lines.insert(insert_pos, value + '\n')
            coord_end += 1

# Traiter la section [data]
data_start, data_end = find_or_create_section('data', lines)
if data_start == -1:
    # Creer la section [data] si elle n'existe pas
    insert_pos = len(lines)
    lines.insert(insert_pos, '\n')
    lines.insert(insert_pos + 1, '[data]\n')
    for key, value in data_mods.items():
        lines.insert(insert_pos + 2, value + '\n')
else:
    # Modifier dans la section existante
    for key, value in data_mods.items():
        found = False
        for i in range(data_start + 1, data_end):
            if lines[i].strip().startswith(key):
                lines[i] = value + '\n'
                found = True
                break
        if not found:
            insert_pos = data_start + 1
            while insert_pos < data_end and lines[insert_pos].strip() == '':
                insert_pos += 1
            lines.insert(insert_pos, value + '\n')
            data_end += 1

# Traiter la section [retention]
retention_start, retention_end = find_or_create_section('retention', lines)
if retention_start == -1:
    # Creer la section [retention]
    insert_pos = len(lines)
    for i, line in enumerate(lines):
        if line.strip() == '[data]':
            insert_pos = i + 1
            while insert_pos < len(lines) and not lines[insert_pos].strip().startswith('['):
                insert_pos += 1
            break
    
    lines.insert(insert_pos, '\n')
    lines.insert(insert_pos + 1, '[retention]\n')
    lines.insert(insert_pos + 2, 'enabled = true\n')
    for key, value in retention_mods.items():
        lines.insert(insert_pos + 3, value + '\n')
else:
    # Modifier dans la section existante
    for key, value in retention_mods.items():
        found = False
        for i in range(retention_start + 1, retention_end):
            if lines[i].strip().startswith(key):
                lines[i] = value + '\n'
                found = True
                break
        if not found:
            insert_pos = retention_start + 1
            while insert_pos < retention_end and lines[insert_pos].strip() == '':
                insert_pos += 1
            lines.insert(insert_pos, value + '\n')
            retention_end += 1

# Ecrire le fichier
with open(config_file, 'w') as f:
    f.writelines(lines)

print('Configuration modifiee avec succes pour l''historique long terme')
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
echo '=== Section [data] (cache et compaction) ==='
sed -n '/^\[data\]/,/^\[/p' /etc/influxdb/influxdb.conf | grep -E 'cache-max-memory-size|cache-snapshot|compact-full-write-cold|max-concurrent-compactions'
echo ''
echo '=== Section [retention] ==='
sed -n '/^\[retention\]/,/^\[/p' /etc/influxdb/influxdb.conf | grep -E 'enabled|check-interval'
echo ''
echo '=== Statut du service ==='
sudo systemctl status influxdb --no-pager | head -3
"@

ssh "${User}@${Node}" $newConfigCmd

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Optimisation terminee!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Les modifications appliquees pour l'historique long terme:" -ForegroundColor Yellow
Write-Host "  [coordinator]:" -ForegroundColor Gray
Write-Host "    - max-concurrent-queries: 100 (augmente pour supporter les connexions simultanees)" -ForegroundColor Gray
Write-Host "    - query-timeout: 300s (plus long pour requetes historiques)" -ForegroundColor Gray
Write-Host "    - max-select-point: 500000000 (500M points)" -ForegroundColor Gray
Write-Host "    - max-select-series: 100000" -ForegroundColor Gray
Write-Host "  [data]:" -ForegroundColor Gray
Write-Host "    - cache-max-memory-size: 500MB (plus de cache pour historique)" -ForegroundColor Gray
Write-Host "    - compact-full-write-cold-duration: 24h (compaction quotidienne)" -ForegroundColor Gray
Write-Host "    - max-concurrent-compactions: 2" -ForegroundColor Gray
Write-Host "  [retention]:" -ForegroundColor Gray
Write-Host "    - check-interval: 1h (verification horaire)" -ForegroundColor Gray
Write-Host ""

