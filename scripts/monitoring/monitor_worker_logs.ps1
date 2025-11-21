# Script PowerShell pour surveiller les logs des workers Dispy sur tous les nœuds
# Usage: .\scripts\monitoring\monitor_worker_logs.ps1 [-Filter "ERROR|Exception"] [-Since "10 minutes ago"]

param(
    [string]$Filter = "",
    [string]$Since = "5 minutes ago",
    [switch]$Follow,
    [switch]$AllNodes
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Surveillance des logs Dispy Worker" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Charger les nœuds depuis nodes.yaml
$workersList = New-Object System.Collections.ArrayList
$storageNode = $null
$master = $null
$inWorkers = $false

if (Test-Path "inventory\nodes.yaml") {
    foreach ($line in (Get-Content "inventory\nodes.yaml")) {
        # Lire storage_node
        if ($line -match "storage_node:\s*(node\d+\.lan)") {
            $storageNode = $matches[1]
        }
        # Lire master
        if ($line -match "master:\s*(node\d+\.lan)") {
            $master = $matches[1]
        }
        # Lire workers
        if ($line -match "workers:") {
            $inWorkers = $true
            continue
        }
        if ($inWorkers) {
            if ($line -match "^\s*-\s*(node\d+\.lan)") {
                [void]$workersList.Add($matches[1])
            }
            if ($line -match "^\w+:") {
                $inWorkers = $false
            }
        }
    }
    
    # Ajouter storage_node et master s'ils ne sont pas déjà dans workers
    if ($storageNode -and $workersList -notcontains $storageNode) {
        [void]$workersList.Add($storageNode)
    }
    if ($master -and $workersList -notcontains $master) {
        [void]$workersList.Add($master)
    }
    
    $workers = $workersList.ToArray()
}

# Si pas de workers trouvés, utiliser la liste par défaut
if (-not $workers -or $workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nNœuds à surveiller: $($workers.Count)" -ForegroundColor Yellow
Write-Host ($workers -join ', ') -ForegroundColor Gray

if ($Filter) {
    Write-Host "`nFiltre: $Filter" -ForegroundColor Yellow
}

if ($Follow) {
    Write-Host "`nMode suivi en temps réel (Ctrl+C pour arrêter)" -ForegroundColor Yellow
} else {
    Write-Host "`nPériode: $Since" -ForegroundColor Yellow
}

Write-Host ""

# Fonction pour obtenir les logs d'un nœud
function Get-NodeLogs {
    param(
        [string]$Node,
        [string]$FilterPattern,
        [string]$Since,
        [bool]$FollowMode
    )
    
    $nodeName = $Node -replace '\.lan$', ''
    
    try {
        if ($FollowMode) {
            # Mode suivi en temps réel
            if ($FilterPattern) {
                $cmd = "journalctl -u dispy_worker -f --no-pager | grep -E '$FilterPattern'"
            } else {
                $cmd = "journalctl -u dispy_worker -f --no-pager"
            }
        } else {
            # Mode historique
            if ($FilterPattern) {
                $cmd = "journalctl -u dispy_worker --since '$Since' --no-pager | grep -E '$FilterPattern'"
            } else {
                $cmd = "journalctl -u dispy_worker --since '$Since' --no-pager"
            }
        }
        
        # Exécuter la commande SSH
        $result = ssh pi@${Node} $cmd 2>&1
        
        if ($LASTEXITCODE -eq 0 -or $result) {
            if ($result) {
                # Ajouter un préfixe avec le nom du nœud
                $lines = $result -split "`n"
                foreach ($line in $lines) {
                    if ($line.Trim()) {
                        Write-Host "[$nodeName] " -ForegroundColor Cyan -NoNewline
                        Write-Host $line
                    }
                }
            }
        } else {
            Write-Host "[$nodeName] " -ForegroundColor Red -NoNewline
            Write-Host "Erreur lors de la récupération des logs" -ForegroundColor Red
        }
    } catch {
        Write-Host "[$nodeName] " -ForegroundColor Red -NoNewline
        Write-Host "Exception: $_" -ForegroundColor Red
    }
}

# Si mode suivi, surveiller un seul nœud (le premier)
if ($Follow) {
    if ($workers.Count -eq 0) {
        Write-Host "ERREUR: Aucun nœud trouvé à surveiller" -ForegroundColor Red
        exit 1
    }
    $firstNode = $workers[0]
    Write-Host "Mode suivi: surveillance de $firstNode" -ForegroundColor Yellow
    Write-Host "Appuie sur Ctrl+C pour arrêter" -ForegroundColor Gray
    Write-Host ""
    
    Get-NodeLogs -Node $firstNode -FilterPattern $Filter -Since $Since -FollowMode $true
} else {
    # Mode historique : afficher les logs de tous les nœuds
    foreach ($node in $workers) {
        Write-Host "`n" + ("="*60) -ForegroundColor Cyan
        Write-Host "Logs de $node" -ForegroundColor Cyan
        Write-Host ("="*60) -ForegroundColor Cyan
        
        Get-NodeLogs -Node $node -FilterPattern $Filter -Since $Since -FollowMode $false
        
        # Petite pause entre les nœuds
        Start-Sleep -Milliseconds 200
    }
    
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Surveillance terminée" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
}

