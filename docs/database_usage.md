# Guide d'utilisation de la base de données

## Vue d'ensemble

Le projet utilise maintenant une architecture hybride de stockage :

- **RedisTimeSeries** : Données temps réel (ticks, prix actuels) - GARDER
- **InfluxDB** : Séries temporelles historiques (bougies OHLCV) - GARDER  
- **Base SQL (SQLAlchemy)** : Données structurées, métadonnées, relations - NOUVEAU

## Pourquoi SQLAlchemy ?

SQLAlchemy est un excellent choix car :

1. **Intégration native FastAPI** : Dependency injection automatique
2. **ORM puissant** : Mapping objet-relationnel pour Python
3. **Support async** : SQLAlchemy 2.0 avec support async
4. **Multi-database** : SQLite (dev) → PostgreSQL (prod) sans changer le code
5. **Migrations** : Alembic pour gérer les changements de schéma
6. **Type safety** : Compatible avec Pydantic

## Données stockées en SQL

### Métadonnées crypto
- Informations générales (nom, description, market cap)
- Contrats blockchain (adresses, créateurs, dates)
- Relations (wrapped tokens, forks, bridges)
- Plateformes blockchain

### Exchanges
- Configuration des exchanges
- Paires de trading disponibles
- Statut et métadonnées

### Stratégies et signaux
- Stratégies configurées
- Signaux générés (BUY/SELL/HOLD)
- Historique des signaux

### Trades et positions
- Trades exécutés
- Positions ouvertes
- PnL et performance

### Performance
- Statistiques agrégées par stratégie
- Performance par période

## Installation

```bash
conda activate cryptocluster
pip install sqlalchemy alembic
```

## Configuration

### Développement (SQLite)

Par défaut, utilise SQLite local (`crypto.db`) :

```python
# Pas de configuration nécessaire
```

### Production (PostgreSQL)

Définir la variable d'environnement :

```bash
export DATABASE_URL="postgresql://user:password@localhost/crypto"
```

## Initialisation

```bash
conda activate cryptocluster
python database/scripts/init_db.py
```

Cela crée le fichier `crypto.db` avec toutes les tables.

## Utilisation basique

### Avec FastAPI

```python
from fastapi import Depends
from sqlalchemy.orm import Session
from database import get_db
from database.crud import crypto as crud_crypto

@router.get("/metadata/{symbol}")
async def get_metadata(symbol: str, db: Session = Depends(get_db)):
    metadata = crud_crypto.get_crypto_metadata(db, symbol)
    return metadata
```

### En Python direct

```python
from database import SessionLocal
from database.crud import crypto as crud_crypto

db = SessionLocal()
metadata = crud_crypto.get_crypto_metadata(db, "BTC")
db.close()
```

## Intégration avec crypto_metadata

Le module `crypto_metadata` peut sauvegarder directement en base :

```python
from database import get_db
from database.crud import crypto as crud_crypto
from crypto_metadata.core.metadata_service import MetadataService

# Collecter
service = MetadataService()
metadata = service.collect_metadata("BTC", save=False)

# Sauvegarder en base
db = next(get_db())
crud_crypto.create_crypto_metadata(db, metadata)
```

Voir `database/examples/integration_example.py` pour un exemple complet.

## Endpoints API disponibles

Une fois l'API démarrée, les endpoints suivants sont disponibles :

- `GET /api/metadata/{symbol}` - Métadonnées d'une crypto
- `GET /api/metadata/` - Liste toutes les métadonnées
- `GET /api/metadata/{symbol}/contracts` - Contrats blockchain
- `GET /api/metadata/{symbol}/relationships` - Relations entre cryptos

## Migrations (Alembic)

Pour gérer les changements de schéma :

```bash
# Initialiser Alembic (une seule fois)
alembic init alembic

# Créer une migration
alembic revision --autogenerate -m "Description du changement"

# Appliquer les migrations
alembic upgrade head

# Revenir en arrière
alembic downgrade -1
```

## Avantages de cette architecture

1. **Séparation claire** :
   - RedisTimeSeries : Temps réel (garde)
   - InfluxDB : Séries temporelles (garde)
   - SQL : Données relationnelles (nouveau)

2. **Flexibilité** :
   - SQLite pour dev (simple, pas de serveur)
   - PostgreSQL pour prod (robuste, scalable)

3. **Requêtes complexes** :
   - JOIN entre tables
   - Agrégations
   - Filtres avancés

4. **Intégrité référentielle** :
   - Foreign keys
   - Contraintes
   - Transactions ACID

## Prochaines étapes

1. Créer les migrations Alembic
2. Migrer les données existantes depuis crypto_metadata
3. Créer les endpoints API pour trades et stratégies
4. Implémenter les agrégations de performance

