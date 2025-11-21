"""
Test pour vérifier la détection des liens entre cryptos
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig
import json


def test_relationships():
    """Test de détection des relations entre cryptos"""
    
    print("Test de détection des liens entre cryptos...")
    config = MetadataConfig.get_providers_config()
    service = MetadataService(providers_config=config)
    
    try:
        # Tester avec Bitcoin (a des wrapped tokens et forks)
        print("\n" + "="*60)
        print("Test 1: Bitcoin (BTC) - Wrapped tokens et forks")
        print("="*60)
        
        btc_metadata = service.collect_metadata("BTC", save=False)
        
        if btc_metadata:
            print(f"\n✓ Données récupérées pour BTC")
            
            # Wrapped tokens
            wrapped = btc_metadata.get("wrapped_tokens", [])
            if wrapped:
                print(f"\n  Wrapped Tokens ({len(wrapped)}):")
                for wt in wrapped:
                    print(f"    - {wt.get('symbol')}: {wt.get('name')} ({wt.get('type')})")
            else:
                print(f"\n  Wrapped Tokens: Aucun détecté")
            
            # Related tokens (forks)
            related = btc_metadata.get("related_tokens", [])
            if related:
                print(f"\n  Tokens liés ({len(related)}):")
                for rel in related:
                    print(f"    - {rel.get('symbol')}: {rel.get('name')} ({rel.get('relation')})")
            else:
                print(f"\n  Tokens liés: Aucun détecté")
            
            # Trading pairs
            pairs = btc_metadata.get("trading_pairs", [])
            if pairs:
                print(f"\n  Paires de trading populaires ({len(pairs)}):")
                for pair in pairs[:5]:  # Afficher les 5 premières
                    print(f"    - {pair.get('pair')} ({pair.get('popularity')})")
        
        # Tester avec Ethereum (a des wrapped tokens)
        print("\n" + "="*60)
        print("Test 2: Ethereum (ETH) - Wrapped tokens et bridges")
        print("="*60)
        
        eth_metadata = service.collect_metadata("ETH", save=False)
        
        if eth_metadata:
            print(f"\n✓ Données récupérées pour ETH")
            
            # Wrapped tokens
            wrapped = eth_metadata.get("wrapped_tokens", [])
            if wrapped:
                print(f"\n  Wrapped Tokens ({len(wrapped)}):")
                for wt in wrapped:
                    print(f"    - {wt.get('symbol')}: {wt.get('name')} ({wt.get('type')})")
            
            # Bridges (tokens sur plusieurs blockchains)
            bridges = eth_metadata.get("bridges", [])
            bridge_count = eth_metadata.get("bridge_count", 0)
            native_chain = eth_metadata.get("native_chain")
            
            if bridges:
                print(f"\n  Bridges ({bridge_count}):")
                for bridge in bridges:
                    platform_name = bridge.get("platform_name", bridge.get("platform_id", "Unknown"))
                    is_native = " (Native)" if bridge.get("is_native") else ""
                    bridge_type = bridge.get("type", "bridge")
                    print(f"    - {platform_name}: {bridge.get('address', 'N/A')[:20]}... [{bridge_type}]{is_native}")
            else:
                print(f"\n  Bridges: Aucun détecté")
            
            if native_chain:
                print(f"\n  Blockchain native: {native_chain}")
            
            # Platforms
            platforms = eth_metadata.get("platforms", {})
            if platforms:
                print(f"\n  Plateformes ({len(platforms)}):")
                for platform, address in platforms.items():
                    if address:
                        print(f"    - {platform}: {address[:20]}...")
        
        # Tester avec un token ERC-20 (USDT - souvent bridgé)
        print("\n" + "="*60)
        print("Test 3: Tether (USDT) - Bridges multi-blockchain")
        print("="*60)
        
        usdt_metadata = service.collect_metadata("USDT", save=False)
        
        if usdt_metadata:
            print(f"\n✓ Données récupérées pour USDT")
            
            # Bridges
            bridges = usdt_metadata.get("bridges", [])
            bridge_count = usdt_metadata.get("bridge_count", 0)
            platforms = usdt_metadata.get("platforms", {})
            native_chain = usdt_metadata.get("native_chain")
            
            if platforms:
                print(f"\n  Plateformes ({len(platforms)}):")
                for platform, address in platforms.items():
                    if address:
                        print(f"    - {platform}: {address[:20]}...")
            
            if bridges:
                print(f"\n  Bridges détectés ({bridge_count}):")
                for bridge in bridges:
                    platform_name = bridge.get("platform_name", bridge.get("platform_id", "Unknown"))
                    is_native = " (Native)" if bridge.get("is_native") else ""
                    bridge_type = bridge.get("type", "bridge")
                    print(f"    - {platform_name}: {bridge.get('address', 'N/A')[:20]}... [{bridge_type}]{is_native}")
            else:
                print(f"\n  Bridges: Aucun détecté (peut nécessiter une clé API CoinGecko)")
            
            if native_chain:
                print(f"\n  Blockchain native: {native_chain}")
        
        print("\n" + "="*60)
        print("✓ Tests terminés")
        
    except Exception as e:
        print(f"\n✗ Erreur: {e}")
        import traceback
        traceback.print_exc()
    finally:
        service.close()


if __name__ == "__main__":
    test_relationships()

