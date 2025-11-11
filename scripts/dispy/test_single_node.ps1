#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Teste la configuration Dispy sur un seul nœud (node6.lan)
    
.DESCRIPTION
    Teste la configuration Dispy avec un scheduler local (JobCluster).
    Les workers utilisent la découverte automatique pour se connecter.
#>

param(
    [string]$Node = "node6.lan"
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Test configuration Dispy sur un seul nœud" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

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

Write-Host "Nœud: $Node" -ForegroundColor Yellow
Write-Host "Scheduler: local sur le client ($clientIP:9700)" -ForegroundColor Yellow
Write-Host "Mode: JobCluster avec découverte automatique" -ForegroundColor Yellow
Write-Host ""

# Étape 1: Vérifier que dispynode tourne
Write-Host "Étape 1: Vérification de dispynode..." -ForegroundColor Cyan
$dispynodeRunning = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$Node" 'pgrep -f dispynode > /dev/null 2>&1; echo $?'
if ($dispynodeRunning.Trim() -eq "0") {
    Write-Host "✓ Processus dispynode actif" -ForegroundColor Green
    $dispynodeInfo = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$Node" "pgrep -af dispynode | head -1"
    Write-Host "  Info: $dispynodeInfo" -ForegroundColor Gray
} else {
    Write-Host "✗ Processus dispynode ne tourne pas" -ForegroundColor Red
}

Write-Host ""

# Étape 2: Vérification de la connectivité réseau
Write-Host "Étape 2: Vérification de la connectivité réseau..." -ForegroundColor Cyan
Write-Host ""

# Test de connexion réseau depuis le worker vers le client (scheduler local)
Write-Host "Test de connexion réseau depuis $Node vers le scheduler local (${clientIP}:9700)..." -ForegroundColor Cyan
$networkTest = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$Node" "timeout 3 nc -zv ${clientIP} 9700 2>&1"
$networkTestOutput = $networkTest -join "`n"
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Connexion réseau OK" -ForegroundColor Green
} else {
    Write-Host "✗ Connexion réseau échouée" -ForegroundColor Red
    if ($networkTestOutput) {
        Write-Host "  Sortie nc: $networkTestOutput" -ForegroundColor Gray
        if ($networkTestOutput -match "Connection refused") {
            Write-Host "  -> Port accessible mais scheduler pas encore démarré (normal, démarrera avec JobCluster)" -ForegroundColor Yellow
        } elseif ($networkTestOutput -match "Connection timed out|No route to host") {
            Write-Host "  -> Le firewall ou le réseau bloque probablement le port 9700 !" -ForegroundColor Red
        }
    } else {
        Write-Host "  Le worker ne peut pas atteindre le scheduler local" -ForegroundColor Yellow
    }
    Write-Host ""
    Write-Host "  Actions à effectuer:" -ForegroundColor Yellow
    Write-Host "    - Teste manuellement depuis le worker: ssh pi@$Node 'nc -zv ${clientIP} 9700'" -ForegroundColor Gray
    Write-Host "    - Vérifie le firewall sur $Node et $clientIP" -ForegroundColor Gray
}
Write-Host ""

