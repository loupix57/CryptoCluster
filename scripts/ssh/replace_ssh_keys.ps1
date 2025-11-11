# Script PowerShell pour remplacer complètement authorized_keys avec la bonne clé
# Usage: .\scripts\ssh\replace_ssh_keys.ps1

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Remplacement des clés SSH dans authorized_keys" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Nœuds en échec
$failedNodes = @('node7.lan', 'node12.lan', 'node13.lan', 'node14.lan')

# Lire la clé publique Windows
$pubKey = Get-Content $env:USERPROFILE\.ssh\id_rsa.pub -ErrorAction Stop

Write-Host "`n🔑 Clé publique Windows:" -ForegroundColor Yellow
Write-Host $pubKey -ForegroundColor Gray

Write-Host "`n🔧 Nœuds à corriger: $($failedNodes.Count)" -ForegroundColor Yellow
Write-Host ($failedNodes -join ', ') -ForegroundColor Gray

$confirm = Read-Host "`nContinuer ? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o") {
    exit 0
}

$successCount = 0
$failCount = 0

foreach ($node in $failedNodes) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Correction de $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        # Remplacer complètement authorized_keys avec la bonne clé
        Write-Host "📝 Remplacement de authorized_keys..." -ForegroundColor Yellow
        
        # Sauvegarder l'ancien fichier et créer le nouveau avec uniquement la bonne clé
        # IMPORTANT: Corriger aussi les permissions du répertoire home
        $replaceScript = @(
            "sudo chmod 755 /home/pi",
            "sudo chown pi:pi /home/pi",
            "cp ~/.ssh/authorized_keys ~/.ssh/authorized_keys.backup.`$(date +%s) 2>/dev/null || true",
            "echo '$pubKey' > ~/.ssh/authorized_keys",
            "chmod 700 ~/.ssh",
            "chmod 600 ~/.ssh/authorized_keys",
            "chown `$USER:`$USER ~/.ssh/authorized_keys 2>/dev/null || true",
            "echo 'authorized_keys remplacé'"
        ) -join " && "
        
        $result = ssh pi@${node} $replaceScript 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ authorized_keys remplacé" -ForegroundColor Green
            
            # Vérifier le contenu
            Write-Host "🔍 Vérification..." -ForegroundColor Yellow
            $checkResult = ssh pi@${node} "cat ~/.ssh/authorized_keys" 2>&1
            
            if ($checkResult -match [regex]::Escape($pubKey.Split(' ')[0])) {
                Write-Host "✅ Clé correcte trouvée dans authorized_keys" -ForegroundColor Green
                Write-Host "   Contenu: $($checkResult.Substring(0, [Math]::Min(80, $checkResult.Length)))..." -ForegroundColor Gray
                
                # Tester la connexion sans mot de passe
                Write-Host "🧪 Test de connexion sans mot de passe..." -ForegroundColor Yellow
                $testResult = ssh -o BatchMode=yes -o ConnectTimeout=5 pi@${node} "echo 'CONNEXION_OK'" 2>&1
                
                if ($LASTEXITCODE -eq 0 -and $testResult -match "CONNEXION_OK") {
                    Write-Host "✅ Connexion sans mot de passe réussie !" -ForegroundColor Green
                    $successCount++
                } else {
                    Write-Host "❌ Connexion sans mot de passe échoue toujours" -ForegroundColor Red
                    Write-Host "   Résultat: $testResult" -ForegroundColor Gray
                    Write-Host "`n💡 Vérifie les logs SSH sur le serveur:" -ForegroundColor Yellow
                    Write-Host "   ssh pi@${node} 'sudo tail -20 /var/log/auth.log | grep ssh'" -ForegroundColor Gray
                    $failCount++
                }
            } else {
                Write-Host "❌ La clé n'a pas été correctement ajoutée" -ForegroundColor Red
                Write-Host "   Résultat: $checkResult" -ForegroundColor Gray
                $failCount++
            }
        } else {
            Write-Host "❌ Erreur lors du remplacement: $result" -ForegroundColor Red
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
Write-Host "✅ Corrigés: $successCount/$($failedNodes.Count)" -ForegroundColor Green
if ($failCount -gt 0) {
    Write-Host "❌ Toujours en échec: $failCount" -ForegroundColor Red
}

if ($successCount -eq $failedNodes.Count) {
    Write-Host "`n🎉 Tous les nœuds sont maintenant configurés !" -ForegroundColor Green
    Write-Host "   Tu peux maintenant lancer le déploiement sans mot de passe." -ForegroundColor Green
}


