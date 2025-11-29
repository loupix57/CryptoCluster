"""
Interface abstraite pour agents RL
Pattern Strategy pour interchanger différents agents
"""

from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class RLAgent(ABC):
    """
    Interface abstraite pour tous les agents RL.
    
    Cette classe définit le contrat que tous les agents doivent respecter.
    Utilise le pattern Strategy pour permettre d'interchanger différents agents.
    """
    
    def __init__(self, agent_name):
        """
        Initialise un agent RL.
        
        Args:
            agent_name: Nom de l'agent (ex: 'qlearning_agent')
        """
        self.agent_name = agent_name
        self.is_initialized = False
    
    @abstractmethod
    def initialize(self):
        """
        Initialise l'agent (charge les modèles, etc.).
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        # Doit retourner un booléen
        pass
    
    @abstractmethod
    def select_action(self, state):
        """
        Sélectionne une action selon l'état actuel.
        
        Args:
            state: État actuel de l'environnement
        
        Returns:
            Action à effectuer
        """
        # state peut être un vecteur, un dict, etc.
        pass
    
    @abstractmethod
    def update(self, state, action, reward, next_state, done):
        """
        Met à jour l'agent avec une nouvelle expérience.
        
        Args:
            state: État actuel
            action: Action effectuée
            reward: Récompense reçue
            next_state: État suivant
            done: True si l'épisode est terminé
        """
        # reward: float, done: bool
        pass

