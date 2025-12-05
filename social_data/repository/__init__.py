"""
Repository pour le stockage des données sociales
Pattern Repository pour abstraire la couche de stockage
"""

from social_data.repository.social_repository import SocialRepository
from social_data.repository.memory_repository import MemoryRepository

# Import conditionnel pour SQLAlchemy (peut nécessiter des dépendances)
try:
    from social_data.repository.sqlalchemy_repository import SQLAlchemyRepository
    __all__ = ["SocialRepository", "MemoryRepository", "SQLAlchemyRepository"]
except (ImportError, Exception) as e:
    # SQLAlchemy non disponible ou erreur d'import
    SQLAlchemyRepository = None
    __all__ = ["SocialRepository", "MemoryRepository"]

