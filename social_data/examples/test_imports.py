"""
Script de test pour vérifier que tous les imports fonctionnent correctement
"""

import sys
import os

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

def test_imports():
    """Teste tous les imports du module social_data."""
    
    print("Test des imports...")
    
    try:
        print("  - Import de BaseSocialProvider...")
        from social_data.core.base_provider import BaseSocialProvider
        print("    OK")
        
        print("  - Import de SocialFactory...")
        from social_data.core.social_factory import SocialFactory
        print("    OK")
        
        print("  - Import de SocialService...")
        from social_data.core.social_service import SocialService
        print("    OK")
        
        print("  - Import des providers...")
        from social_data.providers import TwitterProvider, RedditProvider, ArticlesProvider
        print("    OK")
        
        print("  - Vérification de l'enregistrement dans la factory...")
        providers = SocialFactory.get_available_providers()
        print(f"    Providers disponibles: {providers}")
        
        if "twitter" in providers and "reddit" in providers and "articles" in providers:
            print("    OK - Tous les providers sont enregistrés")
        else:
            print(f"    ERREUR - Providers manquants")
            return False
        
        print("\nTous les imports fonctionnent correctement !")
        return True
        
    except ImportError as e:
        print(f"    ERREUR - Import échoué: {e}")
        return False
    except Exception as e:
        print(f"    ERREUR - {e}")
        return False


if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)

