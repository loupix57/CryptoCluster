"""
Exemple basique d'utilisation du module social_data
"""

import os
import sys
from datetime import datetime, timedelta

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

# Charger les variables d'environnement depuis .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv non installé, utiliser les variables d'environnement système
    pass

# Importer les providers pour qu'ils soient enregistrés dans la factory
import social_data.providers  # noqa: F401

from social_data.core.social_service import SocialService


def main():
    """
    Exemple de recherche de données sociales pour une crypto.
    """
    
    # Configuration des providers depuis les variables d'environnement
    providers_config = {
        "twitter": {
            "bearer_token": os.getenv("TWITTER_BEARER_TOKEN"),
            "client_id": os.getenv("TWITTER_CLIENT_ID"),  # OAuth 2.0
            "client_secret": os.getenv("TWITTER_CLIENT_SECRET"),  # OAuth 2.0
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
        },
        "cryptopanic": {
            "api_key": os.getenv("CRYPTOPANIC_API_KEY"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        },
        "coingecko_news": {
            "api_key": os.getenv("COINGECKO_API_KEY"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        },
        "reddit_crypto": {
            "client_id": os.getenv("REDDIT_CLIENT_ID"),
            "client_secret": os.getenv("REDDIT_CLIENT_SECRET"),
            "user_agent": os.getenv("REDDIT_USER_AGENT", "CryptoCluster/0.1.0"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        }
    }
    
    # Vérifier les clés API
    print("Vérification des clés API...")
    missing_keys = []
    
    # Twitter : Bearer Token OU Client ID/Secret
    has_twitter_bearer = os.getenv("TWITTER_BEARER_TOKEN")
    has_twitter_oauth = os.getenv("TWITTER_CLIENT_ID") and os.getenv("TWITTER_CLIENT_SECRET")
    if not has_twitter_bearer and not has_twitter_oauth:
        missing_keys.append("TWITTER_BEARER_TOKEN ou (TWITTER_CLIENT_ID + TWITTER_CLIENT_SECRET)")
    
    if not os.getenv("REDDIT_CLIENT_ID"):
        missing_keys.append("REDDIT_CLIENT_ID (optionnel)")
    if not os.getenv("NEWSAPI_KEY"):
        missing_keys.append("NEWSAPI_KEY (optionnel)")
    
    # CryptoPanic fonctionne sans clé API (avec limites)
    # CoinGecko News fonctionne sans clé API (avec limites)
    
    if missing_keys:
        print(f"⚠️  Clés API manquantes: {', '.join(missing_keys)}")
        print("   Les providers correspondants ne seront pas disponibles.")
        print("   Pour tester, ajoute les clés dans le fichier .env")
        print("   Voir env_example.txt pour la configuration\n")
    
    # Créer le service
    service = SocialService(providers_config)
    
    available_providers = service.get_providers()
    print(f"Providers disponibles: {available_providers if available_providers else 'Aucun (clés API manquantes)'}")
    print()
    
    if not available_providers:
        print("❌ Aucun provider disponible. Impossible de faire des recherches.")
        print("\nPour activer les providers:")
        print("1. Copie env_example.txt vers .env")
        print("2. Ajoute tes clés API dans .env")
        print("3. Relance ce script")
        service.close()
        return
    
    # Exemple 1 : Recherche simple pour Bitcoin
    print("=== Recherche pour Bitcoin ===")
    results = service.search_by_symbol("BTC", limit=10)
    
    for source, data in results["sources"].items():
        print(f"\n{source.upper()}:")
        print(f"  Nombre de résultats: {data.get('count', 0)}")
        
        if "error" in data:
            print(f"  Erreur: {data['error']}")
        else:
            # Afficher quelques exemples
            for item in data.get("data", [])[:3]:
                if source == "twitter":
                    print(f"  - @{item.get('author', {}).get('username', 'unknown')}: {item.get('text', '')[:80]}...")
                elif source == "reddit":
                    print(f"  - r/{item.get('subreddit', 'unknown')}: {item.get('title', '')[:80]}...")
                elif source == "articles":
                    print(f"  - {item.get('source_name', 'unknown')}: {item.get('title', '')[:80]}...")
    
    print("\n" + "="*50)
    
    # Exemple 2 : Recherche avec dates
    print("\n=== Recherche pour Ethereum (7 derniers jours) ===")
    since = datetime.utcnow() - timedelta(days=7)
    results = service.search_by_symbol("ETH", limit=5, since=since)
    
    for source, data in results["sources"].items():
        print(f"\n{source.upper()}: {data.get('count', 0)} résultats")
    
    print("\n" + "="*50)
    
    # Exemple 3 : Recherche sur un provider spécifique
    print("\n=== Recherche Twitter uniquement ===")
    if "twitter" in available_providers:
        results = service.search("bitcoin price", providers=["twitter"], limit=5)
        
        if "twitter" in results["sources"]:
            data = results["sources"]["twitter"]
            print(f"Tweets trouvés: {data.get('count', 0)}")
            if "error" in data:
                print(f"  Erreur: {data['error']}")
            else:
                for tweet in data.get("data", [])[:3]:
                    print(f"  - {tweet.get('text', '')[:100]}...")
    else:
        print("⚠️  Provider Twitter non disponible (clé API manquante)")
    
    # Fermer les connexions
    service.close()
    print("\nTerminé!")


if __name__ == "__main__":
    main()

