#!/usr/bin/env python3
"""
Test Dispy simple sur un seul nœud.
Affiche les logs en temps réel avec stdout et stderr non buffered.
"""

import sys
import os
import time
import logging
import socket
import threading
import subprocess

# Forcer stdout et stderr non buffered pour voir les logs en temps réel
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

# Forcer UTF-8 pour éviter les erreurs Unicode sur Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', line_buffering=True)

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    import dispy
    from config.dispy_config import LOCAL_IP
except ImportError as e:
    print(f"ERREUR: Impossible d'importer les modules necessaires: {e}", file=sys.stderr)
    sys.exit(1)


def get_master_host():
    """Lit le hostname du master depuis nodes.yaml"""
    nodes_file = os.path.join(project_root, 'inventory', 'nodes.yaml')
    if os.path.exists(nodes_file):
        try:
            with open(nodes_file, 'r', encoding='utf-8') as f:
                content = f.read()
                for line in content.split('\n'):
                    if line.strip().startswith('master:'):
                        master_host = line.split(':', 1)[1].strip()
                        return master_host
        except:
            pass
    # Valeur par défaut
    return None

def get_master_ip():
    """Lit l'IP du master depuis nodes.yaml"""
    master_host = get_master_host()
    if master_host:
        try:
            return socket.gethostbyname(master_host)
        except:
            return master_host
    return None

# Configuration du logging avec flush immédiat
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force=True,
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

# Forcer le flush pour que les messages s'affichent immédiatement
for handler in logger.handlers:
    handler.flush()
sys.stdout.flush()
sys.stderr.flush()


def echo_worker(message):
    """Worker ultra-simple : retourne le message avec des infos sur le nœud."""
    import sys
    import traceback
    
    try:
        # Forcer le flush pour voir les logs en temps réel
        print(f"echo_worker: Début d'exécution avec message: {message}", flush=True)
        sys.stdout.flush()
        
        hostname = socket.gethostname()
        pid = os.getpid()
        timestamp = time.time()
        
        result = {
            'success': True,
            'message': message,
            'hostname': hostname,
            'pid': pid,
            'timestamp': timestamp,
            'node_info': f"{hostname} (PID: {pid})"
        }
        
        print(f"echo_worker: Résultat préparé: {result}", flush=True)
        sys.stdout.flush()
        
        return result
    except Exception as e:
        error_msg = str(e)
        traceback.print_exc()
        print(f"echo_worker: ERREUR: {error_msg}", flush=True, file=sys.stderr)
        sys.stderr.flush()
        return {
            'success': False,
            'message': message,
            'error': error_msg
        }


