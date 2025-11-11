"""
Script pour lister tous les exchanges disponibles dans CCXT
Utile pour voir quels exchanges sont supportés

Utilisation:
    python -m exchanges.list_all_exchanges
    ou depuis le répertoire racine:
    python exchanges/list_all_exchanges.py
"""

import sys
import os

# Ajouter le répertoire parent au path pour permettre l'import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from exchanges.exchange_factory import ExchangeFactory

if __name__ == "__main__":
    print("=" * 60)
    print("LISTE DE TOUS LES EXCHANGES DISPONIBLES DANS CCXT")
    print("=" * 60)
    
    # Récupérer tous les exchanges
    exchanges = ExchangeFactory.get_all_ccxt_exchanges()
    
    print(f"\nNombre total d'exchanges: {len(exchanges)}")
    print("\nListe complète:")
    print("-" * 60)
    
    # Afficher par colonnes (3 colonnes)
    cols = 3
    for i in range(0, len(exchanges), cols):
        row = exchanges[i:i+cols]
        # Formater chaque élément pour avoir la même largeur
        formatted = [f"{ex:<20}" for ex in row]
        print("  ".join(formatted))
    
    print("\n" + "=" * 60)
    print("Pour utiliser un exchange:")
    print("  from exchanges.exchange_manager import ExchangeManager")
    print("  manager = ExchangeManager()")
    print("  exchange = manager.register_exchange('binance')  # ou n'importe quel autre")
    print("=" * 60)

