#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Configure l'IP du scheduler Dispy sur tous les workers
    
.DESCRIPTION
    Configure DISPY_SCHEDULER_IP dans le service dispy_worker sur tous les nœuds
    pour qu'ils pointent vers le scheduler local du client (JobCluster).
#>

param(
    [string]$ClientIP = $null,  # IP du client (scheduler local). Si null, sera détectée automatiquement
    [string]$SchedulerHost = $null,  # Hostname du scheduler distant (ex: node9.lan). Si fourni, résout l'IP automatiquement
    [string[]]$Nodes = $null  # Si null, sera lu depuis nodes.yaml
)

# Charger les nœuds depuis inventory/nodes.yaml
$nodesFile = Join-Path $PSScriptRoot "..\..\inventory\nodes.yaml"

if (Test-Path $nodesFile) {
    Write-Host "📋 Lecture de la configuration depuis nodes.yaml..." -ForegroundColor Cyan
    
    # Lire les workers
    if ($null -eq $Nodes -or $Nodes.Count -eq 0) {
        $Nodes = @()
        $yamlContent = Get-Content $nodesFile -Raw
        if ($yamlContent -match 'workers:') {
            $workersSection = $yamlContent -split 'workers:' | Select-Object -Last 1
            $workersSection -split "`n" | ForEach-Object {
                $line = $_.Trim()
                if ($line -match '^\s*-\s*([^\s:]+)') {
                    $Nodes += $matches[1]
                }
            }
        }
    }
} else {
    Write-Host "⚠️  Fichier nodes.yaml introuvable, utilisation des valeurs par défaut" -ForegroundColor Yellow
    if ($null -eq $Nodes -or $Nodes.Count -eq 0) {
        $Nodes = @("node6.lan", "node7.lan", "node8.lan", "node9.lan", "node10.lan", "node11.lan", "node12.lan", "node13.lan", "node14.lan")
    }
}

# Résoudre l'IP du scheduler
if (-not [string]::IsNullOrWhiteSpace($SchedulerHost)) {
    # Si SchedulerHost est fourni, résoudre son IP
    try {
        $ClientIP = [System.Net.Dns]::GetHostAddresses($SchedulerHost)[0].IPAddressToString
        Write-Host "📋 Scheduler: $SchedulerHost -> $ClientIP" -ForegroundColor Cyan
    } catch {
        Write-Host "ERREUR: Impossible de résoudre $SchedulerHost" -ForegroundColor Red
        exit 1
    }
} elseif ([string]::IsNullOrWhiteSpace($ClientIP)) {
    # Sinon, détecter l'IP du client si non spécifiée
    try {
        $ClientIP = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName())[0].IPAddressToString
        # Essayer de trouver l'IP sur le réseau local (pas 127.0.0.1)
        $localIPs = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName()) | Where-Object { $_.AddressFamily -eq 'InterNetwork' -and $_.IPAddressToString -notlike '127.*' }
        if ($localIPs.Count -gt 0) {
            $ClientIP = $localIPs[0].IPAddressToString
        }
    } catch {
        Write-Host "ERREUR: Impossible de détecter l'IP du client" -ForegroundColor Red
        Write-Host "Spécifie l'IP du client avec -ClientIP ou le hostname avec -SchedulerHost" -ForegroundColor Yellow
        exit 1
    }
}

Write-Host "============================================================" -ForegroundColor Cyan
if (-not [string]::IsNullOrWhiteSpace($SchedulerHost)) {
    Write-Host "Configuration scheduler Dispy (Scheduler distant)" -ForegroundColor Cyan
} else {
    Write-Host "Configuration scheduler Dispy (JobCluster local)" -ForegroundColor Cyan
}
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
if (-not [string]::IsNullOrWhiteSpace($SchedulerHost)) {
    Write-Host "Scheduler distant: $SchedulerHost ($ClientIP:9700)" -ForegroundColor Yellow
} else {
    Write-Host "Scheduler local: $ClientIP:9700" -ForegroundColor Yellow
}
Write-Host "Workers: $($Nodes.Count) nœuds" -ForegroundColor Yellow
Write-Host ""

