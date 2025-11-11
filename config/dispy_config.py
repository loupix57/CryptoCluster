# Configuration Dispy pour DispyCluster
# Résout les erreurs "Bad source address" et problèmes de communication

import socket
import dispy

def get_local_ip():
    """Obtenir l'IP locale de manière fiable."""
    try:
        # Méthode 1: Connexion à une adresse externe
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            return local_ip
    except:
        try:
            # Méthode 2: hostname
            import subprocess
            result = subprocess.run(['hostname', '-I'], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip().split()[0]
        except:
            pass
    
    # Méthode 3: socket.gethostbyname
    try:
        return socket.gethostbyname(socket.gethostname())
    except:
        return "127.0.0.1"

# Configuration réseau
LOCAL_IP = get_local_ip()

# Configuration Dispy
# Les ports par défaut sont 9700 (scheduler) et 9701 (node)
dispy.config.SchedulerIPAddr = LOCAL_IP
dispy.config.SchedulerPort = "9700"  # Port par défaut du scheduler
dispy.config.NodeIPAddr = LOCAL_IP
dispy.config.NodePort = "9701"  # Port par défaut des nodes

# Timeouts
dispy.config.ClientTimeout = "60"  # Chaîne de caractères
dispy.config.NodeTimeout = "30"  # Chaîne de caractères

# Ressources
dispy.config.NodeAvailMem = "100"  # MB, chaîne de caractères
dispy.config.NodeAvailCores = "1"  # Chaîne de caractères

# Configuration de sécurité
dispy.config.NodeSecret = None  # Pas de secret pour simplifier

# Configuration du répertoire pour les fichiers de récupération (fault recovery)
# Les fichiers _dispy_*.dir, _dispy_*.dat, _dispy_*.bak seront créés dans ce dossier
import os
dispy_fault_recovery_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'dispy')
os.makedirs(dispy_fault_recovery_dir, exist_ok=True)
dispy.config.FaultRecoveryDir = dispy_fault_recovery_dir

print(f"Configuration Dispy:")
print(f"  IP locale: {LOCAL_IP}")
print(f"  Scheduler: {dispy.config.SchedulerIPAddr}:{dispy.config.SchedulerPort}")
print(f"  Node: {dispy.config.NodeIPAddr}:{dispy.config.NodePort}")
print(f"  Timeout client: {dispy.config.ClientTimeout}s")
print(f"  Timeout nœud: {dispy.config.NodeTimeout}s")
print(f"  Répertoire fault recovery: {dispy.config.FaultRecoveryDir}")