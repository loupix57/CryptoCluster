"""
Test spécifique pour USDT et les bridges multi-blockchain
"""

import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig


def test_usdt_bridge():
    """Test spécifique pour USDT et la détection des bridges"""
    
    print("Test de détection des bridges pour USDT...")
    print("(Attente de 2 secondes pour éviter le rate limit)")
    time.sleep(2)
    
    config = MetadataConfig.get_providers_config()
    service = MetadataService(providers_config=config)
    
    try:
        # Tester USDT qui est présent sur plusieurs blockchains
        print("\n" + "="*60)
        print("Tether (USDT) - Token multi-blockchain")
        print("="*60)
        
        usdt_metadata = service.collect_metadata("USDT", save=False)
        
        if usdt_metadata:
            print(f"\n✓ Données récupérées pour USDT")
            
            # Platforms
            platforms = usdt_metadata.get("platforms", {})
            if platforms:
                print(f"\n  Plateformes détectées ({len(platforms)}):")
                for platform, address in platforms.items():
                    if address:
                        print(f"    - {platform}: {address[:30]}...")
            
            # Bridges
            bridges = usdt_metadata.get("bridges", [])
            bridge_count = usdt_metadata.get("bridge_count", 0)
            native_chain = usdt_metadata.get("native_chain")
            
            if bridges:
                print(f"\n  Bridges détectés ({bridge_count}):")
                for bridge in bridges:
                    platform_name = bridge.get("platform_name", bridge.get("platform_id", "Unknown"))
                    is_native = " (Native)" if bridge.get("is_native") else ""
                    bridge_type = bridge.get("type", "bridge")
                    address = bridge.get("address", "N/A")
                    print(f"    - {platform_name}: {address[:30]}... [{bridge_type}]{is_native}")
            else:
                print(f"\n  Bridges: Aucun détecté")
                if platforms and len(platforms) > 1:
                    print(f"    ⚠️  {len(platforms)} plateformes détectées mais pas de bridges - à investiguer")
            
            if native_chain:
                print(f"\n  Blockchain native: {native_chain}")
            else:
                print(f"\n  Blockchain native: Non déterminée (USDT est un stablecoin, pas de blockchain native)")
            
            # Afficher les sources disponibles
            sources = usdt_metadata.get("sources", {}) or usdt_metadata.get("_raw_sources", {})
            if sources:
                print(f"\n  Sources de données: {list(sources.keys())}")
        else:
            print("✗ Échec de la collecte pour USDT")
        
        print("\n" + "="*60)
        print("✓ Test terminé")
        
    except Exception as e:
        print(f"\n✗ Erreur: {e}")
        import traceback
        traceback.print_exc()
    finally:
        service.close()


if __name__ == "__main__":
    test_usdt_bridge()

