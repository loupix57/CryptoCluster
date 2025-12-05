# Recommandation Base de Données pour Données Sociales

## Analyse des besoins

Pour les données sociales, on a besoin de :
- **Stockage de textes longs** (tweets, posts Reddit, articles)
- **Recherche full-text** performante sur les contenus
- **Métadonnées structurées** (auteur, date, score, sentiment)
- **Relations** (liens entre posts, threads, etc.)
- **Volume potentiellement important** (milliers de posts/jour)
- **Compatibilité Raspberry Pi** (ressources limitées)

## Recommandation : PostgreSQL

### Pourquoi PostgreSQL ?

1. **Déjà intégré dans le projet**
   - SQLAlchemy déjà configuré
   - Infrastructure existante (SQLite dev / PostgreSQL prod)
   - Pas besoin d'ajouter une nouvelle dépendance

2. **Full-text search excellent**
   - Support natif avec `tsvector` et `tsquery`
   - Indexation automatique
   - Recherche rapide même sur gros volumes
   - Support multilingue

3. **Flexibilité**
   - Colonnes JSON pour données flexibles
   - Support des arrays
   - Extensions (PostGIS, pg_trgm pour recherche fuzzy)

4. **Performance**
   - Gère bien les gros volumes
   - Indexation efficace
   - Requêtes optimisées

5. **Compatibilité Raspberry Pi**
   - Fonctionne sur Raspberry Pi (même si moins performant qu'un serveur dédié)
   - Peut utiliser SQLite pour dev/test (plus léger)

## Architecture proposée

### Option 1 : PostgreSQL (Production recommandée)

```python
# Utilise la même base que les métadonnées crypto
DATABASE_URL = "postgresql://user:password@localhost/crypto"
```

**Avantages** :
- Full-text search puissant
- Gère bien les gros volumes
- Production-ready

**Inconvénients** :
- Nécessite un serveur PostgreSQL
- Plus lourd que SQLite

### Option 2 : SQLite avec FTS5 (Développement/Test)

```python
# SQLite avec extension FTS5 pour full-text search
DATABASE_URL = "sqlite:///./social_data.db"
```

**Avantages** :
- Léger, pas de serveur nécessaire
- Full-text search avec FTS5
- Parfait pour dev/test

**Inconvénients** :
- Moins performant sur gros volumes
- Pas de concurrence élevée

### Option 3 : Hybride (Recommandé)

- **SQLite** pour développement local
- **PostgreSQL** pour production
- Même code grâce à SQLAlchemy

## Structure des tables proposée

### Table principale : `social_posts`

```sql
CREATE TABLE social_posts (
    id SERIAL PRIMARY KEY,
    provider VARCHAR(50) NOT NULL,  -- twitter, reddit, articles
    external_id VARCHAR(255) NOT NULL,  -- ID du provider
    query VARCHAR(255),  -- Requête qui a généré ce post
    symbol VARCHAR(10),  -- Symbole crypto associé (BTC, ETH, etc.)
    
    -- Contenu
    title TEXT,
    text TEXT NOT NULL,
    url TEXT,
    
    -- Auteur
    author_id VARCHAR(255),
    author_username VARCHAR(255),
    author_name VARCHAR(255),
    author_verified BOOLEAN DEFAULT FALSE,
    
    -- Métadonnées
    created_at TIMESTAMP NOT NULL,
    source_name VARCHAR(100),  -- Nom de la source (subreddit, journal, etc.)
    language VARCHAR(10),
    
    -- Métriques
    score INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    retweets INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    upvote_ratio FLOAT,
    
    -- Analyse
    sentiment VARCHAR(20),  -- positive, negative, neutral
    sentiment_score FLOAT,
    
    -- Données brutes (JSON)
    raw_data JSONB,
    
    -- Full-text search
    search_vector tsvector,
    
    -- Index
    created_at_idx TIMESTAMP,
    UNIQUE(provider, external_id)
);

-- Index pour full-text search
CREATE INDEX idx_social_posts_search ON social_posts USING GIN(search_vector);

-- Index pour recherches fréquentes
CREATE INDEX idx_social_posts_symbol ON social_posts(symbol);
CREATE INDEX idx_social_posts_provider ON social_posts(provider);
CREATE INDEX idx_social_posts_created_at ON social_posts(created_at);
CREATE INDEX idx_social_posts_sentiment ON social_posts(sentiment);
```

### Table : `social_collections`

Pour regrouper les recherches et analyses :

```sql
CREATE TABLE social_collections (
    id SERIAL PRIMARY KEY,
    query VARCHAR(255) NOT NULL,
    symbol VARCHAR(10),
    providers TEXT[],  -- Array des providers utilisés
    collected_at TIMESTAMP NOT NULL,
    total_posts INTEGER DEFAULT 0,
    metadata JSONB
);
```

## Utilisation avec SQLAlchemy

Voir `social_data/repository/sqlalchemy_repository.py` pour l'implémentation complète.

## Alternatives considérées

### Elasticsearch
- **Avantages** : Excellent pour recherche full-text, très performant
- **Inconvénients** : Nécessite un serveur dédié, plus complexe, pas déjà intégré

### MongoDB
- **Avantages** : Flexible, bon pour données non structurées
- **Inconvénients** : Full-text search moins puissant, pas déjà intégré

### Redis
- **Avantages** : Déjà utilisé, très rapide
- **Inconvénients** : Pas idéal pour recherche full-text, données volatiles

## Conclusion

**PostgreSQL est le meilleur choix** car :
1. Déjà intégré dans le projet
2. Full-text search excellent
3. Compatible avec l'infrastructure existante
4. Production-ready
5. Flexible (JSON + relations)

Pour le développement, SQLite avec FTS5 est suffisant et plus simple.

