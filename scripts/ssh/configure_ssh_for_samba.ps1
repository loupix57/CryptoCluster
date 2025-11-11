# Script PowerShell pour configurer SSH pour accepter les clés même avec /home/pi en 777
# Usage: .\scripts\ssh\configure_ssh_for_samba.ps1

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Configuration SSH pour fonctionner avec Samba (777)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

Write-Host "`n⚠️  Note: Désactiver StrictModes réduit la sécurité SSH" -ForegroundColor Yellow
Write-Host "   Mais c'est nécessaire si tu veux garder /home/pi en 777 pour Samba" -ForegroundColor Yellow

$confirm = Read-Host "`nContinuer ? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o") {
    exit 0
}

$failedNodes = @('node7.lan', 'node12.lan', 'node13.lan', 'node14.lan')

Write-Host "`n🔧 Nœuds à configurer: $($failedNodes.Count)" -ForegroundColor Yellow

$successCount = 0
$failCount = 0

foreach ($node in $failedNodes) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Configuration de $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        Write-Host "📝 Configuration de SSH..." -ForegroundColor Yellow
        
        # Vérifier si StrictModes est déjà configuré
        $checkScript = "grep -q '^StrictModes' /etc/ssh/sshd_config && echo 'CONFIGURÉ' || echo 'NON_CONFIGURÉ'"
        $checkResult = ssh pi@${node} "sudo $checkScript" 2>&1
        
        if ($checkResult -match "CONFIGURÉ") {
            Write-Host "⚠️  StrictModes déjà configuré, modification..." -ForegroundColor Yellow
            $configScript = "sudo sed -i 's/^StrictModes.*/StrictModes no/' /etc/ssh/sshd_config && echo 'StrictModes modifié'"
        } else {
            Write-Host "➕ Ajout de StrictModes no..." -ForegroundColor Yellow
            $configScript = "echo 'StrictModes no' | sudo tee -a /etc/ssh/sshd_config > /dev/null && echo 'StrictModes ajouté'"
        }
        
        $result = ssh pi@${node} $configScript 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ Configuration SSH modifiée" -ForegroundColor Green
            
            # Vérifier la configuration
            Write-Host "🔍 Vérification..." -ForegroundColor Yellow
            $verifyResult = ssh pi@${node} "sudo grep '^StrictModes' /etc/ssh/sshd_config" 2>&1
            Write-Host "   $verifyResult" -ForegroundColor Gray
            
            # Recharger SSH
            Write-Host "🔄 Rechargement de SSH..." -ForegroundColor Yellow
            $reloadResult = ssh pi@${node} "sudo systemctl reload sshd" 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "✅ SSH rechargé" -ForegroundColor Green
                
                # Attendre un peu pour que SSH se stabilise
                Start-Sleep -Seconds 2
                
                # Vérifier que la bonne clé est dans authorized_keys
                Write-Host "🔍 Vérification de la clé..." -ForegroundColor Yellow
                $pubKey = Get-Content $env:USERPROFILE\.ssh\id_rsa.pub
                
                $replaceScript = "echo '$pubKey' > ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && echo 'Clé configurée'"
                ssh pi@${node} $replaceScript 2>&1 | Out-Null
                
                # Tester la connexion sans mot de passe
                Write-Host "🧪 Test de connexion sans mot de passe..." -ForegroundColor Yellow
                $testResult = ssh -o BatchMode=yes -o ConnectTimeout=5 pi@${node} "echo 'CONNEXION_OK'" 2>&1
                
                if ($LASTEXITCODE -eq 0 -and $testResult -match "CONNEXION_OK") {
                    Write-Host "✅ Connexion sans mot de passe réussie !" -ForegroundColor Green
                    $successCount++
                } else {
                    Write-Host "❌ Connexion sans mot de passe échoue toujours" -ForegroundColor Red
                    Write-Host "   Résultat: $testResult" -ForegroundColor Gray
                    $failCount++
                }
            } else {
                Write-Host "❌ Erreur lors du rechargement: $reloadResult" -ForegroundColor Red
                $failCount++
            }
        } else {
            Write-Host "❌ Erreur lors de la configuration: $result" -ForegroundColor Red
            $failCount++
        }
        
    } catch {
        Write-Host "❌ Erreur lors du traitement de $node : $_" -ForegroundColor Red
        $failCount++
    }
}

# Résumé
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Résumé" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "✅ Configurés: $successCount/$($failedNodes.Count)" -ForegroundColor Green
if ($failCount -gt 0) {
    Write-Host "❌ Échecs: $failCount" -ForegroundColor Red
}

if ($successCount -eq $failedNodes.Count) {
    Write-Host "`n🎉 Tous les nœuds sont maintenant configurés !" -ForegroundColor Green
    Write-Host "   Tu peux garder /home/pi en 777 pour Samba" -ForegroundColor Green
}

Write-Host "`n💡 Alternative: Utiliser des ACLs pour Samba au lieu de 777" -ForegroundColor Yellow
Write-Host "   sudo setfacl -R -m u:sambauser:rwx /home/pi" -ForegroundColor Gray
Write-Host "   sudo setfacl -R -d -m u:sambauser:rwx /home/pi" -ForegroundColor Gray


