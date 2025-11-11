#!/usr/bin/env python3
"""
Script pour découvrir les paires disponibles et les cycles d'arbitrage
"""

import logging
import sys
from exchanges.arbitrage_detector import ArbitrageDetector
from config.exchanges_config import get_exchange_config, PRIORITY_SYMBOLS

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Fonction principale."""
    print("=" * 60)
    print("Découverte des paires disponibles et cycles d'arbitrage")
    print("=" * 60)
    
    exchange_id = 'binance'
    config = get_exchange_config(exchange_id)
    
    # Initialiser le détecteur
    detector = ArbitrageDetector(exchange_id, config)
    
    if not detector.initialize():
        print(f"\n❌ Erreur : Impossible de se connecter à {exchange_id}")
        sys.exit(1)
    
    print(f"\n✅ Connecté à {exchange_id}")
    print(f"📊 Total de paires disponibles : {len(detector.available_pairs)}")
    
    # Filtrer les paires désirées
    print(f"\n🔍 Filtrage des paires désirées ({len(PRIORITY_SYMBOLS)} paires)...")
    available_pairs = detector.filter_desired_pairs(PRIORITY_SYMBOLS)
    
    print(f"\n✅ Paires disponibles : {len(available_pairs)}/{len(PRIORITY_SYMBOLS)}")
    
    # Afficher les paires par catégorie
    pairs_by_quote = detector.get_available_pairs_by_quote(['USDT', 'EUR', 'BTC', 'ETH'])
    
    print("\n📈 Paires par quote asset :")
    for quote, pairs in pairs_by_quote.items():
        print(f"  {quote}: {len(pairs)} paires")
        if len(pairs) <= 10:
            print(f"    {', '.join(pairs)}")
        else:
            print(f"    {', '.join(pairs[:10])} ... (+{len(pairs)-10} autres)")
    
    # Paires croisées
    cross_pairs = detector.get_cross_pairs(['BTC', 'ETH', 'XRP', 'BNB', 'SOL', 'ADA', 'DOT'])
    print(f"\n🔄 Paires croisées : {len(cross_pairs)}")
    if cross_pairs:
        print(f"  {', '.join(cross_pairs[:20])}")
        if len(cross_pairs) > 20:
            print(f"  ... (+{len(cross_pairs)-20} autres)")
    
    # Trouver les cycles d'arbitrage
    print("\n🔁 Recherche de cycles d'arbitrage...")
    
    cycles_eur = detector.find_arbitrage_cycles(start_asset='EUR', min_cycle_length=3, max_cycle_length=4)
    cycles_usdt = detector.find_arbitrage_cycles(start_asset='USDT', min_cycle_length=3, max_cycle_length=4)
    
    print(f"\n✅ Cycles trouvés :")
    print(f"  EUR : {len(cycles_eur)} cycles")
    print(f"  USDT: {len(cycles_usdt)} cycles")
    
    if cycles_eur:
        print("\n💶 Cycles EUR (exemples) :")
        for i, cycle in enumerate(cycles_eur[:10], 1):
            cycle_str = ' → '.join(cycle)
            print(f"  {i}. {cycle_str}")
    
    if cycles_usdt:
        print("\n💵 Cycles USDT (exemples) :")
        for i, cycle in enumerate(cycles_usdt[:10], 1):
            cycle_str = ' → '.join(cycle)
            print(f"  {i}. {cycle_str}")
    
    # Paires recommandées pour la collecte
    print("\n📋 Paires recommandées pour la collecte :")
    recommended = detector.get_all_available_pairs_for_collection()
    print(f"  Total : {len(recommended)} paires")
    print(f"  {', '.join(recommended[:30])}")
    if len(recommended) > 30:
        print(f"  ... (+{len(recommended)-30} autres)")
    
    print("\n" + "=" * 60)
    print("✅ Découverte terminée")
    print("=" * 60)


if __name__ == '__main__':
    main()


