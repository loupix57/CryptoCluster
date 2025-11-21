# Architecture Base de Données - SQLAlchemy + FastAPI

## Vue d'ensemble

Architecture hybride utilisant plusieurs types de stockage selon le type de données :
- **RedisTimeSeries** : Données temps réel (ticks, prix actuels) - garder
- **InfluxDB** : Séries temporelles historiques (bougies OHLCV) - garder
- **Base de données relationnelle (SQL)** : Données structurées, relations, métadonnées - NOUVEAU

## Pourquoi SQLAlchemy ?

SQLAlchemy est un excellent choix pour FastAPI car :
- **Intégration native** : FastAPI a un excellent support pour SQLAlchemy
- **ORM puissant** : Mapping objet-relationnel pour Python
- **Support async** : SQLAlchemy 2.0 avec support async natif
- **Multi-database** : Supporte SQLite (dev), PostgreSQL (prod), MySQL
- **Migrations** : Alembic pour gérer les migrations de schéma
- **Type safety** : Compatible avec Pydantic pour validation

## Données à stocker en base relationnelle

### 1. Métadonnées des cryptomonnaies

**Table : `crypto_metadata`**
- Informations générales (nom, symbole, description)
- Market cap, prix actuel
- Dates (genesis, ICO)
- Données techniques (hashing algorithm, consensus)
- Réseaux sociaux (Twitter, GitHub)
- Créateur, fondateur

**Table : `crypto_contracts`**
- Adresses des contrats sur différentes blockchains
- Créateur, date de création
- Code source (référence)
- Vérification

**Table : `crypto_relationships`**
- Wrapped tokens
- Forks
- Bridges multi-blockchain
- Paires de trading

**Table : `crypto_platforms`**
- Plateformes blockchain (Ethereum, BSC, Polygon, etc.)
- Adresses des contrats par plateforme

### 2. Exchanges et configuration

**Table : `exchanges`**
- Identifiant, nom, URL
- Statut (actif/inactif)
- Configuration API
- Limites de rate

**Table : `trading_pairs`**
- Paires disponibles par exchange
- Statut (actif/inactif)
- Métadonnées (frais, limites)

### 3. Signaux et stratégies

**Table : `strategies`**
- Nom, description
- Paramètres
- Statut (actif/inactif)
- Performance globale

**Table : `signals`**
- Signal généré (BUY/SELL/HOLD)
- Symbol, exchange
- Prix, timestamp
- Force du signal
- Raison
- Stratégie qui l'a généré

**Table : `signal_history`**
- Historique des signaux
- Résultat (si trade exécuté)

### 4. Trades et positions

**Table : `trades`**
- Trade exécuté
- Symbol, exchange
- Type (BUY/SELL)
- Prix d'entrée, prix de sortie
- Quantité
- Frais
- PnL (profit/perte)
- Timestamp
- Stratégie utilisée

**Table : `positions`**
- Positions ouvertes
- Symbol, exchange
- Quantité
- Prix moyen d'entrée
- Prix actuel
- PnL non réalisé
- Timestamp d'ouverture

### 5. Performance et analytics

**Table : `strategy_performance`**
- Performance par stratégie
- Nombre de trades
- Win rate
- PnL total
- Période

**Table : `exchange_performance`**
- Performance par exchange
- Volume échangé
- Nombre de trades
- Frais totaux

### 6. Configuration système

**Table : `system_config`**
- Configuration globale
- Paramètres de collecte
- Seuils d'alerte

## Architecture proposée

### Local (Développement)

**SQLite** :
- Fichier local (`crypto.db`)
- Pas de serveur nécessaire
- Parfait pour le développement
- Facile à backup (juste copier le fichier)

### Production

**PostgreSQL** :
- Base de données robuste et performante
- Support des transactions ACID
- Support JSON pour données flexibles
- Extensions utiles (PostGIS, etc.)
- Scaling horizontal possible

## Structure SQLAlchemy

```
database/
├── __init__.py              # Session, engine, base
├── models/                  # Modèles SQLAlchemy
│   ├── __init__.py
│   ├── crypto.py           # Modèles crypto (metadata, contracts, etc.)
│   ├── exchange.py         # Modèles exchanges
│   ├── strategy.py         # Modèles stratégies et signaux
│   ├── trade.py            # Modèles trades et positions
│   └── performance.py      # Modèles performance
├── schemas/                 # Schémas Pydantic (pour API)
│   ├── __init__.py
│   ├── crypto.py
│   ├── exchange.py
│   └── ...
├── crud/                    # Opérations CRUD
│   ├── __init__.py
│   ├── crypto.py
│   ├── exchange.py
│   └── ...
└── migrations/              # Migrations Alembic
    └── versions/
```

## Intégration avec FastAPI

### Dépendance de base de données

```python
# database/__init__.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# SQLite pour dev, PostgreSQL pour prod
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./crypto.db"  # Dev
    # "postgresql://user:pass@localhost/crypto"  # Prod
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """Dependency pour FastAPI"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### Utilisation dans FastAPI

```python
# api/routers/crypto.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from database.crud import crypto as crud_crypto

router = APIRouter()

@router.get("/metadata/{symbol}")
async def get_metadata(symbol: str, db: Session = Depends(get_db)):
    metadata = crud_crypto.get_crypto_metadata(db, symbol)
    return metadata
```

## Avantages de cette architecture

1. **Séparation des responsabilités** :
   - RedisTimeSeries : Temps réel
   - InfluxDB : Séries temporelles
   - SQL : Données relationnelles et métadonnées

2. **Flexibilité** :
   - SQLite pour dev (simple)
   - PostgreSQL pour prod (robuste)

3. **Intégration FastAPI** :
   - SQLAlchemy s'intègre parfaitement
   - Dependency injection native
   - Validation avec Pydantic

4. **Migrations** :
   - Alembic pour gérer les changements de schéma
   - Versioning des migrations

5. **Performance** :
   - Index sur les colonnes fréquemment requêtées
   - Requêtes optimisées avec SQLAlchemy
   - Cache possible avec Redis

## Migration depuis crypto_metadata

Le module `crypto_metadata` utilise actuellement un repository en mémoire. On peut :
1. Créer un backend SQLAlchemy pour `MetadataRepository`
2. Migrer les données vers la base SQL
3. Garder la compatibilité avec l'API existante

## Prochaines étapes

1. Créer la structure SQLAlchemy
2. Définir les modèles
3. Créer les migrations Alembic
4. Intégrer avec FastAPI
5. Migrer les données existantes
6. Créer les endpoints API

