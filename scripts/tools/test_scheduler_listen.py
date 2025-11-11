#!/usr/bin/env python3
"""
Script minimal pour démarrer le scheduler Dispy et vérifier qu'il écoute sur le port 9700.
Utilisé pour tester la connexion réseau avant le vrai test.
"""
import sys
import os
import time
import logging

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    import dispy
    from config.dispy_config import LOCAL_IP
except ImportError as e:
    print(f"ERREUR: Impossible d'importer les modules: {e}", file=sys.stderr)
    sys.exit(1)

# Créer un cluster minimal juste pour démarrer le scheduler
print(f"Demarrage du scheduler sur {LOCAL_IP}:9700...", flush=True)

def dummy_worker(data):
    return data

try:
    cluster = dispy.JobCluster(
        dummy_worker,
        nodes=[],  # Pas de nodes, juste démarrer le scheduler
        ip_addr=LOCAL_IP,
        loglevel=logging.WARNING
    )
    
    print("Scheduler demarre, attente de 2 secondes...", flush=True)
    time.sleep(2)
    
    # Vérifier que le port est en écoute
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex((LOCAL_IP, 9700))
    sock.close()
    
    if result == 0:
        print("OK: Port 9700 en ecoute", flush=True)
        print("Le scheduler est pret, tu peux maintenant tester la connexion depuis le worker", flush=True)
        print("Appuie sur Ctrl+C pour arreter le scheduler", flush=True)
        
        # Attendre un peu pour permettre le test de connexion
        try:
            time.sleep(10)
        except KeyboardInterrupt:
            pass
    else:
        print(f"ERREUR: Le port 9700 n'est pas accessible (code: {result})", file=sys.stderr, flush=True)
        sys.exit(1)
        
finally:
    if 'cluster' in locals():
        cluster.close()
        print("Scheduler ferme", flush=True)

