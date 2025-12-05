"""
Router pour les données sociales (réseaux sociaux et articles)
"""

import os
import logging
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from datetime import datetime

from social_data.core.social_service import SocialService

logger = logging.getLogger(__name__)

# Créer le router FastAPI
router = APIRouter(prefix="/api/social", tags=["social"])


def get_social_service():
    """
    Dependency pour SocialService.
    Charge la configuration depuis les variables d'environnement.
    """
    providers_config = {
        "twitter": {
            "bearer_token": os.getenv("TWITTER_BEARER_TOKEN"),
            "client_id": os.getenv("TWITTER_CLIENT_ID"),
            "client_secret": os.getenv("TWITTER_CLIENT_SECRET"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        },
        "reddit": {
            "client_id": os.getenv("REDDIT_CLIENT_ID"),
            "client_secret": os.getenv("REDDIT_CLIENT_SECRET"),
            "user_agent": os.getenv("REDDIT_USER_AGENT", "CryptoCluster/0.1.0"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        },
        "articles": {
            "newsapi_key": os.getenv("NEWSAPI_KEY"),
            "timeout": int(os.getenv("SOCIAL_API_TIMEOUT", 30))
        }
    }
    
    return SocialService(providers_config)


@router.get("/search")
async def search_social(
    query: str = Query(..., description="Terme de recherche"),
    providers: Optional[str] = Query(None, description="Providers à utiliser (séparés par des virgules: twitter,reddit,articles)"),
    limit: int = Query(50, description="Nombre maximum de résultats par provider"),
    since: Optional[str] = Query(None, description="Date de début (format ISO)"),
    until: Optional[str] = Query(None, description="Date de fin (format ISO)")
):
    """
    Recherche des contenus sur les réseaux sociaux et articles.
    
    Args:
        query: Terme de recherche (ex: 'bitcoin', 'BTC', 'ethereum')
        providers: Liste de providers (twitter,reddit,articles) ou None pour tous
        limit: Nombre maximum de résultats par provider
        since: Date de début au format ISO (ex: 2024-01-01T00:00:00Z)
        until: Date de fin au format ISO
    
    Returns:
        Dictionnaire avec les résultats par provider
    """
    try:
        service = get_social_service()
        
        # Parser les providers si fournis
        providers_list = None
        if providers:
            providers_list = [p.strip() for p in providers.split(",")]
        
        # Parser les dates si fournies
        since_dt = None
        if since:
            try:
                since_dt = datetime.fromisoformat(since.replace("Z", "+00:00"))
            except:
                raise HTTPException(status_code=400, detail="Format de date 'since' invalide (utiliser ISO format)")
        
        until_dt = None
        if until:
            try:
                until_dt = datetime.fromisoformat(until.replace("Z", "+00:00"))
            except:
                raise HTTPException(status_code=400, detail="Format de date 'until' invalide (utiliser ISO format)")
        
        # Rechercher
        results = service.search(
            query=query,
            providers=providers_list,
            limit=limit,
            since=since_dt,
            until=until_dt
        )
        
        service.close()
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur recherche sociale: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur lors de la recherche: {str(e)}")


@router.get("/symbol/{symbol}")
async def get_social_by_symbol(
    symbol: str,
    providers: Optional[str] = Query(None, description="Providers à utiliser (séparés par des virgules)"),
    limit: int = Query(50, description="Nombre maximum de résultats par provider"),
    since: Optional[str] = Query(None, description="Date de début (format ISO)"),
    until: Optional[str] = Query(None, description="Date de fin (format ISO)")
):
    """
    Recherche des contenus pour un symbole crypto spécifique.
    
    Args:
        symbol: Symbole de la crypto (ex: BTC, ETH, SOL)
        providers: Liste de providers (twitter,reddit,articles) ou None pour tous
        limit: Nombre maximum de résultats par provider
        since: Date de début au format ISO
        until: Date de fin au format ISO
    
    Returns:
        Dictionnaire avec les résultats par provider
    """
    try:
        service = get_social_service()
        
        # Parser les providers si fournis
        providers_list = None
        if providers:
            providers_list = [p.strip() for p in providers.split(",")]
        
        # Parser les dates si fournies
        since_dt = None
        if since:
            try:
                since_dt = datetime.fromisoformat(since.replace("Z", "+00:00"))
            except:
                raise HTTPException(status_code=400, detail="Format de date 'since' invalide")
        
        until_dt = None
        if until:
            try:
                until_dt = datetime.fromisoformat(until.replace("Z", "+00:00"))
            except:
                raise HTTPException(status_code=400, detail="Format de date 'until' invalide")
        
        # Rechercher par symbole
        results = service.search_by_symbol(
            symbol=symbol,
            providers=providers_list,
            limit=limit,
            since=since_dt,
            until=until_dt
        )
        
        service.close()
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur recherche sociale pour {symbol}: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur lors de la recherche: {str(e)}")


@router.get("/providers")
async def get_providers():
    """
    Retourne la liste des providers disponibles.
    
    Returns:
        Liste des noms de providers disponibles
    """
    try:
        service = get_social_service()
        providers = service.get_providers()
        service.close()
        return {"providers": providers}
    except Exception as e:
        logger.error(f"Erreur récupération providers: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

