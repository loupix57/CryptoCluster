#!/usr/bin/env python3
"""
Script de test pour vérifier que les modules peuvent être importés sur les workers
"""

import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')

print(f"PYTHONPATH: {sys.path}")
print(f"Working directory: {os.getcwd()}")

try:
    print("Import de exchanges.dispy_storage_workers...")
    import exchanges.dispy_storage_workers
    print("OK: exchanges.dispy_storage_workers importé")
    
    print("Import de exchanges.dispy_workers...")
    import exchanges.dispy_workers
    print("OK: exchanges.dispy_workers importé")
    
    print("Test de collect_ticker_worker...")
    func = exchanges.dispy_storage_workers.collect_ticker_worker
    print(f"OK: collect_ticker_worker trouvé: {func}")
    
    print("\nTous les imports sont OK!")
    
except Exception as e:
    print(f"ERREUR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)


