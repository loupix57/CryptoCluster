#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Teste les bases de donnees Redis et InfluxDB avec connexions simultanees
    
.DESCRIPTION
    Lance des tests de performance sur Redis et InfluxDB en utilisant la configuration
    depuis nodes.yaml :
    - Redis sur storage_node (node6.lan)
    - InfluxDB sur influx_node (node8.lan)
    
    Le script peut etre execute localement ou sur un serveur distant via SSH.
#>

param(
    [string]$Node = "",
    [int]$Connections = 42,
    [int]$OpsPerConnection = 100
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Test des bases de donnees avec connexions simultanees" -ForegroundColor Cyan
Write-Host "Configuration depuis nodes.yaml" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Configuration:" -ForegroundColor Yellow
if ($Node) {
    Write-Host "  Execution sur: $Node (via SSH)" -ForegroundColor Gray
} else {
    Write-Host "  Execution: locale" -ForegroundColor Gray
}
Write-Host "  Connexions simultanees: $Connections" -ForegroundColor Gray
Write-Host "  Operations par connexion: $OpsPerConnection" -ForegroundColor Gray
Write-Host "  Total d'operations: $($Connections * $OpsPerConnection)" -ForegroundColor Gray
Write-Host ""

# Chemin du script Python
$localScript = Join-Path $PSScriptRoot "test_db_from_config.py"
if (-not (Test-Path $localScript)) {
    Write-Host "✗ Script Python introuvable: $localScript" -ForegroundColor Red
    exit 1
}

if ($Node) {
    # Execution sur serveur distant via SSH
    $remoteScript = "/tmp/test_db_from_config.py"
    
    Write-Host "Copie du script et de la configuration sur $Node..." -ForegroundColor Yellow
    ssh "pi@${Node}" "mkdir -p /tmp/cryptocluster_test" 2>&1 | Out-Null
    scp $localScript "pi@${Node}:${remoteScript}" 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ Erreur lors de la copie du script" -ForegroundColor Red
        exit 1
    }
    scp -r "inventory" "config" "pi@${Node}:/tmp/cryptocluster_test/" 2>&1 | Out-Null
    Write-Host "✓ Fichiers copies avec succes" -ForegroundColor Green
    Write-Host ""
    
    Write-Host "Lancement du test sur $Node..." -ForegroundColor Yellow
    Write-Host ""
    
    # Executer le script sur le serveur distant
    # On copie d'abord le projet complet pour avoir acces a la config
    Write-Host "Copie de la configuration du projet..." -ForegroundColor Yellow
    ssh "pi@${Node}" "mkdir -p /tmp/cryptocluster_test" 2>&1 | Out-Null
    scp -r "inventory" "config" "pi@${Node}:/tmp/cryptocluster_test/" 2>&1 | Out-Null
    
    $env:PYTHONIOENCODING = "utf-8"
    ssh "pi@${Node}" "cd /tmp/cryptocluster_test && PYTHONPATH=/tmp/cryptocluster_test NUM_CONNECTIONS=$Connections OPS_PER_CONNECTION=$OpsPerConnection python3 -u $remoteScript" 2>&1 | ForEach-Object {
        if ($_ -match "ERROR|ERREUR|Exception|Traceback|echoue|echouee") {
            Write-Host $_ -ForegroundColor Red
        } elseif ($_ -match "SUCCES|reussi|✓|Resultats|RESUME") {
            Write-Host $_ -ForegroundColor Green
        } elseif ($_ -match "Test|===|Configuration") {
            Write-Host $_ -ForegroundColor Cyan
        } else {
            Write-Host $_
        }
    }
    
    $testResult = $LASTEXITCODE
    Write-Host ""
    Write-Host "Code de sortie: $testResult" -ForegroundColor $(if ($testResult -eq 0) { "Green" } else { "Red" })
    Write-Host ""
    
    # Nettoyer sur le serveur distant
    Write-Host "Nettoyage sur $Node..." -ForegroundColor Yellow
    ssh "pi@${Node}" "rm -f $remoteScript && rm -rf /tmp/cryptocluster_test" 2>&1 | Out-Null
    Write-Host "✓ Nettoyage termine" -ForegroundColor Green
    Write-Host ""
} else {
    # Execution locale
    Write-Host "Lancement du test local..." -ForegroundColor Yellow
    Write-Host ""
    
    $env:PYTHONIOENCODING = "utf-8"
    $env:NUM_CONNECTIONS = $Connections
    $env:OPS_PER_CONNECTION = $OpsPerConnection
    
    python -u $localScript 2>&1 | ForEach-Object {
        if ($_ -match "ERROR|ERREUR|Exception|Traceback|echoue|echouee") {
            Write-Host $_ -ForegroundColor Red
        } elseif ($_ -match "SUCCES|reussi|✓|Resultats|RESUME") {
            Write-Host $_ -ForegroundColor Green
        } elseif ($_ -match "Test|===|Configuration") {
            Write-Host $_ -ForegroundColor Cyan
        } else {
            Write-Host $_
        }
    }
    
    $testResult = $LASTEXITCODE
    Write-Host ""
    Write-Host "Code de sortie: $testResult" -ForegroundColor $(if ($testResult -eq 0) { "Green" } else { "Red" })
    Write-Host ""
}

if ($testResult -eq 0) {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "Test termine avec succes" -ForegroundColor Green
    Write-Host "============================================================" -ForegroundColor Cyan
} else {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "Test termine avec des erreurs" -ForegroundColor Red
    Write-Host "============================================================" -ForegroundColor Cyan
}

exit $testResult

