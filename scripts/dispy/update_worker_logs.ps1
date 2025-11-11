#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Met à jour les scripts dispy_worker.py sur tous les nœuds pour rediriger les logs vers /tmp/dispy_worker.log
    
.DESCRIPTION
    Modifie dispy_worker.py sur tous les nœuds pour écrire les logs dans /tmp/dispy_worker.log
    au lieu de journalctl.
#>

param(
    [string[]]$Nodes = $null  # Si null, sera lu depuis nodes.yaml
)

# Charger les nœuds depuis inventory/nodes.yaml
$nodesFile = Join-Path $PSScriptRoot "..\..\inventory\nodes.yaml"

if (Test-Path $nodesFile) {
    Write-Host "Lecture de la configuration depuis nodes.yaml..." -ForegroundColor Cyan
    
    # Lire les workers
    if ($null -eq $Nodes -or $Nodes.Count -eq 0) {
        $Nodes = @()
        $yamlContent = Get-Content $nodesFile -Raw
        if ($yamlContent -match 'workers:') {
            $workersSection = $yamlContent -split 'workers:' | Select-Object -Last 1
            $workersSection -split "`n" | ForEach-Object {
                $line = $_.Trim()
                if ($line -match '^\s*-\s*([^\s:]+)') {
                    $Nodes += $matches[1]
                }
            }
        }
    }
} else {
    Write-Host "⚠️  Fichier nodes.yaml introuvable, utilisation des valeurs par défaut" -ForegroundColor Yellow
    if ($null -eq $Nodes -or $Nodes.Count -eq 0) {
        $Nodes = @("node6.lan", "node7.lan", "node8.lan", "node9.lan", "node10.lan", "node11.lan", "node12.lan", "node13.lan", "node14.lan")
    }
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Mise a jour des logs dispy_worker sur tous les nœuds" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Nœuds: $($Nodes.Count)" -ForegroundColor Yellow
Write-Host ""

# Script Python pour modifier LOG_FILE dans dispy_worker.py
$modifyLogFileScript = @'
import sys
import re

worker_file = '$workerFile'

# Lire le fichier
with open(worker_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Vérifier si LOG_FILE est déjà défini à /tmp/dispy_worker.log
if re.search(r"LOG_FILE\s*=\s*['\"]/tmp/dispy_worker\.log['\"]", content):
    print('ALREADY_EXISTS')
    sys.exit(0)

# Remplacer toute la section de recherche de répertoire (lignes 21-46 environ)
# Pattern pour capturer de "# Configuration du logging" jusqu'à la fin de la boucle
pattern = r"(# Configuration du logging.*?# Essayer /var/log.*?LOG_FILE\s*=\s*os\.path\.join\(LOG_DIR,\s*['\"]dispy_worker\.log['\"]\)\s*\n)"
replacement = r"""# Configuration du logging
# Logs dans /tmp/dispy_worker.log
LOG_DIR = '/tmp'
LOG_FILE = '/tmp/dispy_worker.log'
"""

if re.search(pattern, content, re.DOTALL):
    content = re.sub(pattern, replacement, content, flags=re.DOTALL)
else:
    # Si le pattern complet n'est pas trouvé, remplacer juste les assignations
    # Remplacer LOG_DIR = None et LOG_FILE = None
    content = re.sub(
        r"LOG_DIR\s*=\s*None",
        "LOG_DIR = '/tmp'",
        content
    )
    content = re.sub(
        r"LOG_FILE\s*=\s*None",
        "LOG_FILE = '/tmp/dispy_worker.log'",
        content
    )
    # Commenter ou supprimer la boucle de recherche
    content = re.sub(
        r"(possible_dirs\s*=.*?)(?=\n# Si aucun)",
        r"# possible_dirs = ... (desactive, utilise /tmp directement)\n",
        content,
        flags=re.DOTALL
    )
    # Remplacer aussi les assignations dans la boucle
    content = re.sub(
        r"LOG_FILE\s*=\s*os\.path\.join\(LOG_DIR,\s*['\"]dispy_worker\.log['\"]\)",
        "LOG_FILE = '/tmp/dispy_worker.log'",
        content
    )

# Écrire le fichier
with open(worker_file, 'w', encoding='utf-8') as f:
    f.write(content)

print('OK')
'@

$successCount = 0
$failCount = 0

foreach ($node in $Nodes) {
    Write-Host "Mise a jour de $node..." -ForegroundColor Yellow
    
    # Vérifier que le fichier existe
    $fileExists = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "test -f /opt/dispy_worker.py && echo 'exists' || echo 'missing'" 2>&1
    
    if ($fileExists -ne "exists") {
        Write-Host "  ⚠ Fichier /opt/dispy_worker.py introuvable, on essaie /home/pi/dispy_worker.py..." -ForegroundColor Yellow
        $fileExists = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "test -f /home/pi/dispy_worker.py && echo 'exists' || echo 'missing'" 2>&1
        if ($fileExists -eq "exists") {
            $workerFile = "/home/pi/dispy_worker.py"
        } else {
            Write-Host "  ✗ Fichier dispy_worker.py introuvable" -ForegroundColor Red
            $failCount++
            continue
        }
    } else {
        $workerFile = "/opt/dispy_worker.py"
    }
    
    # Vérifier si LOG_FILE est déjà défini à /tmp/dispy_worker.log
    $hasLogFile = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "grep -q \"LOG_FILE.*=.*'/tmp/dispy_worker.log'\" $workerFile 2>/dev/null && echo 'yes' || echo 'no'" 2>&1
    
    if ($hasLogFile -match "yes") {
        Write-Host "  ✓ LOG_FILE deja configure vers /tmp/dispy_worker.log" -ForegroundColor Green
        $successCount++
        Write-Host ""
        continue
    }
    
    # Utiliser base64 pour éviter les problèmes d'échappement
    Write-Host "  → Modification du fichier..." -ForegroundColor Cyan
    
    $pythonScript = @"
import re
import sys

worker_file = '$workerFile'

try:
    with open(worker_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Vérifier si déjà modifié
    if re.search(r"LOG_FILE\s*=\s*['\"]/tmp/dispy_worker\.log['\"]", content):
        print('ALREADY_EXISTS')
        sys.exit(0)
    
    # Remplacer LOG_DIR = None
    content = re.sub(r"LOG_DIR\s*=\s*None", "LOG_DIR = '/tmp'", content)
    
    # Remplacer LOG_FILE = None
    content = re.sub(r"LOG_FILE\s*=\s*None", "LOG_FILE = '/tmp/dispy_worker.log'", content)
    
    # Remplacer les assignations avec os.path.join
    content = re.sub(
        r"LOG_FILE\s*=\s*os\.path\.join\(LOG_DIR,\s*['\"]dispy_worker\.log['\"]\)",
        "LOG_FILE = '/tmp/dispy_worker.log'",
        content
    )
    
    with open(worker_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print('OK')
except Exception as e:
    print(f'ERROR: {e}')
    sys.exit(1)
"@
    
    # Convertir en base64
    $scriptBytes = [System.Text.Encoding]::UTF8.GetBytes($pythonScript)
    $scriptBase64 = [Convert]::ToBase64String($scriptBytes)
    
    # Exécuter via base64
    $sshCmd = "python3 << 'ENDPYTHON'
import base64
import subprocess
import sys

script_b64 = '''$scriptBase64'''
script_content = base64.b64decode(script_b64).decode('utf-8')

result = subprocess.run(['sudo', 'python3', '-c', script_content], capture_output=True, text=True)
print(result.stdout)
if result.returncode != 0:
    print(result.stderr, file=sys.stderr)
    sys.exit(result.returncode)
ENDPYTHON
"
    
    $result = ssh -o ConnectTimeout=10 -o StrictHostKeyChecking=no "pi@$node" $sshCmd 2>&1
    
    if ($result -match "OK") {
        Write-Host "  ✓ LOG_FILE configure vers /tmp/dispy_worker.log" -ForegroundColor Green
        $successCount++
        
        # Redémarrer le service
        Write-Host "  → Redemarrage du service..." -ForegroundColor Cyan
        $restartResult = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$node" "sudo systemctl restart dispy_worker.service 2>&1"
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✓ Service redemarre" -ForegroundColor Green
        } else {
            Write-Host "  ⚠ Erreur redemarrage: $restartResult" -ForegroundColor Yellow
        }
    } elseif ($result -match "ALREADY_EXISTS") {
        Write-Host "  ✓ LOG_FILE deja configure vers /tmp/dispy_worker.log" -ForegroundColor Green
        $successCount++
    } else {
        Write-Host "  ✗ Erreur lors de la modification: $result" -ForegroundColor Red
        $failCount++
    }
    
    Write-Host ""
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Resume:" -ForegroundColor Cyan
Write-Host "  ✓ Succes: $successCount" -ForegroundColor Green
Write-Host "  ✗ Echecs: $failCount" -ForegroundColor $(if ($failCount -gt 0) { "Red" } else { "Gray" })
Write-Host ""
Write-Host "Pour voir les logs sur un nœud:" -ForegroundColor Yellow
Write-Host "  ssh pi@node6.lan 'tail -f /tmp/dispy_worker.log'" -ForegroundColor Gray
Write-Host "============================================================" -ForegroundColor Cyan

