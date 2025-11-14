"""
Configuration partagée pour les tests pytest
"""

import pytest
import sys
from pathlib import Path

# Ajouter le répertoire racine au PYTHONPATH
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


@pytest.fixture
def sample_ohlcv_data():
    """
    Donnees OHLCV d'exemple pour les tests.
    """
    return [
        [1000, 100.0, 105.0, 95.0, 102.0, 1000.0],  # Bougie 1
        [2000, 102.0, 108.0, 100.0, 106.0, 1200.0],  # Bougie 2
        [3000, 106.0, 110.0, 104.0, 108.0, 1500.0],  # Bougie 3
        [4000, 108.0, 112.0, 106.0, 110.0, 1800.0],  # Bougie 4
        [5000, 110.0, 115.0, 108.0, 113.0, 2000.0],  # Bougie 5
    ]


@pytest.fixture
def sample_indicators():
    """
    Indicateurs techniques d'exemple pour les tests.
    """
    return {
        'rsi': 55.0,
        'macd': [100.0, 50.0, 50.0],
        'sma_20': 105.0,
        'sma_50': 100.0,
        'bb_upper': 115.0,
        'bb_lower': 95.0
    }

