# Module Database - SQLAlchemy

Module de base de données utilisant SQLAlchemy pour stocker les données structurées du projet.

## Architecture

- **SQLite** : Développement local (fichier `crypto.db`)
- **PostgreSQL** : Production (serveur dédié)

## Structure

```
database/
├── __init__.py              # Configuration SQLAlchemy (engine, session, base)
├── models/                  # Modèles SQLAlchemy
│   ├── crypto.py           # Métadonnées crypto
│   ├── exchange.py         # Exchanges
│   ├── strategy.py         # Stratégies et signaux
│   ├── trade.py            # Trades et positions
│   └── performance.py      # Performance
├── crud/                   # Opérations CRUD
│   ├── crypto.py
│   └── strategy.py
└── scripts/                # Scripts utilitaires
    └── init_db.py          # Initialisation de la base
```

## Installation

```bash
conda activate cryptocluster
pip install sqlalchemy alembic
```

## Configuration

### Développement (SQLite)

Par défaut, utilise SQLite local :

```python
# Pas de configuration nécessaire, utilise crypto.db par défaut
```

### Production (PostgreSQL)

Définir la variable d'environnement :

```bash
export DATABASE_URL="postgresql://user:password@localhost/crypto"
```

Ou dans le code :

```python
import os
os.environ["DATABASE_URL"] = "postgresql://user:password@localhost/crypto"
```

## Initialisation

```bash
conda activate cryptocluster
python database/scripts/init_db.py
```

Cela crée le fichier `crypto.db` (SQLite) avec toutes les tables.

## Utilisation avec FastAPI

```python
from fastapi import Depends
from sqlalchemy.orm import Session
from database import get_db

@app.get("/items")
def get_items(db: Session = Depends(get_db)):
    return db.query(Item).all()
```

## Modèles disponibles

### Crypto

- `CryptoMetadata` : Métadonnées principales
- `CryptoContract` : Contrats blockchain
- `CryptoRelationship` : Relations entre cryptos
- `CryptoPlatform` : Plateformes blockchain

### Exchange

- `Exchange` : Exchanges configurés
- `TradingPair` : Paires de trading

### Strategy

- `Strategy` : Stratégies de trading
- `Signal` : Signaux générés

### Trade

- `Trade` : Trades exécutés
- `Position` : Positions ouvertes

### Performance

- `StrategyPerformance` : Performance agrégée

## CRUD

Les opérations CRUD sont dans `database/crud/` :

```python
from database.crud import crypto as crud_crypto
from database import get_db

db = next(get_db())
metadata = crud_crypto.get_crypto_metadata(db, "BTC")
```

## Migrations (Alembic)

Pour gérer les migrations de schéma :

```bash
# Initialiser Alembic (une seule fois)
alembic init alembic

# Créer une migration
alembic revision --autogenerate -m "Description"

# Appliquer les migrations
alembic upgrade head
```

## Intégration avec crypto_metadata

Le module `crypto_metadata` peut utiliser cette base de données :

```python
from database import get_db
from database.crud import crypto as crud_crypto
from crypto_metadata.core.metadata_service import MetadataService

# Collecter les métadonnées
service = MetadataService()
metadata = service.collect_metadata("BTC")

# Sauvegarder dans la base
db = next(get_db())
crud_crypto.create_crypto_metadata(db, metadata)
```

## Voir aussi

- [Documentation complète](../docs/database_architecture.md)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [FastAPI + SQLAlchemy](https://fastapi.tiangolo.com/tutorial/sql-databases/)

