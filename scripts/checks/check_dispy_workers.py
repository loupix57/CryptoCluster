"""
Script pour vérifier les workers Dispy sur les nœuds du cluster
"""

import subprocess
import sys
import os

# Ajouter le répertoire racine du projet au PYTHONPATH
# Ce script est dans scripts/checks/, donc la racine est 2 niveaux au-dessus
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from inventory.nodes import get_workers, get_master

def check_dispy_on_node(node_name):
    """
    Vérifie si dispynode tourne sur un nœud
    
    Args:
        node_name: Nom du nœud (ex: 'node6.lan')
    """
    print(f"\n{'='*60}")
    print(f"Vérification de {node_name}")
    print(f"{'='*60}")
    
    # Vérifier si dispynode tourne
    try:
        # Commande pour vérifier les processus dispy
        cmd = f'ssh pi@{node_name} "ps aux | grep -i dispy | grep -v grep"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0 and result.stdout.strip():
            print(f"dispynode tourne sur {node_name}:")
            print(result.stdout.strip())
        else:
            print(f"dispynode ne tourne PAS sur {node_name}")
            print("   Tu dois démarrer dispynode sur ce nœud")
            
            # Afficher comment démarrer dispynode
            print(f"\n   Pour démarrer dispynode sur {node_name}:")
            print(f"   ssh pi@{node_name}")
            print(f"   dispynode.py --clean")
            print(f"   # Ou en arrière-plan:")
            print(f"   nohup dispynode.py --clean > /tmp/dispynode.log 2>&1 &")
    
    except subprocess.TimeoutExpired:
        print(f"Timeout lors de la connexion à {node_name}")
    except Exception as e:
        print(f"Erreur lors de la vérification de {node_name}: {e}")


def check_dispy_logs(node_name):
    """
    Affiche les logs récents de dispynode sur un nœud
    
    Args:
        node_name: Nom du nœud (ex: 'node6.lan')
    """
    print(f"\n{'='*60}")
    print(f"Logs récents de dispynode sur {node_name}")
    print(f"{'='*60}")
    
    # Vérifier les logs système
    try:
        cmd = f'ssh pi@{node_name} "journalctl -u dispynode -n 20 --no-pager 2>/dev/null || tail -20 /tmp/dispynode.log 2>/dev/null || echo \"Pas de logs trouvés\""'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        
        if result.stdout.strip():
            print(result.stdout.strip())
        else:
            print("Aucun log trouvé")
            print("   dispynode n'est peut-être pas configuré comme service systemd")
            print("   ou les logs ne sont pas redirigés vers /tmp/dispynode.log")
    
    except subprocess.TimeoutExpired:
        print(f"Timeout lors de la récupération des logs")
    except Exception as e:
        print(f"Erreur lors de la récupération des logs: {e}")


def main():
    """Fonction principale"""
    print("="*60)
    print("Vérification des workers Dispy")
    print("="*60)
    
    # Récupérer les workers
    workers = get_workers()
    master = get_master()
    
    print(f"\nWorkers à vérifier: {len(workers)} nœuds")
    print(f"Master (scheduler): {master}")
    
    # Vérifier chaque worker
    for worker in workers:
        check_dispy_on_node(worker)
    
    # Demander quel nœud pour voir les logs
    if len(sys.argv) > 1:
        node_name = sys.argv[1]
        if node_name in workers or node_name == master:
            check_dispy_logs(node_name)
        else:
            print(f"\n{node_name} n'est pas un nœud valide")
            print(f"   Workers: {', '.join(workers)}")
            print(f"   Master: {master}")
    else:
        print(f"\nPour voir les logs d'un nœud spécifique:")
        print(f"   python scripts/checks/check_dispy_workers.py node6.lan")
        print(f"\n   Ou connecte-toi directement:")
        print(f"   ssh pi@node6.lan")
        print(f"   tail -f /tmp/dispynode.log")


if __name__ == "__main__":
    main()


