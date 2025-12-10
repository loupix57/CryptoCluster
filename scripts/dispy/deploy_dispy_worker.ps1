# Script PowerShell pour déployer dispy_worker et optionnellement le code du projet sur tous les nœuds
# Usage: 
#   .\scripts\dispy\deploy_dispy_worker.ps1                    # Déploie seulement le worker
#   .\scripts\dispy\deploy_dispy_worker.ps1 -Deploy           # Déploie le worker + le code du projet
#   .\scripts\dispy\deploy_dispy_worker.ps1 -All               # Déploie tout (worker + code + redémarre)

param(
    [switch]$Deploy,      # Déployer aussi le code du projet
    [switch]$All,         # Déployer tout (worker + code + redémarrer workers)
    [switch]$Force        # Pas de confirmation
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Déploiement Dispy Worker sur tous les nœuds" -ForegroundColor Cyan
if ($Deploy -or $All) {
    Write-Host "  + Code du projet (exchanges/, config/, etc.)" -ForegroundColor Yellow
}
if ($All) {
    Write-Host "  + Redémarrage des workers" -ForegroundColor Yellow
}
Write-Host "============================================================" -ForegroundColor Cyan

# Charger les nœuds depuis nodes.yaml
$nodesYaml = Get-Content "inventory\nodes.yaml" -Raw

# Extraire les workers (node6.lan à node14.lan)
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

# Si pas de workers trouvés, utiliser la liste par défaut
if ($workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nNœuds à déployer: $($workers.Count)" -ForegroundColor Yellow
Write-Host ($workers -join ', ') -ForegroundColor Gray

# Vérifier que les fichiers existent (nouveaux chemins)
$workerScript = "scripts\dispy\dispy_worker.py"
$serviceFile = "scripts\dispy\dispy_worker.service"

if (-not (Test-Path $workerScript)) {
    Write-Host "`n❌ Fichier introuvable: $workerScript" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $serviceFile)) {
    Write-Host "`n❌ Fichier introuvable: $serviceFile" -ForegroundColor Red
    exit 1
}

Write-Host "`n✅ Fichiers trouvés:" -ForegroundColor Green
Write-Host "  - $workerScript" -ForegroundColor Gray
Write-Host "  - $serviceFile" -ForegroundColor Gray

# Vérifier le code du projet si --Deploy ou --All
if ($Deploy -or $All) {
    $projectRoot = (Get-Location).Path
    if (-not (Test-Path "$projectRoot\exchanges")) {
        Write-Host "`n❌ Répertoire 'exchanges' introuvable dans $projectRoot" -ForegroundColor Red
        Write-Host "   Assure-toi d'exécuter ce script depuis la racine du projet" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "  - Code du projet: $projectRoot" -ForegroundColor Gray
    Write-Host "    (exchanges/, config/, etc. seront déployés vers /opt/cryptocluster)" -ForegroundColor Gray
}

# Confirmer avant de continuer (sauf si -Force)
if (-not $Force) {
    $action = "déployer le worker"
    if ($Deploy -or $All) {
        $action += " + le code du projet"
    }
    if ($All) {
        $action += " + redémarrer les workers"
    }
    $confirm = Read-Host "`nContinuer le déploiement ($action) sur $($workers.Count) nœuds ? (O/N)"
    if ($confirm -ne "O" -and $confirm -ne "o") {
        Write-Host "Déploiement annulé." -ForegroundColor Yellow
        exit 0
    }
}

# Compteur de succès/échecs
$successCount = 0
$failCount = 0
$failedNodes = @()

# JobCluster démarre un scheduler local sur le client
# Les workers doivent pointer vers l'IP du client
# Obtenir l'IP locale du client (Windows)
try {
    $clientIP = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName())[0].IPAddressToString
    # Essayer de trouver l'IP sur le réseau local (pas 127.0.0.1)
    $localIPs = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName()) | Where-Object { $_.AddressFamily -eq 'InterNetwork' -and $_.IPAddressToString -notlike '127.*' }
    if ($localIPs.Count -gt 0) {
        $clientIP = $localIPs[0].IPAddressToString
    }
} catch {
    # Fallback: utiliser l'IP depuis la config Python
    $clientIP = "192.168.1.238"  # IP par défaut du client
}

