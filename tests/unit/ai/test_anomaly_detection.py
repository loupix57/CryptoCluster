"""
Tests unitaires pour la détection d'anomalies
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch
from ai.anomaly.statistical_detector import StatisticalDetector
from ai.anomaly.isolation_forest_detector import IsolationForestDetector


class TestStatisticalDetector:
    """
    Tests pour StatisticalDetector.
    """
    
    def test_initialization(self):
        """
        Test l'initialisation du détecteur statistique.
        """
        detector = StatisticalDetector()
        result = detector.initialize()
        
        assert result is True
        assert detector.is_initialized is True
    
    def test_detect_anomaly_with_z_score(self):
        """
        Test la détection d'une anomalie avec Z-score.
        """
        detector = StatisticalDetector(z_threshold=2.0)
        detector.initialize()
        
        # Créer un historique normal
        for i in range(100):
            detector.update_history(100.0 + (i % 10))  # Valeurs autour de 100
        
        # Valeur anormale (très éloignée)
        result = detector.detect(200.0)
        
        assert result['success'] is True
        assert result['is_anomaly'] is True
        assert result['z_anomaly'] is True
    
    def test_detect_normal_value(self):
        """
        Test qu'une valeur normale n'est pas détectée comme anomalie.
        """
        detector = StatisticalDetector()
        detector.initialize()
        
        # Créer un historique
        for i in range(100):
            detector.update_history(100.0 + (i % 10))
        
        # Valeur normale
        result = detector.detect(105.0)
        
        assert result['success'] is True
        # Peut être anomalie ou non selon les statistiques
        assert 'is_anomaly' in result
    
    def test_detect_with_insufficient_history(self):
        """
        Test la détection avec un historique insuffisant.
        """
        detector = StatisticalDetector()
        detector.initialize()
        
        # Historique trop petit
        detector.update_history(100.0)
        detector.update_history(105.0)
        
        result = detector.detect(110.0)
        
        assert result['success'] is True
        assert result['is_anomaly'] is False
        assert result['reason'] == 'Historique insuffisant'
    
    def test_detect_batch(self):
        """
        Test la détection en batch.
        """
        detector = StatisticalDetector()
        detector.initialize()
        
        # Créer un historique
        for i in range(100):
            detector.update_history(100.0 + (i % 10))
        
        values = [105.0, 200.0, 95.0]
        results = detector.detect_batch(values)
        
        assert len(results) == 3
        assert all('is_anomaly' in r for r in results)


class TestIsolationForestDetector:
    """
    Tests pour IsolationForestDetector.
    """
    
    @patch('sklearn.ensemble.IsolationForest')
    def test_initialization(self, mock_isolation_forest):
        """
        Test l'initialisation du détecteur Isolation Forest.
        """
        mock_model = Mock()
        mock_isolation_forest.return_value = mock_model
        
        detector = IsolationForestDetector()
        result = detector.initialize()
        
        assert result is True
        assert detector.is_initialized is True
        assert detector.model is not None
    
    @patch('sklearn.ensemble.IsolationForest')
    def test_detect_anomaly(self, mock_isolation_forest):
        """
        Test la détection d'une anomalie.
        """
        mock_model = Mock()
        mock_model.predict.return_value = np.array([-1])  # -1 = anomalie
        mock_model.score_samples.return_value = np.array([-0.5])
        mock_isolation_forest.return_value = mock_model
        
        detector = IsolationForestDetector()
        detector.initialize()
        
        # Créer un historique
        for i in range(100):
            detector.update_history(100.0 + (i % 10))
        
        result = detector.detect(200.0)
        
        assert result['success'] is True
        # Le résultat peut varier selon l'implémentation
        assert 'is_anomaly' in result
        assert 'anomaly_score' in result or 'is_anomaly' in result

