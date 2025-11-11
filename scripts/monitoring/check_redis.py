#!/usr/bin/env python3
"""
Script pour vérifier la connexion Redis et RedisTimeSeries
"""

import sys
import os

# Ajouter le répertoire racine au PYTHONPATH (2 niveaux au-dessus)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import redis
from config.storage_config import REDIS_HOST, REDIS_PORT


def main():
    print("=" * 60)
    print("Vérification Redis et RedisTimeSeries")
    print("=" * 60)
    
    print(f"\nConfiguration Redis:")
    print(f"  Host: {REDIS_HOST}")
    print(f"  Port: {REDIS_PORT}")
    
    try:
        # Connexion à Redis
        print(f"\n1. Connexion à Redis...")
        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
        
        # Test de connexion
        result = r.ping()
        if result:
            print(f"   ✓ Connexion réussie")
        else:
            print(f"   ✗ Connexion échouée")
            return
            
    except Exception as e:
        print(f"   ✗ Erreur de connexion: {e}")
        print(f"\nVérifie que:")
        print(f"  - Redis est démarré sur {REDIS_HOST}:{REDIS_PORT}")
        print(f"  - Le firewall permet la connexion")
        print(f"  - L'IP est correcte")
        return
    
    # Vérifier les modules Redis
    print(f"\n2. Vérification des modules Redis...")
    try:
        modules = r.execute_command('MODULE', 'LIST')
        print(f"   Modules chargés: {len(modules)}")
        timeseries_loaded = False
        for module in modules:
            if 'timeseries' in str(module).lower():
                timeseries_loaded = True
                print(f"   ✓ RedisTimeSeries est chargé")
                break
        if not timeseries_loaded:
            print(f"   ✗ RedisTimeSeries n'est PAS chargé")
            print(f"   Installe RedisTimeSeries sur {REDIS_HOST}")
    except Exception as e:
        print(f"   ⚠ Impossible de vérifier les modules: {e}")
    
    # Vérifier les clés existantes
    print(f"\n3. Vérification des clés existantes...")
    try:
        all_keys = r.keys('*')
        print(f"   Total clés Redis: {len(all_keys)}")
        
        tick_keys = r.keys('tick:*')
        print(f"   Clés tick:*: {len(tick_keys)}")
        
        if tick_keys:
            print(f"   Exemples de clés:")
            for key in tick_keys[:5]:
                print(f"     - {key}")
        else:
            print(f"   ⚠ Aucune clé tick:* trouvée")
            print(f"   Les données ne sont pas encore enregistrées")
            
    except Exception as e:
        print(f"   ✗ Erreur lors de la vérification des clés: {e}")
    
    # Test de création d'une série
    print(f"\n4. Test de création d'une série RedisTimeSeries...")
    try:
        test_key = "test:timeseries:key"
        # Créer une série de test
        r.execute_command('TS.CREATE', test_key, 'RETENTION', 3600000)
        print(f"   ✓ Série de test créée: {test_key}")
        
        # Ajouter une valeur de test
        import time
        timestamp_ms = int(time.time() * 1000)
        r.execute_command('TS.ADD', test_key, timestamp_ms, 123.45)
        print(f"   ✓ Valeur de test ajoutée")
        
        # Récupérer la valeur
        result = r.execute_command('TS.GET', test_key)
        if result:
            ts, value = result
            print(f"   ✓ Valeur récupérée: {value} (timestamp: {ts})")
        
        # Nettoyer
        r.delete(test_key)
        print(f"   ✓ Série de test supprimée")
        
    except Exception as e:
        print(f"   ✗ Erreur lors du test RedisTimeSeries: {e}")
        if "unknown command" in str(e).lower():
            print(f"   ⚠ RedisTimeSeries n'est pas installé ou chargé")
        else:
            print(f"   Erreur: {e}")
    
    # Vérifier la configuration Redis
    print(f"\n5. Vérification de la configuration Redis...")
    try:
        info = r.info('server')
        print(f"   Version Redis: {info.get('redis_version', 'N/A')}")
        
        # Vérifier si le bind permet les connexions distantes
        config = r.config_get('bind')
        bind = config.get('bind', '')
        print(f"   Bind: {bind}")
        if bind and '0.0.0.0' not in bind and '*' not in bind:
            print(f"   ⚠ Redis n'est peut-être pas accessible depuis les autres machines")
            print(f"   Configure bind 0.0.0.0 dans redis.conf pour permettre les connexions distantes")
            
    except Exception as e:
        print(f"   ⚠ Impossible de vérifier la config: {e}")
    
    print(f"\n" + "=" * 60)
    print("Vérification terminée")
    print("=" * 60)
    
    print(f"\nProchaines étapes:")
    print(f"1. Si RedisTimeSeries n'est pas chargé, installe-le sur {REDIS_HOST}")
    print(f"2. Si les clés sont vides, vérifie que le collector tourne")
    print(f"3. Vérifie les logs du collector pour voir s'il y a des erreurs")
    print(f"4. Vérifie que Redis accepte les connexions distantes (bind 0.0.0.0)")


if __name__ == '__main__':
    main()


