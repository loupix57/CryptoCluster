# Script PowerShell pour deployer un fichier .pth sur tous les workers
# Les fichiers .pth sont lus automatiquement par Python pour ajouter des chemins au PYTHONPATH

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

Write-Host "`nDeploiement du fichier .pth sur $($workers.Count) noeuds" -ForegroundColor Cyan

$pthContent = "/opt/cryptocluster"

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
    $pthPath = "$sitePackages/cryptocluster.pth"
    
    Write-Host "   Site-packages: $sitePackages" -ForegroundColor Gray
    Write-Host "   Fichier: $pthPath" -ForegroundColor Gray
    
    # Créer le fichier temporaire localement
    $tempFile = [System.IO.Path]::GetTempFileName()
    $pthContent | Out-File -FilePath $tempFile -Encoding utf8 -NoNewline
    
    # Copier sur le worker
    scp $tempFile pi@${node}:/tmp/cryptocluster.pth
    
    # Déplacer avec sudo
    $moveCommand = "sudo mv /tmp/cryptocluster.pth $pthPath && sudo chmod 644 $pthPath"
    $result = ssh pi@${node} $moveCommand 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   OK: cryptocluster.pth deploye" -ForegroundColor Green
    } else {
        Write-Host "   ERREUR: $result" -ForegroundColor Red
    }
    
    # Nettoyer
    Remove-Item $tempFile -ErrorAction SilentlyContinue
}

Write-Host "`nDeploiement termine. Redemarre les workers pour que les changements prennent effet." -ForegroundColor Yellow

