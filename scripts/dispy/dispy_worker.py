#!/usr/bin/env python3
"""
Script worker Dispy pour JobCluster (API 4.15.2+)
Utilise dispynode.py directement au lieu de l'API Python

Ce script est conçu pour être utilisé comme service systemd.
En mode daemon, dispynode se détache et tourne en arrière-plan.
Le script surveille le processus dispynode réel.
"""

import sys
import os
import subprocess
import signal
import time
import logging
from datetime import datetime

# Configuration du logging
# Essayer /var/log d'abord, puis /tmp si pas de permissions
LOG_DIR = None
LOG_FILE = None

possible_dirs = ['/var/log', '/tmp', '/opt/logs']

for log_dir in possible_dirs:
    try:
        os.makedirs(log_dir, exist_ok=True)
        # Tester si on peut écrire
        test_file = os.path.join(log_dir, '.dispy_test')
        try:
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            LOG_DIR = log_dir
            LOG_FILE = os.path.join(LOG_DIR, 'dispy_worker.log')
            break
        except (PermissionError, OSError):
            continue
    except (PermissionError, OSError):
        continue

# Si aucun répertoire n'est accessible, utiliser le répertoire courant
if not LOG_DIR:
    LOG_DIR = os.path.dirname(os.path.abspath(__file__))
    LOG_FILE = os.path.join(LOG_DIR, 'dispy_worker.log')

# Configurer le logger pour écrire dans le fichier ET stdout
# Créer les handlers avec gestion d'erreur
handlers = [logging.StreamHandler(sys.stdout)]

try:
    # Essayer d'ajouter le FileHandler
    file_handler = logging.FileHandler(LOG_FILE)
    handlers.append(file_handler)
except (PermissionError, OSError) as e:
    # Si échec, continuer sans FileHandler (logs uniquement dans stdout/journalctl)
    pass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=handlers
)

logger = logging.getLogger('dispy_worker')

# Mode foreground: si activé, on lance dispynode sans --daemon pour que ses
# sorties aillent directement dans journalctl (héritage stdout/stderr)
FOREGROUND = os.environ.get('DISPY_FOREGROUND', '0') in ('1', 'true', 'True')
DISPY_DEBUG = os.environ.get('DISPY_DEBUG', '0') in ('1', 'true', 'True')
if FOREGROUND:
    logger.info('Mode foreground activé (DISPY_FOREGROUND=1) - logs dispynode visibles dans journalctl')
logger.info(f'Debug dispynode: {DISPY_DEBUG}')

# Obtenir l'IP locale depuis la variable d'environnement
# IMPORTANT: Utiliser une IP directement, pas un hostname, pour éviter le bug IndexError
# dans dispy.host_addrinfo() qui accède à socket_families[1]
local_ip = os.environ.get('DISPY_LOCAL_IP', '127.0.0.1')
# Pas besoin de DISPY_SCHEDULER_IP : dispynode fait la découverte automatique

# Vérifier que local_ip est bien une IP (pas un hostname)
# Si c'est un hostname, le résoudre en IP
import socket
import re

def is_ip_address(addr):
    """Vérifie si l'adresse est une IP (IPv4)"""
    try:
        parts = addr.split('.')
        if len(parts) != 4:
            return False
        return all(0 <= int(part) <= 255 for part in parts)
    except:
        return False

def resolve_to_ip(hostname_or_ip):
    """Résout un hostname en IP, ou retourne l'IP si c'est déjà une IP"""
    if is_ip_address(hostname_or_ip):
        return hostname_or_ip
    
    # C'est un hostname, le résoudre
    try:
        ip = socket.gethostbyname(hostname_or_ip)
        logger.info(f'Hostname {hostname_or_ip} résolu en IP: {ip}')
        return ip
    except Exception as e:
        logger.warning(f'Impossible de résoudre {hostname_or_ip} en IP: {e}')
        return hostname_or_ip

# Résoudre local_ip en IP si nécessaire
local_ip = resolve_to_ip(local_ip)

# Importer la config Dispy pour obtenir les ports
try:
    # Ajouter le répertoire du projet au PYTHONPATH si nécessaire
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    from config.dispy_config import dispy
    SCHEDULER_PORT = dispy.config.SchedulerPort
    NODE_PORT = dispy.config.NodePort
except:
    # Fallback vers les ports par défaut
    SCHEDULER_PORT = "9700"
    NODE_PORT = "9701"

logger.info('='*60)
logger.info('DispyNode Worker pour JobCluster')
logger.info('='*60)
logger.info(f'Démarrage sur {local_ip}:{NODE_PORT}')
logger.info('Scheduler: découverte automatique (dispynode trouve le scheduler local du JobCluster)')
logger.info('Utilisation de dispynode.py (API 4.15.2+)')
logger.info(f'Logs: {LOG_FILE}')

# Trouver le script dispynode.py
dispy_paths = [
    '/usr/local/bin/dispynode.py',
    '/usr/bin/dispynode.py',
    '/opt/dispy_worker.py'
]

