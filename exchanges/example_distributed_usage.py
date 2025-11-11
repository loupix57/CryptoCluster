"""
Exemple d'utilisation de l'orchestrateur distribué
Collecte, stockage et calculs de stratégies distribués sur plusieurs Pi
"""

import logging
from exchanges.distributed_collector import DistributedCollector

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Configuration depuis les fichiers de config
from inventory.nodes import get_workers

# Nœuds du cluster (par défaut: node8.lan)
CLUSTER_NODES = get_workers()


def example_simple_collect():
    """Exemple simple : collecte de tickers."""
    print("=== Exemple : Collecte simple ===")
    
    # Utilise les valeurs par défaut depuis config/storage_config.py
    collector = DistributedCollector()
    
    try:
        collector.start()
        
        # Collecter en continu (toutes les 5 secondes)
        print("Collecte en cours... (Ctrl+C pour arrêter)")
        collector.collect_tickers_continuous(interval_seconds=5)
        
    except KeyboardInterrupt:
        print("\nArrêt demandé...")
    finally:
        collector.stop()


def example_sync_to_influx():
    """Exemple : synchronisation RedisTimeSeries → InfluxDB."""
    print("=== Exemple : Synchronisation ===")
    
    # Utilise les valeurs par défaut depuis config/storage_config.py
    collector = DistributedCollector()
    
    try:
        collector.start()
        
        # Synchroniser les dernières 5 minutes
        results = collector.sync_to_influxdb(lookback_minutes=5)
        
        print(f"Synchronisation terminée : {len(results)} résultats")
        for result in results:
            if result.get('success'):
                print(f"  ✓ {result['exchange_id']}/{result['symbol']}: "
                      f"{result.get('points_written', 0)} points")
        
    finally:
        collector.stop()


def example_calculate_strategies():
    """Exemple : calcul de stratégies distribuées."""
    print("=== Exemple : Calcul de stratégies ===")
    
    # Utilise les valeurs par défaut depuis config/storage_config.py
    collector = DistributedCollector()
    
    try:
        collector.start()
        
        # Calculer RSI pour toutes les paires
        signals = collector.calculate_strategies_distributed(
            indicator_type='RSI',
            timeframe='1m',
            lookback=14
        )
        
        print("\nSignaux générés :")
        for symbol, indicators in signals.items():
            for indicator, data in indicators.items():
                signal = data['signal']
                if signal != 'HOLD':
                    print(f"  🚨 {symbol}: {signal} (RSI={data.get('value', 'N/A')})")
        
    finally:
        collector.stop()


def example_full_pipeline():
    """Exemple complet : pipeline de bout en bout."""
    print("=== Exemple : Pipeline complet ===")
    print("Collecte → Sync → Bougies → Stratégies")
    print("(Appuie sur Ctrl+C pour arrêter)\n")
    
    # Utilise les valeurs par défaut depuis config/storage_config.py
    collector = DistributedCollector()
    
    try:
        # Démarrer le pipeline complet
        # - Collecte continue toutes les secondes
        # - Sync et calculs toutes les 60 secondes
        collector.run_full_pipeline(
            collect_interval=1,
            sync_interval=60
        )
        
    except KeyboardInterrupt:
        print("\nArrêt demandé...")
    finally:
        collector.stop()


def example_context_manager():
    """Exemple avec context manager (recommandé)."""
    print("=== Exemple : Context Manager ===")
    
    # Utilisation avec 'with' pour gestion automatique
    # Utilise les valeurs par défaut depuis config/storage_config.py
    with DistributedCollector() as collector:
        
        # Synchroniser une fois
        results = collector.sync_to_influxdb(lookback_minutes=1)
        print(f"Sync terminée : {len(results)} résultats")
        
        # Calculer les bougies
        candles = collector.calculate_candles_distributed(timeframe='1m')
        print(f"Bougies créées : {len(candles)}")
        
        # Calculer les stratégies
        signals = collector.calculate_strategies_distributed(indicator_type='RSI')
        print(f"Signaux calculés : {len(signals)} symboles")
    
    # Le collector est automatiquement arrêté ici


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        example = sys.argv[1]
        
        if example == 'collect':
            example_simple_collect()
        elif example == 'sync':
            example_sync_to_influx()
        elif example == 'strategies':
            example_calculate_strategies()
        elif example == 'pipeline':
            example_full_pipeline()
        elif example == 'context':
            example_context_manager()
        else:
            print("Usage: python example_distributed_usage.py [collect|sync|strategies|pipeline|context]")
    else:
        # Exemple par défaut
        print("Exécution de l'exemple avec context manager...")
        example_context_manager()

