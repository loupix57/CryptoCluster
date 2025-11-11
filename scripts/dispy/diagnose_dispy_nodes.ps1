#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Script de diagnostic pour les nœuds Dispy qui ne démarrent pas
    
.DESCRIPTION
    Vérifie tous les nœuds et diagnostique pourquoi dispynode ne démarre pas
    sur certains nœuds (tous sauf 8, 9, 10)
#>

param(
    [string]$SchedulerHost = $null  # Hostname du scheduler (optionnel, sera lu depuis nodes.yaml)
)

# Charger les nœuds depuis inventory/nodes.yaml
$nodesFile = Join-Path $PSScriptRoot "..\..\inventory\nodes.yaml"

if (-not (Test-Path $nodesFile)) {
    Write-Host "Erreur: fichier nodes.yaml introuvable" -ForegroundColor Red
    exit 1
}

# Lire les nœuds
$yamlContent = Get-Content $nodesFile -Raw
$workers = @()

# Parser simple du YAML (basique)
if ($yamlContent -match 'workers:') {
    $workersSection = $yamlContent -split 'workers:' | Select-Object -Last 1
    $workersSection -split "`n" | ForEach-Object {
        $line = $_.Trim()
        if ($line -match '^\s*-\s*([^\s:]+)') {
            $workers += $matches[1]
        }
    }
}

if ($workers.Count -eq 0) {
    Write-Host "Aucun worker trouvé dans nodes.yaml" -ForegroundColor Yellow
    Write-Host "Utilisation des nœuds par défaut: node6 à node14" -ForegroundColor Yellow
    $workers = @("node6", "node7", "node8", "node9", "node10", "node11", "node12", "node13", "node14")
}

# Obtenir le scheduler depuis nodes.yaml si non spécifié
if ([string]::IsNullOrWhiteSpace($SchedulerHost)) {
    foreach ($line in (Get-Content $nodesFile)) {
        if ($line -match "master:\s*(.+)") {
            $SchedulerHost = $matches[1].Trim()
            break
        }
    }
    
    # Si pas trouvé dans nodes.yaml, utiliser node13.lan par défaut
    if ([string]::IsNullOrWhiteSpace($SchedulerHost)) {
        $SchedulerHost = "node13.lan"
    }
}

# Résoudre l'IP du scheduler automatiquement
Write-Host "Résolution de l'IP du scheduler ($SchedulerHost)..." -ForegroundColor Yellow
try {
    $SchedulerIP = [System.Net.Dns]::GetHostAddresses($SchedulerHost)[0].IPAddressToString
    Write-Host "✓ IP du scheduler trouvée: $SchedulerIP" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Impossible de résoudre $SchedulerHost" -ForegroundColor Yellow
    # Fallback: essayer de calculer depuis le hostname
    $hostname = $SchedulerHost -replace '\.lan$', ''
    if ($hostname -match 'node(\d+)') {
        $nodeNumber = [int]$matches[1]
        $SchedulerIP = "192.168.1.$nodeNumber"
        Write-Host "⚠️  Utilisation de l'IP calculée: $SchedulerIP" -ForegroundColor Yellow
    } else {
        $SchedulerIP = "192.168.1.13"
        Write-Host "⚠️  Utilisation de l'IP par défaut: $SchedulerIP" -ForegroundColor Yellow
    }
}

Write-Host "=" * 60
Write-Host "Diagnostic des nœuds Dispy"
Write-Host "=" * 60
Write-Host "Scheduler: $SchedulerHost ($SchedulerIP)" -ForegroundColor Cyan
Write-Host "Workers à vérifier: $($workers -join ', ')" -ForegroundColor Cyan
Write-Host ""

$results = @()

