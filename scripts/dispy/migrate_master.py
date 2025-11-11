#!/usr/bin/env python3
"""
Script de migration complète pour changer de master.

Ce script:
1. Évalue tous les nœuds et sélectionne le meilleur master
2. Met à jour nodes.yaml
3. Met à jour le scheduler sur le nouveau master
4. Redémarre le scheduler
5. Met à jour les workers pour pointer vers le nouveau scheduler (optionnel)

Usage:
    conda activate cryptocluster
    python scripts/dispy/migrate_master.py [--new-master node13.lan] [--update-workers]
"""

import sys
import os
import subprocess
import argparse
import logging
import time

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    from inventory.nodes import get_master, get_workers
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


def update_master_config(new_master: str) -> bool:
    """Met à jour le master dans nodes.yaml"""
    try:
        from scripts.dispy.update_master import update_master_config as update_func
        return update_func(new_master)
    except ImportError:
        # Fallback: mettre à jour directement
        import yaml
        from inventory.nodes import NODES_FILE
        
        with open(NODES_FILE, 'r') as f:
            config = yaml.safe_load(f)
        
        config['master'] = new_master
        
        with open(NODES_FILE, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        return True


def update_scheduler_on_master(master_host: str) -> bool:
    """Met à jour le scheduler sur le master"""
    logger.info(f"Mise à jour du scheduler sur {master_host}...")
    
    # Vérifier si le script PowerShell existe
    script_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'update_master_scheduler.ps1'
    )
    
    if not os.path.exists(script_path):
        logger.warning(f"Script update_master_scheduler.ps1 introuvable: {script_path}")
        logger.info("Tu devras mettre à jour le scheduler manuellement")
        return False
    
    try:
        # Exécuter le script PowerShell
        if sys.platform == 'win32':
            cmd = f'pwsh -File "{script_path}" -MasterHost {master_host}'
        else:
            # Sur Linux/Mac, on peut essayer avec pwsh si disponible
            cmd = f'pwsh -File "{script_path}" -MasterHost {master_host}'
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            logger.info("✓ Scheduler mis à jour")
            return True
        else:
            logger.warning(f"Erreur lors de la mise à jour du scheduler: {result.stderr}")
            return False
    
    except Exception as e:
        logger.warning(f"Erreur lors de l'exécution du script: {e}")
        return False


def restart_scheduler(master_host: str) -> bool:
    """Redémarre le scheduler sur le master"""
    logger.info(f"Redémarrage du scheduler sur {master_host}...")
    
    try:
        cmd = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{master_host} "sudo systemctl restart dispy-master"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            logger.info("✓ Scheduler redémarré")
            
            # Attendre un peu et vérifier le statut
            time.sleep(3)
            cmd_status = f'ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{master_host} "sudo systemctl is-active dispy-master"'
            result_status = subprocess.run(cmd_status, shell=True, capture_output=True, text=True, timeout=10)
            
            if 'active' in result_status.stdout:
                logger.info("✓ Scheduler actif")
                return True
            else:
                logger.warning("⚠ Scheduler redémarré mais statut incertain")
                return False
        else:
            logger.warning(f"Erreur lors du redémarrage: {result.stderr}")
            return False
    
    except Exception as e:
        logger.warning(f"Erreur lors du redémarrage: {e}")
        return False


def update_workers_scheduler(old_master: str, new_master: str, workers: list) -> bool:
    """Met à jour les workers pour pointer vers le nouveau scheduler"""
    logger.info(f"Mise à jour des workers pour pointer vers {new_master}...")
    
    # Résoudre l'IP du nouveau master
    try:
        import socket
        new_master_ip = socket.gethostbyname(new_master)
    except Exception as e:
        logger.error(f"Impossible de résoudre {new_master}: {e}")
        return False
    
    logger.info(f"IP du nouveau scheduler: {new_master_ip}")
    
    success_count = 0
    for worker in workers:
        if worker == new_master:
            # Le nouveau master n'a pas besoin d'être mis à jour (il est le scheduler)
            continue
        
        logger.info(f"  Mise à jour de {worker}...")
        
        try:
            # Mettre à jour la variable d'environnement DISPY_SCHEDULER_IP dans le service
            # On doit modifier le fichier de service systemd
            cmd = f'''ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no pi@{worker} "sudo sed -i 's|Environment=DISPY_SCHEDULER_IP=.*|Environment=DISPY_SCHEDULER_IP={new_master_ip}|' /etc/systemd/system/dispy_worker.service && sudo systemctl daemon-reload && sudo systemctl restart dispy_worker && echo OK"'''
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            if 'OK' in result.stdout:
                logger.info(f"    ✓ {worker} mis à jour")
                success_count += 1
            else:
                logger.warning(f"    ⚠ {worker}: {result.stderr}")
        
        except Exception as e:
            logger.warning(f"    ⚠ {worker}: {e}")
    
    logger.info(f"Workers mis à jour: {success_count}/{len(workers)}")
    return success_count > 0


