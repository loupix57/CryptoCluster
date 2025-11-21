"""
Script d'initialisation de la base de données

Crée toutes les tables et peut peupler avec des données de base.
"""

import sys
import os

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from database import Base, engine, init_db
from database.models import *  # Importe tous les modèles

def main():
    """Initialise la base de données."""
    print("Initialisation de la base de données...")
    
    # Créer toutes les tables
    init_db()
    
    print("✓ Base de données initialisée avec succès")
    print(f"  Fichier: {engine.url}")

if __name__ == "__main__":
    main()

