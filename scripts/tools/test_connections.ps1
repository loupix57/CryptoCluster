#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Teste les connexions simultanees aux bases de donnees
    
.DESCRIPTION
    Lance un test simple de connexions simultanees pour verifier
    que Redis et InfluxDB peuvent gerer le nombre de connexions specifie.
#>

param(
    [int]$Connections = 50
)

# Forcer l'encodage UTF-8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Test de connexions simultanees" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Verifier que l'environnement conda est active
$condaEnv = $env:CONDA_DEFAULT_ENV
if ($condaEnv -ne "cryptocluster") {
    Write-Host "Activation de l'environnement conda 'cryptocluster'..." -ForegroundColor Yellow
    
    if (Get-Command conda -ErrorAction SilentlyContinue) {
        conda activate cryptocluster
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Impossible d'activer l'environnement conda automatiquement" -ForegroundColor Yellow
            Write-Host "Active-le manuellement: conda activate cryptocluster" -ForegroundColor Yellow
        } else {
            Write-Host "Environnement conda active" -ForegroundColor Green
        }
    } else {
        Write-Host "Conda n'est pas disponible dans le PATH" -ForegroundColor Yellow
        Write-Host "Assure-toi que l'environnement conda 'cryptocluster' est active" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Configuration:" -ForegroundColor Yellow
Write-Host "  Connexions simultanees: $Connections" -ForegroundColor Gray
Write-Host ""

# Verifier que le script Python existe
$pythonScript = Join-Path $PSScriptRoot "test_connections_simple.py"
if (-not (Test-Path $pythonScript)) {
    Write-Host "Script Python introuvable: $pythonScript" -ForegroundColor Red
    exit 1
}

Write-Host "Lancement du test..." -ForegroundColor Yellow
Write-Host ""

# Executer le script Python
$env:PYTHONIOENCODING = "utf-8"

python -u $pythonScript -n $Connections 2>&1 | ForEach-Object {
    if ($_ -match "ERROR|ERREUR|Exception|Traceback|echoue|echouee") {
        Write-Host $_ -ForegroundColor Red
    } elseif ($_ -match "SUCCES|reussi|Toutes les connexions") {
        Write-Host $_ -ForegroundColor Green
    } elseif ($_ -match "Test|===|Configuration|RESUME") {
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

