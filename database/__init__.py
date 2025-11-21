"""
Configuration de la base de données avec SQLAlchemy

Support pour SQLite (développement) et PostgreSQL (production)
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# URL de la base de données
# SQLite pour dev, PostgreSQL pour prod
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./crypto.db"  # Par défaut SQLite local
)

# Configuration selon le type de base
if DATABASE_URL.startswith("sqlite"):
    # SQLite : pas de pool, check_same_thread=False pour FastAPI
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=False  # Mettre à True pour voir les requêtes SQL en dev
    )
else:
    # PostgreSQL ou autre : pool de connexions
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,  # Vérifier les connexions avant utilisation
        pool_size=10,
        max_overflow=20
    )

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base pour les modèles
Base = declarative_base()


def get_db():
    """
    Dependency pour FastAPI.
    
    Crée une session de base de données et la ferme automatiquement
    après utilisation.
    
    Usage:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Initialise la base de données.
    
    Crée toutes les tables définies dans les modèles.
    À appeler une fois au démarrage de l'application.
    """
    Base.metadata.create_all(bind=engine)

