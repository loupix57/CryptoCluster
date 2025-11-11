#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Vérifie la connexion entre le scheduler et les workers Dispy
    
.DESCRIPTION
    Ce script vérifie que les workers peuvent se connecter au scheduler
    et que le scheduler peut voir les workers.
#>

param(
    [string]$SchedulerHost = $null,  # Si null, sera lu depuis nodes.yaml
    [int]$SchedulerPort = 9700,  # Port Dispy par défaut
    [string[]]$Nodes = $null  # Si null, sera lu depuis nodes.yaml
)

# Charger les nœuds depuis inventory/nodes.yaml
$nodesFile = Join-Path $PSScriptRoot "..\..\inventory\nodes.yaml"

if (Test-Path $nodesFile) {
    Write-Host "📋 Lecture de la configuration depuis nodes.yaml..." -ForegroundColor Cyan
    
    # Lire le master (scheduler)
    if ([string]::IsNullOrWhiteSpace($SchedulerHost)) {
        foreach ($line in (Get-Content $nodesFile)) {
            if ($line -match "master:\s*(.+)") {
                $SchedulerHost = $matches[1].Trim()
                break
            }
        }
    }
    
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
    if ([string]::IsNullOrWhiteSpace($SchedulerHost)) {
        $SchedulerHost = "node13.lan"
    }
    if ($null -eq $Nodes -or $Nodes.Count -eq 0) {
        $Nodes = @("node6.lan", "node7.lan", "node8.lan", "node9.lan", "node10.lan", "node11.lan", "node12.lan", "node13.lan", "node14.lan")
    }
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Diagnostic connexion Dispy Scheduler <-> Workers" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Résoudre l'IP du scheduler (le master)
try {
    $schedulerIPResolved = [System.Net.Dns]::GetHostAddresses($SchedulerHost)[0].IPAddressToString
    Write-Host "Scheduler: $SchedulerHost -> ${schedulerIPResolved}:${SchedulerPort}" -ForegroundColor Yellow
} catch {
    Write-Host "ERREUR: Impossible de résoudre $SchedulerHost" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Vérifier chaque nœud
$allConnected = $true
foreach ($node in $Nodes) {
    Write-Host "Vérification de $node..." -ForegroundColor Yellow
    
    # Résoudre l'IP du nœud
    try {
        $nodeIP = [System.Net.Dns]::GetHostAddresses($node)[0].IPAddressToString
    } catch {
        Write-Host "  ✗ Impossible de résoudre $node" -ForegroundColor Red
        $allConnected = $false
        continue
    }
    
    # Vérifier que le service dispy_worker tourne
    $serviceStatus = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "sudo systemctl is-active dispy_worker 2>&1"
    if ($null -ne $serviceStatus) { $serviceStatus = $serviceStatus.Trim() }
    if ($LASTEXITCODE -ne 0 -or $serviceStatus -ne "active") {
        Write-Host "  ✗ Service dispy_worker non actif: $serviceStatus" -ForegroundColor Red
        $allConnected = $false
        continue
    }
    
    # Vérifier que dispynode tourne (détection plus large)
    $dispynodeRunning = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" 'pgrep -f dispynode > /dev/null 2>&1; echo $?'
    if ($null -ne $dispynodeRunning) { $dispynodeRunning = $dispynodeRunning.Trim() }
    if ($dispynodeRunning -ne "0") {
        Write-Host "  ✗ Processus dispynode ne tourne pas" -ForegroundColor Red
        $allConnected = $false
        continue
    }
    
    # Vérifier la connectivité réseau vers le scheduler
    $canReachScheduler = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "timeout 2 nc -zv $schedulerIPResolved $SchedulerPort 2>&1"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ⚠ Connexion réseau vers scheduler: échec" -ForegroundColor Yellow
        Write-Host "    Détails: $canReachScheduler" -ForegroundColor Gray
    } else {
        Write-Host "  ✓ Connexion réseau OK" -ForegroundColor Green
    }
    
    # Vérifier les logs récents pour voir si le worker se connecte
    $recentLogs = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "sudo journalctl -u dispy_worker -n 5 --no-pager 2>&1 | tail -3"
    Write-Host "  Logs récents:" -ForegroundColor Cyan
    Write-Host "    $($recentLogs -replace "`n", "`n    ")" -ForegroundColor Gray
    
    Write-Host ""
}

Write-Host "============================================================" -ForegroundColor Cyan
if ($allConnected) {
    Write-Host "✓ Tous les nœuds sont prêts" -ForegroundColor Green
} else {
    Write-Host "✗ Certains nœuds ont des problèmes" -ForegroundColor Red
    Write-Host ""
    Write-Host "Actions possibles:" -ForegroundColor Yellow
    Write-Host "  1. Redémarrer le service: ssh pi@nodeX 'sudo systemctl restart dispy_worker'" -ForegroundColor White
    Write-Host "  2. Vérifier les logs: ssh pi@nodeX 'sudo journalctl -u dispy_worker -f'" -ForegroundColor White
    Write-Host "  3. Vérifier que le scheduler écoute sur ${schedulerIPResolved}:${SchedulerPort}" -ForegroundColor White
}
Write-Host "============================================================" -ForegroundColor Cyan

