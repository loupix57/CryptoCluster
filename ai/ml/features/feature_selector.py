"""
Sélection de features pour optimiser les modèles
"""

import pandas as pd
import numpy as np
from typing import List, Optional
from sklearn.feature_selection import SelectKBest, f_regression, f_classif
import logging

logger = logging.getLogger(__name__)


class FeatureSelector:
    """
    Sélecteur de features pour optimiser les modèles ML.
    
    Utile pour réduire la complexité des modèles et améliorer les performances
    sur Raspberry Pi 3B+.
    """
    
    @staticmethod
    def select_best_features(X: pd.DataFrame, y: pd.Series, k: int = 15, 
                            task: str = 'regression') -> List[str]:
        """
        Sélectionne les k meilleures features.
        
        Args:
            X: DataFrame avec les features
            y: Série avec la target
            k: Nombre de features à sélectionner
            task: Type de tâche ('regression' ou 'classification')
        
        Returns:
            Liste des noms des features sélectionnées
        """
        try:
            # Nettoyer les NaN
            valid_idx = ~(X.isna().any(axis=1) | y.isna())
            X_clean = X[valid_idx]
            y_clean = y[valid_idx]
            
            # Choisir la fonction de score selon la tâche
            if task == 'regression':
                score_func = f_regression
            else:
                score_func = f_classif
            
            # Sélectionner les meilleures features
            selector = SelectKBest(score_func=score_func, k=min(k, len(X_clean.columns)))
            X_selected = selector.fit_transform(X_clean, y_clean)
            
            # Obtenir les noms des features sélectionnées
            selected_features = X_clean.columns[selector.get_support()].tolist()
            
            logger.info(f"Sélectionné {len(selected_features)} features sur {len(X_clean.columns)}")
            
            return selected_features
            
        except Exception as e:
            logger.error(f"Erreur lors de la sélection de features: {e}")
            # Retourner toutes les features en cas d'erreur
            return list(X.columns)
    
    @staticmethod
    def select_by_correlation(X: pd.DataFrame, y: pd.Series, threshold: float = 0.1) -> List[str]:
        """
        Sélectionne les features selon leur corrélation avec la target.
        
        Args:
            X: DataFrame avec les features
            y: Série avec la target
            threshold: Seuil de corrélation minimum
        
        Returns:
            Liste des noms des features sélectionnées
        """
        try:
            # Nettoyer les NaN
            valid_idx = ~(X.isna().any(axis=1) | y.isna())
            X_clean = X[valid_idx]
            y_clean = y[valid_idx]
            
            # Calculer les corrélations
            correlations = X_clean.corrwith(y_clean).abs()
            
            # Sélectionner les features avec corrélation > threshold
            selected_features = correlations[correlations > threshold].index.tolist()
            
            logger.info(f"Sélectionné {len(selected_features)} features par corrélation")
            
            return selected_features
            
        except Exception as e:
            logger.error(f"Erreur lors de la sélection par corrélation: {e}")
            return list(X.columns)

