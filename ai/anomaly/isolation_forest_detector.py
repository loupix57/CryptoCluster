"""
Détecteur d'anomalies utilisant Isolation Forest (léger pour Raspberry Pi)
"""

import logging
from typing import Any, Dict, List, Optional
from .base_detector import AnomalyDetector

logger = logging.getLogger(__name__)


class IsolationForestDetector(AnomalyDetector):
    """
    Détecteur d'anomalies utilisant Isolation Forest.
    
    Isolation Forest est un algorithme léger et efficace pour détecter
    les anomalies. Adapté pour Raspberry Pi 3B+ avec des modèles pré-entraînés.
    """
    
    def __init__(self, detector_name: str = 'isolation_forest_detector'):
        """
        Initialise le détecteur Isolation Forest.
        
        Args:
            detector_name: Nom du détecteur
        """
        super().__init__(detector_name)
        self.model = None
        self.history: List[float] = []
        self.max_history_size = 1000
    
    def initialize(self, model_path: Optional[str] = None) -> bool:
        """
        Initialise le détecteur Isolation Forest.
        
        Args:
            model_path: Chemin vers un modèle pré-entraîné (optionnel)
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        try:
            from sklearn.ensemble import IsolationForest
            
            if model_path:
                # Charger un modèle pré-entraîné
                import joblib
                self.model = joblib.load(model_path)
            else:
                # Créer un nouveau modèle (sera entraîné avec l'historique)
                self.model = IsolationForest(
                    contamination=0.1,  # 10% d'anomalies attendues
                    random_state=42,
                    n_estimators=50  # Nombre d'arbres réduit pour Raspberry Pi
                )
            
            self.is_initialized = True
            logger.info("Détecteur Isolation Forest initialisé")
            return True
            
        except ImportError:
            logger.error("scikit-learn n'est pas installé. Installez-le avec: pip install scikit-learn")
            self.is_initialized = False
            return False
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation du détecteur Isolation Forest: {e}")
            self.is_initialized = False
            return False
    
    def update_history(self, value: float):
        """
        Met à jour l'historique et réentraîne le modèle si nécessaire.
        
        Args:
            value: Nouvelle valeur à ajouter à l'historique
        """
        self.history.append(value)
        
        # Limiter la taille de l'historique
        if len(self.history) > self.max_history_size:
            self.history = self.history[-self.max_history_size:]
        
        # Réentraîner le modèle si l'historique est suffisant
        if len(self.history) >= 50 and self.model is not None:
            try:
                import numpy as np
                X = np.array(self.history).reshape(-1, 1)
                self.model.fit(X)
            except Exception as e:
                logger.warning(f"Erreur lors de la réentraînement du modèle: {e}")
    
    def detect(self, value: float, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Détecte si une valeur est une anomalie.
        
        Args:
            value: Valeur à vérifier
            context: Contexte supplémentaire
        
        Returns:
            Dictionnaire avec les résultats de la détection
        """
        if not self.is_initialized or self.model is None:
            raise RuntimeError("Le détecteur n'est pas initialisé")
        
        try:
            import numpy as np
            
            # Utiliser l'historique fourni dans le contexte ou l'historique interne
            history = context.get('history', self.history) if context else self.history
            
            # Mettre à jour l'historique
            self.update_history(value)
            
            # Si l'historique est trop petit, ne pas détecter d'anomalie
            if len(history) < 50:
                return {
                    'success': True,
                    'is_anomaly': False,
                    'reason': 'Historique insuffisant',
                    'value': value,
                    'method': 'isolation_forest'
                }
            
            # Faire la prédiction
            X = np.array([[value]])
            prediction = self.model.predict(X)[0]
            is_anomaly = prediction == -1  # -1 = anomalie, 1 = normal
            
            # Calculer le score d'anomalie
            score = self.model.score_samples(X)[0]
            
            return {
                'success': True,
                'is_anomaly': is_anomaly,
                'value': value,
                'method': 'isolation_forest',
                'anomaly_score': float(score)
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la détection d'anomalie: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def detect_batch(self, values: List[float], context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Détecte les anomalies dans une liste de valeurs.
        
        Args:
            values: Liste de valeurs à vérifier
            context: Contexte supplémentaire
        
        Returns:
            Liste de dictionnaires avec les résultats
        """
        if not self.is_initialized or self.model is None:
            raise RuntimeError("Le détecteur n'est pas initialisé")
        
        try:
            import numpy as np
            
            # Utiliser l'historique fourni dans le contexte ou l'historique interne
            history = context.get('history', self.history) if context else self.history
            
            # Mettre à jour l'historique avec toutes les valeurs
            for value in values:
                self.update_history(value)
            
            # Si l'historique est trop petit, retourner des résultats par défaut
            if len(history) < 50:
                return [{
                    'success': True,
                    'is_anomaly': False,
                    'reason': 'Historique insuffisant',
                    'value': value,
                    'method': 'isolation_forest'
                } for value in values]
            
            # Faire les prédictions en batch
            X = np.array(values).reshape(-1, 1)
            predictions = self.model.predict(X)
            scores = self.model.score_samples(X)
            
            results = []
            for i, value in enumerate(values):
                is_anomaly = predictions[i] == -1
                results.append({
                    'success': True,
                    'is_anomaly': is_anomaly,
                    'value': value,
                    'method': 'isolation_forest',
                    'anomaly_score': float(scores[i])
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Erreur lors de la détection batch d'anomalies: {e}")
            return [{
                'success': False,
                'error': str(e)
            } for _ in values]

