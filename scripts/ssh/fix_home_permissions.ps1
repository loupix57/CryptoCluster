# Script PowerShell pour corriger les permissions du répertoire home
# Usage: .\scripts\ssh\fix_home_permissions.ps1

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Correction des permissions du répertoire home" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Nœuds en échec
$failedNodes = @('node7.lan', 'node12.lan', 'node13.lan', 'node14.lan')

Write-Host "`n🔧 Nœuds à corriger: $($failedNodes.Count)" -ForegroundColor Yellow
Write-Host ($failedNodes -join ', ') -ForegroundColor Gray

Write-Host "`n⚠️  Le problème est que /home/pi a des permissions trop permissives (777)" -ForegroundColor Yellow
Write-Host "   SSH refuse les clés publiques si le répertoire home n'est pas en 755" -ForegroundColor Yellow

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
        # Commande pour corriger les permissions du répertoire home
        Write-Host "📝 Correction des permissions de /home/pi..." -ForegroundColor Yellow
        
        $fixScript = @(
            "sudo chmod 755 /home/pi",
            "sudo chown pi:pi /home/pi",
            "chmod 700 ~/.ssh",
            "chmod 600 ~/.ssh/authorized_keys",
            "ls -ld /home/pi",
            "ls -la ~/.ssh/",
            "echo 'Permissions corrigées'"
        ) -join " && "
        
        $result = ssh pi@${node} $fixScript 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ Permissions corrigées" -ForegroundColor Green
            Write-Host $result -ForegroundColor Gray
            
            # Vérifier que la bonne clé est dans authorized_keys
            Write-Host "🔍 Vérification de la clé..." -ForegroundColor Yellow
            $pubKey = Get-Content $env:USERPROFILE\.ssh\id_rsa.pub
            
            # Remplacer authorized_keys avec la bonne clé
            $replaceScript = "echo '$pubKey' > ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && echo 'Clé remplacée'"
            ssh pi@${node} $replaceScript 2>&1 | Out-Null
            
            # Tester la connexion sans mot de passe
            Write-Host "🧪 Test de connexion sans mot de passe..." -ForegroundColor Yellow
            Start-Sleep -Seconds 2  # Attendre un peu pour que SSH se rafraîchisse
            
            $testResult = ssh -o BatchMode=yes -o ConnectTimeout=5 pi@${node} "echo 'CONNEXION_OK'" 2>&1
            
            if ($LASTEXITCODE -eq 0 -and $testResult -match "CONNEXION_OK") {
                Write-Host "✅ Connexion sans mot de passe réussie !" -ForegroundColor Green
                $successCount++
            } else {
                Write-Host "❌ Connexion sans mot de passe échoue toujours" -ForegroundColor Red
                Write-Host "   Résultat: $testResult" -ForegroundColor Gray
                
                # Vérifier les logs SSH
                Write-Host "`n📋 Vérification des logs SSH..." -ForegroundColor Yellow
                $logResult = ssh pi@${node} "sudo tail -5 /var/log/auth.log | grep ssh" 2>&1
                Write-Host $logResult -ForegroundColor Gray
                
                $failCount++
            }
        } else {
            Write-Host "❌ Erreur lors de la correction: $result" -ForegroundColor Red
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
    Write-Host "`n💡 Les permissions doivent être:" -ForegroundColor Yellow
    Write-Host "   /home/pi : 755 (drwxr-xr-x)" -ForegroundColor Gray
    Write-Host "   ~/.ssh : 700 (drwx------)" -ForegroundColor Gray
    Write-Host "   ~/.ssh/authorized_keys : 600 (-rw-------)" -ForegroundColor Gray
}

if ($successCount -eq $failedNodes.Count) {
    Write-Host "`n🎉 Tous les nœuds sont maintenant configurés !" -ForegroundColor Green
}


