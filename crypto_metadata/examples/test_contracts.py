"""
Test spécifique pour vérifier la récupération des contrats blockchain
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig


def test_contracts():
    """Test de collecte pour des tokens avec contrats ERC-20"""
    
    print("Test de collecte pour tokens ERC-20 avec contrats...")
    config = MetadataConfig.get_providers_config()
    service = MetadataService(providers_config=config)
    
    try:
        # Tokens ERC-20 qui ont des contrats sur Ethereum
        tokens = ["USDT", "USDC", "DAI", "LINK", "UNI"]
        
        for token in tokens:
            print(f"\n{'='*60}")
            print(f"Collecte pour {token}...")
            print(f"{'='*60}")
            
            metadata = service.collect_metadata(token, save=False)
            
            if metadata:
                print(f"✓ Données récupérées")
                
                # Informations générales
                if metadata.get("name"):
                    print(f"  Nom: {metadata.get('name')}")
                
                if metadata.get("market_cap"):
                    print(f"  Market Cap: ${metadata.get('market_cap'):,.0f}")
                
                if metadata.get("current_price"):
                    print(f"  Prix: ${metadata.get('current_price'):,.4f}")
                
                # Contrats blockchain
                contracts = metadata.get("contracts", [])
                contract_count = metadata.get("contract_count", 0)
                
                print(f"  Contrats trouvés: {contract_count}")
                
                if contracts:
                    for i, contract in enumerate(contracts, 1):
                        print(f"\n  Contrat #{i}:")
                        print(f"    Adresse: {contract.get('address', 'N/A')}")
                        print(f"    Nom: {contract.get('contract_name', 'N/A')}")
                        print(f"    Vérifié: {'Oui' if contract.get('verified') else 'Non'}")
                        
                        if contract.get("creator"):
                            print(f"    Créateur: {contract.get('creator')}")
                        
                        if contract.get("creation_timestamp"):
                            from datetime import datetime
                            creation_date = datetime.fromtimestamp(contract.get("creation_timestamp"))
                            print(f"    Date création: {creation_date.strftime('%Y-%m-%d %H:%M:%S')}")
                else:
                    print(f"  Aucun contrat trouvé (peut nécessiter une clé API Etherscan)")
            else:
                print(f"✗ Échec de la collecte")
        
        print(f"\n{'='*60}")
        print("✓ Tests terminés")
        
    except Exception as e:
        print(f"\n✗ Erreur: {e}")
        import traceback
        traceback.print_exc()
    finally:
        service.close()


if __name__ == "__main__":
    test_contracts()

