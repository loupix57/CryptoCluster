"""
Détecteur d'anomalies statistique (léger pour Raspberry Pi)
Utilise Z-score et IQR (Interquartile Range)
"""

import logging
import statistics
from typing import Any, Dict, List, Optional
from .base_detector import AnomalyDetector

logger = logging.getLogger(__name__)


class StatisticalDetector(AnomalyDetector):
    """
    Détecteur d'anomalies utilisant des méthodes statistiques.
    
    Méthodes utilisées :
    - Z-score : Détecte les valeurs éloignées de la moyenne
    - IQR (Interquartile Range) : Détecte les valeurs en dehors de la plage normale
    
    Léger et efficace pour Raspberry Pi 3B+.
    """
    
    def __init__(self, detector_name: str = 'statistical_detector', z_threshold: float = 3.0):
        """
        Initialise le détecteur statistique.
        
        Args:
            detector_name: Nom du détecteur
            z_threshold: Seuil Z-score pour détecter les anomalies (défaut: 3.0)
        """
        super().__init__(detector_name)
        self.z_threshold = z_threshold
        self.history: List[float] = []
        self.max_history_size = 1000  # Limiter l'historique pour économiser la mémoire
    
    def initialize(self) -> bool:
        """
        Initialise le détecteur statistique.
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        self.is_initialized = True
        logger.info("Détecteur statistique initialisé")
        return True
    
    def update_history(self, value: float):
        """
        Met à jour l'historique avec une nouvelle valeur.
        
        Args:
            value: Nouvelle valeur à ajouter à l'historique
        """
        self.history.append(value)
        
        # Limiter la taille de l'historique
        if len(self.history) > self.max_history_size:
            self.history = self.history[-self.max_history_size:]
    
    def detect(self, value: float, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Détecte si une valeur est une anomalie.
        
        Args:
            value: Valeur à vérifier
            context: Contexte supplémentaire (historique, etc.)
        
        Returns:
            Dictionnaire avec les résultats de la détection
        """
        if not self.is_initialized:
            raise RuntimeError("Le détecteur n'est pas initialisé")
        
        try:
            # Utiliser l'historique fourni dans le contexte ou l'historique interne
            history = context.get('history', self.history) if context else self.history
            
            # Mettre à jour l'historique interne
            self.update_history(value)
            
            # Si l'historique est trop petit, ne pas détecter d'anomalie
            if len(history) < 10:
                return {
                    'success': True,
                    'is_anomaly': False,
                    'reason': 'Historique insuffisant',
                    'value': value,
                    'method': 'statistical'
                }
            
            # Calculer les statistiques
            mean = statistics.mean(history)
            stdev = statistics.stdev(history) if len(history) > 1 else 0.0
            
            # Z-score
            z_score = abs((value - mean) / stdev) if stdev > 0 else 0.0
            is_z_anomaly = z_score > self.z_threshold
            
            # IQR (Interquartile Range)
            q1 = statistics.quantiles(history, n=4)[0] if len(history) >= 4 else history[0]
            q3 = statistics.quantiles(history, n=4)[2] if len(history) >= 4 else history[-1]
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            is_iqr_anomaly = value < lower_bound or value > upper_bound
            
            # Considérer comme anomalie si l'une des méthodes détecte une anomalie
            is_anomaly = is_z_anomaly or is_iqr_anomaly
            
            return {
                'success': True,
                'is_anomaly': is_anomaly,
                'value': value,
                'method': 'statistical',
                'z_score': z_score,
                'z_anomaly': is_z_anomaly,
                'iqr_anomaly': is_iqr_anomaly,
                'mean': mean,
                'stdev': stdev,
                'lower_bound': lower_bound,
                'upper_bound': upper_bound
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
        results = []
        for value in values:
            result = self.detect(value, context)
            results.append(result)
        return results

