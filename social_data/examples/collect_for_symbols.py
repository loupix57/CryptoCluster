"""
Exemple de collecte de données sociales pour plusieurs symboles crypto
Utile pour collecter des données en batch
"""

import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from social_data.core.social_service import SocialService


def collect_for_symbols(symbols, output_dir="data/social", limit=50):
    """
    Collecte des données sociales pour une liste de symboles.
    
    Args:
        symbols: Liste de symboles crypto (ex: ['BTC', 'ETH', 'SOL'])
        output_dir: Répertoire de sortie pour sauvegarder les données
        limit: Nombre de résultats par provider et par symbole
    """
    
    # Configuration
    providers_config = {
        "twitter": {
            "bearer_token": os.getenv("TWITTER_BEARER_TOKEN"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        },
        "reddit": {
            "client_id": os.getenv("REDDIT_CLIENT_ID"),
            "client_secret": os.getenv("REDDIT_CLIENT_SECRET"),
            "user_agent": os.getenv("REDDIT_USER_AGENT", "CryptoCluster/0.1.0"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        },
        "articles": {
            "newsapi_key": os.getenv("NEWSAPI_KEY"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        }
    }
    
    # Créer le service
    service = SocialService(providers_config)
    
    # Créer le répertoire de sortie
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"Collecte de données sociales pour {len(symbols)} symboles...")
    print(f"Résultats sauvegardés dans: {output_dir}")
    print()
    
    results_summary = {}
    
    for symbol in symbols:
        print(f"Collecte pour {symbol}...")
        
        try:
            # Rechercher les données
            results = service.search_by_symbol(symbol, limit=limit)
            
            # Sauvegarder dans un fichier JSON
            filename = os.path.join(output_dir, f"{symbol.lower()}_social_data.json")
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            # Compter les résultats
            total_count = 0
            for source, data in results["sources"].items():
                count = data.get("count", 0)
                total_count += count
                print(f"  {source}: {count} résultats")
            
            results_summary[symbol] = {
                "total": total_count,
                "sources": {k: v.get("count", 0) for k, v in results["sources"].items()}
            }
            
            print(f"  Total: {total_count} résultats sauvegardés dans {filename}")
            print()
            
        except Exception as e:
            print(f"  Erreur pour {symbol}: {e}")
            results_summary[symbol] = {"error": str(e)}
            print()
    
    # Sauvegarder un résumé
    summary_file = os.path.join(output_dir, "summary.json")
    summary = {
        "collected_at": datetime.utcnow().isoformat(),
        "symbols": results_summary
    }
    
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    
    print(f"Résumé sauvegardé dans: {summary_file}")
    
    # Afficher le résumé
    print("\n=== Résumé ===")
    for symbol, data in results_summary.items():
        if "error" in data:
            print(f"{symbol}: Erreur - {data['error']}")
        else:
            print(f"{symbol}: {data['total']} résultats totaux")
            for source, count in data["sources"].items():
                if count > 0:
                    print(f"  - {source}: {count}")
    
    # Fermer les connexions
    service.close()
    
    print("\nTerminé!")


if __name__ == "__main__":
    # Symboles à collecter
    symbols = ["BTC", "ETH", "SOL", "BNB", "XRP"]
    
    # Ou depuis les arguments de ligne de commande
    if len(sys.argv) > 1:
        symbols = sys.argv[1].split(",")
    
    collect_for_symbols(symbols)

