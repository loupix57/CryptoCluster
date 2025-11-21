"""
Exemple d'utilisation basique du module crypto_metadata
"""

from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig
import json


def main():
    """Exemple de collecte de métadonnées"""
    
    # Créer le service avec la configuration
    config = MetadataConfig.get_providers_config()
    service = MetadataService(providers_config=config)
    
    try:
        # Collecter les métadonnées pour Bitcoin
        print("Collecte des métadonnées pour BTC...")
        btc_metadata = service.collect_metadata("BTC", save=True)
        
        print("\n=== Métadonnées BTC ===")
        print(json.dumps(btc_metadata, indent=2, default=str))
        
        # Collecter pour Ethereum
        print("\n\nCollecte des métadonnées pour ETH...")
        eth_metadata = service.collect_metadata("ETH", save=True)
        
        print("\n=== Métadonnées ETH ===")
        print(f"Nom: {eth_metadata.get('name')}")
        print(f"Market Cap: ${eth_metadata.get('market_cap'):,.2f}" if eth_metadata.get('market_cap') else "N/A")
        print(f"Prix actuel: ${eth_metadata.get('current_price'):,.2f}" if eth_metadata.get('current_price') else "N/A")
        print(f"Contrats: {eth_metadata.get('contract_count', 0)}")
        print(f"Brevets: {eth_metadata.get('patent_count', 0)}")
        
        # Collecter pour plusieurs cryptos
        print("\n\nCollecte pour plusieurs cryptos...")
        symbols = ["BTC", "ETH", "BNB", "SOL"]
        all_metadata = service.collect_multiple(symbols, save=True)
        
        print(f"\n=== Résumé ===")
        for symbol, metadata in all_metadata.items():
            if "error" not in metadata:
                print(f"{symbol}: {metadata.get('name')} - Market Cap: ${metadata.get('market_cap'):,.0f}" if metadata.get('market_cap') else f"{symbol}: {metadata.get('name')} - Market Cap: N/A")
        
        # Récupérer depuis le repository
        print("\n\nRécupération depuis le repository...")
        saved_btc = service.get_metadata("BTC")
        if saved_btc:
            print(f"BTC sauvegardé: {saved_btc.get('name')}")
        
    finally:
        service.close()


if __name__ == "__main__":
    main()

