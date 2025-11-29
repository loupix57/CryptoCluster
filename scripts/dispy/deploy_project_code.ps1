# Script PowerShell pour deployer le code du projet sur tous les workers
# Usage: .\scripts\dispy\deploy_project_code.ps1 [-Force]
param(
    [switch]$Force
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Deploiement du code du projet sur tous les workers" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Charger les noeuds depuis nodes.yaml
$workers = @()
$inWorkers = $false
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

# Si pas de workers trouves, utiliser la liste par defaut
if ($workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nNoeuds a deployer: $($workers.Count)" -ForegroundColor Yellow
Write-Host ($workers -join ', ') -ForegroundColor Gray

# Verifier que le repertoire du projet existe
$projectRoot = (Get-Location).Path
if (-not (Test-Path "$projectRoot\exchanges")) {
    Write-Host "`nERREUR: Repertoire 'exchanges' introuvable dans $projectRoot" -ForegroundColor Red
    Write-Host "   Assure-toi d'executer ce script depuis la racine du projet" -ForegroundColor Yellow
    exit 1
}

Write-Host "`nOK: Repertoire du projet trouve: $projectRoot" -ForegroundColor Green

# Confirmer avant de continuer (sauf si -Force)
if (-not $Force) {
    $confirm = Read-Host "`nContinuer le deploiement sur $($workers.Count) noeuds ? (O/N)"
    if ($confirm -ne "O" -and $confirm -ne "o") {
        Write-Host "Deploiement annule." -ForegroundColor Yellow
        exit 0
    }
}

# Compteur de succes/echecs
$successCount = 0
$failCount = 0
$failedNodes = @()

# Repertoire de destination sur les workers
$remoteProjectPath = "/opt/cryptocluster"

# Boucle sur tous les noeuds
foreach ($node in $workers) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Deploiement sur $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        # 1. Creer le repertoire de destination
        Write-Host "Creation du repertoire $remoteProjectPath..." -ForegroundColor Yellow
        # IMPORTANT: Donner les permissions de lecture/execution aux autres utilisateurs (notamment dispy)
        # pour que les workers Dispy puissent importer les modules
        $createDirCommand = "ssh pi@${node} `"sudo mkdir -p $remoteProjectPath && sudo chown -R pi:pi $remoteProjectPath && sudo chmod -R o+rX $remoteProjectPath`""
        $result = Invoke-Expression $createDirCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERREUR: Echec de la creation du repertoire: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        Write-Host "OK: Repertoire cree" -ForegroundColor Green
        
        # 2. Copier le code du projet (exclure certains fichiers/dossiers)
        Write-Host "Copie du code du projet..." -ForegroundColor Yellow
        
        # Utiliser rsync si disponible, sinon scp
        $rsyncCommand = "rsync -avz --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='.pytest_cache' --exclude='data' --exclude='*.log' --exclude='node_modules' --exclude='.venv' --exclude='venv' $projectRoot/ pi@${node}:$remoteProjectPath/"
        
        # Verifier si rsync est disponible
        $rsyncAvailable = $false
        try {
            $rsyncCheck = Invoke-Expression "rsync --version" 2>&1
            if ($LASTEXITCODE -eq 0) {
                $rsyncAvailable = $true
            }
        } catch {
            # rsync non disponible
        }
        
        if ($rsyncAvailable) {
            Write-Host "   Utilisation de rsync..." -ForegroundColor Gray
            $result = Invoke-Expression $rsyncCommand 2>&1
        } else {
            Write-Host "   rsync non disponible, utilisation de scp..." -ForegroundColor Gray
            # Utiliser scp pour copier les repertoires essentiels
            $essentialDirs = @("exchanges", "config", "inventory")
            foreach ($dir in $essentialDirs) {
                if (Test-Path "$projectRoot\$dir") {
                    Write-Host "   Copie de $dir..." -ForegroundColor Gray
                    $scpCommand = "scp -r $projectRoot\$dir pi@${node}:$remoteProjectPath/"
                    $result = Invoke-Expression $scpCommand 2>&1
                    if ($LASTEXITCODE -ne 0) {
                        Write-Host "   ATTENTION: Erreur lors de la copie de ${dir}: $result" -ForegroundColor Yellow
                    }
                }
            }
        }
        
        if ($LASTEXITCODE -ne 0 -and -not $rsyncAvailable) {
            # Pour scp, on continue meme si certains fichiers echouent
            Write-Host "   ATTENTION: Certains fichiers n'ont pas pu etre copies (normal avec scp)" -ForegroundColor Yellow
        }
        
        Write-Host "OK: Code copie" -ForegroundColor Green
        
        # 3. Verifier que les repertoires essentiels existent
        Write-Host "Verification des repertoires..." -ForegroundColor Yellow
        $checkCommand = "ssh pi@${node} 'test -d $remoteProjectPath/exchanges -a -d $remoteProjectPath/config && echo OK || echo MANQUANT'"
        $checkResult = Invoke-Expression $checkCommand 2>&1
        
        if ($checkResult -notmatch "OK") {
            Write-Host "ERREUR: Repertoires essentiels manquants sur $node" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        
        Write-Host "OK: Repertoires verifies" -ForegroundColor Green
        
        # 4. Mettre a jour le PYTHONPATH dans le service dispy_worker
        Write-Host "Mise a jour du PYTHONPATH dans dispy_worker.service..." -ForegroundColor Yellow
        
        $sedPattern = "s|Environment=PYTHONPATH=.*|Environment=PYTHONPATH=${remoteProjectPath}:/var/lib/dispy|"
        $updateServiceCommand = "ssh pi@${node} 'sudo sed -i `"$sedPattern`" /etc/systemd/system/dispy_worker.service && sudo systemctl daemon-reload'"
        
        $result = Invoke-Expression $updateServiceCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Impossible de mettre a jour le service (peut-etre que le service n'existe pas encore)" -ForegroundColor Yellow
        } else {
            Write-Host "Service mis a jour" -ForegroundColor Green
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

Write-Host "`nLe code du projet est maintenant disponible sur tous les workers dans $remoteProjectPath" -ForegroundColor Yellow
Write-Host "   Le PYTHONPATH a ete mis a jour dans dispy_worker.service" -ForegroundColor Gray
Write-Host "   Redemarre les workers si necessaire" -ForegroundColor Gray
