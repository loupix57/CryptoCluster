"""
Agent Q-Learning (simple pour Raspberry Pi)
Pas de réseau de neurones, juste une table Q
"""

import logging
import random
from typing import Any, Dict, List, Optional
from .base_agent import RLAgent

logger = logging.getLogger(__name__)


class QLearningAgent(RLAgent):
    """
    Agent Q-Learning simple (sans réseau de neurones).
    
    Utilise une table Q pour stocker les valeurs Q(state, action).
    Adapté pour Raspberry Pi 3B+ car très léger en mémoire.
    """
    
    def __init__(self, agent_name: str = 'qlearning_agent', 
                 learning_rate: float = 0.1,
                 discount_factor: float = 0.95,
                 epsilon: float = 0.1):
        """
        Initialise l'agent Q-Learning.
        
        Args:
            agent_name: Nom de l'agent
            learning_rate: Taux d'apprentissage (alpha)
            discount_factor: Facteur d'actualisation (gamma)
            epsilon: Probabilité d'exploration (epsilon-greedy)
        """
        super().__init__(agent_name)
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.epsilon = epsilon
        self.q_table: Dict[str, Dict[str, float]] = {}  # Q[state][action] = value
    
    def initialize(self) -> bool:
        """
        Initialise l'agent Q-Learning.
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        self.is_initialized = True
        logger.info("Agent Q-Learning initialisé")
        return True
    
    def _state_to_key(self, state: Any) -> str:
        """
        Convertit un état en clé pour la table Q.
        
        Args:
            state: État à convertir
        
        Returns:
            Clé de l'état (string)
        """
        if isinstance(state, (list, tuple)):
            # Arrondir les valeurs pour réduire l'espace d'états
            rounded_state = [round(v, 2) for v in state]
            return str(rounded_state)
        else:
            return str(state)
    
    def select_action(self, state: Any) -> Any:
        """
        Sélectionne une action selon l'état actuel (epsilon-greedy).
        
        Args:
            state: État actuel de l'environnement
        
        Returns:
            Action à effectuer
        """
        if not self.is_initialized:
            raise RuntimeError("L'agent n'est pas initialisé")
        
        state_key = self._state_to_key(state)
        
        # Exploration (epsilon-greedy)
        if random.random() < self.epsilon:
            # Action aléatoire
            actions = ['buy', 'sell', 'hold']  # Actions par défaut
            return random.choice(actions)
        
        # Exploitation : choisir l'action avec la meilleure valeur Q
        if state_key in self.q_table and self.q_table[state_key]:
            best_action = max(self.q_table[state_key], key=self.q_table[state_key].get)
            return best_action
        else:
            # Si l'état n'existe pas encore, action aléatoire
            actions = ['buy', 'sell', 'hold']
            return random.choice(actions)
    
    def update(self, state: Any, action: Any, reward: float, next_state: Any, done: bool):
        """
        Met à jour l'agent avec une nouvelle expérience (formule Q-Learning).
        
        Args:
            state: État actuel
            action: Action effectuée
            reward: Récompense reçue
            next_state: État suivant
            done: True si l'épisode est terminé
        """
        if not self.is_initialized:
            raise RuntimeError("L'agent n'est pas initialisé")
        
        state_key = self._state_to_key(state)
        next_state_key = self._state_to_key(next_state)
        action_str = str(action)
        
        # Initialiser la table Q si nécessaire
        if state_key not in self.q_table:
            self.q_table[state_key] = {}
        if action_str not in self.q_table[state_key]:
            self.q_table[state_key][action_str] = 0.0
        
        # Calculer la valeur Q cible
        if done:
            q_target = reward
        else:
            # Valeur Q maximale pour le prochain état
            if next_state_key in self.q_table and self.q_table[next_state_key]:
                max_next_q = max(self.q_table[next_state_key].values())
            else:
                max_next_q = 0.0
            
            q_target = reward + self.discount_factor * max_next_q
        
        # Mettre à jour la valeur Q (formule Q-Learning)
        current_q = self.q_table[state_key][action_str]
        self.q_table[state_key][action_str] = current_q + self.learning_rate * (q_target - current_q)
    
    def get_q_value(self, state: Any, action: Any) -> float:
        """
        Récupère la valeur Q pour un état et une action.
        
        Args:
            state: État
            action: Action
        
        Returns:
            Valeur Q
        """
        state_key = self._state_to_key(state)
        action_str = str(action)
        
        if state_key in self.q_table and action_str in self.q_table[state_key]:
            return self.q_table[state_key][action_str]
        else:
            return 0.0

