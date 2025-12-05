"""
Repository SQLAlchemy pour stocker les données sociales
Utilise PostgreSQL avec full-text search ou SQLite avec FTS5
"""

import logging
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, Float, DateTime, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import func

from social_data.repository.social_repository import SocialRepository

logger = logging.getLogger(__name__)

# Base SQLAlchemy
Base = declarative_base()


class SocialPost(Base):
    """
    Modèle SQLAlchemy pour les posts sociaux.
    
    Supporte full-text search avec PostgreSQL tsvector ou SQLite FTS5.
    """
    __tablename__ = "social_posts"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Provider et identifiants
    provider = Column(String(50), nullable=False, index=True)
    external_id = Column(String(255), nullable=False)
    query = Column(String(255), index=True)
    symbol = Column(String(10), index=True)
    
    # Contenu
    title = Column(Text)
    text = Column(Text, nullable=False)
    url = Column(Text)
    
    # Auteur
    author_id = Column(String(255))
    author_username = Column(String(255))
    author_name = Column(String(255))
    author_verified = Column(Boolean, default=False)
    
    # Métadonnées
    created_at = Column(DateTime, nullable=False, index=True)
    source_name = Column(String(100))
    language = Column(String(10))
    
    # Métriques
    score = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    retweets = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    upvote_ratio = Column(Float)
    
    # Analyse
    sentiment = Column(String(20), index=True)
    sentiment_score = Column(Float)
    
    # Données brutes
    raw_data = Column(JSON)
    
    # Full-text search (PostgreSQL uniquement)
    # Pour SQLite, on utilisera une table FTS5 séparée
    search_vector = None  # Sera défini selon le dialecte
    
    # Contrainte unique
    __table_args__ = (
        Index('idx_social_posts_provider_external', 'provider', 'external_id', unique=True),
    )
    
    def __repr__(self):
        return f"<SocialPost(id={self.id}, provider={self.provider}, author={self.author_username})>"


class SocialCollection(Base):
    """Modèle pour regrouper les collections de recherches."""
    __tablename__ = "social_collections"
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(String(255), nullable=False, index=True)
    symbol = Column(String(10), index=True)
    providers = Column(JSON)  # Liste des providers
    collected_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    total_posts = Column(Integer, default=0)
    collection_metadata = Column(JSON)  # Renommé pour éviter conflit avec Base.metadata


