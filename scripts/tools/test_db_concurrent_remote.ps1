#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Teste les bases de donnees Redis et InfluxDB avec 100 connexions simultanees sur node6.lan
    
.DESCRIPTION
    Lance des tests de performance sur Redis et InfluxDB directement sur node6.lan
    avec 100 connexions simultanees pour tester les ecritures et lectures.
    
    Le script est execute directement sur node6.lan via SSH pour eviter les problemes
    de connectivite reseau depuis Windows.
#>

param(
    [string]$Node = "node6.lan",
    [int]$Connections = 100,
    [int]$OpsPerConnection = 100
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Test des bases de donnees avec connexions simultanees" -ForegroundColor Cyan
Write-Host "Execution sur $Node via SSH" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Configuration:" -ForegroundColor Yellow
Write-Host "  Node: $Node" -ForegroundColor Gray
Write-Host "  Connexions simultanees: $Connections" -ForegroundColor Gray
Write-Host "  Operations par connexion: $OpsPerConnection" -ForegroundColor Gray
Write-Host "  Total d'operations: $($Connections * $OpsPerConnection)" -ForegroundColor Gray
Write-Host ""

# Chemin du script Python local (version standalone)
$localScript = Join-Path $PSScriptRoot "test_db_concurrent_standalone.py"
if (-not (Test-Path $localScript)) {
    Write-Host "✗ Script Python introuvable: $localScript" -ForegroundColor Red
    exit 1
}

# Chemin de destination sur le serveur distant
$remoteScript = "/tmp/test_db_concurrent.py"

Write-Host "Copie du script sur $Node..." -ForegroundColor Yellow
scp $localScript "pi@${Node}:${remoteScript}" 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Erreur lors de la copie du script" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Script copie avec succes" -ForegroundColor Green
Write-Host ""

Write-Host "Lancement du test sur $Node..." -ForegroundColor Yellow
Write-Host ""

# Exécuter le script sur le serveur distant
# On lance le script avec python3
$env:PYTHONIOENCODING = "utf-8"
ssh "pi@${Node}" "NUM_CONNECTIONS=$Connections OPS_PER_CONNECTION=$OpsPerConnection python3 -u $remoteScript" 2>&1 | ForEach-Object {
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

# Nettoyer le script sur le serveur distant
Write-Host "Nettoyage du script sur $Node..." -ForegroundColor Yellow
ssh "pi@${Node}" "rm -f $remoteScript" 2>&1 | Out-Null
Write-Host "✓ Nettoyage termine" -ForegroundColor Green
Write-Host ""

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

