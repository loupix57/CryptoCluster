# Un outil unifié pour gérer les nœuds Dispy
# Usage exemples (exécuter dans la racine du projet):
#   scripts\dispy\manage_dispy.ps1 -Action Deploy
#   scripts\dispy\manage_dispy.ps1 -Action Restart
#   scripts\dispy\manage_dispy.ps1 -Action UpdatePythonPath
#   scripts\dispy\manage_dispy.ps1 -Action FixPermissions
#   scripts\dispy\manage_dispy.ps1 -Action All

param(
    [ValidateSet("Deploy","Restart","UpdatePythonPath","FixPermissions","All")]
    [string]$Action = "All"
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "CryptoCluster - Gestion Dispy ($Action)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Fonctions wrappers (sans pipes ni &&)
function Do-Deploy {
    Write-Host "\n[Deploy] Déploiement du code sur les nœuds..." -ForegroundColor Yellow
    & scripts\dispy\deploy_project_code.ps1 -Force
}

function Do-Restart {
    Write-Host "\n[Restart] Redémarrage des services dispy_worker..." -ForegroundColor Yellow
    # Lire les nœuds depuis inventory/nodes.yaml si dispo, sinon liste par défaut
    $workers = @()
    $inWorkers = $false
    if (Test-Path "inventory\nodes.yaml") {
        foreach ($line in (Get-Content "inventory\nodes.yaml")) {
            if ($line -match "workers:") { $inWorkers = $true; continue }
            if ($inWorkers) {
                if ($line -match "^\s*-\s*(node\d+\.lan)") { $workers += $matches[1] }
                if ($line -match "^\w+:") { $inWorkers = $false }
            }
        }
    }
    if ($workers.Count -eq 0) {
        $workers = @('node6.lan','node7.lan','node8.lan','node9.lan','node10.lan','node11.lan','node12.lan','node13.lan','node14.lan')
    }
    foreach ($node in $workers) {
        Write-Host "  -> $node" -ForegroundColor Gray
        $cmd = "sudo systemctl restart dispy_worker"
        try { ssh pi@${node} $cmd | Out-Null } catch { }
    }
    Write-Host "OK" -ForegroundColor Green
}

function Do-UpdatePythonPath {
    Write-Host "\n[Update] Mise à jour PYTHONPATH dans le service..." -ForegroundColor Yellow
    & scripts\dispy\update_pythonpath_service.ps1
}

function Do-FixPermissions {
    Write-Host "\n[FixPermissions] Correction des permissions sur les nœuds..." -ForegroundColor Yellow
    # Lire les nœuds depuis inventory/nodes.yaml si dispo, sinon liste par défaut
    $workers = @()
    $inWorkers = $false
    if (Test-Path "inventory\nodes.yaml") {
        foreach ($line in (Get-Content "inventory\nodes.yaml")) {
            if ($line -match "workers:") { $inWorkers = $true; continue }
            if ($inWorkers) {
                if ($line -match "^\s*-\s*(node\d+\.lan)") { $workers += $matches[1] }
                if ($line -match "^\w+:") { $inWorkers = $false }
            }
        }
    }
    if ($workers.Count -eq 0) {
        $workers = @('node6.lan', 'node7.lan', 'node9.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
    }
    
    Write-Host "Correction des permissions sur $($workers.Count) noeuds..." -ForegroundColor Cyan
    
    foreach ($node in $workers) {
        Write-Host "  -> Correction permissions sur $node..." -ForegroundColor Gray
        $result = ssh pi@${node} "sudo chmod -R o+rX /opt/cryptocluster" 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "    OK: Permissions corrigees" -ForegroundColor Green
        } else {
            Write-Host "    ERREUR: $result" -ForegroundColor Red
        }
    }
    Write-Host "OK" -ForegroundColor Green
}

switch ($Action) {
    "Deploy" { Do-Deploy }
    "Restart" { Do-Restart }
    "UpdatePythonPath" { Do-UpdatePythonPath }
    "FixPermissions" { Do-FixPermissions }
    "All" {
        Do-Deploy
        Do-UpdatePythonPath
        Do-FixPermissions
        Do-Restart
    }
}

Write-Host "\nTerminé." -ForegroundColor Green
