# Script PowerShell pour corriger les permissions SSH sur les nœuds en échec
# Usage: .\scripts\ssh\fix_ssh_permissions.ps1

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Correction des permissions SSH" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Nœuds en échec (ou tous les nœuds pour vérifier)
$failedNodes = @('node7.lan', 'node12.lan', 'node13.lan', 'node14.lan')

# Ou tous les nœuds si tu veux tout vérifier
$allNodes = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
              'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')

Write-Host "`n🔧 Nœuds à corriger: $($failedNodes.Count)" -ForegroundColor Yellow
Write-Host ($failedNodes -join ', ') -ForegroundColor Gray

$confirm = Read-Host "`nContinuer ? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o") {
    exit 0
}

$successCount = 0
$stillFailCount = 0
$stillFailedNodes = @()

foreach ($node in $failedNodes) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Correction de $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        # Commande pour corriger les permissions
        $fixCommands = @(
            "mkdir -p ~/.ssh",
            "chmod 700 ~/.ssh",
            "chmod 600 ~/.ssh/authorized_keys 2>/dev/null || echo 'authorized_keys pas encore créé'",
            "chown -R `$USER:`$USER ~/.ssh 2>/dev/null || true",
            "ls -la ~/.ssh/",
            "echo 'Permissions corrigées'"
        )
        
        $fixScript = $fixCommands -join " && "
        Write-Host "📝 Correction des permissions..." -ForegroundColor Yellow
        
        $result = ssh pi@${node} $fixScript 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ Permissions corrigées" -ForegroundColor Green
            Write-Host $result -ForegroundColor Gray
            
            # Vérifier que la clé publique est bien dans authorized_keys
            Write-Host "🔍 Vérification de authorized_keys..." -ForegroundColor Yellow
            $pubKey = Get-Content $env:USERPROFILE\.ssh\id_rsa.pub
            
            # Vérifier si la clé est présente (comparer la partie avant le commentaire)
            $pubKeyBase = ($pubKey -split ' ')[0..1] -join ' '
            $checkScript = "grep -q '${pubKeyBase}' ~/.ssh/authorized_keys 2>/dev/null && echo 'CLÉ_TROUVÉE' || echo 'CLÉ_MANQUANTE'"
            $checkResult = ssh pi@${node} $checkScript 2>&1
            
            if ($checkResult -match "CLÉ_TROUVÉE") {
                Write-Host "✅ Clé publique trouvée dans authorized_keys" -ForegroundColor Green
            } else {
                Write-Host "⚠️  Clé publique manquante, ajout..." -ForegroundColor Yellow
                # Supprimer les anciennes clés et ajouter la nouvelle
                $addScript = "grep -v 'loicdaniel@DESKTOP' ~/.ssh/authorized_keys > ~/.ssh/authorized_keys.tmp 2>/dev/null || true; grep -v '`$USER@' ~/.ssh/authorized_keys.tmp > ~/.ssh/authorized_keys.tmp2 2>/dev/null || cat ~/.ssh/authorized_keys.tmp > ~/.ssh/authorized_keys.tmp2; echo '$pubKey' >> ~/.ssh/authorized_keys.tmp2; mv ~/.ssh/authorized_keys.tmp2 ~/.ssh/authorized_keys; chmod 600 ~/.ssh/authorized_keys; echo 'Clé ajoutée'"
                ssh pi@${node} $addScript 2>&1 | Out-Null
            }
            
            # Tester la connexion sans mot de passe
            Write-Host "🧪 Test de connexion sans mot de passe..." -ForegroundColor Yellow
            $testResult = ssh -o BatchMode=yes -o ConnectTimeout=5 pi@${node} "echo 'CONNEXION_OK'" 2>&1
            
            if ($LASTEXITCODE -eq 0 -and $testResult -match "CONNEXION_OK") {
                Write-Host "✅ Connexion sans mot de passe réussie !" -ForegroundColor Green
                $successCount++
            } else {
                Write-Host "❌ Connexion sans mot de passe échoue toujours" -ForegroundColor Red
                Write-Host "   Résultat: $testResult" -ForegroundColor Gray
                
                # Afficher les permissions actuelles
                Write-Host "`n📋 Permissions actuelles:" -ForegroundColor Yellow
                ssh pi@${node} "ls -la ~/.ssh/ && echo '---' && cat ~/.ssh/authorized_keys | head -1"
                
                $stillFailCount++
                $stillFailedNodes += $node
            }
            
        } else {
            Write-Host "❌ Erreur lors de la correction: $result" -ForegroundColor Red
            $stillFailCount++
            $stillFailedNodes += $node
        }
        
    } catch {
        Write-Host "❌ Erreur lors du traitement de $node : $_" -ForegroundColor Red
        $stillFailCount++
        $stillFailedNodes += $node
    }
}

# Résumé
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Résumé de la correction" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "✅ Corrigés: $successCount/$($failedNodes.Count)" -ForegroundColor Green
if ($stillFailCount -gt 0) {
    Write-Host "❌ Toujours en échec: $stillFailCount" -ForegroundColor Red
    Write-Host "Nœuds: $($stillFailedNodes -join ', ')" -ForegroundColor Red
    Write-Host "`n💡 Pour vérifier manuellement:" -ForegroundColor Yellow
    Write-Host "   ssh pi@node7.lan" -ForegroundColor Gray
    Write-Host "   ls -la ~/.ssh/" -ForegroundColor Gray
    Write-Host "   cat ~/.ssh/authorized_keys" -ForegroundColor Gray
    Write-Host "   # Les permissions doivent être:" -ForegroundColor Gray
    Write-Host "   # ~/.ssh : 700 (drwx------)" -ForegroundColor Gray
    Write-Host "   # ~/.ssh/authorized_keys : 600 (-rw-------)" -ForegroundColor Gray
}


