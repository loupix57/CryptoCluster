# Script PowerShell pour déployer dispy_scheduler sur le master
# Usage: .\scripts\dispy\deploy_dispy_scheduler.ps1 [--master node9.lan]

param(
    [string]$MasterHost = $null  # Si null, sera lu depuis nodes.yaml
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Déploiement Dispy Scheduler sur le master" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Charger le master depuis nodes.yaml
$nodesFile = Join-Path $PSScriptRoot "..\..\inventory\nodes.yaml"

if (Test-Path $nodesFile) {
    Write-Host "📋 Lecture de la configuration depuis nodes.yaml..." -ForegroundColor Cyan
    
    # Lire le master
    if ([string]::IsNullOrWhiteSpace($MasterHost)) {
        foreach ($line in (Get-Content $nodesFile)) {
            if ($line -match "master:\s*(.+)") {
                $MasterHost = $matches[1].Trim()
                break
            }
        }
    }
} else {
    Write-Host "⚠️  Fichier nodes.yaml introuvable, utilisation de la valeur par défaut" -ForegroundColor Yellow
    if ([string]::IsNullOrWhiteSpace($MasterHost)) {
        $MasterHost = "node9.lan"
    }
}

if ([string]::IsNullOrWhiteSpace($MasterHost)) {
    Write-Host "❌ Impossible de déterminer le master" -ForegroundColor Red
    exit 1
}

Write-Host "`nMaster: $MasterHost" -ForegroundColor Yellow

# Résoudre l'IP du master
try {
    $masterIP = [System.Net.Dns]::GetHostAddresses($MasterHost)[0].IPAddressToString
    Write-Host "IP du master: $masterIP" -ForegroundColor Green
} catch {
    Write-Host "❌ ERREUR: Impossible de résoudre $MasterHost" -ForegroundColor Red
    exit 1
}

# Vérifier que le fichier existe
$serviceFile = "scripts\dispy\dispy_scheduler.service"

if (-not (Test-Path $serviceFile)) {
    Write-Host "`n❌ Fichier introuvable: $serviceFile" -ForegroundColor Red
    exit 1
}

Write-Host "`n✅ Fichier trouvé:" -ForegroundColor Green
Write-Host "  - $serviceFile" -ForegroundColor Gray

# Confirmer avant de continuer
$confirm = Read-Host "`nContinuer le déploiement sur $MasterHost ? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o" -and $confirm -ne "Y" -and $confirm -ne "y") {
    Write-Host "Déploiement annulé" -ForegroundColor Yellow
    exit 0
}

Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Déploiement sur $MasterHost" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host ""

# Vérifier la connexion SSH
Write-Host "🔌 Vérification de la connexion SSH..." -ForegroundColor Yellow
$sshTest = ssh -o ConnectTimeout=5 -o BatchMode=yes "pi@$MasterHost" "echo OK" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Impossible de se connecter à $MasterHost via SSH" -ForegroundColor Red
    Write-Host "   Vérifie que:" -ForegroundColor Yellow
    Write-Host "   - Le nœud est accessible" -ForegroundColor Gray
    Write-Host "   - La clé SSH est configurée" -ForegroundColor Gray
    Write-Host "   - L'utilisateur 'pi' existe" -ForegroundColor Gray
    exit 1
}
Write-Host "✅ Connexion SSH OK" -ForegroundColor Green