# Test de connectivité depuis le client vers le worker (port 9701)
Write-Host "Test de connectivité depuis le client vers le worker (port 9701)..." -ForegroundColor Cyan
$workerIP = (ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$Node" "getent hosts $Node 2>/dev/null | awk '{print `$1}' | head -1" 2>&1).Trim()
if ([string]::IsNullOrWhiteSpace($workerIP)) {
    $workerIP = $Node
}

$testWorkerPort = Test-NetConnection -ComputerName $workerIP -Port 9701 -WarningAction SilentlyContinue -InformationLevel Quiet
if ($testWorkerPort) {
    Write-Host "✓ Connexion vers le worker ($workerIP:9701) OK" -ForegroundColor Green
} else {
    Write-Host "⚠️  Connexion vers le worker ($workerIP:9701) échouée" -ForegroundColor Yellow
    Write-Host "  Le scheduler local ne peut peut-être pas envoyer les jobs au worker" -ForegroundColor Yellow
    Write-Host "  Vérifie que le firewall sur $Node autorise les connexions entrantes sur le port 9701" -ForegroundColor Yellow
}
Write-Host ""

# Vérifier la configuration du worker
Write-Host "Vérification de la configuration du worker..." -ForegroundColor Cyan
$workerSchedulerIP = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$Node" "grep '^[[:space:]]*Environment=DISPY_SCHEDULER_IP=' /etc/systemd/system/dispy_worker.service 2>/dev/null | sed 's/.*=//' | head -1" 2>&1
if ($LASTEXITCODE -eq 0 -and $workerSchedulerIP) {
    $workerSchedulerIP = $workerSchedulerIP.Trim()
    if ($workerSchedulerIP -eq $clientIP) {
        Write-Host "  ✓ DISPY_SCHEDULER_IP configuré correctement ($workerSchedulerIP)" -ForegroundColor Green
        Write-Host "  Le worker pointe vers le scheduler local" -ForegroundColor Green
    } else {
        Write-Host "  ⚠️  DISPY_SCHEDULER_IP pointe vers $workerSchedulerIP mais le scheduler local est sur $clientIP" -ForegroundColor Yellow
        Write-Host "  Le worker ne pourra pas se connecter au scheduler local" -ForegroundColor Yellow
        Write-Host "  Configure DISPY_SCHEDULER_IP=$clientIP:" -ForegroundColor Yellow
        Write-Host "    ssh pi@$Node 'sudo sed -i \"s|^[[:space:]]*Environment=DISPY_SCHEDULER_IP=.*|Environment=DISPY_SCHEDULER_IP=$clientIP|\" /etc/systemd/system/dispy_worker.service && sudo systemctl daemon-reload && sudo systemctl restart dispy_worker'" -ForegroundColor Gray
    }
} else {
    Write-Host "  ⚠️  DISPY_SCHEDULER_IP non configuré" -ForegroundColor Yellow
    Write-Host "  Le worker doit pointer vers l'IP du client ($clientIP) pour se connecter" -ForegroundColor Yellow
    Write-Host "  Configure DISPY_SCHEDULER_IP:" -ForegroundColor Yellow
    Write-Host "    ssh pi@$Node 'sudo sed -i \"s|^[[:space:]]*Environment=DISPY_SCHEDULER_IP=.*|Environment=DISPY_SCHEDULER_IP=$clientIP|\" /etc/systemd/system/dispy_worker.service && sudo systemctl daemon-reload && sudo systemctl restart dispy_worker'" -ForegroundColor Gray
}
Write-Host ""

# Étape 3: Lancer le test dispy simple avec ce nœud uniquement
Write-Host "Étape 3: Test Dispy simple avec $Node uniquement..." -ForegroundColor Cyan
Write-Host ""

# Appeler le script Python dédié avec redirection en temps réel
$pythonScript = Join-Path $PSScriptRoot "..\tools\test_dispy_single_node.py"
if (-not (Test-Path $pythonScript)) {
    Write-Host "✗ Script Python introuvable: $pythonScript" -ForegroundColor Red
    exit 1
}

Write-Host "Lancement du test Python..." -ForegroundColor Yellow
Write-Host ""

# Exécuter le script Python avec -u (unbuffered) pour voir les logs en temps réel
# Rediriger stderr vers stdout pour tout voir ensemble
# Forcer UTF-8 pour éviter les problèmes d'encodage
$env:PYTHONIOENCODING = "utf-8"
python -u $pythonScript $Node 2>&1 | ForEach-Object {
    if ($_ -match "ERROR|ERREUR|TIMEOUT|Exception|Traceback") {
        Write-Host $_ -ForegroundColor Red
    } elseif ($_ -match "SUCCES|reussi|✓") {
        Write-Host $_ -ForegroundColor Green
    } else {
        Write-Host $_
    }
}
$pythonTest = $LASTEXITCODE
Write-Host ""
Write-Host "Code de sortie: $pythonTest" -ForegroundColor $(if ($pythonTest -eq 0) { "Green" } else { "Red" })
Write-Host ""

# Étape 4: Vérifier les logs du worker en cas d'échec
if ($pythonTest -ne 0) {
    Write-Host "Étape 4: Vérification des logs du worker..." -ForegroundColor Cyan
    $recentLogs = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$Node" "sudo journalctl -u dispy_worker -n 20 --no-pager 2>&1 | tail -10"
    Write-Host "Logs récents du worker:" -ForegroundColor Yellow
    Write-Host $recentLogs -ForegroundColor Gray
    Write-Host ""
    Write-Host "💡 Si tu vois des erreurs de connexion:" -ForegroundColor Yellow
    Write-Host "   - Vérifie que le worker pointe vers l'IP du client ($clientIP)" -ForegroundColor Yellow
    Write-Host "   - Vérifie la configuration: ssh pi@$Node 'grep DISPY_SCHEDULER_IP /etc/systemd/system/dispy_worker.service'" -ForegroundColor Yellow
    Write-Host "   - Configure DISPY_SCHEDULER_IP=$clientIP: .\scripts\dispy\fix_scheduler_ip.ps1 -ClientIP $clientIP" -ForegroundColor Yellow
    Write-Host "   - Vérifie la connectivité réseau entre le worker et le client ($clientIP)" -ForegroundColor Yellow
    Write-Host "   - Vérifie que le firewall autorise les connexions sur les ports 9700 et 9701" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Test terminé" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

