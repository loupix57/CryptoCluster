# Script PowerShell pour optimiser Redis sur node6
# Applique la configuration optimisée pour améliorer les performances

param(
    [string]$Node = "node6.lan",
    [string]$User = "pi"
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Optimisation Redis sur $Node" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Chemin du fichier de configuration optimisé
$ConfigFile = Join-Path $PSScriptRoot "redis_optimized.conf"
$RemoteConfigPath = "/etc/redis/redis.conf"
$BackupPath = "/etc/redis/redis.conf.backup.$(Get-Date -Format 'yyyyMMdd_HHmmss')"

if (-not (Test-Path $ConfigFile)) {
    Write-Host "❌ Fichier de configuration non trouvé: $ConfigFile" -ForegroundColor Red
    exit 1
}

Write-Host "📋 Fichier de configuration: $ConfigFile" -ForegroundColor Green

# Étape 1: Sauvegarder la configuration actuelle
Write-Host "`n📦 Sauvegarde de la configuration actuelle..." -ForegroundColor Yellow
$backupCmd = "sudo cp $RemoteConfigPath $BackupPath"
$backupResult = ssh "${User}@${Node}" $backupCmd

if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  Impossible de sauvegarder la config (peut-être que le fichier n'existe pas encore)" -ForegroundColor Yellow
} else {
    Write-Host "✓ Configuration sauvegardée: $BackupPath" -ForegroundColor Green
}

# Étape 2: Copier la nouvelle configuration
Write-Host "`n📤 Copie de la nouvelle configuration..." -ForegroundColor Yellow
$scpResult = scp $ConfigFile "${User}@${Node}:~/redis_optimized.conf"

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Erreur lors de la copie du fichier" -ForegroundColor Red
    exit 1
}

Write-Host "✓ Fichier copié sur $Node" -ForegroundColor Green

# Étape 3: Installer la nouvelle configuration
Write-Host "`n🔧 Installation de la nouvelle configuration..." -ForegroundColor Yellow
$installCmd = @"
sudo cp ~/redis_optimized.conf $RemoteConfigPath
sudo chown redis:redis $RemoteConfigPath
sudo chmod 644 $RemoteConfigPath
"@

$installResult = ssh "${User}@${Node}" $installCmd

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Erreur lors de l'installation de la configuration" -ForegroundColor Red
    exit 1
}

Write-Host "✓ Configuration installée" -ForegroundColor Green

# Étape 4: Vérifier la configuration
Write-Host "`n🔍 Vérification de la configuration..." -ForegroundColor Yellow
$checkCmd = "sudo redis-server --test-memory 1"
$checkResult = ssh "${User}@${Node}" $checkCmd

# Étape 5: Redémarrer Redis
Write-Host "`n🔄 Redémarrage de Redis..." -ForegroundColor Yellow
$restartCmd = "sudo systemctl restart redis-server"
$restartResult = ssh "${User}@${Node}" $restartCmd

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Erreur lors du redémarrage de Redis" -ForegroundColor Red
    Write-Host "💡 Vérifie les logs: sudo journalctl -u redis-server -n 50" -ForegroundColor Yellow
    exit 1
}

# Attendre un peu que Redis démarre
Start-Sleep -Seconds 2

# Étape 6: Vérifier que Redis fonctionne
Write-Host "`n✅ Vérification que Redis fonctionne..." -ForegroundColor Yellow
$testCmd = "redis-cli ping"
$testResult = ssh "${User}@${Node}" $testCmd

if ($testResult -eq "PONG") {
    Write-Host "✓ Redis fonctionne correctement!" -ForegroundColor Green
} else {
    Write-Host "⚠️  Redis ne répond pas correctement" -ForegroundColor Yellow
    Write-Host "💡 Vérifie les logs: sudo journalctl -u redis-server -n 50" -ForegroundColor Yellow
}

# Étape 7: Afficher les paramètres importants
Write-Host "`n📊 Configuration actuelle:" -ForegroundColor Cyan
$infoCmd = @"
redis-cli CONFIG GET maxmemory
redis-cli CONFIG GET maxclients
redis-cli CONFIG GET timeout
redis-cli CONFIG GET tcp-keepalive
redis-cli INFO stats | grep -E 'total_connections_received|total_commands_processed'
"@

ssh "${User}@${Node}" $infoCmd

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "✅ Optimisation terminée!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`n💡 Pour restaurer l'ancienne config:" -ForegroundColor Yellow
Write-Host "   ssh ${User}@${Node} 'sudo cp $BackupPath $RemoteConfigPath && sudo systemctl restart redis-server'" -ForegroundColor Gray

