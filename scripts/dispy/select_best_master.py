#!/usr/bin/env python3
"""
Script pour sélectionner automatiquement le meilleur master parmi tous les nœuds.

Évalue chaque nœud selon plusieurs critères:
- Disponibilité (SSH accessible)
- Charge CPU (moins chargé = mieux)
- Mémoire disponible (plus de mémoire = mieux)
- Latence réseau (plus rapide = mieux)
- Uptime (plus stable = mieux)
- État du service dispy_worker (actif = mieux)

Usage:
    conda activate cryptocluster
    python scripts/dispy/select_best_master.py
"""

import sys
import os
import subprocess
import socket
import time
import logging

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    from inventory.nodes import get_workers, get_master, get_storage_node
except ImportError as e:
    print(f"ERREUR: Impossible d'importer les modules nécessaires: {e}")
    print("Assure-toi que l'environnement conda 'cryptocluster' est activé:")
    print("  conda activate cryptocluster")
    sys.exit(1)

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NodeMetrics:
    """Métriques d'un nœud pour l'évaluation"""
    def __init__(self, hostname, ip):
        # hostname: chaîne, ip: chaîne
        self.hostname = hostname
        self.ip = ip
        self.available = False
        self.cpu_load = 100.0  # 0-100, plus bas = mieux
        self.memory_available_percent = 0.0  # 0-100, plus haut = mieux
        self.memory_available_mb = 0.0
        self.latency_ms = 999.0  # millisecondes
        self.uptime_hours = 0.0  # heures
        self.dispy_worker_active = False
        self.error = None
        self.score = 0.0  # Score final


def resolve_hostname(hostname):
    """Résout un hostname en IP"""
    # hostname: chaîne, retourne une IP sous forme de chaîne ou None
    try:
        return socket.gethostbyname(hostname)
    except Exception as e:
        logger.debug(f"Impossible de résoudre {hostname}: {e}")
        return None


def check_ssh_access(hostname, timeout=5):
    """Vérifie si SSH est accessible sur le nœud"""
    # hostname: chaîne, timeout: int secondes
    try:
        if sys.platform == 'win32':
            cmd = f'ssh -o ConnectTimeout={timeout} -o BatchMode=yes -o StrictHostKeyChecking=no pi@{hostname} "echo OK" 2>$null'
        else:
            cmd = f"ssh -o ConnectTimeout={timeout} -o BatchMode=yes -o StrictHostKeyChecking=no pi@{hostname} 'echo OK' 2>/dev/null"
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout + 2)
        return result.returncode == 0 and 'OK' in result.stdout
    except Exception as e:
        logger.debug(f"Erreur SSH pour {hostname}: {e}")
        return False


def measure_latency(hostname, count=1):
    """Mesure la latence réseau moyenne en millisecondes"""
    # hostname: chaîne, count: nombre de paquets ping
    try:
        # Méthode 1: Ping (rapide et fiable)
        if sys.platform == 'win32':
            cmd = f'ping -n {count} -w 2000 {hostname}'
        else:
            cmd = f"ping -c {count} -W 2 {hostname}"
        
        start_time = time.time()
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        ping_time = (time.time() - start_time) * 1000  # temps total en ms
        
        if result.returncode != 0:
            return 999.0
        
        # Parser la sortie de ping
        output = result.stdout
        import re
        
        if sys.platform == 'win32':
            # Windows: chercher toutes les valeurs de temps dans la sortie
            # Format: "Temps = XXms" ou "Time = XXms" ou "Temps moyen = XXms"
            matches = re.findall(r'(\d+)ms', output)
            if matches:
                # Prendre toutes les valeurs et calculer la moyenne
                try:
                    values = [float(m) for m in matches]
                    if values:
                        return sum(values) / len(values)
                except:
                    pass
            # Si pas de match, utiliser le temps total divisé par le nombre de pings
            return ping_time / count
        else:
            # Linux: "min/avg/max/mdev = X.X/X.X/X.X/X.X ms"
            match = re.search(r'min/avg/max.*?= ([\d.]+)/([\d.]+)/([\d.]+)', output)
            if match:
                return float(match.group(2))  # moyenne
            # Fallback: utiliser le temps total
            return ping_time / count
        
    except Exception as e:
        logger.debug(f"Erreur mesure latence pour {hostname}: {e}")
        return 999.0