def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(
        description='Migration complète vers un nouveau master'
    )
    parser.add_argument(
        '--new-master',
        help='Nom d\'hôte du nouveau master (ex: node13.lan). Si non fourni, sélection automatique.'
    )
    parser.add_argument(
        '--update-workers',
        action='store_true',
        help='Met à jour les workers pour pointer vers le nouveau scheduler'
    )
    parser.add_argument(
        '--skip-scheduler-update',
        action='store_true',
        help='Ignore la mise à jour du scheduler (pour tests)'
    )
    
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("Migration du master Dispy")
    logger.info("=" * 60)
    logger.info("")
    
    # Récupérer la configuration actuelle
    current_master = get_master()
    workers = get_workers()
    
    logger.info(f"Master actuel: {current_master}")
    logger.info(f"Workers: {len(workers)}")
    logger.info("")
    
    # Déterminer le nouveau master
    if args.new_master:
        new_master = args.new_master
        logger.info(f"Nouveau master (spécifié): {new_master}")
    else:
        logger.info("Sélection automatique du meilleur master...")
        try:
            # Ajouter le répertoire scripts/dispy au path
            script_dir = os.path.dirname(os.path.abspath(__file__))
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
            
            from select_best_master import evaluate_all_nodes, select_best_master
            
            metrics_list = evaluate_all_nodes(workers)
            best = select_best_master(metrics_list)
            
            if not best:
                logger.error("Aucun master valide trouvé !")
                return 1
            
            new_master = best.hostname
            logger.info(f"Nouveau master (sélectionné): {new_master}")
        
        except ImportError as e:
            logger.error(f"Impossible d'importer select_best_master: {e}")
            return 1
    
    if new_master == current_master:
        logger.info("")
        logger.info("ℹ Le master sélectionné est déjà le master actuel")
        logger.info("Aucune migration nécessaire")
        return 0
    
    logger.info("")
    logger.info("=" * 60)
    logger.info("Début de la migration")
    logger.info("=" * 60)
    logger.info("")
    
    # Étape 1: Mettre à jour nodes.yaml
    logger.info("Étape 1/4: Mise à jour de nodes.yaml...")
    if not update_master_config(new_master):
        logger.error("✗ Échec de la mise à jour de nodes.yaml")
        return 1
    logger.info("✓ nodes.yaml mis à jour")
    logger.info("")
    
    # Étape 2: Mettre à jour le scheduler sur le nouveau master
    if not args.skip_scheduler_update:
        logger.info("Étape 2/4: Mise à jour du scheduler sur le nouveau master...")
        update_scheduler_on_master(new_master)
        logger.info("")
    
    # Étape 3: Redémarrer le scheduler
    if not args.skip_scheduler_update:
        logger.info("Étape 3/4: Redémarrage du scheduler...")
        restart_scheduler(new_master)
        logger.info("")
    
    # Étape 4: Mettre à jour les workers (optionnel)
    if args.update_workers:
        logger.info("Étape 4/4: Mise à jour des workers...")
        update_workers_scheduler(current_master, new_master, workers)
        logger.info("")
    else:
        logger.info("Étape 4/4: Mise à jour des workers (ignorée)")
        logger.info("  Utilise --update-workers pour mettre à jour les workers")
        logger.info("")
    
    logger.info("=" * 60)
    logger.info("Migration terminée")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Prochaines étapes:")
    logger.info("  1. Vérifier que le scheduler tourne sur le nouveau master:")
    logger.info(f"     ssh pi@{new_master} 'sudo systemctl status dispy-master'")
    logger.info("  2. Si nécessaire, mettre à jour les workers:")
    logger.info(f"     python scripts/dispy/migrate_master.py --new-master {new_master} --update-workers")
    logger.info("  3. Tester la connexion:")
    logger.info("     python scripts/tools/test_all_dispy_nodes.py")
    logger.info("")
    
    return 0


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

