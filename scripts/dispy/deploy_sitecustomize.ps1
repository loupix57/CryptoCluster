# Script PowerShell pour deployer sitecustomize.py sur tous les workers
# Ce fichier configure le PYTHONPATH au démarrage de Python

$SITECUSTOMIZE_CONTENT = @'
# Sitecustomize.py pour CryptoCluster
# Ce fichier est exécuté automatiquement au démarrage de Python
# pour ajouter /opt/cryptocluster au PYTHONPATH

import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH si disponible
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')
'@

# Charger les noeuds depuis nodes.yaml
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

# Si pas de workers trouves, utiliser la liste par defaut
if ($workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nDeploiement de sitecustomize.py sur $($workers.Count) noeuds" -ForegroundColor Cyan

foreach ($node in $workers) {
    Write-Host "`nDeploiement sur $node..." -ForegroundColor Yellow
    
    # Trouver site-packages
    $findSitePackages = "python3 -c 'import site; print(site.getsitepackages()[0])'"
    $sitePackages = ssh pi@${node} $findSitePackages 2>&1
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERREUR: Impossible de trouver site-packages sur $node" -ForegroundColor Red
        continue
    }
    
    $sitePackages = $sitePackages.Trim()
    $sitecustomizePath = "$sitePackages/sitecustomize.py"
    
    Write-Host "   Site-packages: $sitePackages" -ForegroundColor Gray
    Write-Host "   Fichier: $sitecustomizePath" -ForegroundColor Gray
    
    # Créer le fichier temporaire localement
    $tempFile = [System.IO.Path]::GetTempFileName()
    $SITECUSTOMIZE_CONTENT | Out-File -FilePath $tempFile -Encoding utf8 -NoNewline
    
    # Copier sur le worker
    scp $tempFile pi@${node}:/tmp/sitecustomize.py
    
    # Déplacer avec sudo
    $moveCommand = "sudo mv /tmp/sitecustomize.py $sitecustomizePath && sudo chmod 644 $sitecustomizePath"
    $result = ssh pi@${node} $moveCommand 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   OK: sitecustomize.py deploye" -ForegroundColor Green
    } else {
        Write-Host "   ERREUR: $result" -ForegroundColor Red
    }
    
    # Nettoyer
    Remove-Item $tempFile -ErrorAction SilentlyContinue
}

Write-Host "`nDeploiement termine. Redemarre les workers pour que les changements prennent effet." -ForegroundColor Yellow

