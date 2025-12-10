#!/usr/bin/env python3
"""
Script pour tester toutes les paires configurées sur Binance
"""

import sys
import os

# Ajouter le répertoire racine au PYTHONPATH
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import ccxt
from config.exchanges_config import get_exchange_config, PRIORITY_SYMBOLS
from datetime import datetime, timedelta

def test_all_pairs():
    """Teste toutes les paires configurées sur Binance"""
    
    print("=" * 80)
    print("TEST DE TOUTES LES PAIRES CONFIGURÉES SUR BINANCE")
    print("=" * 80)
    print()
    
    try:
        # Configuration
        exchange_id = 'binance'
        config = get_exchange_config(exchange_id)
        
        # Créer l'exchange
        print(f"Connexion à {exchange_id}...")
        exchange = ccxt.binance({
            'apiKey': config.get('api_key', ''),
            'secret': config.get('api_secret', ''),
            'enableRateLimit': True,
            'options': {'defaultType': 'spot'}
        })
        
        # Charger les marchés
        print("Chargement des marchés...")
        markets = exchange.load_markets()
        print(f"  {len(markets)} marchés chargés")
        
        # Récupérer les timeframes supportés
        test_timeframes = ['1m', '5m', '1h', '6h']
        if hasattr(exchange, 'timeframes') and exchange.timeframes:
            exchange_timeframes = set(exchange.timeframes.keys())
            print(f"\nTimeframes supportés par Binance: {len(exchange_timeframes)}")
            for tf in test_timeframes:
                if tf in exchange_timeframes:
                    print(f"  ✓ {tf}")
                else:
                    print(f"  ✗ {tf} (non supporté)")
        else:
            print("\n⚠️  Impossible de récupérer les timeframes")
            exchange_timeframes = set()
        
        # Tester toutes les paires
        print(f"\n{'=' * 80}")
        print(f"TEST DE {len(PRIORITY_SYMBOLS)} PAIRES")
        print(f"{'=' * 80}\n")
        
        test_since = int((datetime.now() - timedelta(days=1)).timestamp() * 1000)
        
        results = {
            'available': [],
            'unavailable': [],
            'inactive': [],
            'valid_combinations': [],
            'invalid_combinations': []
        }
        
        for symbol in PRIORITY_SYMBOLS:
            print(f"\n{'─' * 80}")
            print(f"Paire: {symbol}")
            print(f"{'─' * 80}")
            
            # Vérifier si la paire existe
            if symbol not in markets:
                print(f"  ✗ NON DISPONIBLE dans les marchés")
                results['unavailable'].append(symbol)
                
                # Chercher des paires similaires
                base = symbol.split('/')[0] if '/' in symbol else ''
                quote = symbol.split('/')[1] if '/' in symbol else ''
                similar = []
                if base and quote:
                    similar = [s for s in markets.keys() if base in s and quote in s]
                if similar:
                    print(f"    Paires similaires trouvées: {', '.join(similar[:5])}")
                continue
            
            market = markets[symbol]
            is_active = market.get('active', True)
            
            if not is_active:
                print(f"  ⚠️  DISPONIBLE mais INACTIVE")
                results['inactive'].append(symbol)
            else:
                print(f"  ✓ DISPONIBLE et ACTIVE")
                print(f"    Base: {market.get('base', 'N/A')}, Quote: {market.get('quote', 'N/A')}")
                results['available'].append(symbol)
            
            # Tester chaque timeframe
            print(f"\n  Test des timeframes:")
            for timeframe in test_timeframes:
                # Vérifier d'abord si le timeframe est supporté
                if exchange_timeframes and timeframe not in exchange_timeframes:
                    print(f"    {timeframe}: ✗ Non supporté par l'exchange")
                    results['invalid_combinations'].append((symbol, timeframe))
                    continue
                
                try:
                    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=test_since, limit=10)
                    if ohlcv and len(ohlcv) > 0:
                        print(f"    {timeframe}: ✓ OK ({len(ohlcv)} bougies)")
                        results['valid_combinations'].append((symbol, timeframe))
                    else:
                        print(f"    {timeframe}: ✗ Aucune donnée")
                        results['invalid_combinations'].append((symbol, timeframe))
                except Exception as e:
                    error_msg = str(e)
                    # Raccourcir les messages d'erreur longs
                    if len(error_msg) > 60:
                        error_msg = error_msg[:57] + "..."
                    print(f"    {timeframe}: ✗ ERREUR - {error_msg}")
                    results['invalid_combinations'].append((symbol, timeframe))
        
        # Résumé
        print(f"\n{'=' * 80}")
        print("RÉSUMÉ")
        print(f"{'=' * 80}\n")
        
        print(f"Paires disponibles et actives: {len(results['available'])}/{len(PRIORITY_SYMBOLS)}")
        if results['available']:
            print(f"  {', '.join(results['available'])}")
        
        if results['unavailable']:
            print(f"\nPaires non disponibles: {len(results['unavailable'])}")
            print(f"  {', '.join(results['unavailable'])}")
        
        if results['inactive']:
            print(f"\nPaires inactives: {len(results['inactive'])}")
            print(f"  {', '.join(results['inactive'])}")
        
        print(f"\nCombinaisons valides: {len(results['valid_combinations'])}")
        if results['valid_combinations']:
            # Grouper par paire
            by_symbol = {}
            for symbol, tf in results['valid_combinations']:
                if symbol not in by_symbol:
                    by_symbol[symbol] = []
                by_symbol[symbol].append(tf)
            
            for symbol, tfs in sorted(by_symbol.items()):
                print(f"  {symbol}: {', '.join(sorted(tfs))}")
        
        if results['invalid_combinations']:
            print(f"\nCombinaisons invalides: {len(results['invalid_combinations'])}")
            # Grouper par paire
            by_symbol = {}
            for symbol, tf in results['invalid_combinations']:
                if symbol not in by_symbol:
                    by_symbol[symbol] = []
                by_symbol[symbol].append(tf)
            
            for symbol, tfs in sorted(by_symbol.items()):
                print(f"  {symbol}: {', '.join(sorted(tfs))}")
        
        # Fermer l'exchange
        if hasattr(exchange, 'close'):
            try:
                exchange.close()
            except:
                pass
        
        print(f"\n{'=' * 80}")
        print("TEST TERMINÉ")
        print(f"{'=' * 80}\n")
        
    except Exception as e:
        print(f"\n❌ ERREUR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_all_pairs()

