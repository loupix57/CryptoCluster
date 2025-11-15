# Script PowerShell pour deployer les modeles AI sur tous les workers
# Usage: .\scripts\ai\deploy_models.ps1 [-Force]
param(
    [switch]$Force
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Deploiement des modeles AI sur tous les workers" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Charger les noeuds depuis nodes.yaml
$workers = @()
$inWorkers = $false
if (Test-Path "inventory\nodes.yaml") {
    foreach ($line in (Get-Content "inventory\nodes.yaml")) {
        if ($line -match "workers:") {
            $inWorkers = $true
            continue
        }
        if ($inWorkers) {
            if ($line -match "^\s*-\s*(node\d+\.lan)") {
                $workers += $matches[1]
            }
            if ($line -match "^\w+:") {
                $inWorkers = $false
            }
        }
    }
}

# Si pas de workers trouves, utiliser la liste par defaut
if ($workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nNoeuds a deployer: $($workers.Count)" -ForegroundColor Yellow
Write-Host ($workers -join ', ') -ForegroundColor Gray

# Verifier que le repertoire des modeles existe
$modelsPath = "ai\models"
if (-not (Test-Path $modelsPath)) {
    Write-Host "`nERREUR: Repertoire 'ai\models' introuvable" -ForegroundColor Red
    Write-Host "   Assure-toi d'executer ce script depuis la racine du projet" -ForegroundColor Yellow
    exit 1
}

# Lister les modeles
$models = Get-ChildItem -Path $modelsPath -Filter "*.pkl" -File
if ($models.Count -eq 0) {
    Write-Host "`nATTENTION: Aucun modele trouve dans $modelsPath" -ForegroundColor Yellow
    Write-Host "   Les modeles doivent etre entraines avant le deploiement" -ForegroundColor Gray
    exit 0
}

Write-Host "`nModeles trouves: $($models.Count)" -ForegroundColor Green
foreach ($model in $models) {
    $sizeMB = [math]::Round($model.Length / 1MB, 2)
    Write-Host "  - $($model.Name) ($sizeMB MB)" -ForegroundColor Gray
}

# Confirmer avant de continuer (sauf si -Force)
if (-not $Force) {
    $confirm = Read-Host "`nContinuer le deploiement sur $($workers.Count) noeuds ? (O/N)"
    if ($confirm -ne "O" -and $confirm -ne "o") {
        Write-Host "Deploiement annule." -ForegroundColor Yellow
        exit 0
    }
}

# Repertoire de destination sur les workers
$remoteModelsPath = "/opt/cryptocluster/ai/models"

# Compteur de succes/echecs
$successCount = 0
$failCount = 0
$failedNodes = @()

# Boucle sur tous les noeuds
foreach ($node in $workers) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Deploiement sur $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        # 1. Creer le repertoire de destination
        Write-Host "Creation du repertoire $remoteModelsPath..." -ForegroundColor Yellow
        $createDirCommand = "ssh pi@${node} `"sudo mkdir -p $remoteModelsPath && sudo chown -R pi:pi $remoteModelsPath`""
        $result = Invoke-Expression $createDirCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERREUR: Echec de la creation du repertoire: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        Write-Host "OK: Repertoire cree" -ForegroundColor Green
        
        # 2. Copier les modeles
        Write-Host "Copie des modeles..." -ForegroundColor Yellow
        $scpCommand = "scp $modelsPath\*.pkl pi@${node}:$remoteModelsPath/"
        $result = Invoke-Expression $scpCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERREUR: Echec de la copie: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        Write-Host "OK: Modeles copies" -ForegroundColor Green
        
        # 3. Verifier que les modeles sont presents
        Write-Host "Verification des modeles..." -ForegroundColor Yellow
        $checkCommand = "ssh pi@${node} `"ls -lh $remoteModelsPath/*.pkl 2>/dev/null | wc -l`""
        $checkResult = Invoke-Expression $checkCommand 2>&1
        
        if ([int]$checkResult -lt $models.Count) {
            Write-Host "ATTENTION: Seulement $checkResult modeles sur $($models.Count) trouves" -ForegroundColor Yellow
        } else {
            Write-Host "OK: Tous les modeles verifies" -ForegroundColor Green
        }
        
        $successCount++
        
    } catch {
        Write-Host "ERREUR: Erreur lors du deploiement sur $node : $_" -ForegroundColor Red
        $failCount++
        $failedNodes += $node
    }
}

# Resume
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Resume du deploiement" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "OK: Succes: $successCount/$($workers.Count)" -ForegroundColor Green
if ($failCount -gt 0) {
    Write-Host "ERREUR: Echecs: $failCount" -ForegroundColor Red
    $failedNodesStr = $failedNodes -join ","
    Write-Host "Noeuds en echec: $failedNodesStr" -ForegroundColor Red
}

Write-Host "`nLes modeles AI sont maintenant disponibles sur tous les workers dans $remoteModelsPath" -ForegroundColor Yellow
