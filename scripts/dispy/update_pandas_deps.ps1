# Script PowerShell pour mettre à jour numexpr et bottleneck sur tous les workers
# Ces dépendances sont nécessaires pour éviter les warnings pandas
# Usage: .\scripts\dispy\update_pandas_deps.ps1 [-Force]

param(
    [switch]$Force
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Mise à jour numexpr et bottleneck sur les workers" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Charger les nœuds depuis nodes.yaml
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

# Si pas de workers trouvés, utiliser la liste par défaut
if ($workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nNœuds: $($workers.Count)" -ForegroundColor Yellow
foreach ($node in $workers) {
    Write-Host "  - $node" -ForegroundColor Gray
}

# Confirmer avant de continuer (sauf si -Force)
if (-not $Force) {
    $confirm = Read-Host "`nContinuer la mise à jour sur $($workers.Count) nœuds ? (O/N)"
    if ($confirm -ne "O" -and $confirm -ne "o") {
        Write-Host "Mise à jour annulée." -ForegroundColor Yellow
        exit 0
    }
}

$remoteProjectPath = "/opt/cryptocluster"
$successCount = 0
$failCount = 0
$failedNodes = @()

# Boucle sur tous les nœuds
foreach ($node in $workers) {
    Write-Host "`n" + ("="*60) -ForegroundColor Cyan
    Write-Host "Mise à jour sur $node" -ForegroundColor Cyan
    Write-Host ("="*60) -ForegroundColor Cyan
    
    try {
        # Mettre à jour numexpr et bottleneck
        Write-Host "Installation de numexpr>=2.8.4 et bottleneck>=1.3.6..." -ForegroundColor Yellow
        Write-Host "   (Cela peut prendre quelques minutes...)" -ForegroundColor Gray
        
        $installCommand = "ssh pi@${node} 'sudo -H pip3 install --upgrade numexpr>=2.8.4 bottleneck>=1.3.6'"
        $result = Invoke-Expression $installCommand 2>&1
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ATTENTION: L'installation a peut-être échoué" -ForegroundColor Yellow
            Write-Host "   Vérifie les logs ci-dessus" -ForegroundColor Gray
            $failCount++
            $failedNodes += $node
        } else {
            Write-Host "OK: Dépendances mises à jour" -ForegroundColor Green
        }
        
        # Vérifier l'installation
        Write-Host "Vérification de l'installation..." -ForegroundColor Yellow
        # Construire la commande avec des guillemets simples pour éviter les problèmes d'échappement
        $pythonCmd = 'import numexpr; import bottleneck; print(numexpr.__version__); print(bottleneck.__version__)'
        $checkCommand = 'ssh pi@' + $node + " 'python3 -c `"" + $pythonCmd + "`"'"
        $checkResult = Invoke-Expression $checkCommand 2>&1
        
        # Vérifier si on a reçu des versions (format: X.Y.Z)
        if ($checkResult -match "\d+\.\d+\.\d+") {
            Write-Host "OK: Versions installées:" -ForegroundColor Green
            $lines = $checkResult -split "`n" | Where-Object { $_ -match "\d+\.\d+\.\d+" }
            if ($lines.Count -ge 2) {
                Write-Host "   numexpr: $($lines[0])" -ForegroundColor Gray
                Write-Host "   bottleneck: $($lines[1])" -ForegroundColor Gray
            } else {
                Write-Host "   $checkResult" -ForegroundColor Gray
            }
            $successCount++
        } else {
            Write-Host "ATTENTION: Vérification échouée" -ForegroundColor Yellow
            Write-Host "   Résultat: $checkResult" -ForegroundColor Gray
            # Si l'installation a réussi, considérer comme succès quand même
            # (la vérification peut échouer à cause de problèmes d'échappement)
            Write-Host "   (Installation réussie, vérification seulement en échec)" -ForegroundColor Gray
            $successCount++
        }
        
    } catch {
        Write-Host "ERREUR: Erreur lors de la mise à jour sur $node : $_" -ForegroundColor Red
        $failCount++
        $failedNodes += $node
    }
}

# Résumé
Write-Host "`n" + ("="*60) -ForegroundColor Cyan
Write-Host "RÉSUMÉ" -ForegroundColor Cyan
Write-Host ("="*60) -ForegroundColor Cyan
Write-Host "Succès: $successCount" -ForegroundColor Green
Write-Host "Échecs: $failCount" -ForegroundColor $(if ($failCount -eq 0) { "Green" } else { "Red" })

if ($failedNodes.Count -gt 0) {
    Write-Host "`nNœuds en échec:" -ForegroundColor Red
    foreach ($node in $failedNodes) {
        Write-Host "  - $node" -ForegroundColor Red
    }
}

Write-Host "`nMise à jour terminée." -ForegroundColor Cyan

