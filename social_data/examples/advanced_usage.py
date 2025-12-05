"""
Exemple d'utilisation avancée avec tous les design patterns
"""

import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from social_data.core.enhanced_social_service import EnhancedSocialService
from social_data.builders import SearchBuilder
from social_data.observers import SocialObserver
from social_data.processors import FilterProcessor, NormalizeProcessor, SentimentProcessor


class ConsoleObserver(SocialObserver):
    """Observer simple qui affiche dans la console."""
    
    def on_data_collected(self, source, query, data):
        print(f"[Observer] Données collectées depuis {source} pour '{query}': {len(data)} items")
    
    def on_error(self, source, query, error):
        print(f"[Observer] Erreur depuis {source} pour '{query}': {error}")


def main():
    """Exemple d'utilisation avec tous les patterns."""
    
    # Configuration avec decorators
    providers_config = {
        "twitter": {
            "bearer_token": os.getenv("TWITTER_BEARER_TOKEN"),
            "cache": {"ttl": 300},  # Cache 5 minutes
            "rate_limit": {"max_requests": 100, "window_seconds": 60},
            "retry": {"max_retries": 3, "retry_delay": 1},
            "logging": {"log_level": "INFO"}
        },
        "reddit": {
            "client_id": os.getenv("REDDIT_CLIENT_ID"),
            "client_secret": os.getenv("REDDIT_CLIENT_SECRET"),
            "cache": {"ttl": 600},  # Cache 10 minutes
            "rate_limit": {"max_requests": 60, "window_seconds": 60}
        },
        "articles": {
            "newsapi_key": os.getenv("NEWSAPI_KEY"),
            "cache": {"ttl": 1800}  # Cache 30 minutes
        }
    }
    
    # Créer les processors en chaîne
    normalize = NormalizeProcessor()
    filter_proc = FilterProcessor(min_score=5, languages=["en", "fr"])
    sentiment = SentimentProcessor()
    
    normalize.set_next(filter_proc)
    filter_proc.set_next(sentiment)
    
    # Créer le service amélioré
    service = EnhancedSocialService(
        providers_config=providers_config,
        use_decorators=True,
        processors=normalize
    )
    
    # Attacher un observer
    observer = ConsoleObserver()
    service.attach_observer(observer)
    
    print("=== Exemple 1 : Recherche simple avec Builder ===")
    
    # Utiliser le Builder pour construire une requête
    builder = SearchBuilder()
    search_params = (builder
        .query("bitcoin")
        .or_query("BTC")
        .providers(["twitter", "reddit"])
        .limit(20)
        .since(datetime.utcnow() - timedelta(days=7))
        .build())
    
    results = service.search(**search_params, process=True, save=True)
    
    print(f"\nRésultats: {sum(s['count'] for s in results['sources'].values())} items totaux")
    for source, data in results["sources"].items():
        print(f"  {source}: {data['count']} items")
    
    print("\n=== Exemple 2 : Recherche par symbole ===")
    
    results = service.search_by_symbol(
        "ETH",
        limit=10,
        since=datetime.utcnow() - timedelta(days=3),
        process=True
    )
    
    print(f"\nRésultats pour ETH:")
    for source, data in results["sources"].items():
        print(f"  {source}: {data['count']} items")
        
        # Afficher quelques exemples avec sentiment
        for item in data.get("data", [])[:2]:
            sentiment = item.get("sentiment", "unknown")
            score = item.get("sentiment_score", 0)
            print(f"    - Sentiment: {sentiment} ({score:.2f})")
    
    print("\n=== Exemple 3 : Statistiques de cache ===")
    
    # Récupérer les stats de cache pour chaque provider
    for name, provider in service.providers.items():
        if hasattr(provider, "get_cache_stats"):
            stats = provider.get_cache_stats()
            print(f"{name}: {stats}")
    
    print("\n=== Exemple 4 : Récupération depuis repository ===")
    
    # Récupérer des données sauvegardées
    cache_key = "twitter:bitcoin OR BTC:20"
    cached_data = service.repository.get(cache_key)
    if cached_data:
        print(f"Données en cache trouvées: {len(cached_data)} items")
    
    # Fermer
    service.close()
    print("\nTerminé!")


if __name__ == "__main__":
    main()

