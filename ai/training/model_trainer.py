"""
Entraîneur de modèles ML légers (pour PC/Cloud)
"""

import logging
import joblib
import pickle
from pathlib import Path
from typing import Optional, Dict, Any
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score, classification_report
import pandas as pd

logger = logging.getLogger(__name__)


class ModelTrainer:
    """
    Entraîneur de modèles ML légers adaptés aux Raspberry Pi 3B+.
    
    Cette classe permet d'entraîner des modèles sur PC/Cloud et de les exporter
    pour être utilisés sur Raspberry Pi.
    """
    
    def __init__(self):
        """Initialise l'entraîneur."""
        self.models_dir = Path('models')
        self.models_dir.mkdir(exist_ok=True)
    
    def train_price_predictor(self, X: pd.DataFrame, y: pd.Series,
                            n_estimators: int = 30,
                            max_depth: int = 5,
                            test_size: float = 0.2,
                            model_name: str = 'price_predictor_light') -> Optional[Dict[str, Any]]:
        """
        Entraîne un modèle de prédiction de prix.
        
        Args:
            X: DataFrame avec les features
            y: Série avec les prix cibles
            n_estimators: Nombre d'arbres (défaut: 30, léger pour RPi)
            max_depth: Profondeur maximale (défaut: 5, léger pour RPi)
            test_size: Proportion de données de test (défaut: 0.2)
            model_name: Nom du modèle (défaut: 'price_predictor_light')
        
        Returns:
            Dictionnaire avec les résultats de l'entraînement
        """
        try:
            # Nettoyer les données
            valid_idx = ~(X.isna().any(axis=1) | y.isna())
            X_clean = X[valid_idx]
            y_clean = y[valid_idx]
            
            logger.info(f"Données valides: {len(X_clean)} échantillons")
            
            # Diviser en train/test
            X_train, X_test, y_train, y_test = train_test_split(
                X_clean, y_clean, test_size=test_size, random_state=42, shuffle=False
            )
            
            # Créer le modèle
            model = RandomForestRegressor(
                n_estimators=n_estimators,
                max_depth=max_depth,
                min_samples_split=10,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=-1
            )
            
            # Entraîner
            logger.info("Entraînement du modèle...")
            model.fit(X_train, y_train)
            
            # Évaluer
            y_pred = model.predict(X_test)
            mse = mean_squared_error(y_test, y_pred)
            r2 = r2_score(y_test, y_pred)
            
            logger.info(f"MSE: {mse:.2f}")
            logger.info(f"R²: {r2:.4f}")
            
            # Sauvegarder le modèle
            model_path = self.models_dir / f"{model_name}.pkl"
            joblib.dump(model, model_path)
            logger.info(f"Modèle sauvegardé: {model_path}")
            
            # Sauvegarder les métadonnées
            metadata = {
                'feature_names': list(X_clean.columns),
                'model_type': 'sklearn',
                'model_class': 'RandomForestRegressor',
                'mse': float(mse),
                'r2': float(r2),
                'n_features': len(X_clean.columns),
                'n_train_samples': len(X_train),
                'n_test_samples': len(X_test),
                'n_estimators': n_estimators,
                'max_depth': max_depth
            }
            
            metadata_path = self.models_dir / f"{model_name}.metadata.pkl"
            with open(metadata_path, 'wb') as f:
                pickle.dump(metadata, f)
            logger.info(f"Métadonnées sauvegardées: {metadata_path}")
            
            return {
                'success': True,
                'model_path': str(model_path),
                'metadata_path': str(metadata_path),
                'mse': float(mse),
                'r2': float(r2)
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de l'entraînement: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def train_pattern_classifier(self, X: pd.DataFrame, y: pd.Series,
                                n_estimators: int = 30,
                                max_depth: int = 5,
                                test_size: float = 0.2,
                                model_name: str = 'pattern_classifier_light') -> Optional[Dict[str, Any]]:
        """
        Entraîne un modèle de classification de patterns.
        
        Args:
            X: DataFrame avec les features
            y: Série avec les classes de patterns
            n_estimators: Nombre d'arbres (défaut: 30)
            max_depth: Profondeur maximale (défaut: 5)
            test_size: Proportion de données de test (défaut: 0.2)
            model_name: Nom du modèle (défaut: 'pattern_classifier_light')
        
        Returns:
            Dictionnaire avec les résultats de l'entraînement
        """
        try:
            # Nettoyer les données
            valid_idx = ~(X.isna().any(axis=1) | y.isna())
            X_clean = X[valid_idx]
            y_clean = y[valid_idx]
            
            # Diviser en train/test
            X_train, X_test, y_train, y_test = train_test_split(
                X_clean, y_clean, test_size=test_size, random_state=42, shuffle=False
            )
            
            # Créer le modèle
            model = RandomForestClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                min_samples_split=10,
                random_state=42,
                n_jobs=-1
            )
            
            # Entraîner
            logger.info("Entraînement du modèle de classification...")
            model.fit(X_train, y_train)
            
            # Évaluer
            y_pred = model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            
            logger.info(f"Accuracy: {accuracy:.4f}")
            logger.info("\nClassification Report:")
            logger.info(classification_report(y_test, y_pred))
            
            # Sauvegarder
            model_path = self.models_dir / f"{model_name}.pkl"
            joblib.dump(model, model_path)
            
            # Métadonnées
            metadata = {
                'feature_names': list(X_clean.columns),
                'model_type': 'sklearn',
                'model_class': 'RandomForestClassifier',
                'accuracy': float(accuracy),
                'n_features': len(X_clean.columns),
                'n_train_samples': len(X_train),
                'n_test_samples': len(X_test)
            }
            
            metadata_path = self.models_dir / f"{model_name}.metadata.pkl"
            with open(metadata_path, 'wb') as f:
                pickle.dump(metadata, f)
            
            return {
                'success': True,
                'model_path': str(model_path),
                'metadata_path': str(metadata_path),
                'accuracy': float(accuracy)
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de l'entraînement: {e}")
            return {
                'success': False,
                'error': str(e)
            }

