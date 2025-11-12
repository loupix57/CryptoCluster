"""
Modèles ML concrets (légers pour Raspberry Pi)
"""

from .sklearn_model import SklearnModel
from .xgboost_model import XGBoostModel

__all__ = [
    'SklearnModel',
    'XGBoostModel',
]

