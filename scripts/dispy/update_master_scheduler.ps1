#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Met à jour les scripts Python du scheduler sur le master (node13.lan)
    
.DESCRIPTION
    Modifie /opt/dispy_scheduler.py et /opt/dispy_jobcluster.py pour utiliser
    le port 9700 et démarrer correctement le scheduler distant.
#>

param(
    [string]$MasterHost = "node13.lan"
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Mise a jour des scripts scheduler sur le master" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Master: $MasterHost" -ForegroundColor Yellow
Write-Host ""

# Résoudre l'IP du master
try {
    $masterIP = [System.Net.Dns]::GetHostAddresses($MasterHost)[0].IPAddressToString
    Write-Host "Master IP: $masterIP" -ForegroundColor Green
} catch {
    Write-Host "ERREUR: Impossible de resoudre $MasterHost" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Script pour démarrer le scheduler standalone (dispyscheduler)
$schedulerScript = @'
#!/usr/bin/env python3
"""Scheduler Dispy standalone sur le master"""

import sys
import os
import subprocess

# Rediriger stdout et stderr vers le fichier de log
log_file = '/tmp/dispy_scheduler.log'
log_fd = open(log_file, 'a', buffering=1)  # Mode append, line buffered
sys.stdout = log_fd
sys.stderr = log_fd

# Obtenir l'IP locale depuis la variable d'environnement
local_ip = os.environ.get('DISPY_LOCAL_IP', '127.0.0.1')
# Le scheduler partagé (dispyscheduler) doit écouter sur DispyPort + 2 (9702)
# Le port 9700 est utilisé par le scheduler local créé par JobCluster
port = 9702

print(f'Demarrage du scheduler Dispy sur {local_ip}:{port}')
print(f'IP: {local_ip}')
print(f'Port: {port}')
print(f'Logs ecrits dans: {log_file}')

# Créer le répertoire pour le scheduler avec les bonnes permissions
# Utiliser un répertoire dans /tmp que l'utilisateur peut créer
scheduler_dir = '/tmp/dispy_scheduler'
try:
    os.makedirs(scheduler_dir, exist_ok=True)
    # Obtenir l'utilisateur actuel
    import pwd
    current_user = pwd.getpwuid(os.getuid()).pw_name
    # Changer le propriétaire du répertoire
    os.system(f'chown -R {current_user}:{current_user} {scheduler_dir}')
    print(f'Repertoire scheduler cree: {scheduler_dir}')
except Exception as e:
    print(f'ATTENTION: Impossible de creer le repertoire {scheduler_dir}: {e}')
    print('Le scheduler peut echouer si le repertoire n existe pas')

# Démarrer dispyscheduler
try:
    # Utiliser subprocess pour lancer dispyscheduler et rediriger les logs
    import subprocess
    
    print('Demarrage du scheduler Dispy...')
    print('Le scheduler va ecouter sur {}:{}'.format(local_ip, port))
    
    # Lancer dispyscheduler avec redirection des logs et répertoire personnalisé
    # On utilise Popen pour que le processus reste actif
    # --daemon pour lancer en mode daemon (non-interactif)
    process = subprocess.Popen(
        [sys.executable, '-m', 'dispy.dispyscheduler', '--host', local_ip, '--port', str(port), '--dest_path_prefix', scheduler_dir, '--daemon'],
        stdout=log_fd,
        stderr=log_fd,
        stdin=subprocess.DEVNULL  # Pas d'entrée interactive
    )
    
    print('Scheduler demarre (PID: {})'.format(process.pid))
    print('Le scheduler ecoute sur {}:{}'.format(local_ip, port))
    
    # Attendre que le processus se termine
    try:
        process.wait()
    except KeyboardInterrupt:
        print('\nArret du scheduler...')
        process.terminate()
        process.wait()
        print('Scheduler arrete')
    
    log_fd.close()
        
except FileNotFoundError:
    print('ERREUR: dispy non trouve')
    print('Installez-le avec: pip3 install dispy')
    sys.exit(1)
except Exception as e:
    print(f'ERREUR: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
'@

# Script pour utiliser le scheduler distant avec Client (optionnel, pour référence)
$clientScript = @'
#!/usr/bin/env python3
"""Exemple d'utilisation du scheduler distant avec dispy.Client"""

import sys
import os
import dispy

# Obtenir l'IP locale depuis la variable d'environnement
local_ip = os.environ.get('DISPY_LOCAL_IP', '127.0.0.1')
scheduler_ip = local_ip  # Le scheduler tourne sur le master
scheduler_port = 9700

print(f'Connexion au scheduler distant sur {scheduler_ip}:{scheduler_port}')

# Fonction worker
def worker_function(data):
    return f"Traite: {data}"

try:
    # Se connecter au scheduler distant avec Client
    # Note: Client est une API différente de JobCluster
    client = dispy.Client(server=[f'{scheduler_ip}:{scheduler_port}'])
    
    print('Client connecte au scheduler')
    
    # Soumettre un job
    job = client.submit(worker_function, "test")
    result = job()
    
    print(f'Resultat: {result}')
    
    client.close()
    
except Exception as e:
    print(f'ERREUR: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
'@

Write-Host "Mise a jour de /opt/dispy_scheduler.py..." -ForegroundColor Cyan

# Corriger les fins de ligne du fichier existant s'il existe
Write-Host "  Correction des fins de ligne du fichier existant (si present)..." -ForegroundColor Gray
ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$MasterHost" "sudo dos2unix /opt/dispy_scheduler.py 2>/dev/null || sudo sed -i 's/\r$//' /opt/dispy_scheduler.py 2>/dev/null || true" | Out-Null

# Créer le script directement sur le master via SSH (pour éviter les problèmes de fins de ligne)
Write-Host "  Creation du script sur le master..." -ForegroundColor Gray

# Convertir le script en base64 pour éviter les problèmes d'encodage
$scriptBytes = [System.Text.Encoding]::UTF8.GetBytes($schedulerScript)
$scriptBase64 = [Convert]::ToBase64String($scriptBytes)

# Créer le script sur le master via SSH avec heredoc
$createScript = @"
python3 << 'ENDOFSCRIPT'
import base64
import os

script_b64 = '''$scriptBase64'''
script_content = base64.b64decode(script_b64).decode('utf-8')

# Écrire le fichier avec des fins de ligne Unix
# Remplacer tous les \r\n par \n pour forcer les fins de ligne Unix
script_content = script_content.replace('\r\n', '\n').replace('\r', '\n')
with open('/tmp/dispy_scheduler.py', 'w', encoding='utf-8', newline='\n') as f:
    f.write(script_content)

# Déplacer et rendre exécutable
os.system('sudo mv /tmp/dispy_scheduler.py /opt/dispy_scheduler.py')
os.system('sudo chmod +x /opt/dispy_scheduler.py')
print('OK')
ENDOFSCRIPT
"@

$createResult = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$MasterHost" $createScript 2>&1
$moveResult = $createResult
if ($moveResult -match "OK") {
    Write-Host "  ✓ Script mis a jour" -ForegroundColor Green
} else {
    Write-Host "  ✗ Erreur lors du deplacement: $moveResult" -ForegroundColor Red
}

Write-Host ""

# Mettre à jour le service systemd
Write-Host "Mise a jour du service systemd dispy-master.service..." -ForegroundColor Cyan

$serviceUpdate = @"
sudo sed -i 's|ExecStart=.*|ExecStart=/opt/dispy_scheduler.py|' /etc/systemd/system/dispy-master.service
sudo sed -i '/StandardOutput=/d; /StandardError=/d' /etc/systemd/system/dispy-master.service
sudo sed -i '/\[Service\]/a StandardOutput=null\nStandardError=null' /etc/systemd/system/dispy-master.service
sudo systemctl daemon-reload
sudo systemctl restart dispy-master
echo OK
"@

$serviceResult = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$MasterHost" $serviceUpdate 2>&1
if ($serviceResult -match "OK") {
    Write-Host "  ✓ Service mis a jour" -ForegroundColor Green
} else {
    Write-Host "  ⚠ Erreur lors de la mise a jour du service: $serviceResult" -ForegroundColor Yellow
}

Write-Host ""

# Vérifier que dispyscheduler est disponible
Write-Host "Verification que dispyscheduler est disponible..." -ForegroundColor Cyan
$checkDispy = ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no "pi@$MasterHost" "which dispyscheduler 2>&1"
if ($LASTEXITCODE -eq 0 -and $checkDispy) {
    Write-Host "  ✓ dispyscheduler trouve: $checkDispy" -ForegroundColor Green
} else {
    Write-Host "  ⚠ dispyscheduler non trouve" -ForegroundColor Yellow
    Write-Host "     Installez-le avec: ssh pi@$MasterHost 'pip3 install dispy'" -ForegroundColor Gray
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Mise a jour terminee" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Pour demarrer le scheduler:" -ForegroundColor Yellow
Write-Host "  ssh pi@$MasterHost 'sudo systemctl restart dispy-master'" -ForegroundColor Gray
Write-Host ""
Write-Host "Pour verifier le statut:" -ForegroundColor Yellow
Write-Host "  ssh pi@$MasterHost 'sudo systemctl status dispy-master'" -ForegroundColor Gray
Write-Host ""
Write-Host "Pour voir les logs:" -ForegroundColor Yellow
Write-Host "  ssh pi@$MasterHost 'tail -f /tmp/dispy_scheduler.log'" -ForegroundColor Gray
Write-Host ""
Write-Host "IMPORTANT: Ouvrir le port 9702 dans le firewall (ufw):" -ForegroundColor Yellow
Write-Host "  ssh pi@$MasterHost 'sudo ufw allow 9702/tcp comment \"Dispy Shared Scheduler\"'" -ForegroundColor Gray
Write-Host "  ssh pi@$MasterHost 'sudo ufw reload'" -ForegroundColor Gray
Write-Host ""

