#!/usr/bin/env python3
"""
Script pour mettre à jour le master dans nodes.yaml.

Usage:
    conda activate cryptocluster
    python scripts/dispy/update_master.py node13.lan
    python scripts/dispy/update_master.py --auto  # Sélectionne automatiquement le meilleur
"""

import sys
import os
import argparse
import logging
import yaml

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    from inventory.nodes import get_master, NODES_FILE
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
    """
    Met à jour le master dans nodes.yaml.
    
    Args:
        new_master: Nom d'hôte du nouveau master (ex: 'node13.lan')
    
    Returns:
        True si la mise à jour a réussi, False sinon
    """
    try:
        # Charger la configuration actuelle
        with open(NODES_FILE, 'r') as f:
            config = yaml.safe_load(f)
        
        old_master = config.get('master', 'unknown')
        
        if old_master == new_master:
            logger.info(f"Le master est déjà configuré sur {new_master}")
            return True
        
        # Mettre à jour
        config['master'] = new_master
        
        # Sauvegarder
        with open(NODES_FILE, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        logger.info(f"Master mis à jour: {old_master} -> {new_master}")
        return True
    
    except FileNotFoundError:
        logger.error(f"Fichier de configuration introuvable: {NODES_FILE}")
        return False
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour: {e}", exc_info=True)
        return False


def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(
        description='Met à jour le master dans nodes.yaml'
    )
    parser.add_argument(
        'master',
        nargs='?',
        help='Nom d\'hôte du nouveau master (ex: node13.lan)'
    )
    parser.add_argument(
        '--auto',
        action='store_true',
        help='Sélectionne automatiquement le meilleur master'
    )
    
    args = parser.parse_args()
    
    if args.auto:
        # Importer et utiliser select_best_master
        try:
            # Ajouter le répertoire scripts/dispy au path
            script_dir = os.path.dirname(os.path.abspath(__file__))
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
            
            from select_best_master import evaluate_all_nodes, select_best_master
            from inventory.nodes import get_workers
            
            logger.info("Sélection automatique du meilleur master...")
            workers = get_workers()
            metrics_list = evaluate_all_nodes(workers)
            best = select_best_master(metrics_list)
            
            if not best:
                logger.error("Aucun master valide trouvé !")
                return 1
            
            new_master = best.hostname
            logger.info(f"Meilleur master sélectionné: {new_master}")
        
        except ImportError as e:
            logger.error(f"Impossible d'importer select_best_master: {e}")
            logger.error("Assure-toi que le script select_best_master.py est dans le même répertoire")
            return 1
    
    elif args.master:
        new_master = args.master
    else:
        parser.print_help()
        return 1
    
    # Afficher le master actuel
    current_master = get_master()
    logger.info(f"Master actuel: {current_master}")
    logger.info(f"Nouveau master: {new_master}")
    logger.info("")
    
    # Mettre à jour la configuration
    if update_master_config(new_master):
        logger.info("")
        logger.info("✓ Configuration mise à jour avec succès")
        logger.info("")
        logger.info("Prochaines étapes:")
        logger.info("  1. Mettre à jour le scheduler sur le nouveau master:")
        logger.info(f"     python scripts/dispy/update_master_scheduler.ps1 -MasterHost {new_master}")
        logger.info("  2. Redémarrer le scheduler sur le nouveau master:")
        logger.info(f"     ssh pi@{new_master} 'sudo systemctl restart dispy-master'")
        logger.info("  3. Mettre à jour les workers pour pointer vers le nouveau scheduler:")
        logger.info("     (voir scripts/dispy/update_workers_scheduler.ps1)")
        return 0
    else:
        logger.error("✗ Échec de la mise à jour")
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

