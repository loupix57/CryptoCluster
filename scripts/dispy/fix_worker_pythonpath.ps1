# Script PowerShell pour corriger le PYTHONPATH sur les workers Dispy
# Vérifie où le projet est déployé et met à jour le service dispy_worker.service

param(
    [string[]]$Nodes = @(),
    [string]$ProjectPath = ""
)

# Charger les workers depuis nodes.yaml si aucun nœud n'est spécifié
if ($Nodes.Count -eq 0) {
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
    
    if ($workers.Count -eq 0) {
        $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                     'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
    }
    $Nodes = $workers
}

Write-Host "`nCorrection du PYTHONPATH sur les workers Dispy" -ForegroundColor Cyan
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""

foreach ($node in $Nodes) {
    Write-Host "`nTraitement de $node..." -ForegroundColor Yellow
    
    try {
        # 1. Vérifier où le projet est déployé
        Write-Host "  Vérification de l'emplacement du projet..." -ForegroundColor Gray
        
        $checkPaths = @("/opt/cryptocluster", "/home/pi/Documents/CryptoCluster")
        $foundPath = $null
        
        foreach ($path in $checkPaths) {
            $checkCommand = "ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@${node} 'test -d $path/exchanges && echo $path || echo'"
            $result = Invoke-Expression $checkCommand 2>&1
            if ($result -and $result.Trim() -eq $path) {
                $foundPath = $path
                break
            }
        }
        
        if (-not $foundPath) {
            Write-Host "  ⚠ Projet non trouvé sur $node (cherché dans /opt/cryptocluster et /home/pi/Documents/CryptoCluster)" -ForegroundColor Yellow
            Write-Host "  → Utilise --ProjectPath pour spécifier le chemin manuellement" -ForegroundColor Gray
            if ($ProjectPath) {
                $foundPath = $ProjectPath
                Write-Host "  → Utilisation du chemin fourni: $ProjectPath" -ForegroundColor Gray
            } else {
                continue
            }
        } else {
            Write-Host "  ✓ Projet trouvé dans: $foundPath" -ForegroundColor Green
        }
        
        # 2. Vérifier le PYTHONPATH actuel du service
        Write-Host "  Vérification du PYTHONPATH actuel..." -ForegroundColor Gray
        $checkPythonPathCommand = "ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@${node} 'sudo grep -E \"^Environment=PYTHONPATH=\" /etc/systemd/system/dispy_worker.service 2>/dev/null || echo \"PYTHONPATH not found\"'"
        $currentPythonPath = Invoke-Expression $checkPythonPathCommand 2>&1
        
        if ($currentPythonPath -match "PYTHONPATH not found" -or -not $currentPythonPath) {
            Write-Host "  ⚠ Service dispy_worker.service non trouvé ou PYTHONPATH non configuré" -ForegroundColor Yellow
            Write-Host "  → Ajout de la ligne PYTHONPATH..." -ForegroundColor Gray
            
            # Ajouter la ligne PYTHONPATH après les autres Environment
            $addPythonPathCommand = "ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@${node} 'sudo sed -i \"/^Environment=DISPY_LOCAL_IP/a Environment=PYTHONPATH=${foundPath}:/var/lib/dispy\" /etc/systemd/system/dispy_worker.service 2>/dev/null || echo \"Service file not found\"'"
            $result = Invoke-Expression $addPythonPathCommand 2>&1
        } else {
            Write-Host "  PYTHONPATH actuel: $currentPythonPath" -ForegroundColor Gray
            
            # Vérifier si le chemin du projet est déjà dans le PYTHONPATH
            if ($currentPythonPath -match $foundPath) {
                Write-Host "  ✓ Le chemin du projet est déjà dans le PYTHONPATH" -ForegroundColor Green
            } else {
                Write-Host "  → Mise à jour du PYTHONPATH..." -ForegroundColor Yellow
                
                # Mettre à jour le PYTHONPATH
                $newPythonPath = "${foundPath}:/var/lib/dispy"
                $sedPattern = "s|Environment=PYTHONPATH=.*|Environment=PYTHONPATH=${newPythonPath}|"
                $updateCommand = "ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@${node} 'sudo sed -i `"$sedPattern`" /etc/systemd/system/dispy_worker.service && sudo systemctl daemon-reload'"
                
                $result = Invoke-Expression $updateCommand 2>&1
                
                if ($LASTEXITCODE -eq 0) {
                    Write-Host "  ✓ PYTHONPATH mis à jour: $newPythonPath" -ForegroundColor Green
                } else {
                    Write-Host "  ❌ Erreur lors de la mise à jour: $result" -ForegroundColor Red
                    continue
                }
            }
        }
        
        # 3. Redémarrer le service pour appliquer les changements
        Write-Host "  Redémarrage du service dispy_worker..." -ForegroundColor Gray
        $restartCommand = "ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@${node} 'sudo systemctl restart dispy_worker'"
        $result = Invoke-Expression $restartCommand 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✓ Service redémarré" -ForegroundColor Green
        } else {
            Write-Host "  ⚠ Erreur lors du redémarrage: $result" -ForegroundColor Yellow
        }
        
        # 4. Vérifier que le service tourne
        Write-Host "  Vérification du statut du service..." -ForegroundColor Gray
        Start-Sleep -Seconds 2
        $statusCommand = "ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@${node} 'sudo systemctl is-active dispy_worker'"
        $status = Invoke-Expression $statusCommand 2>&1
        
        if ($status.Trim() -eq "active") {
            Write-Host "  ✓ Service actif" -ForegroundColor Green
        } else {
            Write-Host "  ⚠ Service non actif: $status" -ForegroundColor Yellow
        }
        
    } catch {
        Write-Host "  ❌ Erreur lors du traitement de $node : $_" -ForegroundColor Red
    }
}

Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Correction terminée" -ForegroundColor Cyan
Write-Host "`nNote: Les workers doivent être redémarrés pour que les changements prennent effet." -ForegroundColor Yellow
Write-Host "Si le service ne redémarre pas automatiquement, utilise:" -ForegroundColor Gray
Write-Host "  ssh pi@nodeX.lan 'sudo systemctl restart dispy_worker'" -ForegroundColor Gray