# Mettre à jour chaque nœud
$successCount = 0
$failCount = 0

foreach ($node in $Nodes) {
    Write-Host "Mise à jour de $node..." -ForegroundColor Yellow
    
    # Vérifier si le service existe
    $serviceExists = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "test -f /etc/systemd/system/dispy_worker.service && echo 'exists' || echo 'missing'" 2>&1
    
    if ($serviceExists -ne "exists") {
        Write-Host "  ✗ Service dispy_worker.service introuvable" -ForegroundColor Red
        $failCount++
        continue
    }
    
    # Mettre à jour DISPY_SCHEDULER_IP pour pointer vers le scheduler
    # Gérer les lignes commentées (#) et non commentées
    # Échapper correctement les guillemets pour SSH
    # D'abord décommenter et mettre à jour si la ligne commentée existe, sinon remplacer si non commentée, sinon ajouter
    $updateScript = "sudo sed -i 's|^[[:space:]]*#[[:space:]]*Environment=DISPY_SCHEDULER_IP=.*|Environment=DISPY_SCHEDULER_IP=$ClientIP|' /etc/systemd/system/dispy_worker.service; sudo sed -i 's|^[[:space:]]*Environment=DISPY_SCHEDULER_IP=.*|Environment=DISPY_SCHEDULER_IP=$ClientIP|' /etc/systemd/system/dispy_worker.service || sudo sed -i '/Environment=DISPY_LOCAL_IP=/a Environment=DISPY_SCHEDULER_IP=$ClientIP' /etc/systemd/system/dispy_worker.service; sudo systemctl daemon-reload && sudo systemctl restart dispy_worker && echo OK"
    $updateResult = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" $updateScript 2>&1
    
    if ($LASTEXITCODE -ne 0 -or $updateResult -notmatch "OK") {
        Write-Host "  ✗ Erreur lors de la mise à jour: $updateResult" -ForegroundColor Red
        $failCount++
        continue
    }
    
    # Vérifier que DISPY_SCHEDULER_IP a bien été configurée
    $verifyResult = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "grep 'Environment=DISPY_SCHEDULER_IP=' /etc/systemd/system/dispy_worker.service 2>&1" 2>&1
    if ($verifyResult -match "DISPY_SCHEDULER_IP=$ClientIP") {
        Write-Host "  ✓ DISPY_SCHEDULER_IP configurée: $ClientIP" -ForegroundColor Green
        $successCount++
        
        # Redémarrer le service pour appliquer les changements
        Write-Host "  → Redémarrage du service..." -ForegroundColor Cyan
        $restartResult = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "sudo systemctl restart dispy_worker.service 2>&1"
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✓ Service redémarré" -ForegroundColor Green
        } else {
            Write-Host "  ⚠ Erreur redémarrage: $restartResult" -ForegroundColor Yellow
        }
    } else {
        Write-Host "  ✗ Vérification échouée: $verifyResult" -ForegroundColor Red
        $failCount++
    }
    
    Write-Host ""
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Résumé:" -ForegroundColor Cyan
Write-Host "  ✓ Succès: $successCount" -ForegroundColor Green
Write-Host "  ✗ Échecs: $failCount" -ForegroundColor $(if ($failCount -gt 0) { "Red" } else { "Gray" })
Write-Host ""
if ($successCount -gt 0) {
    if (-not [string]::IsNullOrWhiteSpace($SchedulerHost)) {
        Write-Host "Les workers pointent maintenant vers le scheduler distant ($SchedulerHost - $ClientIP:9700)" -ForegroundColor Green
        Write-Host "Ils se connecteront au scheduler distant sur $SchedulerHost" -ForegroundColor Green
    } else {
        Write-Host "Les workers pointent maintenant vers le scheduler local ($ClientIP:9700)" -ForegroundColor Green
        Write-Host "Ils se connecteront au scheduler local créé par JobCluster" -ForegroundColor Green
    }
}
Write-Host "============================================================" -ForegroundColor Cyan

