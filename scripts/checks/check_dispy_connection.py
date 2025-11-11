"""
Script pour vérifier la connexion Dispy entre le client et les workers
"""

import sys
import os

# Ajouter le répertoire racine au path Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import dispy
import logging
from inventory.nodes import get_workers, get_master
from config.dispy_config import LOCAL_IP

logging.basicConfig(level=logging.DEBUG)

def test_worker_connection():
    """Teste la connexion à un worker simple"""
    
    def simple_worker(x):
        """Worker de test simple"""
        return x * 2
    
    workers = get_workers()
    master = get_master()
    
    print("="*60)
    print("Test de connexion Dispy")
    print("="*60)
    print(f"\nClient (scheduler): {LOCAL_IP}:{dispy.config.SchedulerPort}")
    print(f"Workers à tester: {workers}")
    print(f"Master: {master}")
    
    print("\nCréation du JobCluster...")
    try:
        cluster = dispy.JobCluster(
            simple_worker,
            nodes=workers,
            ip_addr=LOCAL_IP,
            reentrant=True,
            loglevel=logging.DEBUG
        )
        
        # Attendre que les workers se connectent
        import time
        print("Attente de connexion des workers (5 secondes)...")
        time.sleep(5)
        
        # Vérifier les workers connectés
        connected = 0
        if hasattr(cluster, 'nodes'):
            connected = len(cluster.nodes)
        
        print(f"\nWorkers connectés: {connected}/{len(workers)}")
        
        if connected > 0:
            print("\nDétails des workers:")
            for node in cluster.nodes:
                print(f"   - {node.ip_addr}:{node.port} (status: {node.status})")
            
            # Tester un job simple
            print("\nTest d'un job simple...")
            try:
                job = cluster.submit(42)
                result = job()
                print(f"Résultat: {result} (attendu: 84)")
            except Exception as e:
                print(f"Erreur lors du test: {e}")
        else:
            print("\nAucun worker connecté !")
            print("\nVérifications à faire:")
            print("   1. Les workers (dispynode.py) tournent sur les nœuds")
            print("   2. Les ports 51347/51348 sont ouverts")
            print(f"   3. Les workers doivent se connecter au scheduler sur {LOCAL_IP}:{dispy.config.SchedulerPort}")
            print("   4. Les workers ne sont pas déjà connectés à un autre scheduler")
            print("\n   Pour redémarrer un worker sur un nœud:")
            print("   ssh pi@node6.lan")
            print(f"   sudo pkill -f dispynode.py")
            print(f"   dispynode.py --host {LOCAL_IP} --clean")
        
        print("\nFermeture du cluster...")
        cluster.close()
        
    except Exception as e:
        print(f"\nErreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_worker_connection()


