"""
Pipelines d'inference distribuée (Template Method Pattern)
"""

from .base_inference import BaseInference
from .price_inference import PriceInference
from .pattern_inference import PatternInference

__all__ = [
    'BaseInference',
    'PriceInference',
    'PatternInference',
]