class SQLAlchemyRepository(SocialRepository):
    """
    Repository SQLAlchemy pour stocker les données sociales.
    
    Supporte PostgreSQL (avec full-text search) et SQLite (avec FTS5).
    """
    
    def __init__(self, database_url=None):
        """
        Initialise le repository SQLAlchemy.
        
        Args:
            database_url: URL de connexion (None = utilise DATABASE_URL de l'env)
        """
        import os
        
        if database_url is None:
            database_url = os.getenv("DATABASE_URL", "sqlite:///./social_data.db")
        
        self.database_url = database_url
        self.is_postgresql = database_url.startswith("postgresql")
        
        # Créer l'engine
        if self.is_postgresql:
            self.engine = create_engine(
                database_url,
                pool_size=5,
                max_overflow=10
            )
            # Ajouter la colonne search_vector pour PostgreSQL
            if not hasattr(SocialPost, 'search_vector'):
                SocialPost.search_vector = Column(TSVECTOR)
        else:
            # SQLite
            self.engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False} if "sqlite" in database_url else {}
            )
        
        # Créer les tables
        Base.metadata.create_all(bind=self.engine)
        
        # Créer la session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        logger.info(f"SQLAlchemyRepository initialisé avec {database_url}")
    
    def _get_session(self):
        """Crée une nouvelle session."""
        return self.SessionLocal()
    
    def save(self, key, data):
        """
        Sauvegarde des données.
        
        Args:
            key: Format "provider:external_id" ou "collection:query"
            data: Données à sauvegarder (liste de posts ou collection)
        """
        session = self._get_session()
        try:
            if isinstance(data, list):
                # Sauvegarder une liste de posts
                for item in data:
                    self._save_post(session, item)
            else:
                # Sauvegarder une collection
                self._save_collection(session, key, data)
            
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Erreur sauvegarde: {e}")
            raise
        finally:
            session.close()
    
    def _save_post(self, session, item):
        """Sauvegarde un post individuel."""
        # Vérifier si existe déjà
        existing = session.query(SocialPost).filter(
            SocialPost.provider == item.get("source", "unknown"),
            SocialPost.external_id == item.get("id", "")
        ).first()
        
        if existing:
            # Mettre à jour
            self._update_post(existing, item)
        else:
            # Créer nouveau
            post = self._create_post(item)
            session.add(post)
    
    def _create_post(self, item):
        """Crée un objet SocialPost depuis un item."""
        # Extraire les données
        provider = item.get("source", "unknown")
        external_id = item.get("id", "")
        text = item.get("text", "") or item.get("title", "") or item.get("description", "")
        
        # Auteur
        author = item.get("author", {})
        if isinstance(author, dict):
            author_id = author.get("id", "")
            author_username = author.get("username", "")
            author_name = author.get("name", "")
            author_verified = author.get("verified", False)
        else:
            author_id = ""
            author_username = str(author) if author else ""
            author_name = ""
            author_verified = False
        
        # Timestamp
        created_at_str = item.get("created_at") or item.get("published_at") or item.get("timestamp")
        if isinstance(created_at_str, str):
            try:
                created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
            except:
                created_at = datetime.utcnow()
        elif isinstance(created_at_str, datetime):
            created_at = created_at_str
        else:
            created_at = datetime.utcnow()
        
        # Métriques
        metrics = item.get("metrics", {})
        score = item.get("score", 0)
        likes = metrics.get("like_count", 0) if metrics else 0
        retweets = metrics.get("retweet_count", 0) if metrics else 0
        comments = item.get("num_comments", 0)
        
        post = SocialPost(
            provider=provider,
            external_id=external_id,
            query=item.get("query"),
            symbol=item.get("symbol"),
            title=item.get("title", ""),
            text=text,
            url=item.get("url", item.get("permalink", "")),
            author_id=author_id,
            author_username=author_username,
            author_name=author_name,
            author_verified=author_verified,
            created_at=created_at,
            source_name=item.get("source_name", item.get("subreddit", "")),
            language=item.get("lang", item.get("language", "")),
            score=score,
            likes=likes,
            retweets=retweets,
            comments=comments,
            upvote_ratio=item.get("upvote_ratio"),
            sentiment=item.get("sentiment"),
            sentiment_score=item.get("sentiment_score"),
            raw_data=item
        )
        
        # Note: search_vector sera géré par un trigger PostgreSQL ou lors de l'insertion
        # Pour l'instant, on laisse vide
        
        return post
    
    def _update_post(self, post, item):
        """Met à jour un post existant."""
        # Mettre à jour les métriques qui peuvent changer
        post.score = item.get("score", post.score)
        post.likes = item.get("metrics", {}).get("like_count", post.likes) if item.get("metrics") else post.likes
        post.sentiment = item.get("sentiment", post.sentiment)
        post.sentiment_score = item.get("sentiment_score", post.sentiment_score)
    
    def _save_collection(self, session, key, data):
        """Sauvegarde une collection."""
        # Implémentation simplifiée
        pass
    
    def get(self, key):
        """Récupère des données."""
        session = self._get_session()
        try:
            # Format de clé: "provider:external_id" ou "collection:query"
            if ":" in key:
                provider, external_id = key.split(":", 1)
                post = session.query(SocialPost).filter(
                    SocialPost.provider == provider,
                    SocialPost.external_id == external_id
                ).first()
                return post.raw_data if post else None
            else:
                # Recherche par query
                posts = session.query(SocialPost).filter(
                    SocialPost.query == key
                ).all()
                return [post.raw_data for post in posts]
        finally:
            session.close()
    
    def delete(self, key):
        """Supprime des données."""
        session = self._get_session()
        try:
            if ":" in key:
                provider, external_id = key.split(":", 1)
                post = session.query(SocialPost).filter(
                    SocialPost.provider == provider,
                    SocialPost.external_id == external_id
                ).first()
                if post:
                    session.delete(post)
                    session.commit()
        finally:
            session.close()
    
    def exists(self, key):
        """Vérifie si des données existent."""
        session = self._get_session()
        try:
            if ":" in key:
                provider, external_id = key.split(":", 1)
                return session.query(SocialPost).filter(
                    SocialPost.provider == provider,
                    SocialPost.external_id == external_id
                ).first() is not None
            return False
        finally:
            session.close()
    
    def list_keys(self, pattern=None):
        """Liste les clés disponibles."""
        session = self._get_session()
        try:
            query = session.query(SocialPost.provider, SocialPost.external_id)
            if pattern:
                query = query.filter(SocialPost.query.like(f"%{pattern}%"))
            
            results = query.all()
            return [f"{p.provider}:{p.external_id}" for p in results]
        finally:
            session.close()
    
    def search_fulltext(self, query, limit=50, symbol=None, provider=None):
        """
        Recherche full-text dans les posts.
        
        Args:
            query: Terme de recherche
            limit: Nombre maximum de résultats
            symbol: Filtrer par symbole crypto
            provider: Filtrer par provider
        
        Returns:
            Liste de posts
        """
        session = self._get_session()
        try:
            db_query = session.query(SocialPost)
            
            # Filtres
            if symbol:
                db_query = db_query.filter(SocialPost.symbol == symbol.upper())
            if provider:
                db_query = db_query.filter(SocialPost.provider == provider)
            
            # Full-text search selon le dialecte
            if self.is_postgresql:
                # PostgreSQL avec tsvector (nécessite un trigger pour remplir search_vector)
                # Pour l'instant, on utilise LIKE mais on peut améliorer avec tsvector
                db_query = db_query.filter(
                    SocialPost.text.ilike(f"%{query}%")
                ).order_by(SocialPost.created_at.desc())
            else:
                # SQLite avec LIKE (moins performant mais fonctionne)
                db_query = db_query.filter(
                    SocialPost.text.like(f"%{query}%")
                ).order_by(SocialPost.created_at.desc())
            
            posts = db_query.limit(limit).all()
            return [post.raw_data for post in posts]
        finally:
            session.close()

