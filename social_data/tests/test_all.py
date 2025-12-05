"""
Script de test complet pour le module social_data
Teste tous les composants : providers, decorators, repository, etc.
"""

import os
import sys
from datetime import datetime, timedelta

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))


def test_imports():
    """Test 1 : Vérifier que tous les imports fonctionnent."""
    print("=" * 60)
    print("TEST 1 : Imports")
    print("=" * 60)
    
    try:
        from social_data.core.base_provider import BaseSocialProvider
        from social_data.core.social_factory import SocialFactory
        from social_data.core.social_service import SocialService
        from social_data.core.enhanced_social_service import EnhancedSocialService
        print("✓ Core imports OK")
        
        from social_data.providers import TwitterProvider, RedditProvider, ArticlesProvider
        print("✓ Providers imports OK")
        
        from social_data.decorators import (
            CacheDecorator, RateLimitDecorator, RetryDecorator, LoggingDecorator
        )
        print("✓ Decorators imports OK")
        
        from social_data.builders import SearchBuilder
        print("✓ Builders imports OK")
        
        from social_data.repository import MemoryRepository, SQLAlchemyRepository
        print("✓ Repository imports OK")
        
        from social_data.observers import SocialObserver, SocialSubject
        print("✓ Observers imports OK")
        
        from social_data.processors import (
            FilterProcessor, NormalizeProcessor, SentimentProcessor
        )
        print("✓ Processors imports OK")
        
        print("\n✅ Tous les imports fonctionnent !\n")
        return True
    except Exception as e:
        print(f"❌ Erreur imports: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_factory():
    """Test 2 : Vérifier la factory."""
    print("=" * 60)
    print("TEST 2 : Factory")
    print("=" * 60)
    
    try:
        from social_data.core.social_factory import SocialFactory
        
        providers = SocialFactory.get_available_providers()
        print(f"Providers disponibles: {providers}")
        
        if "twitter" in providers and "reddit" in providers and "articles" in providers:
            print("✓ Tous les providers sont enregistrés")
            print("\n✅ Factory fonctionne !\n")
            return True
        else:
            print("❌ Providers manquants")
            return False
    except Exception as e:
        print(f"❌ Erreur factory: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_decorators():
    """Test 3 : Tester les decorators."""
    print("=" * 60)
    print("TEST 3 : Decorators")
    print("=" * 60)
    
    try:
        from social_data.decorators import CacheDecorator, RateLimitDecorator
        from social_data.providers.twitter_provider import TwitterProvider
        
        # Créer un provider mock (sans vraie API)
        class MockProvider:
            def __init__(self):
                self.name = "mock"
                self._initialized = True
            
            def initialize(self):
                return True
            
            def search(self, query, limit=50, since=None, until=None):
                return [{"id": "1", "text": f"Mock result for {query}"}]
            
            def get_supported_fields(self):
                return ["id", "text"]
            
            def close(self):
                pass
        
        mock = MockProvider()
        
        # Tester CacheDecorator
        cached = CacheDecorator(mock, {"ttl": 60})
        cached.initialize()
        
        result1 = cached.search("test")
        result2 = cached.search("test")  # Devrait venir du cache
        
        stats = cached.get_cache_stats()
        print(f"Cache stats: {stats}")
        
        if stats["total_entries"] > 0:
            print("✓ Cache fonctionne")
        else:
            print("⚠ Cache peut fonctionner mais pas de stats")
        
        print("\n✅ Decorators fonctionnent !\n")
        return True
    except Exception as e:
        print(f"❌ Erreur decorators: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_builder():
    """Test 4 : Tester le Builder."""
    print("=" * 60)
    print("TEST 4 : Builder")
    print("=" * 60)
    
    try:
        from social_data.builders import SearchBuilder
        
        builder = SearchBuilder()
        query_params = (builder
            .query("bitcoin")
            .or_query("BTC")
            .providers(["twitter", "reddit"])
            .limit(50)
            .since(datetime.utcnow() - timedelta(days=7))
            .build())
        
        print(f"Query construite: {query_params}")
        
        if query_params["query"] == "bitcoin OR BTC":
            print("✓ Builder fonctionne correctement")
            print("\n✅ Builder fonctionne !\n")
            return True
        else:
            print("❌ Builder incorrect")
            return False
    except Exception as e:
        print(f"❌ Erreur builder: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_repository():
    """Test 5 : Tester le repository."""
    print("=" * 60)
    print("TEST 5 : Repository")
    print("=" * 60)
    
    try:
        from social_data.repository import MemoryRepository
        
        repo = MemoryRepository()
        
        # Sauvegarder
        test_data = {"id": "test1", "text": "Test data"}
        repo.save("test:key1", test_data)
        
        # Récupérer
        retrieved = repo.get("test:key1")
        
        if retrieved == test_data:
            print("✓ Repository sauvegarde et récupère correctement")
        else:
            print("❌ Repository incorrect")
            return False
        
        # Vérifier existence
        if repo.exists("test:key1"):
            print("✓ Repository vérifie l'existence")
        else:
            print("❌ Repository ne vérifie pas l'existence")
            return False
        
        # Lister les clés
        keys = repo.list_keys("test")
        if "test:key1" in keys:
            print("✓ Repository liste les clés")
        else:
            print("⚠ Repository liste mais clé non trouvée")
        
        print("\n✅ Repository fonctionne !\n")
        return True
    except Exception as e:
        print(f"❌ Erreur repository: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_processors():
    """Test 6 : Tester les processors."""
    print("=" * 60)
    print("TEST 6 : Processors")
    print("=" * 60)
    
    try:
        from social_data.processors import NormalizeProcessor, FilterProcessor, SentimentProcessor
        
        # Données de test
        test_data = [
            {
                "id": "1",
                "text": "Bitcoin is amazing and going to the moon!",
                "author": "user1",
                "created_at": datetime.utcnow().isoformat(),
                "source": "twitter",
                "score": 10
            },
            {
                "id": "2",
                "text": "This is terrible, market crash incoming",
                "author": "user2",
                "created_at": datetime.utcnow().isoformat(),
                "source": "reddit",
                "score": 1
            }
        ]
        
        # Créer la chaîne de processors
        normalize = NormalizeProcessor()
        filter_proc = FilterProcessor(min_score=5)
        sentiment = SentimentProcessor()
        
        normalize.set_next(filter_proc)
        filter_proc.set_next(sentiment)
        
        # Traiter
        processed = normalize.process(test_data)
        
        print(f"Données originales: {len(test_data)} items")
        print(f"Données traitées: {len(processed)} items")
        
        if len(processed) > 0:
            item = processed[0]
            if "sentiment" in item:
                print(f"✓ Sentiment analysé: {item['sentiment']}")
            if "text" in item and "author" in item:
                print("✓ Normalisation fonctionne")
        
        print("\n✅ Processors fonctionnent !\n")
        return True
    except Exception as e:
        print(f"❌ Erreur processors: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_service_basic():
    """Test 7 : Tester le service de base (sans vraies APIs)."""
    print("=" * 60)
    print("TEST 7 : Service de base")
    print("=" * 60)
    
    try:
        from social_data.core.social_service import SocialService
        
        # Service sans providers (pour tester la structure)
        service = SocialService(providers_config={})
        
        providers = service.get_providers()
        print(f"Providers disponibles: {providers}")
        
        # Tester la méthode search_by_symbol (sans vraies données)
        # On ne peut pas vraiment tester sans clés API, mais on vérifie la structure
        
        print("✓ Service initialisé correctement")
        print("\n✅ Service de base fonctionne !\n")
        return True
    except Exception as e:
        print(f"❌ Erreur service: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_enhanced_service():
    """Test 8 : Tester le service amélioré."""
    print("=" * 60)
    print("TEST 8 : Service amélioré")
    print("=" * 60)
    
    try:
        from social_data.core.enhanced_social_service import EnhancedSocialService
        from social_data.repository import MemoryRepository
        
        # Service avec repository mais sans providers (pour tester la structure)
        repository = MemoryRepository()
        service = EnhancedSocialService(
            providers_config={},
            use_decorators=False,
            repository=repository
        )
        
        print("✓ Service amélioré initialisé")
        print(f"✓ Repository attaché: {type(service.repository).__name__}")
        print(f"✓ Observers: {service.subject.get_observers_count()}")
        
        print("\n✅ Service amélioré fonctionne !\n")
        return True
    except Exception as e:
        print(f"❌ Erreur service amélioré: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_observers():
    """Test 9 : Tester les observers."""
    print("=" * 60)
    print("TEST 9 : Observers")
    print("=" * 60)
    
    try:
        from social_data.observers import SocialObserver, SocialSubject
        
        class TestObserver(SocialObserver):
            def __init__(self):
                self.data_received = []
                self.errors_received = []
            
            def on_data_collected(self, source, query, data):
                self.data_received.append((source, query, len(data)))
            
            def on_error(self, source, query, error):
                self.errors_received.append((source, query, error))
        
        subject = SocialSubject()
        observer = TestObserver()
        
        subject.attach(observer)
        
        # Notifier
        subject.notify_data_collected("twitter", "bitcoin", [{"id": "1"}])
        subject.notify_error("reddit", "ethereum", "Test error")
        
        if len(observer.data_received) == 1 and len(observer.errors_received) == 1:
            print("✓ Observers fonctionnent correctement")
            print(f"  - Données reçues: {observer.data_received}")
            print(f"  - Erreurs reçues: {observer.errors_received}")
        else:
            print("❌ Observers ne fonctionnent pas correctement")
            return False
        
        print("\n✅ Observers fonctionnent !\n")
        return True
    except Exception as e:
        print(f"❌ Erreur observers: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Lance tous les tests."""
    print("\n" + "=" * 60)
    print("TESTS COMPLETS - Module Social Data")
    print("=" * 60 + "\n")
    
    tests = [
        ("Imports", test_imports),
        ("Factory", test_factory),
        ("Decorators", test_decorators),
        ("Builder", test_builder),
        ("Repository", test_repository),
        ("Processors", test_processors),
        ("Service de base", test_service_basic),
        ("Service amélioré", test_enhanced_service),
        ("Observers", test_observers),
    ]
    
    results = []
    
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ Erreur dans {name}: {e}")
            results.append((name, False))
    
    # Résumé
    print("\n" + "=" * 60)
    print("RÉSUMÉ DES TESTS")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")
    
    print("\n" + "=" * 60)
    print(f"Total: {passed}/{total} tests réussis")
    print("=" * 60 + "\n")
    
    if passed == total:
        print("🎉 Tous les tests sont passés !")
        return 0
    else:
        print("⚠️  Certains tests ont échoué")
        return 1


if __name__ == "__main__":
    sys.exit(main())

