# Script PowerShell pour installer les dependances Python sur tous les workers
# Usage: .\scripts\dispy\install_worker_dependencies.ps1 [-WithAI] [-Force]
param(
    [switch]$WithAI,
    [switch]$Force
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Installation des dependances Python sur les workers" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Determiner le fichier requirements
if ($WithAI) {
    $requirementsFile = "requirements-workers-ai.txt"
    Write-Host "Mode: Workers avec AI (dependances completes)" -ForegroundColor Yellow
} else {
    $requirementsFile = "requirements-workers.txt"
    Write-Host "Mode: Workers de base (collecte + strategies)" -ForegroundColor Yellow
}

# Verifier que le fichier existe
if (-not (Test-Path $requirementsFile)) {
    Write-Host "`nERREUR: Fichier $requirementsFile introuvable" -ForegroundColor Red
    Write-Host "   Assure-toi d'executer ce script depuis la racine du projet" -ForegroundColor Yellow
    exit 1
}

Write-Host "Fichier requirements: $requirementsFile" -ForegroundColor Green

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

Write-Host "`nNoeuds: $($workers.Count)" -ForegroundColor Yellow
Write-Host ($workers -join ', ') -ForegroundColor Gray

# Confirmer avant de continuer (sauf si -Force)
if (-not $Force) {
    Write-Host "`nATTENTION: Cette operation va installer les dependances sur $($workers.Count) noeuds" -ForegroundColor Yellow
    Write-Host "   Cela peut prendre du temps (surtout avec -WithAI)" -ForegroundColor Gray
    $confirm = Read-Host "`nContinuer ? (O/N)"
    if ($confirm -ne "O" -and $confirm -ne "o") {
        Write-Host "Installation annulee." -ForegroundColor Yellow
        exit 0
    }
}

# Repertoire de destination sur les workers
$remoteProjectPath = "/opt/cryptocluster"

# Compteur de succes/echecs
$successCount = 0
$failCount = 0
$failedNodes = @()

# Boucle sur tous les noeuds
foreach ($node in $workers) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Installation sur $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        # 1. Copier le fichier requirements
        Write-Host "Copie du fichier requirements..." -ForegroundColor Yellow
        $scpCommand = "scp $requirementsFile pi@${node}:$remoteProjectPath/"
        $result = Invoke-Expression $scpCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERREUR: Echec de la copie: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        Write-Host "OK: Fichier copie" -ForegroundColor Green
        
        # 2. Installer les dependances
        Write-Host "Installation des dependances Python..." -ForegroundColor Yellow
        Write-Host "   (Cela peut prendre plusieurs minutes...)" -ForegroundColor Gray
        
        $installCommand = "ssh pi@${node} 'cd $remoteProjectPath && sudo -H pip3 install --upgrade -r $requirementsFile'"
        $result = Invoke-Expression $installCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ATTENTION: Certaines dependances ont peut-etre echoue" -ForegroundColor Yellow
            Write-Host "   Verifie les logs ci-dessus" -ForegroundColor Gray
        } else {
            Write-Host "OK: Dependances installees" -ForegroundColor Green
        }
        
        # 3. Verifier l'installation
        Write-Host "Verification de l'installation..." -ForegroundColor Yellow
        $pythonCheck = "import ccxt, redis, dispy, numpy, pandas, typing_extensions; print('OK')"
        $checkCommand = "ssh pi@${node} python3 -c `"$pythonCheck`""
        $checkResult = Invoke-Expression $checkCommand 2>&1
        
        if ($checkResult -match "OK") {
            Write-Host "OK: Modules essentiels verifies" -ForegroundColor Green
        } else {
            Write-Host "ATTENTION: Verification echouee: $checkResult" -ForegroundColor Yellow
        }
        
        # Si -WithAI, verifier aussi les modules AI
        if ($WithAI) {
            $pythonAICheck = "import sklearn, joblib; print('OK')"
            $checkAICommand = "ssh pi@${node} python3 -c `"$pythonAICheck`""
            $checkAIResult = Invoke-Expression $checkAICommand 2>&1
            
            if ($checkAIResult -match "OK") {
                Write-Host "OK: Modules AI verifies" -ForegroundColor Green
            } else {
                Write-Host "ATTENTION: Verification AI echouee: $checkAIResult" -ForegroundColor Yellow
            }
        }
        
        $successCount++
        
    } catch {
        Write-Host "ERREUR: Erreur lors de l'installation sur $node : $_" -ForegroundColor Red
        $failCount++
        $failedNodes += $node
    }
}

# Resume
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Resume de l'installation" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "OK: Succes: $successCount/$($workers.Count)" -ForegroundColor Green
if ($failCount -gt 0) {
    Write-Host "ERREUR: Echecs: $failCount" -ForegroundColor Red
    $failedNodesStr = $failedNodes -join ","
    Write-Host "Noeuds en echec: $failedNodesStr" -ForegroundColor Red
}

Write-Host "`nLes dependances sont maintenant installees sur tous les workers" -ForegroundColor Yellow
Write-Host "   Redemarre les services dispy_worker si necessaire" -ForegroundColor Gray
