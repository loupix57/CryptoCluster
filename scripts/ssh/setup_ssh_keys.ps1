# Script PowerShell pour configurer l'authentification SSH par clé sur tous les nœuds
# Usage: .\scripts\ssh\setup_ssh_keys.ps1

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Configuration de l'authentification SSH par clé" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Vérifier si une clé SSH existe déjà
$sshKeyPath = "$env:USERPROFILE\.ssh\id_rsa"
$sshKeyPubPath = "$env:USERPROFILE\.ssh\id_rsa.pub"

if (-not (Test-Path $sshKeyPath)) {
    Write-Host "`n🔑 Génération d'une nouvelle clé SSH..." -ForegroundColor Yellow
    Write-Host "   (Appuie sur Entrée pour les valeurs par défaut)" -ForegroundColor Gray
    
    ssh-keygen -t rsa -b 4096 -f $sshKeyPath -N '""'
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Erreur lors de la génération de la clé SSH" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✅ Clé SSH générée avec succès" -ForegroundColor Green
} else {
    Write-Host "`n✅ Clé SSH existante trouvée: $sshKeyPath" -ForegroundColor Green
}

# Charger les nœuds depuis nodes.yaml
$workers = @()
$storageNode = $null
$master = $null
$inWorkers = $false

if (Test-Path "inventory\nodes.yaml") {
    foreach ($line in (Get-Content "inventory\nodes.yaml")) {
        # Lire storage_node
        if ($line -match "storage_node:\s*(node\d+\.lan)") {
            $storageNode = $matches[1]
        }
        # Lire master
        if ($line -match "master:\s*(node\d+\.lan)") {
            $master = $matches[1]
        }
        # Lire workers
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
    
    # Ajouter storage_node et master s'ils ne sont pas déjà dans workers
    $allNodes = $workers.Clone()
    if ($storageNode -and $allNodes -notcontains $storageNode) {
        $allNodes += $storageNode
    }
    if ($master -and $allNodes -notcontains $master) {
        $allNodes += $master
    }
    $workers = $allNodes
}

# Si pas de workers trouvés, utiliser la liste par défaut
if ($workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`n📋 Nœuds à configurer: $($workers.Count)" -ForegroundColor Yellow
Write-Host ($workers -join ', ') -ForegroundColor Gray

# Lire la clé publique
$publicKey = Get-Content $sshKeyPubPath -ErrorAction Stop
Write-Host "`n🔑 Clé publique:" -ForegroundColor Yellow
Write-Host $publicKey -ForegroundColor Gray

$confirm = Read-Host "`nContinuer la configuration sur tous les nœuds ? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o") {
    Write-Host "Configuration annulée." -ForegroundColor Yellow
    exit 0
}

$successCount = 0
$failCount = 0
$failedNodes = @()

foreach ($node in $workers) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Configuration de $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        # Copier la clé publique sur le nœud
        Write-Host "📤 Copie de la clé publique..." -ForegroundColor Yellow
        
        # Créer le répertoire .ssh et le fichier authorized_keys
        # Utiliser des guillemets simples pour $USER pour éviter l'interprétation par PowerShell
        $chownUser = '$USER:$USER'
        
        $setupCommands = @(
            'mkdir -p ~/.ssh',
            'chmod 700 ~/.ssh',
            "chown -R $chownUser ~/.ssh 2>/dev/null || true",
            "grep -q '$publicKey' ~/.ssh/authorized_keys 2>/dev/null || echo '$publicKey' >> ~/.ssh/authorized_keys",
            'chmod 600 ~/.ssh/authorized_keys',
            "chown $chownUser ~/.ssh/authorized_keys 2>/dev/null || true",
            "echo 'Clé SSH configurée avec succès'"
        )
        
        $setupScript = $setupCommands -join ' && '
        # Appeler ssh directement avec les arguments pour éviter l'interprétation par PowerShell
        $result = & ssh "pi@${node}" $setupScript 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ Clé SSH configurée avec succès" -ForegroundColor Green
            
            # Tester la connexion sans mot de passe
            Write-Host "🧪 Test de connexion sans mot de passe..." -ForegroundColor Yellow
            $testResult = ssh -o BatchMode=yes -o ConnectTimeout=5 pi@${node} "echo 'Connexion OK'" 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "✅ Connexion sans mot de passe réussie !" -ForegroundColor Green
                $successCount++
            } else {
                Write-Host "⚠️  Clé configurée mais connexion sans mot de passe échoue" -ForegroundColor Yellow
                Write-Host "   Résultat: $testResult" -ForegroundColor Gray
                $failCount++
                $failedNodes += $node
            }
        } else {
            Write-Host "❌ Échec de la configuration: $result" -ForegroundColor Red
            $failCount++
            $failedNodes += $node
        }
        
    } catch {
        Write-Host "❌ Erreur lors de la configuration de $node : $_" -ForegroundColor Red
        $failCount++
        $failedNodes += $node
    }
}

# Résumé
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "Résumé de la configuration" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "✅ Succès: $successCount/$($workers.Count)" -ForegroundColor Green
if ($failCount -gt 0) {
    Write-Host "❌ Échecs: $failCount" -ForegroundColor Red
    Write-Host "Nœuds en échec: $($failedNodes -join ', ')" -ForegroundColor Red
}

Write-Host "`n💡 Pour tester manuellement:" -ForegroundColor Yellow
Write-Host "   ssh pi@node8.lan" -ForegroundColor Gray
Write-Host "   (Tu ne devrais plus avoir besoin de mot de passe)" -ForegroundColor Gray


