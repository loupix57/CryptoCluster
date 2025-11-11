#!/usr/bin/env python3
"""
Script pour créer sitecustomize.py sur les workers
Ce fichier est exécuté automatiquement au démarrage de Python,
avant que Dispy n'essaie d'importer les modules.
"""

import sys
import os

SITECUSTOMIZE_CONTENT = '''# Sitecustomize.py pour CryptoCluster
# Ce fichier est exécuté automatiquement au démarrage de Python
# pour ajouter /opt/cryptocluster au PYTHONPATH

import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH si disponible
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')
'''

def get_site_packages():
    """Trouve le répertoire site-packages de Python"""
    import site
    # site.getsitepackages() retourne une liste de chemins
    # On prend le premier (généralement le site-packages système)
    site_packages = site.getsitepackages()
    if site_packages:
        return site_packages[0]
    # Fallback: chercher manuellement
    for path in sys.path:
        if 'site-packages' in path:
            return path
    return None

def main():
    site_packages = get_site_packages()
    if not site_packages:
        print("ERREUR: Impossible de trouver site-packages")
        sys.exit(1)
    
    sitecustomize_path = os.path.join(site_packages, 'sitecustomize.py')
    
    print(f"Création de {sitecustomize_path}...")
    try:
        with open(sitecustomize_path, 'w') as f:
            f.write(SITECUSTOMIZE_CONTENT)
        print(f"OK: sitecustomize.py créé")
        print(f"   Contenu: {len(SITECUSTOMIZE_CONTENT)} caractères")
    except Exception as e:
        print(f"ERREUR: Impossible de créer sitecustomize.py: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()