def main():
    """Fonction principale"""
    if len(sys.argv) < 2:
        print("Usage: python test_dispy_single_node.py <node> [scheduler_host]", file=sys.stderr)
        sys.exit(1)
    
    node = sys.argv[1]
    
    # Utiliser le scheduler distant depuis nodes.yaml
    master_host = get_master_host()
    master_ip = get_master_ip()
    
    if not master_host or not master_ip:
        logger.error("ERREUR: Impossible de déterminer le master depuis nodes.yaml")
        logger.error("Spécifie le scheduler avec: python test_dispy_single_node.py <node> <scheduler_host>")
        sys.exit(1)
    
    logger.info(f"Configuration: Scheduler distant sur {master_host} ({master_ip}:9700)")
    logger.info(f"Les workers doivent pointer vers {master_ip} pour se connecter")
    
    logger.info(f"Test avec le nœud: {node}")
    sys.stdout.flush()
    logger.info(f"Scheduler distant: {master_host} ({master_ip}:9700)")
    sys.stdout.flush()
    
    cluster = None
    try:
        logger.info("Creation du cluster...")
        sys.stdout.flush()
        
        # Utiliser SharedJobCluster pour se connecter au scheduler distant
        # Les workers doivent pointer vers l'IP du master (master_ip)
        logger.info(f"Utilisation du scheduler distant sur {master_host} ({master_ip}:9700)")
        logger.info(f"Creation du SharedJobCluster avec scheduler distant...")
        logger.info(f"IMPORTANT: Le worker doit pointer vers {master_ip} pour se connecter")
        sys.stdout.flush()
        
        # SharedJobCluster se connecte à un scheduler distant existant
        # scheduler_host spécifie où tourne le scheduler distant (IP ou hostname)
        cluster = dispy.SharedJobCluster(
            echo_worker,
            nodes=[node],
            scheduler_host=master_ip,  # IP du scheduler distant (sans port)
            reentrant=True,
            loglevel=logging.DEBUG  # Activer les logs détaillés pour le diagnostic
        )
        logger.info("Cluster cree")
        sys.stdout.flush()
        
        logger.info("Attente de 10 secondes pour que le worker se connecte...")
        sys.stdout.flush()
        time.sleep(10)
        
        status = cluster.status()
        connected = len(status.nodes) if hasattr(status, 'nodes') else 0
        logger.info(f"Workers connectes: {connected}/1")
        sys.stdout.flush()
        
        if connected == 0:
            logger.error("ERREUR: Aucun worker connecte !")
            logger.error("Le worker tourne mais ne se connecte pas au scheduler")
            logger.error("")
            logger.error("Diagnostics:")
            logger.error(f"  - Scheduler distant: {master_host} ({master_ip}:9700)")
            logger.error(f"  - Worker attendu: {node}")
            logger.error("")
            logger.error("Causes possibles:")
            logger.error(f"  1. Le worker ne pointe pas vers l'IP du scheduler ({master_ip})")
            logger.error(f"  2. Le worker ne peut pas atteindre le scheduler distant (reseau/firewall)")
            logger.error("  3. Le scheduler distant ne tourne pas sur {master_host}")
            logger.error("  4. Plusieurs processus dispynode (conflits)")
            logger.error("")
            logger.error("Solutions:")
            logger.error(f"  - Verifie que le scheduler tourne: ssh pi@{master_host} 'sudo systemctl status dispy_scheduler'")
            logger.error(f"  - Verifie que le worker pointe vers {master_ip}: ssh pi@{node} 'grep DISPY_SCHEDULER_IP /etc/systemd/system/dispy_worker.service'")
            logger.error(f"  - Configure DISPY_SCHEDULER_IP={master_ip}: ssh pi@{node} 'sudo sed -i \"s|^[[:space:]]*#*[[:space:]]*Environment=DISPY_SCHEDULER_IP=.*|Environment=DISPY_SCHEDULER_IP={master_ip}|\" /etc/systemd/system/dispy_worker.service && sudo systemctl daemon-reload && sudo systemctl restart dispy_worker'")
            logger.error(f"  - Redemarre le worker: ssh pi@{node} 'sudo systemctl restart dispy_worker'")
            logger.error(f"  - Verifie les processus: ssh pi@{node} 'pgrep -af dispynode | wc -l' (devrait etre 1)")
            logger.error(f"  - Teste la connexion depuis le worker: ssh pi@{node} 'nc -zv {master_ip} 9700'")
            sys.stdout.flush()
            sys.exit(1)
        
        logger.info("Soumission d'un job echo...")
        sys.stdout.flush()
        job = cluster.submit("Hello from Dispy test!")
        
        logger.info("Attente du resultat (timeout 15s)...")
        sys.stdout.flush()
        
        # Utiliser un timeout pour eviter le blocage
        # Augmenter le timeout car le job semble s'exécuter mais le résultat ne revient pas
        timeout_seconds = 30
        result_container = {'result': None, 'exception': None}
        
        def get_result():
            try:
                result_container['result'] = job()
            except Exception as e:
                result_container['exception'] = e
        
        thread = threading.Thread(target=get_result)
        thread.daemon = True
        thread.start()
        thread.join(timeout=timeout_seconds)
        
        if thread.is_alive():
            logger.error(f"TIMEOUT apres {timeout_seconds}s en attendant le resultat")
            sys.stdout.flush()
            if hasattr(job, 'status'):
                logger.error(f"   Statut du job: {job.status}")
                logger.error(f"   (Statut 6 = en attente, probleme de communication probable)")
            if hasattr(job, 'exception'):
                logger.error(f"   Exception: {job.exception}")
            
            # Verifier le statut du cluster en detail
            try:
                status = cluster.status()
                logger.error(f"   Workers connectes: {len(status.nodes) if hasattr(status, 'nodes') else 'N/A'}")
                if hasattr(status, 'nodes'):
                    for node_obj in status.nodes:
                        node_info = f"   - Node: {node_obj.name if hasattr(node_obj, 'name') else node_obj}"
                        if hasattr(node_obj, 'status'):
                            node_info += f", Status: {node_obj.status}"
                        if hasattr(node_obj, 'ip_addr'):
                            node_info += f", IP: {node_obj.ip_addr}"
                        if hasattr(node_obj, 'port'):
                            node_info += f", Port: {node_obj.port}"
                        logger.error(node_info)
                        
                        # Verifier si le worker peut recevoir des jobs
                        if hasattr(node_obj, 'avail_cpus'):
                            logger.error(f"     CPUs disponibles: {node_obj.avail_cpus}")
                        if hasattr(node_obj, 'jobs'):
                            logger.error(f"     Jobs en cours: {len(node_obj.jobs) if hasattr(node_obj.jobs, '__len__') else 'N/A'}")
            except Exception as e:
                logger.error(f"   Erreur lors de la verification du cluster: {e}")
            
            # Diagnostic supplementaire
            logger.error("")
            logger.error("   DIAGNOSTIC:")
            logger.error("   Le worker est connecte mais le job reste bloque (statut 6 = en attente).")
            logger.error("   Le job est envoye au worker mais le resultat ne revient pas.")
            logger.error("")
            logger.error("   Causes possibles:")
            logger.error("     1. Firewall bloque la communication bidirectionnelle (worker -> scheduler)")
            logger.error("     2. Le worker ne peut pas renvoyer le resultat au scheduler")
            logger.error("     3. Probleme de ports (scheduler ecoute mais worker ne peut pas repondre)")
            logger.error("     4. Le worker est bloque ou en erreur")
            logger.error("")
            
            # Recuperer automatiquement les logs du worker
            logger.error("   Recuperation des logs du worker...")
            sys.stdout.flush()
            try:
                # Logs du service systemd
                logs_cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{node} "sudo journalctl -u dispy_worker -n 30 --no-pager 2>&1 | tail -20"'
                logs_output = subprocess.run(logs_cmd, shell=True, capture_output=True, text=True, timeout=10)
                if logs_output.returncode == 0 and logs_output.stdout:
                    logger.error("   Logs systemd (dernieres 20 lignes):")
                    for line in logs_output.stdout.strip().split('\n'):
                        if any(keyword in line.lower() for keyword in ['error', 'exception', 'traceback', 'fail', 'timeout', 'job', 'result']):
                            logger.error(f"      {line}")
                        else:
                            logger.error(f"      {line}")
                else:
                    logger.error("      (Impossible de recuperer les logs systemd)")
                
                # Logs du fichier /tmp/dispy_worker.log si existe
                logfile_cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{node} "tail -20 /tmp/dispy_worker.log 2>&1"'
                logfile_output = subprocess.run(logfile_cmd, shell=True, capture_output=True, text=True, timeout=10)
                if logfile_output.returncode == 0 and logfile_output.stdout:
                    logger.error("   Logs fichier (/tmp/dispy_worker.log):")
                    for line in logfile_output.stdout.strip().split('\n'):
                        if any(keyword in line.lower() for keyword in ['error', 'exception', 'traceback', 'fail', 'timeout', 'job', 'result']):
                            logger.error(f"      {line}")
                        else:
                            logger.error(f"      {line}")
                
                # Verifier les processus dispynode
                proc_cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{node} "pgrep -af dispynode 2>&1"'
                proc_output = subprocess.run(proc_cmd, shell=True, capture_output=True, text=True, timeout=10)
                if proc_output.returncode == 0 and proc_output.stdout:
                    proc_count = len([l for l in proc_output.stdout.strip().split('\n') if l.strip()])
                    logger.error(f"   Processus dispynode: {proc_count}")
                    if proc_count > 1:
                        logger.error("      ⚠ ATTENTION: Plusieurs processus dispynode detectes (conflit possible)")
                    for line in proc_output.stdout.strip().split('\n'):
                        if line.strip():
                            logger.error(f"      {line}")
                
                # Tester la connectivite bidirectionnelle
                logger.error("")
                logger.error("   Test de connectivite bidirectionnelle:")
                # Worker -> Scheduler (port 9700)
                test_cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{node} "nc -zv -w 2 {master_ip} 9700 2>&1"'
                test_output = subprocess.run(test_cmd, shell=True, capture_output=True, text=True, timeout=10)
                if test_output.returncode == 0:
                    logger.error(f"      ✓ Worker peut atteindre le scheduler ({master_ip}:9700)")
                else:
                    logger.error(f"      ✗ Worker NE PEUT PAS atteindre le scheduler ({master_ip}:9700)")
                    logger.error(f"         Erreur: {test_output.stderr.strip() if test_output.stderr else 'timeout/refused'}")
                
            except subprocess.TimeoutExpired:
                logger.error("      (Timeout lors de la recuperation des logs)")
            except Exception as e:
                logger.error(f"      (Erreur lors de la recuperation des logs: {e})")
            
            logger.error("")
            logger.error("   Solutions:")
            logger.error(f"     1. Verifie le firewall sur le worker: ssh pi@{node} 'sudo ufw status'")
            logger.error(f"     2. Verifie le firewall sur le scheduler: ssh pi@{master_host} 'sudo ufw status'")
            logger.error(f"     3. Teste la connexion depuis le worker: ssh pi@{node} 'nc -zv {master_ip} 9700'")
            logger.error(f"     4. Verifie que le scheduler tourne: ssh pi@{master_host} 'sudo systemctl status dispy_scheduler'")
            logger.error(f"     5. Redemarre le worker: ssh pi@{node} 'sudo systemctl restart dispy_worker'")
            logger.error(f"     6. Verifie les logs en direct: ssh pi@{node} 'sudo journalctl -u dispy_worker -f'")
            sys.stdout.flush()
            sys.exit(1)
        
        if result_container['exception']:
            logger.error(f"ERREUR: Exception lors de l'execution du job: {result_container['exception']}")
            sys.stdout.flush()
            sys.exit(1)
        
        result = result_container['result']
        
        if result is None:
            logger.error("ERREUR: Le job a retourne None")
            if hasattr(job, 'status'):
                logger.error(f"   Statut: {job.status}")
            if hasattr(job, 'exception'):
                logger.error(f"   Exception: {job.exception}")
            sys.stdout.flush()
            sys.exit(1)
        elif result.get('success'):
            logger.info("SUCCES: Job reussi !")
            logger.info(f"   Message: {result.get('message')}")
            logger.info(f"   Node: {result.get('node_info')}")
            logger.info(f"   Timestamp: {result.get('timestamp')}")
            sys.stdout.flush()
            sys.exit(0)
        else:
            logger.error(f"ERREUR: Job echoue: {result.get('error')}")
            sys.stdout.flush()
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"ERREUR: Erreur lors du test: {e}", exc_info=True)
        sys.stdout.flush()
        sys.exit(1)
    finally:
        if cluster:
            logger.info("Fermeture du cluster...")
            sys.stdout.flush()
            try:
                # Fermer le cluster
                # Note: signal.SIGALRM n'existe pas sur Windows, on utilise juste close()
                cluster.close()
            except SystemExit:
                raise
            except Exception as e:
                logger.warning(f"Erreur lors de la fermeture du cluster: {e}")
                pass


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("")
        logger.info("Interruption par l'utilisateur (Ctrl+C)")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Erreur fatale: {e}", exc_info=True)
        sys.exit(1)

