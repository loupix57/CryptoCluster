# Script PowerShell pour mettre a jour le PYTHONPATH dans dispy_worker.service
# Usage: .\scripts\dispy\update_pythonpath_service.ps1

Write-Host "Mise a jour du PYTHONPATH dans dispy_worker.service" -ForegroundColor Cyan
Write-Host "=" * 60 -ForegroundColor Cyan

# Charger les workers depuis nodes.yaml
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

# Si pas de workers trouves, utiliser la liste par defaut
if ($workers.Count -eq 0) {
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nNoeuds a traiter: $($workers.Count)" -ForegroundColor Yellow

foreach ($node in $workers) {
    Write-Host "`nTraitement de $node..." -ForegroundColor Yellow
    
    try {
        # Mettre a jour le PYTHONPATH dans le service
        $updateCmd = "sudo sed -i 's|Environment=PYTHONPATH=.*|Environment=PYTHONPATH=/opt/cryptocluster:/var/lib/dispy|' /etc/systemd/system/dispy_worker.service && sudo systemctl daemon-reload"
        $result = ssh pi@${node} $updateCmd 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  OK: PYTHONPATH mis a jour" -ForegroundColor Green
            
            # Redemarrer le service
            Write-Host "  Redemarrage du service..." -ForegroundColor Gray
            ssh pi@${node} "sudo systemctl restart dispy_worker" 2>&1 | Out-Null
            if ($LASTEXITCODE -eq 0) {
                Write-Host "  OK: Service redemarre" -ForegroundColor Green
            } else {
                Write-Host "  ERREUR: Impossible de redemarrer le service" -ForegroundColor Red
            }
        } else {
            Write-Host "  ERREUR: $result" -ForegroundColor Red
        }
    } catch {
        Write-Host "  ERREUR: $_" -ForegroundColor Red
    }
}

Write-Host "`nMise a jour terminee." -ForegroundColor Cyan

