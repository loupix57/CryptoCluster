"""
Router pour les stratégies de trading

Ce router expose les endpoints pour gérer et consulter les stratégies
de trading disponibles dans le système. Compatible Python 3.9 pour Raspberry Pi 2B+.
"""

from fastapi import APIRouter, HTTPException
from api.models.schemas import StrategyInfo
from exchanges.strategies import StrategyFactory

# Créer le router FastAPI
router = APIRouter()


@router.get("/strategies")
async def get_strategies():
    """
    Récupère la liste de toutes les stratégies disponibles.
    
    Les stratégies sont récupérées depuis la StrategyFactory qui contient
    toutes les stratégies enregistrées (engulfing, hammer_shooting_star, etc.).
    
    Returns:
        Liste de StrategyInfo avec les détails de chaque stratégie
    """
    try:
        # Récupérer les stratégies depuis la factory
        strategy_names = ['engulfing', 'hammer_shooting_star', 'three_soldiers_crows']
        
        strategies = []
        for name in strategy_names:
            if StrategyFactory.is_strategy_available(name):
                strategy = StrategyFactory.create(name)
                strategies.append(StrategyInfo(
                    name=name,
                    description=f"Stratégie {name}",
                    params=strategy.params if strategy else None,
                    active=False  # TODO: gérer l'état actif/inactif
                ))
        
        return strategies
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")


@router.get("/strategies/{strategy_name}", response_model=StrategyInfo)
async def get_strategy(strategy_name):
    """
    Récupère les détails d'une stratégie spécifique.
    
    Args:
        strategy_name: Nom de la stratégie (ex: 'engulfing')
    
    Returns:
        StrategyInfo avec les détails de la stratégie
    
    Raises:
        HTTPException 404 si la stratégie n'existe pas
    """
    try:
        if not StrategyFactory.is_strategy_available(strategy_name):
            raise HTTPException(status_code=404, detail=f"Stratégie {strategy_name} non trouvée")
        
        strategy = StrategyFactory.create(strategy_name)
        return StrategyInfo(
            name=strategy_name,
            description=f"Stratégie {strategy_name}",
            params=strategy.params if strategy else None,
            active=False
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