Write-Host "`nℹ️  Configuration: Scheduler local sur le client ($clientIP:9700)" -ForegroundColor Cyan
Write-Host "   Les workers pointeront vers $clientIP" -ForegroundColor Gray

# Boucle sur tous les nœuds
foreach ($node in $workers) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Déploiement sur $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    # Résoudre l'IP locale du nœud automatiquement via DNS
    Write-Host "Résolution de l'IP de $node..." -ForegroundColor Yellow
    $nodeIP = $null
    try {
        $nodeIP = [System.Net.Dns]::GetHostAddresses($node)[0].IPAddressToString
        Write-Host "✓ IP trouvée: $nodeIP" -ForegroundColor Green
    } catch {
        Write-Host "⚠️  Impossible de résoudre $node via DNS" -ForegroundColor Yellow
        # Fallback: essayer de calculer depuis le hostname (node13.lan -> 192.168.1.13)
        try {
            $hostname = $node -replace '\.lan$', ''
            if ($hostname -match 'node(\d+)') {
                $nodeNumber = [int]$matches[1]
                $nodeIP = "192.168.1.$nodeNumber"
                Write-Host "⚠️  Utilisation de l'IP calculée: $nodeIP" -ForegroundColor Yellow
            } else {
                throw "Format de hostname non reconnu"
            }
        } catch {
            Write-Host "❌ Impossible de déterminer l'IP pour $node" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
    }
    
    try {
        # 0. Déployer le code du projet si demandé
        if ($Deploy -or $All) {
            $projectRoot = (Get-Location).Path
            $remoteProjectPath = "/opt/cryptocluster"
            
            Write-Host "📦 Déploiement du code du projet vers $remoteProjectPath..." -ForegroundColor Yellow
            
            # Créer le répertoire avec les bonnes permissions (sudo nécessaire pour /opt)
            Write-Host "  🔧 Création du répertoire avec permissions..." -ForegroundColor Yellow
            # Supprimer l'ancien répertoire s'il existe et recréer avec les bonnes permissions
            $createDirCmd = "ssh -o StrictHostKeyChecking=no -o BatchMode=yes pi@${node} `"sudo rm -rf $remoteProjectPath 2>/dev/null; sudo mkdir -p $remoteProjectPath && sudo chown -R pi:pi $remoteProjectPath && sudo chmod -R u+rwX,go+rX $remoteProjectPath`""
            $createResult = Invoke-Expression $createDirCmd 2>&1
            if ($LASTEXITCODE -ne 0) {
                Write-Host "❌ Échec création répertoire: $createResult" -ForegroundColor Red
                $failCount++
                $failedNodes += $node
                continue
            }
            
            # Vérifier que les permissions sont correctes
            $checkPermsCmd = "ssh -o StrictHostKeyChecking=no -o BatchMode=yes pi@${node} `"test -w $remoteProjectPath && echo 'OK' || echo 'FAIL'`""
            $checkResult = Invoke-Expression $checkPermsCmd 2>&1
            if ($checkResult -notmatch 'OK') {
                Write-Host "⚠️  Permissions incorrectes, tentative de correction..." -ForegroundColor Yellow
                $fixPermsCmd = "ssh -o StrictHostKeyChecking=no -o BatchMode=yes pi@${node} `"sudo chown -R pi:pi $remoteProjectPath && sudo chmod -R u+rwX,go+rX $remoteProjectPath`""
                $fixResult = Invoke-Expression $fixPermsCmd 2>&1
            }
            Write-Host "  ✅ Répertoire créé avec permissions" -ForegroundColor Green
            
            # Copier le code avec scp récursif vers un répertoire temporaire accessible à pi
            Write-Host "  📤 Copie du code (scp récursif)..." -ForegroundColor Yellow
            
            # Utiliser un répertoire temporaire dans /home/pi pour éviter les problèmes de permissions
            $tempRemotePath = "/home/pi/cryptocluster_temp"
            
            # Créer le répertoire temporaire
            $createTempCmd = "ssh -o StrictHostKeyChecking=no -o BatchMode=yes pi@${node} `"rm -rf $tempRemotePath && mkdir -p $tempRemotePath`""
            $createTempResult = Invoke-Expression $createTempCmd 2>&1
            
            # Copier seulement les répertoires essentiels pour les workers Dispy
            $dirsToCopy = @('exchanges', 'config')
            $copiedCount = 0
            $failedDirs = @()
            
            foreach ($dir in $dirsToCopy) {
                $localDir = Join-Path $projectRoot $dir
                if (Test-Path $localDir) {
                    Write-Host "    📁 Copie de ${dir}..." -ForegroundColor Gray
                    $scpDir = "scp -r -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=30 `"$localDir`" pi@${node}:$tempRemotePath/ 2>&1"
                    $scpResult = Invoke-Expression $scpDir 2>&1
                    if ($LASTEXITCODE -eq 0) {
                        $copiedCount++
                    } else {
                        Write-Host "    ⚠️  Échec copie ${dir}: $scpResult" -ForegroundColor Yellow
                        $failedDirs += $dir
                    }
                }
            }
            
            # Copier aussi les fichiers racine importants
            $rootFiles = @('requirements.txt', 'requirements-workers.txt', 'requirements-workers-ai.txt', 'pytest.ini')
            foreach ($file in $rootFiles) {
                $localFile = Join-Path $projectRoot $file
                if (Test-Path $localFile) {
                    $scpFile = "scp -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=30 `"$localFile`" pi@${node}:$tempRemotePath/ 2>&1"
                    $scpResult = Invoke-Expression $scpFile 2>&1
                    if ($LASTEXITCODE -ne 0) {
                        Write-Host "    ⚠️  Échec copie ${file}: $scpResult" -ForegroundColor Yellow
                    }
                }
            }
            
            # Vérifier qu'au moins les répertoires essentiels ont été copiés
            if ($copiedCount -eq 0) {
                Write-Host "❌ Aucun répertoire copié avec succès" -ForegroundColor Red
                $failCount++
                $failedNodes += $node
                continue
            }
            
            if ($failedDirs.Count -gt 0) {
                Write-Host "  ⚠️  Répertoires non copiés: $($failedDirs -join ', ')" -ForegroundColor Yellow
            }
            
            Write-Host "  ✅ $copiedCount/$($dirsToCopy.Count) répertoires copiés vers répertoire temporaire" -ForegroundColor Green
            
            # Déplacer le répertoire temporaire vers /opt/cryptocluster avec sudo
            Write-Host "  🔄 Déplacement vers $remoteProjectPath..." -ForegroundColor Yellow
            $moveCmd = "ssh -o StrictHostKeyChecking=no -o BatchMode=yes pi@${node} `"sudo rm -rf $remoteProjectPath && sudo mv $tempRemotePath $remoteProjectPath && sudo chown -R pi:pi $remoteProjectPath && sudo chmod -R u+rwX,go+rX $remoteProjectPath`""
            $moveResult = Invoke-Expression $moveCmd 2>&1
            if ($LASTEXITCODE -ne 0) {
                Write-Host "❌ Échec déplacement vers ${remoteProjectPath}: $moveResult" -ForegroundColor Red
                $failCount++
                $failedNodes += $node
                continue
            }
            Write-Host "  ✅ Code déployé dans $remoteProjectPath" -ForegroundColor Green
            
            Write-Host "✅ Code du projet déployé" -ForegroundColor Green
        }
        
        # 1. Modifier le script worker pour utiliser /tmp/dispy_worker.log
        Write-Host "📝 Configuration des logs vers /tmp/dispy_worker.log..." -ForegroundColor Yellow
        $workerContent = Get-Content $workerScript -Raw
        
        # Remplacer la section LOG_DIR/LOG_FILE pour utiliser /tmp directement
        $workerContent = $workerContent -replace "LOG_DIR\s*=\s*None", "LOG_DIR = '/tmp'"
        $workerContent = $workerContent -replace "LOG_FILE\s*=\s*None", "LOG_FILE = '/tmp/dispy_worker.log'"
        $workerContent = $workerContent -replace "LOG_FILE\s*=\s*os\.path\.join\(LOG_DIR,\s*['\""]dispy_worker\.log['\""]\)", "LOG_FILE = '/tmp/dispy_worker.log'"
        
        # Créer un fichier temporaire avec le contenu modifié
        $tempWorkerFile = [System.IO.Path]::GetTempFileName()
        Set-Content -Path $tempWorkerFile -Value $workerContent -NoNewline
        
        # 2. Copier le script worker modifié
        Write-Host "📤 Copie de dispy_worker.py..." -ForegroundColor Yellow
        $scpWorker = "scp $tempWorkerFile pi@${node}:/tmp/dispy_worker.py"
        $result = Invoke-Expression $scpWorker 2>&1
        
        # Nettoyer le fichier temporaire
        Remove-Item $tempWorkerFile -Force
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "❌ Échec de la copie du script: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        Write-Host "✅ Script copié avec succès" -ForegroundColor Green
        
        # 2. Créer un fichier de service temporaire avec l'IP correcte pour ce nœud
        Write-Host "📝 Configuration du service avec IP locale: $nodeIP..." -ForegroundColor Yellow
        $tempServiceFile = [System.IO.Path]::GetTempFileName()
        
        # Lire le fichier de service et remplacer les IPs
        # DISPY_SCHEDULER_IP doit pointer vers l'IP du client (scheduler local)
        $serviceContent = Get-Content $serviceFile -Raw
        $serviceContent = $serviceContent -replace 'Environment=DISPY_LOCAL_IP=.*', "Environment=DISPY_LOCAL_IP=$nodeIP"
        $serviceContent = $serviceContent -replace 'Environment=DISPY_SCHEDULER_IP=.*', "Environment=DISPY_SCHEDULER_IP=$clientIP"
        
        # Écrire le fichier temporaire
        Set-Content -Path $tempServiceFile -Value $serviceContent
        
        # 3. Copier le fichier de service modifié
        Write-Host "📤 Copie de dispy_worker.service (avec IP $nodeIP)..." -ForegroundColor Yellow
        $scpService = "scp $tempServiceFile pi@${node}:/tmp/dispy_worker.service"
        $result = Invoke-Expression $scpService 2>&1
        
        # Nettoyer le fichier temporaire
        Remove-Item $tempServiceFile -Force
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "❌ Échec de la copie du service: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        Write-Host "✅ Service copié avec succès (IP: $nodeIP)" -ForegroundColor Green
        
        # 4. Installer sur le nœud
        Write-Host "📦 Installation sur le nœud..." -ForegroundColor Yellow
        
        $installCommands = @(
            "sudo mv /tmp/dispy_worker.py /opt/dispy_worker.py",
            "sudo chmod +x /opt/dispy_worker.py",
            "sudo mv /tmp/dispy_worker.service /etc/systemd/system/dispy_worker.service",
            "sudo systemctl daemon-reload",
            "sudo systemctl restart dispy_worker"
        )
        
        $installScript = $installCommands -join " && "
        $sshCommand = "ssh pi@${node} `"$installScript`""
        
        $result = Invoke-Expression $sshCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "❌ Échec de l'installation: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
            continue
        }
        
        Write-Host "✅ Installation terminée avec succès" -ForegroundColor Green
        $successCount++
        
        # 5. Redémarrer le service (toujours, surtout si code déployé)
        Write-Host "🔄 Redémarrage du service..." -ForegroundColor Yellow
        $restartCommand = "ssh -o StrictHostKeyChecking=no -o BatchMode=yes pi@${node} `"sudo systemctl restart dispy_worker`""
        $result = Invoke-Expression $restartCommand 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ Service redémarré" -ForegroundColor Green
        } else {
            Write-Host "⚠️  Service non démarré (peut être normal si première installation)" -ForegroundColor Yellow
        }
        
        # 6. Vérifier le statut
        Write-Host "📊 Vérification du statut..." -ForegroundColor Yellow
        $statusCommand = "ssh pi@${node} `"sudo systemctl status dispy_worker --no-pager -l | head -n 10`""
        $status = Invoke-Expression $statusCommand 2>&1
        Write-Host $status -ForegroundColor Gray
        
    } catch {
        Write-Host "❌ Erreur lors du déploiement sur $node : $_" -ForegroundColor Red
        $failCount++
        $failedNodes += $node
    }
}

# Résumé
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Résumé du déploiement" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "✅ Succès: $successCount/$($workers.Count)" -ForegroundColor Green
if ($failCount -gt 0) {
    Write-Host "❌ Échecs: $failCount" -ForegroundColor Red
    Write-Host "Nœuds en échec: $($failedNodes -join ', ')" -ForegroundColor Red
}

Write-Host "`n💡 Pour voir les logs sur un nœud:" -ForegroundColor Yellow
Write-Host "   ssh pi@node8.lan 'tail -f /tmp/dispy_worker.log'" -ForegroundColor Gray


