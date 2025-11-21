"""
Exemple d'intégration du module crypto_metadata avec la base de données SQLAlchemy
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from database import get_db, init_db
from database.crud import crypto as crud_crypto
from crypto_metadata.core.metadata_service import MetadataService
from crypto_metadata.config.metadata_config import MetadataConfig


def integrate_metadata_to_db():
    """
    Exemple d'intégration : collecte les métadonnées et les sauvegarde en base.
    """
    print("Initialisation de la base de données...")
    init_db()
    
    print("\nCollecte des métadonnées...")
    config = MetadataConfig.get_providers_config()
    service = MetadataService(providers_config=config)
    
    try:
        # Collecter pour quelques cryptos
        symbols = ["BTC", "ETH", "BNB"]
        
        db = next(get_db())
        
        for symbol in symbols:
            print(f"\nCollecte pour {symbol}...")
            metadata = service.collect_metadata(symbol, save=False)
            
            if metadata:
                # Préparer les données pour la base
                metadata_data = {
                    "symbol": metadata.get("symbol"),
                    "name": metadata.get("name"),
                    "coingecko_id": metadata.get("coingecko_id"),
                    "market_cap": metadata.get("market_cap"),
                    "current_price": metadata.get("current_price"),
                    "total_volume": metadata.get("total_volume"),
                    "price_change_24h": metadata.get("price_change_24h"),
                    "description": metadata.get("description"),
                    "homepage": metadata.get("homepage"),
                    "hashing_algorithm": metadata.get("hashing_algorithm"),
                    "consensus_algorithm": metadata.get("consensus_algorithm"),
                    "proof_type": metadata.get("proof_type"),
                    "twitter_handle": metadata.get("twitter_handle"),
                    "github_repo": metadata.get("github_repo"),
                    "categories": metadata.get("categories", []),
                }
                
                # Créer/mettre à jour les métadonnées
                crypto = crud_crypto.create_crypto_metadata(db, metadata_data)
                print(f"  ✓ Métadonnées sauvegardées (ID: {crypto.id})")
                
                # Sauvegarder les contrats
                contracts = metadata.get("contracts", [])
                if contracts:
                    for contract_data in contracts:
                        crud_crypto.create_crypto_contract(db, crypto.id, {
                            "address": contract_data.get("address"),
                            "platform": contract_data.get("platform", "ethereum"),
                            "contract_name": contract_data.get("contract_name"),
                            "verified": contract_data.get("verified"),
                            "creator": contract_data.get("creator"),
                        })
                    print(f"  ✓ {len(contracts)} contrat(s) sauvegardé(s)")
                
                # Sauvegarder les relations
                wrapped_tokens = metadata.get("wrapped_tokens", [])
                for wt in wrapped_tokens:
                    crud_crypto.create_crypto_relationship(db, crypto.id, {
                        "related_symbol": wt.get("symbol"),
                        "relationship_type": "wrapped",
                        "description": wt.get("name"),
                    })
                
                related_tokens = metadata.get("related_tokens", [])
                for rel in related_tokens:
                    crud_crypto.create_crypto_relationship(db, crypto.id, {
                        "related_symbol": rel.get("symbol"),
                        "relationship_type": rel.get("relation", "related"),
                        "description": rel.get("name"),
                    })
                
                if wrapped_tokens or related_tokens:
                    print(f"  ✓ {len(wrapped_tokens) + len(related_tokens)} relation(s) sauvegardée(s)")
        
        print("\n✓ Intégration terminée")
        
        # Afficher ce qui a été sauvegardé
        print("\nRécupération depuis la base...")
        all_metadata = crud_crypto.get_all_crypto_metadata(db)
        print(f"  {len(all_metadata)} crypto(s) en base:")
        for m in all_metadata:
            print(f"    - {m.symbol}: {m.name} (Market Cap: ${m.market_cap:,.0f}" if m.market_cap else f"    - {m.symbol}: {m.name} (Market Cap: N/A)")
        
    finally:
        service.close()


if __name__ == "__main__":
    integrate_metadata_to_db()

