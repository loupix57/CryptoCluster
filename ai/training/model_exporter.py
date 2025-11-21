"""
Exporteur de modèles pour Raspberry Pi
"""

import logging
import joblib
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)


class ModelExporter:
    """
    Exporteur de modèles pour déploiement sur Raspberry Pi.
    
    Optimise les modèles et prépare les métadonnées pour le déploiement.
    """
    
    @staticmethod
    def export_model(model, model_path, metadata=None):
        """
        Exporte un modèle pour Raspberry Pi.
        
        Args:
            model: Modèle à exporter
            model_path: Chemin où sauvegarder le modèle
            metadata: Métadonnées optionnelles
        
        Returns:
            True si l'export réussit, False sinon
        """
        # model: instance sklearn, model_path: chaîne, metadata: dict optionnel
        try:
            model_path_obj = Path(model_path)
            model_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            # Sauvegarder le modèle
            joblib.dump(model, model_path)
            logger.info(f"Modèle exporté: {model_path}")
            
            # Sauvegarder les métadonnées si fournies
            if metadata:
                metadata_path = model_path_obj.with_suffix('.metadata.pkl')
                with open(metadata_path, 'wb') as f:
                    pickle.dump(metadata, f)
                logger.info(f"Métadonnées exportées: {metadata_path}")
            
            # Vérifier la taille
            size_mb = model_path_obj.stat().st_size / (1024 * 1024)
            logger.info(f"Taille du modèle: {size_mb:.2f} MB")
            
            if size_mb > 10:
                logger.warning("⚠️  Le modèle est peut-être trop lourd pour Raspberry Pi 3B+")
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de l'export: {e}")
            return False
    
    @staticmethod
    def optimize_model_size(model, X_train, y_train):
        """
        Optimise un modèle pour réduire sa taille.
        
        Args:
            model: Modèle à optimiser
            X_train: Données d'entraînement
            y_train: Targets d'entraînement
        
        Returns:
            Modèle optimisé
        """
        # model: instance sklearn, X_train/y_train: données d'entraînement
        try:
            # Réduire le nombre d'arbres si possible
            if hasattr(model, 'n_estimators'):
                original_n = model.n_estimators
                model.n_estimators = min(original_n, 50)
                if model.n_estimators != original_n:
                    logger.info(f"Arbres réduits: {original_n} → {model.n_estimators}")
                    model.fit(X_train, y_train)
            
            # Réduire la profondeur si possible
            if hasattr(model, 'max_depth'):
                original_depth = model.max_depth
                model.max_depth = min(original_depth, 5)
                if model.max_depth != original_depth:
                    logger.info(f"Profondeur réduite: {original_depth} → {model.max_depth}")
                    model.fit(X_train, y_train)
            
            return model
            
        except Exception as e:
            logger.error(f"Erreur lors de l'optimisation: {e}")
            return model