dispy_script = None
for path in dispy_paths:
    if os.path.exists(path):
        dispy_script = path
        break

if not dispy_script:
    # Essayer de trouver via Python
    try:
        import dispy
        dispy_dir = os.path.dirname(dispy.__file__)
        dispy_script = os.path.join(dispy_dir, 'dispynode.py')
        if not os.path.exists(dispy_script):
            dispy_script = None
    except ImportError:
        pass

if not dispy_script:
    logger.error('✗ Script dispynode.py introuvable')
    logger.error('   Chemins testés: ' + ', '.join(dispy_paths))
    sys.exit(1)

logger.info(f'✓ Script dispynode trouvé: {dispy_script}')

# Variable globale pour le PID de dispynode (sera défini après le démarrage)
dispynode_pid = None

def signal_handler(signum, frame):
    """Gestionnaire de signaux pour arrêt propre"""
    logger.info(f'Signal {signum} reçu, arrêt du worker...')
    # Arrêter le processus dispynode réel
    if dispynode_pid:
        try:
            os.kill(dispynode_pid, signal.SIGTERM)
            logger.info(f'Processus dispynode {dispynode_pid} arrêté')
        except:
            pass
    else:
        # Essayer de trouver le processus
        try:
            check_cmd = ['pgrep', '-f', f'dispynode.*{local_ip}']
            result = subprocess.run(check_cmd, capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                pids = result.stdout.strip().split('\n')
                for pid in pids:
                    if pid:
                        try:
                            os.kill(int(pid), signal.SIGTERM)
                            logger.info(f'Processus dispynode {pid} arrêté')
                        except:
                            pass
        except:
            pass
    sys.exit(0)

# Enregistrer les gestionnaires de signaux
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

try:
    # Utiliser un répertoire dans /var/lib/dispy pour éviter les problèmes de permissions dans /tmp
    # dispynode ajoute automatiquement /dispy/node au chemin fourni avec --dest_path_prefix
    # Donc si on passe /var/lib/dispy, il créera /var/lib/dispy/dispy/node
    import stat
    import shutil
    import pwd
    import grp
    
    # Essayer d'obtenir l'UID/GID de l'utilisateur courant
    try:
        current_user = pwd.getpwuid(os.getuid())
        user_home = current_user.pw_dir
        # Utiliser /var/lib/dispy si disponible, sinon le home de l'utilisateur
        if os.path.exists('/var/lib/dispy') or os.access('/', os.W_OK):
            dest_path_prefix = '/var/lib/dispy'
        else:
            dest_path_prefix = os.path.join(user_home, 'dispy')
    except:
        # Fallback vers /tmp/dispy
        dest_path_prefix = '/tmp/dispy'
    
    try:
        # Créer le répertoire de base avec les bonnes permissions
        os.makedirs(dest_path_prefix, exist_ok=True)
        os.chmod(dest_path_prefix, stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR | 
                 stat.S_IRGRP | stat.S_IWGRP | stat.S_IXGRP | 
                 stat.S_IROTH | stat.S_IXOTH)
        logger.info(f'✓ Répertoire de base créé/vérifié: {dest_path_prefix}')
        logger.info(f'  dispynode créera automatiquement {dest_path_prefix}/dispy/node')
    except (PermissionError, OSError) as e:
        # Ce n'est pas grave, dispynode créera le répertoire lui-même
        logger.warning(f'Impossible de créer {dest_path_prefix}: {e}')
        logger.warning('Dispynode créera le répertoire automatiquement')

    # Démarrer dispynode avec les paramètres appropriés
    # IMPORTANT: Utiliser --ipv4 pour forcer IPv4 uniquement et éviter le bug IndexError
    # dans dispy.host_addrinfo() qui accède à socket_families[1] quand il n'y a qu'une seule famille
    # Utiliser --dest_path_prefix pour spécifier le répertoire de base (dispynode ajoute /dispy/node)
    cmd = [
        sys.executable, dispy_script,
        '--host', local_ip,
        '--name', f'worker-{local_ip}',
        '--ipv4',  # Forcer IPv4 uniquement pour éviter IndexError
        '--dest_path_prefix', dest_path_prefix  # Répertoire de base (dispynode ajoute /dispy/node)
    ]
    # Debug
    if DISPY_DEBUG:
        cmd.append('--debug')

    if not FOREGROUND:
        cmd.append('--daemon')
    
    # dispynode fait la découverte automatique du scheduler local du JobCluster
    # Pas besoin de configurer DISPY_SCHEDULER_IP
    
    logger.info(f'Commande: {" ".join(cmd)}')
    logger.info('Démarrage de dispynode...')

    # Préparer l'environnement pour dispynode (hérite de l'environnement actuel)
    dispy_env = os.environ.copy()

    # Démarrer le processus selon le mode
    # En mode daemon: même logique qu'avant (test sans daemon puis relance avec --daemon)
    # En mode foreground: on démarre sans --daemon et on laisse stdout/stderr aller au journal
    error_log = os.path.join(LOG_DIR, 'dispy_worker_startup_errors.log')
    try:
        # Préparer un test sans --daemon pour capturer des erreurs éventuelles
        test_cmd = cmd.copy()
        if '--daemon' in test_cmd:
            test_cmd.remove('--daemon')
        test_cmd.extend(['--clean'])
        logger.info('Test de démarrage (sans --daemon) pour capturer les erreurs...')
        test_process = subprocess.Popen(
            test_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            text=True,
            env=dispy_env
        )
        time.sleep(2)
        if test_process.poll() is not None:
            stdout, stderr = test_process.communicate()
            if stderr or test_process.returncode != 0:
                logger.error('✗ Erreur lors du démarrage de dispynode (sans --daemon):')
                logger.error(f'Code de retour: {test_process.returncode}')
                if stdout:
                    logger.error(f'Stdout: {stdout}')
                if stderr:
                    logger.error(f'Stderr: {stderr}')
                try:
                    test_process.terminate()
                    test_process.wait(timeout=2)
                except:
                    try:
                        test_process.kill()
                    except:
                        pass
                sys.exit(1)
        # Test OK, arrêter le test
        try:
            test_process.terminate()
            test_process.wait(timeout=2)
        except:
            try:
                test_process.kill()
            except:
                pass

        if FOREGROUND:
            logger.info('✓ Test réussi, démarrage en mode foreground...')
            # Lancer la vraie commande SANS --daemon et SANS --clean, en gardant stdin ouvert
            cmd_no_daemon = cmd.copy()
            if '--daemon' in cmd_no_daemon:
                cmd_no_daemon.remove('--daemon')
            process = subprocess.Popen(
                cmd_no_daemon,
                stdin=subprocess.PIPE,  # garder stdin ouvert pour éviter une sortie immédiate
                env=dispy_env
            )
        else:
            logger.info('✓ Test réussi, démarrage en mode daemon...')
            with open(error_log, 'w') as err_file:
                process = subprocess.Popen(
                    cmd,  # avec --daemon
                    stdout=err_file,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL,
                    text=True,
                    env=dispy_env
                )

        # Attendre un peu pour que dispynode démarre
        time.sleep(3)

        return_code = process.poll()
        if return_code is not None and return_code != 0:
            logger.error(f"✗ dispynode s'est terminé avec le code: {return_code}")
            try:
                if os.path.exists(error_log):
                    with open(error_log, 'r') as f:
                        errors = f.read()
                        if errors:
                            logger.error('Erreurs capturées:')
                            logger.error(errors)
            except:
                pass
            sys.exit(1)

        # Vérifier que dispynode tourne vraiment
        check_cmd = ['pgrep', '-f', f'dispynode.*{local_ip}']
        result = subprocess.run(check_cmd, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            pids = result.stdout.strip().split('\n')
            dispynode_pid = int(pids[0])
            mode_str = 'foreground' if FOREGROUND else 'daemon'
            logger.info(f'✓ dispynode démarré en mode {mode_str} (PID: {dispynode_pid})')
            logger.info('Nœud prêt à recevoir des tâches du JobCluster')
            logger.info(f'  Worker disponible sur: {local_ip}:{NODE_PORT}')
            logger.info('  Scheduler: découverte automatique')
            try:
                if os.path.exists(error_log):
                    os.remove(error_log)
            except:
                pass
        else:
            logger.error("✗ dispynode ne tourne pas après le démarrage")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f'Erreur lors du démarrage: {e}', exc_info=True)
        sys.exit(1)
    
    # Surveiller le processus dispynode indéfiniment
    # Le script doit continuer de tourner tant que dispynode tourne
    logger.info('Surveillance du processus dispynode...')
    logger.info('Worker prêt à recevoir des jobs')
    
    check_count = 0
    while True:
        # Vérifier que dispynode tourne toujours
        check_cmd = ['pgrep', '-f', f'dispynode.*{local_ip}']
        result = subprocess.run(check_cmd, capture_output=True, text=True, timeout=5)
        
        if result.returncode != 0:
            # Le processus dispynode n'existe plus
            logger.error('✗ Processus dispynode s\'est terminé')
            sys.exit(1)
        
        # Afficher un log périodique pour montrer que le worker est actif
        check_count += 1
        if check_count % 6 == 0:  # Toutes les 60 secondes (6 * 10s)
            logger.info(f'Worker actif - dispynode tourne toujours (PID: {dispynode_pid})')
            logger.info('  Scheduler: découverte automatique')
            logger.info(f'  Node: {local_ip}:{NODE_PORT}')
        
        # Attendre avant de vérifier à nouveau
        time.sleep(10)  # Vérifier toutes les 10 secondes
        
except KeyboardInterrupt:
    logger.info('Interruption demandée')
    signal_handler(signal.SIGTERM, None)
except Exception as e:
    logger.error(f'Erreur: {e}', exc_info=True)
    signal_handler(signal.SIGTERM, None)
    sys.exit(1)