foreach ($node in $workers) {
    $nodeName = "$node"
    Write-Host "`n[$nodeName] Vérification..." -ForegroundColor Yellow
    
    $result = @{
        Node = $nodeName
        SSH = $false
        DispynodeRunning = $false
        DispynodePID = $null
        ServiceStatus = $null
        ServiceError = $null
        NetworkReachability = $false
        Logs = $null
    }
    
    # 1. Test de connexion SSH
    try {
        $sshTest = ssh -o ConnectTimeout=5 -o BatchMode=yes "pi@$nodeName" "echo OK" 2>&1
        if ($LASTEXITCODE -eq 0) {
            $result.SSH = $true
            Write-Host "  ✓ SSH accessible" -ForegroundColor Green
        } else {
            Write-Host "  ✗ SSH inaccessible" -ForegroundColor Red
            Write-Host "    $sshTest" -ForegroundColor Red
        }
    } catch {
        Write-Host "  ✗ Erreur SSH: $_" -ForegroundColor Red
    }
    
    if (-not $result.SSH) {
        $results += $result
        continue
    }
    
    # 2. Vérifier si dispynode tourne
    try {
        $pidCmd = "pgrep -f 'dispynode'"
        $pidOutput = ssh "pi@$nodeName" $pidCmd 2>&1
        if ($LASTEXITCODE -eq 0 -and $pidOutput) {
            $result.DispynodeRunning = $true
            $result.DispynodePID = $pidOutput.Trim()
            Write-Host "  ✓ dispynode tourne (PID: $($result.DispynodePID))" -ForegroundColor Green
        } else {
            Write-Host "  ✗ dispynode ne tourne pas" -ForegroundColor Red
        }
    } catch {
        Write-Host "  ✗ Erreur lors de la vérification du processus: $_" -ForegroundColor Red
    }
    
    # 3. Vérifier le statut du service systemd
    try {
        $serviceStatus = ssh "pi@$nodeName" "systemctl is-active dispy_worker.service" 2>&1
        $serviceEnabled = ssh "pi@$nodeName" "systemctl is-enabled dispy_worker.service" 2>&1
        
        $result.ServiceStatus = $serviceStatus.Trim()
        Write-Host "  Service status: $($result.ServiceStatus)" -ForegroundColor $(if ($result.ServiceStatus -eq "active") { "Green" } else { "Red" })
        Write-Host "  Service enabled: $($serviceEnabled.Trim())" -ForegroundColor $(if ($serviceEnabled.Trim() -eq "enabled") { "Green" } else { "Yellow" })
        
        # Voir les dernières erreurs du service
        if ($result.ServiceStatus -ne "active") {
            Write-Host "  Dernières erreurs du service:" -ForegroundColor Yellow
            $serviceLogs = ssh "pi@$nodeName" "journalctl -u dispy_worker.service -n 10 --no-pager" 2>&1
            $result.ServiceError = $serviceLogs
            Write-Host $serviceLogs -ForegroundColor Red
        }
    } catch {
        Write-Host "  ✗ Erreur lors de la vérification du service: $_" -ForegroundColor Red
    }
    
    # 4. Vérifier la connectivité réseau au scheduler
    try {
        $pingCmd = "ping -c 1 -W 2 $SchedulerIP 2>&1"
        $pingOutput = ssh "pi@$nodeName" $pingCmd 2>&1
        if ($LASTEXITCODE -eq 0) {
            $result.NetworkReachability = $true
            Write-Host "  ✓ Scheduler accessible" -ForegroundColor Green
        } else {
            Write-Host "  ✗ Scheduler inaccessible" -ForegroundColor Red
            Write-Host "    $pingOutput" -ForegroundColor Red
        }
    } catch {
        Write-Host "  ✗ Erreur lors du test de connectivité: $_" -ForegroundColor Red
    }
    
    # 5. Vérifier les logs de démarrage
    try {
        $errorLog = ssh "pi@$nodeName" "cat /tmp/dispy_worker_startup_errors.log 2>/dev/null" 2>&1
        if ($errorLog -and $errorLog -notmatch "No such file") {
            $result.Logs = $errorLog
            Write-Host "  ⚠️  Logs d'erreur de démarrage trouvés:" -ForegroundColor Yellow
            Write-Host $errorLog -ForegroundColor Red
        }
    } catch {
        # Pas de logs d'erreur, c'est normal
    }
    
    $results += $result
}

# Résumé
Write-Host "`n" + ("=" * 60)
Write-Host "Résumé" -ForegroundColor Cyan
Write-Host ("=" * 60)

$working = $results | Where-Object { $_.DispynodeRunning -eq $true }
$broken = $results | Where-Object { $_.DispynodeRunning -eq $false }

Write-Host "`nNœuds fonctionnels ($($working.Count)):" -ForegroundColor Green
$working | ForEach-Object {
    Write-Host "  ✓ $($_.Node) (PID: $($_.DispynodePID))" -ForegroundColor Green
}

Write-Host "`nNœuds en erreur ($($broken.Count)):" -ForegroundColor Red
$broken | ForEach-Object {
    Write-Host "  ✗ $($_.Node)" -ForegroundColor Red
    if (-not $_.SSH) {
        Write-Host "    - SSH inaccessible" -ForegroundColor Red
    }
    if (-not $_.NetworkReachability) {
        Write-Host "    - Scheduler inaccessible" -ForegroundColor Red
    }
    if ($_.ServiceStatus -ne "active") {
        Write-Host "    - Service: $($_.ServiceStatus)" -ForegroundColor Red
    }
}

# Suggestions
Write-Host "`nSuggestions:" -ForegroundColor Cyan
if ($broken.Count -gt 0) {
    Write-Host "1. Vérifier les logs sur les nœuds en erreur:" -ForegroundColor Yellow
    Write-Host "   ssh pi@<node>.lan 'journalctl -u dispy_worker.service -n 50'" -ForegroundColor White
    
    Write-Host "2. Vérifier les erreurs de démarrage:" -ForegroundColor Yellow
    Write-Host "   ssh pi@<node>.lan 'cat /tmp/dispy_worker_startup_errors.log'" -ForegroundColor White
    
    Write-Host "3. Redémarrer le service:" -ForegroundColor Yellow
    Write-Host "   ssh pi@<node>.lan 'sudo systemctl restart dispy_worker.service'" -ForegroundColor White
}

Write-Host ""