try {
    # 1. Créer un fichier de service temporaire avec l'IP correcte pour le master
    Write-Host "📝 Configuration du service avec IP locale: $masterIP..." -ForegroundColor Yellow
    $tempServiceFile = [System.IO.Path]::GetTempFileName()
    
    # Lire le fichier de service et remplacer l'IP
    $serviceContent = Get-Content $serviceFile -Raw
    $serviceContent = $serviceContent -replace 'Environment=DISPY_LOCAL_IP=.*', "Environment=DISPY_LOCAL_IP=$masterIP"
    
    # Écrire le fichier temporaire
    Set-Content -Path $tempServiceFile -Value $serviceContent
    
    # 2. Copier le fichier de service modifié
    Write-Host "📤 Copie de dispy_scheduler.service (avec IP $masterIP)..." -ForegroundColor Yellow
    $scpService = "scp $tempServiceFile pi@${MasterHost}:/tmp/dispy_scheduler.service"
    $result = Invoke-Expression $scpService 2>&1
    
    # Nettoyer le fichier temporaire
    Remove-Item $tempServiceFile -Force
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Échec de la copie du service: $result" -ForegroundColor Red
        exit 1
    }
    Write-Host "✅ Service copié avec succès (IP: $masterIP)" -ForegroundColor Green
    
    # 3. Installer sur le master
    Write-Host "📦 Installation sur le master..." -ForegroundColor Yellow
    
    $installCommands = @(
        "sudo mv /tmp/dispy_scheduler.service /etc/systemd/system/dispy_scheduler.service",
        "sudo systemctl daemon-reload",
        "sudo systemctl enable dispy_scheduler.service"
    )
    
    $installScript = $installCommands -join " && "
    $sshCommand = "ssh pi@${MasterHost} `"$installScript`""
    
    $result = Invoke-Expression $sshCommand 2>&1
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Erreur lors de l'installation: $result" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✅ Installation terminée avec succès" -ForegroundColor Green
    
    # 4. Redémarrer le service
    Write-Host "🔄 Redémarrage du service..." -ForegroundColor Yellow
    $restartCommand = "ssh pi@${MasterHost} `"sudo systemctl restart dispy_scheduler 2>&1 || echo 'Service non démarré (normal si première installation)'`""
    $result = Invoke-Expression $restartCommand 2>&1
    
    # Attendre un peu pour que le service démarre
    Start-Sleep -Seconds 3
    
    # 5. Vérifier le statut
    Write-Host "📊 Vérification du statut..." -ForegroundColor Yellow
    $statusCommand = "ssh pi@${MasterHost} `"sudo systemctl status dispy_scheduler --no-pager -l | head -n 15`""
    $status = Invoke-Expression $statusCommand 2>&1
    Write-Host $status -ForegroundColor Gray
    
    # 6. Vérifier que le scheduler écoute sur le port
    Write-Host "`n🔍 Vérification que le scheduler écoute sur le port 9700..." -ForegroundColor Yellow
    $portCheck = "ssh pi@${MasterHost} `"sudo netstat -tlnp | grep 9700 || sudo ss -tlnp | grep 9700`""
    $portResult = Invoke-Expression $portCheck 2>&1
    if ($portResult) {
        Write-Host "✅ Scheduler écoute sur le port 9700" -ForegroundColor Green
        Write-Host $portResult -ForegroundColor Gray
    } else {
        Write-Host "⚠️  Le scheduler ne semble pas écouter sur le port 9700" -ForegroundColor Yellow
        Write-Host "   Vérifie les logs: ssh pi@${MasterHost} 'sudo journalctl -u dispy_scheduler -n 50'" -ForegroundColor Gray
    }
    
} catch {
    Write-Host "❌ Erreur lors du déploiement sur $MasterHost : $_" -ForegroundColor Red
    exit 1
}

# Résumé
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Déploiement terminé" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "✅ Scheduler déployé sur $MasterHost ($masterIP)" -ForegroundColor Green

Write-Host "`n💡 Commandes utiles:" -ForegroundColor Yellow
Write-Host "   Voir les logs: ssh pi@${MasterHost} 'sudo journalctl -u dispy_scheduler -f'" -ForegroundColor Gray
Write-Host "   Statut: ssh pi@${MasterHost} 'sudo systemctl status dispy_scheduler'" -ForegroundColor Gray
Write-Host "   Redémarrer: ssh pi@${MasterHost} 'sudo systemctl restart dispy_scheduler'" -ForegroundColor Gray
Write-Host "   Arrêter: ssh pi@${MasterHost} 'sudo systemctl stop dispy_scheduler'" -ForegroundColor Gray
Write-Host ""

