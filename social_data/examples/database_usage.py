"""
Exemple d'utilisation du repository SQLAlchemy pour les données sociales
"""

import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from social_data.core.enhanced_social_service import EnhancedSocialService
from social_data.repository.sqlalchemy_repository import SQLAlchemyRepository


def main():
    """Exemple d'utilisation avec base de données."""
    
    # Configuration des providers
    providers_config = {
        "twitter": {
            "bearer_token": os.getenv("TWITTER_BEARER_TOKEN"),
            "cache": {"ttl": 300}
        },
        "reddit": {
            "client_id": os.getenv("REDDIT_CLIENT_ID"),
            "client_secret": os.getenv("REDDIT_CLIENT_SECRET")
        }
    }
    
    # Créer le repository SQLAlchemy
    # Utilise la même base que les métadonnées crypto ou une base dédiée
    database_url = os.getenv("DATABASE_URL", "sqlite:///./social_data.db")
    repository = SQLAlchemyRepository(database_url=database_url)
    
    # Créer le service avec le repository
    service = EnhancedSocialService(
        providers_config=providers_config,
        use_decorators=True,
        repository=repository
    )
    
    print("=== Collecte et sauvegarde de données ===")
    
    # Rechercher et sauvegarder automatiquement
    results = service.search_by_symbol(
        "BTC",
        limit=20,
        since=datetime.utcnow() - timedelta(days=1),
        process=True,
        save=True  # Sauvegarde automatique dans la base
    )
    
    print(f"Collecté: {sum(s['count'] for s in results['sources'].values())} posts")
    
    print("\n=== Recherche full-text dans la base ===")
    
    # Rechercher dans la base de données
    posts = repository.search_fulltext(
        query="bitcoin price",
        limit=10,
        symbol="BTC"
    )
    
    print(f"Trouvé {len(posts)} posts dans la base")
    for post in posts[:3]:
        print(f"  - {post.get('text', '')[:80]}...")
    
    print("\n=== Statistiques ===")
    
    # Compter les posts par provider
    session = repository._get_session()
    try:
        from social_data.repository.sqlalchemy_repository import SocialPost
        from sqlalchemy import func
        
        total = session.query(SocialPost).count()
        by_provider = session.query(
            SocialPost.provider,
            func.count(SocialPost.id)
        ).group_by(SocialPost.provider).all()
        
        print(f"Total posts en base: {total}")
        for provider, count in by_provider:
            print(f"  {provider}: {count}")
    finally:
        session.close()
    
    service.close()
    print("\nTerminé!")


if __name__ == "__main__":
    main()

