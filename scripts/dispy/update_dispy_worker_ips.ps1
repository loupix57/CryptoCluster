# Script pour mettre à jour les IPs dans le fichier de service sur tous les nœuds
# Usage: .\scripts\dispy\update_dispy_worker_ips.ps1

param(
    [string]$SchedulerHost = $null  # Hostname du scheduler (optionnel, sera lu depuis nodes.yaml)
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Mise à jour des IPs dans dispy_worker.service" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# JobCluster démarre un scheduler local sur le client
# Les workers doivent pointer vers l'IP du client
# Obtenir l'IP locale du client (Windows)
try {
    $clientIP = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName())[0].IPAddressToString
    # Essayer de trouver l'IP sur le réseau local (pas 127.0.0.1)
    $localIPs = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName()) | Where-Object { $_.AddressFamily -eq 'InterNetwork' -and $_.IPAddressToString -notlike '127.*' }
    if ($localIPs.Count -gt 0) {
        $clientIP = $localIPs[0].IPAddressToString
    }
} catch {
    # Fallback: utiliser l'IP depuis la config Python
    $clientIP = "192.168.1.238"  # IP par défaut du client
}

Write-Host "`nℹ️  Configuration: Scheduler local sur le client ($clientIP:9700)" -ForegroundColor Cyan
Write-Host "   Les workers pointeront vers $clientIP" -ForegroundColor Gray

# Charger les workers depuis nodes.yaml
$workers = @()
$yamlContent = Get-Content "inventory\nodes.yaml" -Raw
if ($yamlContent -match 'workers:') {
    $workersSection = $yamlContent -split 'workers:' | Select-Object -Last 1
    $workersSection -split "`n" | ForEach-Object {
        $line = $_.Trim()
        if ($line -match '^\s*-\s*([^\s:]+)') {
            $workers += $matches[1]
        }
    }
}

# Si pas de workers trouvés, utiliser la liste par défaut
if ($workers.Count -eq 0) {
    Write-Host "⚠️  Aucun worker trouvé dans nodes.yaml, utilisation des valeurs par défaut" -ForegroundColor Yellow
    $workers = @('node6.lan', 'node7.lan', 'node8.lan', 'node9.lan', 
                 'node10.lan', 'node11.lan', 'node12.lan', 'node13.lan', 'node14.lan')
}

Write-Host "`nWorkers trouvés: $($workers.Count)" -ForegroundColor Cyan

Write-Host "`nNœuds à mettre à jour: $($workers.Count)" -ForegroundColor Yellow

$confirm = Read-Host "`nContinuer ? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o") {
    exit 0
}

foreach ($node in $workers) {
    Write-Host "`n📝 Mise à jour de $node..." -ForegroundColor Yellow
    
    # Résoudre l'IP du nœud automatiquement via DNS
    $nodeIP = $null
    try {
        $nodeIP = [System.Net.Dns]::GetHostAddresses($node)[0].IPAddressToString
        Write-Host "  ✓ IP trouvée: $nodeIP" -ForegroundColor Green
    } catch {
        Write-Host "  ⚠️  Impossible de résoudre $node via DNS" -ForegroundColor Yellow
        # Fallback: essayer de calculer depuis le hostname (node13.lan -> 192.168.1.13)
        try {
            $hostname = $node -replace '\.lan$', ''
            if ($hostname -match 'node(\d+)') {
                $nodeNumber = [int]$matches[1]
                $nodeIP = "192.168.1.$nodeNumber"
                Write-Host "  ⚠️  Utilisation de l'IP calculée: $nodeIP" -ForegroundColor Yellow
            } else {
                Write-Host "  ❌ Impossible de déterminer l'IP pour $node" -ForegroundColor Red
                continue
            }
        } catch {
            Write-Host "  ❌ Impossible de déterminer l'IP pour $node" -ForegroundColor Red
            continue
        }
    }
    
    Write-Host "  IP locale: $nodeIP" -ForegroundColor Gray
    Write-Host "  IP scheduler (client): $clientIP" -ForegroundColor Gray
    
    # Mettre à jour le service via SSH
    $updateScript = @"
sudo sed -i 's/Environment=DISPY_LOCAL_IP=.*/Environment=DISPY_LOCAL_IP=$nodeIP/' /etc/systemd/system/dispy_worker.service
sudo sed -i 's/Environment=DISPY_SCHEDULER_IP=.*/Environment=DISPY_SCHEDULER_IP=$clientIP/' /etc/systemd/system/dispy_worker.service
sudo systemctl daemon-reload
sudo systemctl restart dispy_worker
echo "Service mis à jour sur $node"
"@
    
    try {
        $result = ssh pi@${node} $updateScript 2>&1
        Write-Host "✅ $node mis à jour" -ForegroundColor Green
        Write-Host $result -ForegroundColor Gray
    } catch {
        Write-Host "❌ Erreur sur $node : $_" -ForegroundColor Red
    }
}

Write-Host "`n✅ Mise à jour terminée" -ForegroundColor Green
Write-Host "`n💡 Pour redémarrer les services:" -ForegroundColor Yellow
Write-Host "   foreach (`$n in node6,node7,node8,node9,node10,node11,node12,node13,node14) { ssh pi@`${n}.lan 'sudo systemctl restart dispy_worker' }" -ForegroundColor Gray