def get_node_metrics(hostname):
    """Collecte les métriques d'un nœud"""
    # hostname: chaîne, retourne une instance NodeMetrics remplie
    logger.info(f"Évaluation de {hostname}...")
    
    metrics = NodeMetrics(hostname=hostname, ip="")
    
    # Résoudre l'IP
    ip = resolve_hostname(hostname)
    if not ip:
        metrics.error = "Impossible de résoudre le hostname"
        return metrics
    
    metrics.ip = ip
    
    # Vérifier l'accès SSH
    if not check_ssh_access(hostname):
        metrics.error = "SSH inaccessible"
        return metrics
    
    metrics.available = True
    
    # Mesurer la latence (rapide, 1 ping seulement)
    metrics.latency_ms = measure_latency(hostname, count=1)
    
    # Collecter les métriques système via SSH
    # On essaie d'abord avec psutil (plus précis), puis on fait un fallback
    try:
        # Créer un script Python en une ligne pour éviter les problèmes d'encodage
        # On encode le script en base64 pour éviter les problèmes de guillemets
        import base64
        
        remote_script = '''import psutil,time,subprocess;cpu=psutil.cpu_percent(interval=1);mem=psutil.virtual_memory();uptime=(time.time()-psutil.boot_time())/3600;dispy=0;exec("try:\\n r=subprocess.run(['systemctl','is-active','dispy_worker.service'],capture_output=1,timeout=2)\\n dispy=1 if r.returncode==0 and r.stdout.strip()==b'active' else 0\\nexcept:pass");print(f"CPU_LOAD:{cpu}");print(f"MEM_USED_PCT:{mem.percent}");print(f"MEM_AVAIL_MB:{mem.available/(1024*1024)}");print(f"UPTIME_HOURS:{uptime}");print(f"DISPY_ACTIVE:{dispy}")'''
        
        # Encoder en base64 pour éviter les problèmes d'encodage
        script_b64 = base64.b64encode(remote_script.encode('utf-8')).decode('ascii')
        
        # Commande SSH qui décode et exécute le script
        cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{hostname} "python3 -c \\"import base64;exec(base64.b64decode(\\\'{script_b64}\\\').decode(\\\'utf-8\\\'))\\"" 2>&1'
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=15)
        
        if result.returncode == 0:
            # Parser les résultats
            for line in result.stdout.strip().split('\n'):
                if line.startswith('CPU_LOAD:'):
                    metrics.cpu_load = float(line.split(':', 1)[1])
                elif line.startswith('MEM_USED_PCT:'):
                    # psutil.virtual_memory().percent retourne l'utilisation
                    used_pct = float(line.split(':', 1)[1])
                    metrics.memory_available_percent = 100.0 - used_pct
                elif line.startswith('MEM_AVAIL_MB:'):
                    metrics.memory_available_mb = float(line.split(':', 1)[1])
                elif line.startswith('UPTIME_HOURS:'):
                    metrics.uptime_hours = float(line.split(':', 1)[1])
                elif line.startswith('DISPY_ACTIVE:'):
                    metrics.dispy_worker_active = (line.split(':', 1)[1].strip() == '1')
        else:
            logger.debug(f"psutil non disponible sur {hostname}, utilisation de la méthode fallback")
            metrics = get_node_metrics_fallback(hostname, metrics)
    
    except Exception as e:
        logger.debug(f"Erreur avec psutil pour {hostname}: {e}, utilisation de la méthode fallback")
        metrics = get_node_metrics_fallback(hostname, metrics)
    
    return metrics


def get_node_metrics_fallback(hostname, metrics):
    """Méthode alternative pour collecter les métriques sans psutil"""
    # hostname: chaîne, metrics: NodeMetrics déjà partiellement rempli
    try:
        # Utiliser des commandes système basiques (fonctionne sur Linux/Raspberry Pi)
        # CPU: utiliser top ou /proc/loadavg
        cmd_cpu = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{hostname} "cat /proc/loadavg | awk \'{{print $1}}\'" 2>&1'
        result = subprocess.run(cmd_cpu, shell=True, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            try:
                # loadavg est une moyenne sur 1 minute, on multiplie par 100 pour avoir un pourcentage approximatif
                # (c'est une approximation, mais ça donne une idée)
                load = float(result.stdout.strip())
                # Sur un système à 4 cores, loadavg de 2 = 50% utilisation
                # On suppose 4 cores par défaut (à ajuster si besoin)
                metrics.cpu_load = min(100.0, load * 25.0)  # Approximation
            except:
                pass
        
        # Mémoire: utiliser free
        cmd_mem = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{hostname} "free | grep Mem | awk \'{{printf \\"%.1f\\", $3/$2 * 100}}\'" 2>&1'
        result = subprocess.run(cmd_mem, shell=True, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            try:
                used_pct = float(result.stdout.strip())
                metrics.memory_available_percent = 100.0 - used_pct
                # Essayer aussi de récupérer la mémoire disponible en MB
                cmd_mem_mb = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{hostname} "free -m | grep Mem | awk \'{{print $7}}\'" 2>&1'
                result_mb = subprocess.run(cmd_mem_mb, shell=True, capture_output=True, text=True, timeout=5)
                if result_mb.returncode == 0:
                    metrics.memory_available_mb = float(result_mb.stdout.strip())
            except:
                pass
        
        # Uptime: utiliser uptime
        cmd_uptime = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{hostname} "cat /proc/uptime | awk \'{{print $1/3600}}\'" 2>&1'
        result = subprocess.run(cmd_uptime, shell=True, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            try:
                metrics.uptime_hours = float(result.stdout.strip())
            except:
                pass
        
        # Vérifier dispy_worker
        cmd_dispy = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{hostname} "systemctl is-active dispy_worker.service 2>&1"'
        result = subprocess.run(cmd_dispy, shell=True, capture_output=True, text=True, timeout=5)
        if result.returncode == 0 and 'active' in result.stdout:
            metrics.dispy_worker_active = True
    
    except Exception as e:
        logger.debug(f"Erreur fallback pour {hostname}: {e}")
    
    return metrics


def calculate_score(metrics):
    """
    Calcule un score pour le nœud (plus haut = mieux).
    
    Critères:
    - Disponibilité: 30 points (tout ou rien)
    - CPU: 20 points (moins chargé = mieux)
    - Mémoire: 20 points (plus disponible = mieux)
    - Latence: 15 points (plus rapide = mieux)
    - Uptime: 10 points (plus stable = mieux)
    - Dispy worker actif: 5 points (bonus)
    """
    # metrics: NodeMetrics, résultat: float
    if not metrics.available:
        return 0.0
    
    score = 0.0
    
    # Disponibilité (30 points)
    score += 30.0
    
    # CPU (20 points) - moins chargé = mieux
    # 0% charge = 20 points, 100% charge = 0 points
    cpu_score = 20.0 * (1.0 - metrics.cpu_load / 100.0)
    score += max(0.0, cpu_score)
    
    # Mémoire (20 points) - plus disponible = mieux
    # 100% disponible = 20 points, 0% = 0 points
    mem_score = 20.0 * (metrics.memory_available_percent / 100.0)
    score += max(0.0, mem_score)
    
    # Latence (15 points) - plus rapide = mieux
    # 0ms = 15 points, 200ms+ = 0 points (on augmente la tolérance)
    if metrics.latency_ms < 200:
        latency_score = 15.0 * (1.0 - metrics.latency_ms / 200.0)
    else:
        latency_score = 0.0
    score += max(0.0, latency_score)
    
    # Uptime (10 points) - plus stable = mieux
    # 24h+ = 10 points, 0h = 0 points
    if metrics.uptime_hours >= 24:
        uptime_score = 10.0
    elif metrics.uptime_hours > 0:
        uptime_score = 10.0 * (metrics.uptime_hours / 24.0)
    else:
        uptime_score = 0.0
    score += max(0.0, uptime_score)
    
    # Dispy worker actif (5 points bonus)
    if metrics.dispy_worker_active:
        score += 5.0
    
    metrics.score = score
    return score


def evaluate_all_nodes(workers):
    """Évalue tous les nœuds et retourne les métriques"""
    # workers: liste de chaînes (hostnames)
    logger.info("=" * 60)
    logger.info("Évaluation de tous les nœuds candidats")
    logger.info("=" * 60)
    logger.info("")
    
    all_metrics = []
    
    for hostname in workers:
        metrics = get_node_metrics(hostname)
        calculate_score(metrics)
        all_metrics.append(metrics)
        
        # Afficher un résumé
        if metrics.available:
            logger.info(f"  {hostname}: score={metrics.score:.1f}/100, CPU={metrics.cpu_load:.1f}%, "
                       f"Mémoire={metrics.memory_available_percent:.1f}%, Latence={metrics.latency_ms:.1f}ms")
        else:
            logger.warning(f"  {hostname}: Non disponible - {metrics.error}")
    
    return all_metrics


def select_best_master(metrics_list):
    """Sélectionne le meilleur master parmi les métriques"""
    # metrics_list: liste de NodeMetrics
    # Filtrer les nœuds disponibles
    available_nodes = [m for m in metrics_list if m.available]
    
    if not available_nodes:
        logger.error("Aucun nœud disponible !")
        return None
    
    # Trier par score décroissant
    available_nodes.sort(key=lambda x: x.score, reverse=True)
    
    return available_nodes[0]


def print_results(metrics_list, best, current_master):
    """Affiche les résultats de l'évaluation"""
    # metrics_list: liste de NodeMetrics, best: NodeMetrics ou None, current_master: chaîne
    logger.info("")
    logger.info("=" * 60)
    logger.info("RÉSULTATS DE L'ÉVALUATION")
    logger.info("=" * 60)
    logger.info("")
    
    # Trier par score
    sorted_metrics = sorted(metrics_list, key=lambda x: x.score, reverse=True)
    
    logger.info(f"{'Nœud':<20} {'Score':<10} {'CPU%':<8} {'Mémoire%':<10} {'Latence':<10} {'Disponible':<12}")
    logger.info("-" * 80)
    
    for metrics in sorted_metrics:
        status = "✓" if metrics.available else "✗"
        logger.info(f"{metrics.hostname:<20} {metrics.score:<10.1f} {metrics.cpu_load:<8.1f} "
                   f"{metrics.memory_available_percent:<10.1f} {metrics.latency_ms:<10.1f} {status:<12}")
    
    logger.info("")
    
    if best:
        logger.info(f"Meilleur master sélectionné: {best.hostname} ({best.ip})")
        logger.info(f"  Score: {best.score:.1f}/100")
        logger.info(f"  CPU: {best.cpu_load:.1f}%")
        logger.info(f"  Mémoire disponible: {best.memory_available_percent:.1f}% ({best.memory_available_mb:.0f} MB)")
        logger.info(f"  Latence: {best.latency_ms:.1f}ms")
        logger.info(f"  Uptime: {best.uptime_hours:.1f} heures")
        logger.info(f"  Dispy worker: {'Actif' if best.dispy_worker_active else 'Inactif'}")
        
        if best.hostname == current_master:
            logger.info("")
            logger.info("  ℹ Le nœud sélectionné est déjà le master actuel")
        else:
            logger.info("")
            logger.info(f"  ⚠ Le master actuel est {current_master}, le nouveau serait {best.hostname}")
    else:
        logger.error("Aucun master valide trouvé !")


def main():
    """Fonction principale"""
    logger.info("Sélection automatique du meilleur master")
    logger.info("")
    
    # Récupérer la configuration
    workers = get_workers()
    current_master = get_master()
    storage_node = get_storage_node()
    
    logger.info(f"Master actuel: {current_master}")
    logger.info(f"Nœuds candidats: {len(workers)}")
    logger.info("")
    
    # Exclure le nœud de stockage des candidats (optionnel, mais généralement on veut un master dédié)
    # On peut aussi l'inclure, c'est au choix
    candidates = [w for w in workers if w != storage_node] or workers
    
    if not candidates:
        logger.error("Aucun nœud candidat disponible !")
        return 1
    
    # Évaluer tous les nœuds
    metrics_list = evaluate_all_nodes(candidates)
    
    # Sélectionner le meilleur
    best = select_best_master(metrics_list)
    
    # Afficher les résultats
    print_results(metrics_list, best, current_master)
    
    if best:
        logger.info("")
        logger.info("Pour mettre à jour le master, exécute:")
        logger.info(f"  python scripts/dispy/update_master.py {best.hostname}")
        return 0
    else:
        return 1


if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("")
        logger.info("Interruption par l'utilisateur (Ctrl+C)")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Erreur fatale: {e}", exc_info=True)
        sys.exit(1)

