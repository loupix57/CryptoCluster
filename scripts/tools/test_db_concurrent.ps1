#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Teste les bases de donnees Redis et InfluxDB avec connexions simultanees
    
.DESCRIPTION
    Lance des tests de performance sur Redis, InfluxDB et InfluxDB Historique
    avec connexions simultanees pour tester les ecritures et lectures.
    
    Teste:
    - Redis sur node6.lan
    - InfluxDB sur node8.lan
    - InfluxDB Historique sur node6.lan
    
    Chaque connexion effectue des operations d'ecriture et de lecture.
#>

param(
    [int]$Connections = 100,
    [int]$OpsPerConnection = 100
)

# Forcer l'encodage UTF-8 pour eviter les problemes d'affichage
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Test des bases de donnees avec connexions simultanees" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Vérifier que l'environnement conda est activé
$condaEnv = $env:CONDA_DEFAULT_ENV
if ($condaEnv -ne "cryptocluster") {
    Write-Host "Activation de l'environnement conda 'cryptocluster'..." -ForegroundColor Yellow
    
    # Essayer d'activer conda
    if (Get-Command conda -ErrorAction SilentlyContinue) {
        conda activate cryptocluster
        if ($LASTEXITCODE -ne 0) {
            Write-Host "⚠️  Impossible d'activer l'environnement conda automatiquement" -ForegroundColor Yellow
            Write-Host "   Active-le manuellement: conda activate cryptocluster" -ForegroundColor Yellow
        } else {
            Write-Host "✓ Environnement conda activé" -ForegroundColor Green
        }
    } else {
        Write-Host "⚠️  Conda n'est pas disponible dans le PATH" -ForegroundColor Yellow
        Write-Host "   Assure-toi que l'environnement conda 'cryptocluster' est activé" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Configuration:" -ForegroundColor Yellow
Write-Host "  Connexions simultanees: $Connections" -ForegroundColor Gray
Write-Host "  Operations par connexion: $OpsPerConnection" -ForegroundColor Gray
Write-Host "  Total d'operations: $($Connections * $OpsPerConnection)" -ForegroundColor Gray
Write-Host ""

# Vérifier que le script Python existe
$pythonScript = Join-Path $PSScriptRoot "test_db_concurrent.py"
if (-not (Test-Path $pythonScript)) {
    Write-Host "✗ Script Python introuvable: $pythonScript" -ForegroundColor Red
    exit 1
}

Write-Host "Lancement du test..." -ForegroundColor Yellow
Write-Host ""

# Exécuter le script Python avec -u (unbuffered) pour voir les logs en temps réel
# Rediriger stderr vers stdout pour tout voir ensemble
# Forcer UTF-8 pour éviter les problèmes d'encodage
$env:PYTHONIOENCODING = "utf-8"
$env:NUM_CONNECTIONS = $Connections
$env:OPS_PER_CONNECTION = $OpsPerConnection

python -u $pythonScript 2>&1 | ForEach-Object {
    if ($_ -match "ERROR|ERREUR|Exception|Traceback|échoué|échouée") {
        Write-Host $_ -ForegroundColor Red
    } elseif ($_ -match "SUCCES|réussi|✓|Résultats|RÉSUMÉ") {
        Write-Host $_ -ForegroundColor Green
    } elseif ($_ -match "Test|===|Configuration") {
        Write-Host $_ -ForegroundColor Cyan
    } else {
        Write-Host $_
    }
}

$pythonTest = $LASTEXITCODE
Write-Host ""
Write-Host "Code de sortie: $pythonTest" -ForegroundColor $(if ($pythonTest -eq 0) { "Green" } else { "Red" })
Write-Host ""

if ($pythonTest -eq 0) {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "Test termine avec succes" -ForegroundColor Green
    Write-Host "============================================================" -ForegroundColor Cyan
} else {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "Test termine avec des erreurs" -ForegroundColor Red
    Write-Host "============================================================" -ForegroundColor Cyan
}

exit $pythonTest

