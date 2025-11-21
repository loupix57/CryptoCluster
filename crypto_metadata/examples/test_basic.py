"""
Script de test basique pour vérifier que le module fonctionne
"""

import sys
import os

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig


def test_basic():
    """Test basique de collecte de métadonnées"""
    
    print("Initialisation du service...")
    config = MetadataConfig.get_providers_config()
    service = MetadataService(providers_config=config)
    
    try:
        print("\nTest 1: Collecte pour Bitcoin (BTC)...")
        btc_metadata = service.collect_metadata("BTC", save=False)
        
        # Vérifier les données fusionnées (niveau racine)
        if btc_metadata:
            print(f"✓ Collecte réussie pour BTC")
            
            # Afficher les sources disponibles
            sources = btc_metadata.get("sources", {}) or btc_metadata.get("_raw_sources", {})
            if sources:
                print(f"  - Sources disponibles: {list(sources.keys())}")
            else:
                print(f"  - Sources disponibles: Aucune (données fusionnées uniquement)")
            
            # Afficher les données fusionnées depuis CoinGecko
            if btc_metadata.get("name"):
                print(f"  - Nom: {btc_metadata.get('name')}")
            
            if btc_metadata.get("market_cap"):
                print(f"  - Market Cap: ${btc_metadata.get('market_cap'):,.0f}")
            else:
                print(f"  - Market Cap: N/A")
            
            if btc_metadata.get("current_price"):
                print(f"  - Prix actuel: ${btc_metadata.get('current_price'):,.2f}")
            
            # Vérifier les données brutes de CoinGecko
            if sources and "coingecko" in sources:
                cg_data = sources["coingecko"]
                if cg_data and not cg_data.get("error"):
                    print(f"  - CoinGecko: ✓ Données récupérées")
                elif cg_data and cg_data.get("error"):
                    print(f"  - CoinGecko: ✗ Erreur - {cg_data.get('error')}")
            else:
                # Si pas de sources mais qu'on a des données, CoinGecko a fonctionné
                if btc_metadata.get("name") or btc_metadata.get("market_cap"):
                    print(f"  - CoinGecko: ✓ Données récupérées (fusionnées)")
                else:
                    print(f"  - CoinGecko: ✗ Aucune donnée")
        else:
            print("✗ Échec de la collecte pour BTC (aucune métadonnée retournée)")
        
        print("\nTest 2: Collecte pour Ethereum (ETH)...")
        eth_metadata = service.collect_metadata("ETH", save=False)
        
        if eth_metadata:
            print(f"✓ Collecte réussie pour ETH")
            sources = eth_metadata.get("sources", {}) or eth_metadata.get("_raw_sources", {})
            if sources:
                print(f"  - Sources disponibles: {list(sources.keys())}")
            
            if eth_metadata.get("name"):
                print(f"  - Nom: {eth_metadata.get('name')}")
            
            if eth_metadata.get("market_cap"):
                print(f"  - Market Cap: ${eth_metadata.get('market_cap'):,.0f}")
            
            if eth_metadata.get("current_price"):
                print(f"  - Prix actuel: ${eth_metadata.get('current_price'):,.2f}")
            
            # Vérifier les contrats
            if eth_metadata.get("contract_count", 0) > 0:
                print(f"  - Contrats trouvés: {eth_metadata.get('contract_count')}")
            else:
                print(f"  - Contrats: Aucun (normal pour ETH natif)")
        else:
            print("✗ Échec de la collecte pour ETH (aucune métadonnée retournée)")
        
        print("\nTest 3: Vérification des providers disponibles...")
        from crypto_metadata.core.metadata_factory import MetadataFactory
        providers = MetadataFactory.get_available_providers()
        print(f"  - Providers disponibles: {', '.join(providers)}")
        
        print("\n✓ Tous les tests sont terminés")
        
    except Exception as e:
        print(f"\n✗ Erreur lors des tests: {e}")
        import traceback
        traceback.print_exc()
    finally:
        service.close()


if __name__ == "__main__":
    test_basic()

