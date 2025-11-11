#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Vérifie les logs des workers Dispy sur les nœuds
    
.DESCRIPTION
    Affiche les logs récents des workers pour voir si les jobs s'exécutent
#>

param(
    [string[]]$Nodes = @("node6", "node7", "node8", "node9", "node10", "node11", "node12", "node13", "node14"),
    [int]$Lines = 50,
    [int]$ServiceLines = 10,
    [int]$WorkerLines = 5
)

Write-Host "Vérification des logs des workers Dispy..." -ForegroundColor Cyan
Write-Host ""

foreach ($node in $Nodes) {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "Node: $node" -ForegroundColor Yellow
    
    # Vérifier si le service est actif
    try {
        $serviceStatusOutput = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "sudo systemctl is-active dispy_worker.service 2>&1" 2>&1
        if ($null -eq $serviceStatusOutput) {
            $serviceStatus = "unknown"
        } elseif ($serviceStatusOutput -is [string]) {
            $serviceStatus = $serviceStatusOutput.Trim()
        } elseif ($serviceStatusOutput -is [array]) {
            $serviceStatus = ($serviceStatusOutput | Where-Object { $_ -ne $null }) -join " " | ForEach-Object { $_.Trim() }
        } else {
            $serviceStatus = $serviceStatusOutput.ToString().Trim()
        }
        $statusColor = if ($serviceStatus -eq "active") { "Green" } else { "Red" }
        Write-Host "  Service status: $serviceStatus" -ForegroundColor $statusColor
    } catch {
        Write-Host "  ✗ Erreur lors de la vérification du service: $_" -ForegroundColor Red
        $serviceStatus = "unknown"
    }
    
    # Vérifier si dispynode tourne
    try {
        # Vérifier directement si le processus existe en récupérant le PID
        # Éviter d'utiliser $? qui peut être interprété comme booléen par PowerShell
        $pidOutput = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "pgrep -f 'dispynode.py' 2>/dev/null | head -1" 2>&1
        
        # Convertir en chaîne en évitant les conversions automatiques
        # Forcer la conversion en chaîne dès le début pour éviter tout problème
        $pidStr = ""
        if ($null -ne $pidOutput) {
            if ($pidOutput -is [array]) {
                $firstItem = $pidOutput | Where-Object { $_ -ne $null } | Select-Object -First 1
                if ($null -ne $firstItem) {
                    $pidStr = [string]$firstItem
                }
            } else {
                # Forcer la conversion en chaîne, même si c'est un entier
                $pidStr = [string]$pidOutput
            }
        }
        
        # Nettoyer et vérifier si c'est un PID valide
        # S'assurer que c'est toujours une chaîne
        $pidStr = [string]$pidStr
        
        # Nettoyer les espaces et les sauts de ligne
        $pidStr = $pidStr.Trim()
        
        # Extraire les lignes et trouver le PID
        # Convertir en chaîne AVANT d'appeler Trim()
        $lines = $pidStr -split "`r?`n" | Where-Object { 
            $line = [string]$_
            $line = $line.Trim()
            $line -ne '' -and $line -match '^\d+$' 
        }
        
        # Extraire le PID (première ligne qui correspond)
        # Utiliser $dispynodePid au lieu de $pid car $PID est réservé par PowerShell
        $dispynodePid = ""
        if ($lines.Count -gt 0) {
            $first = $lines[0]
            $dispynodePid = [string]$first
            $dispynodePid = $dispynodePid.Trim()
        }
        
        if ($dispynodePid -ne "" -and $dispynodePid -match '^\d+$') {
            Write-Host "  ✓ dispynode tourne (PID: $dispynodePid)" -ForegroundColor Green
        } else {
            Write-Host "  ✗ dispynode ne tourne pas" -ForegroundColor Red
        }
    } catch {
        Write-Host "  ✗ Erreur lors de la vérification de dispynode: $_" -ForegroundColor Red
    }
    
    # Logs du service
    Write-Host "  Logs du service (dernières $ServiceLines lignes):" -ForegroundColor Cyan
    try {
        # Simplifier la commande pour éviter les duplications
        $serviceLogsOutput = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "sudo journalctl -u dispy_worker.service -n $ServiceLines --no-pager 2>/dev/null" 2>$null
        if ($null -eq $serviceLogsOutput) {
            Write-Host "    Aucun log trouvé" -ForegroundColor Yellow
        } elseif ($serviceLogsOutput -is [string]) {
            $serviceLogs = $serviceLogsOutput
            if ($serviceLogs.Trim().Length -gt 0) {
                # Supprimer les lignes dupliquées (lignes identiques consécutives)
                $uniqueLines = @()
                $lastLine = ""
                foreach ($line in ($serviceLogs -split "`r?`n")) {
                    if ($line.Trim() -ne $lastLine.Trim()) {
                        $uniqueLines += $line
                        $lastLine = $line
                    }
                }
                Write-Host ($uniqueLines -join "`n") -ForegroundColor Gray
            } else {
                Write-Host "    Aucun log trouvé" -ForegroundColor Yellow
            }
        } elseif ($serviceLogsOutput -is [array]) {
            $serviceLogs = ($serviceLogsOutput | Where-Object { $_ -ne $null }) -join "`n"
            if ($serviceLogs.Trim().Length -gt 0) {
                # Supprimer les lignes dupliquées
                $uniqueLines = @()
                $lastLine = ""
                foreach ($line in ($serviceLogs -split "`r?`n")) {
                    if ($line.Trim() -ne $lastLine.Trim()) {
                        $uniqueLines += $line
                        $lastLine = $line
                    }
                }
                Write-Host ($uniqueLines -join "`n") -ForegroundColor Gray
            } else {
                Write-Host "    Aucun log trouvé" -ForegroundColor Yellow
            }
        } else {
            $serviceLogs = $serviceLogsOutput.ToString()
            if ($serviceLogs.Trim().Length -gt 0) {
                # Supprimer les lignes dupliquées
                $uniqueLines = @()
                $lastLine = ""
                foreach ($line in ($serviceLogs -split "`r?`n")) {
                    if ($line.Trim() -ne $lastLine.Trim()) {
                        $uniqueLines += $line
                        $lastLine = $line
                    }
                }
                Write-Host ($uniqueLines -join "`n") -ForegroundColor Gray
            } else {
                Write-Host "    Aucun log trouvé" -ForegroundColor Yellow
            }
        }
    } catch {
        Write-Host "    Erreur lors de la récupération des logs: $_" -ForegroundColor Red
    }
    
    # Logs des workers Dispy (si disponibles)
    Write-Host "  Logs des workers Dispy (storage):" -ForegroundColor Cyan
    try {
        $workerLogsOutput = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "sudo journalctl -u dispy_worker -n $Lines --no-pager 2>&1 | grep -E 'dispy_worker.storage|collect_ticker|ERROR|ERREUR' | tail -$WorkerLines" 2>&1
        if ($null -eq $workerLogsOutput) {
            Write-Host "    Aucun log worker trouvé (normal si aucun job n'a été exécuté)" -ForegroundColor Yellow
        } elseif ($workerLogsOutput -is [string]) {
            $workerLogs = $workerLogsOutput
            if ($workerLogs.Trim().Length -gt 0) {
                Write-Host $workerLogs -ForegroundColor Gray
            } else {
                Write-Host "    Aucun log worker trouvé (normal si aucun job n'a été exécuté)" -ForegroundColor Yellow
            }
        } elseif ($workerLogsOutput -is [array]) {
            $workerLogs = ($workerLogsOutput | Where-Object { $_ -ne $null }) -join "`n"
            if ($workerLogs.Trim().Length -gt 0) {
                Write-Host $workerLogs -ForegroundColor Gray
            } else {
                Write-Host "    Aucun log worker trouvé (normal si aucun job n'a été exécuté)" -ForegroundColor Yellow
            }
        } else {
            $workerLogs = $workerLogsOutput.ToString()
            if ($workerLogs.Trim().Length -gt 0) {
                Write-Host $workerLogs -ForegroundColor Gray
            } else {
                Write-Host "    Aucun log worker trouvé (normal si aucun job n'a été exécuté)" -ForegroundColor Yellow
            }
        }
    } catch {
        Write-Host "    Erreur lors de la récupération des logs workers: $_" -ForegroundColor Red
    }
    
    # Logs de démarrage si disponibles
    Write-Host "  Erreurs de démarrage:" -ForegroundColor Cyan
    try {
        $startupErrorsOutput = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "cat /tmp/dispy_worker_startup_errors.log 2>/dev/null | tail -10" 2>&1
        if ($null -eq $startupErrorsOutput) {
            Write-Host "    Aucune erreur de démarrage" -ForegroundColor Green
        } elseif ($startupErrorsOutput -is [string]) {
            $startupErrors = $startupErrorsOutput
            if ($startupErrors.Trim().Length -gt 0) {
                Write-Host $startupErrors -ForegroundColor Red
            } else {
                Write-Host "    Aucune erreur de démarrage" -ForegroundColor Green
            }
        } elseif ($startupErrorsOutput -is [array]) {
            $startupErrors = ($startupErrorsOutput | Where-Object { $_ -ne $null }) -join "`n"
            if ($startupErrors.Trim().Length -gt 0) {
                Write-Host $startupErrors -ForegroundColor Red
            } else {
                Write-Host "    Aucune erreur de démarrage" -ForegroundColor Green
            }
        } else {
            $startupErrors = $startupErrorsOutput.ToString()
            if ($startupErrors.Trim().Length -gt 0) {
                Write-Host $startupErrors -ForegroundColor Red
            } else {
                Write-Host "    Aucune erreur de démarrage" -ForegroundColor Green
            }
        }
    } catch {
        Write-Host "    Aucune erreur de démarrage" -ForegroundColor Green
    }
    
    Write-Host ""
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Pour voir les logs en temps réel sur un node:" -ForegroundColor Yellow
Write-Host "  ssh pi@nodeX.lan 'sudo journalctl -u dispy_worker -f'" -ForegroundColor White
Write-Host ""

