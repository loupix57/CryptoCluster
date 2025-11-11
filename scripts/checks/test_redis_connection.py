#!/usr/bin/env python3
"""
Script simple pour tester la connexion Redis depuis différentes machines
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import redis
import socket

def test_connection(host, port):
    """Test de connexion réseau"""
    print(f"\nTest de connexion réseau vers {host}:{port}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((host, port))
        sock.close()
        if result == 0:
            print(f"   ✓ Port {port} est ouvert sur {host}")
            return True
        else:
            print(f"   ✗ Port {port} est fermé ou inaccessible sur {host}")
            return False
    except socket.gaierror as e:
        print(f"   ✗ Erreur de résolution DNS: {e}")
        return False
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        return False

def test_redis(host, port):
    """Test de connexion Redis"""
    print(f"\nTest de connexion Redis vers {host}:{port}...")
    try:
        r = redis.Redis(host=host, port=port, decode_responses=True, socket_connect_timeout=5)
        result = r.ping()
        if result:
            print(f"   ✓ Connexion Redis réussie")
            return True
        else:
            print(f"   ✗ Connexion Redis échouée")
            return False
    except redis.ConnectionError as e:
        print(f"   ✗ Erreur de connexion Redis: {e}")
        return False
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        return False

def main():
    print("=" * 60)
    print("Test de connexion Redis")
    print("=" * 60)
    
    # Tester différentes adresses
    hosts_to_test = [
        'node8.lan',
        '127.0.0.1',
        'localhost',
    ]
    
    port = 6379
    
    for host in hosts_to_test:
        print(f"\n{'='*60}")
        print(f"Test avec {host}:{port}")
        print(f"{'='*60}")
        
        # Test de connexion réseau d'abord
        network_ok = test_connection(host, port)
        
        if network_ok:
            # Si la connexion réseau fonctionne, tester Redis
            redis_ok = test_redis(host, port)
            
            if redis_ok:
                print(f"\n✓ Connexion Redis OK avec {host}:{port}")
                return
        else:
            print(f"\n✗ Impossible de se connecter à {host}:{port}")
    
    print(f"\n{'='*60}")
    print("Aucune connexion Redis n'a fonctionné")
    print(f"{'='*60}")

if __name__ == '__main__':
    main()


