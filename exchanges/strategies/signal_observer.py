"""
Système de signaux avec Observer Pattern
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Callable
from .base_strategy import Signal
import logging

logger = logging.getLogger(__name__)


class SignalObserver(ABC):
    """
    Interface pour les observateurs de signaux (Observer Pattern).
    
    Les observateurs sont notifiés lorsqu'un signal est généré.
    """
    
    @abstractmethod
    def on_signal(self, signal: Signal):
        """
        Appelé lorsqu'un signal est généré.
        
        Args:
            signal: Signal généré
        """
        pass


class SignalNotifier:
    """
    Notificateur de signaux (Subject dans Observer Pattern).
    
    Gère la liste des observateurs et les notifie lors de nouveaux signaux.
    """
    
    def __init__(self):
        """Initialise le notificateur."""
        self._observers: List[SignalObserver] = []
        self._signal_history: List[Signal] = []
    
    def attach(self, observer: SignalObserver):
        """
        Attache un observateur.
        
        Args:
            observer: Observateur à attacher
        """
        if observer not in self._observers:
            self._observers.append(observer)
            logger.info(f"Observateur attaché: {type(observer).__name__}")
    
    def detach(self, observer: SignalObserver):
        """
        Détache un observateur.
        
        Args:
            observer: Observateur à détacher
        """
        if observer in self._observers:
            self._observers.remove(observer)
            logger.info(f"Observateur détaché: {type(observer).__name__}")
    
    def notify(self, signal: Signal):
        """
        Notifie tous les observateurs d'un nouveau signal.
        
        Args:
            signal: Signal à notifier
        """
        self._signal_history.append(signal)
        
        for observer in self._observers:
            try:
                observer.on_signal(signal)
            except Exception as e:
                logger.error(f"Erreur lors de la notification à {type(observer).__name__}: {e}")
    
    def get_signal_history(self, limit: int = None) -> List[Signal]:
        """
        Récupère l'historique des signaux.
        
        Args:
            limit: Nombre maximum de signaux à retourner
        
        Returns:
            Liste des signaux
        """
        if limit is None:
            return self._signal_history.copy()
        return self._signal_history[-limit:]
    
    def clear_history(self):
        """Efface l'historique des signaux."""
        self._signal_history.clear()


class TradingSignalObserver(SignalObserver):
    """
    Observateur qui exécute automatiquement les trades basés sur les signaux.
    """
    
    def __init__(self, execute_trade_callback: Callable):
        """
        Initialise l'observateur.
        
        Args:
            execute_trade_callback: Fonction à appeler pour exécuter un trade
        """
        self.execute_trade_callback = execute_trade_callback
        self.executed_signals = []
    
    def on_signal(self, signal: Signal):
        """Exécute un trade basé sur le signal."""
        if signal.signal_type in ['BUY', 'SELL']:
            try:
                result = self.execute_trade_callback(signal)
                self.executed_signals.append({
                    'signal': signal,
                    'result': result
                })
                logger.info(f"Trade exécuté pour signal {signal.signal_type} sur {signal.symbol}")
            except Exception as e:
                logger.error(f"Erreur lors de l'exécution du trade: {e}")


class LoggingSignalObserver(SignalObserver):
    """Observateur qui log tous les signaux."""
    
    def on_signal(self, signal: Signal):
        """Log le signal."""
        logger.info(
            f"SIGNAL {signal.signal_type} pour {signal.symbol} "
            f"({signal.exchange_id}) - Force: {signal.strength:.2f} - {signal.reason}"
        )


class FilteringSignalObserver(SignalObserver):
    """
    Observateur qui filtre les signaux selon des critères.
    
    Ne notifie que les signaux qui passent les filtres.
    """
    
    def __init__(self, min_strength: float = 0.5, signal_types: List[str] = None):
        """
        Initialise l'observateur avec des filtres.
        
        Args:
            min_strength: Force minimale requise
            signal_types: Types de signaux acceptés (None = tous)
        """
        self.min_strength = min_strength
        self.signal_types = signal_types or ['BUY', 'SELL']
        self.filtered_signals = []
    
    def on_signal(self, signal: Signal):
        """Filtre et traite le signal."""
        if signal.signal_type not in self.signal_types:
            return
        
        if signal.strength < self.min_strength:
            return
        
        self.filtered_signals.append(signal)
        logger.info(f"Signal filtré accepté: {signal.signal_type} {signal.symbol} (force: {signal.strength:.2f})")


class StatisticsSignalObserver(SignalObserver):
    """Observateur qui collecte des statistiques sur les signaux."""
    
    def __init__(self):
        """Initialise l'observateur."""
        self.stats = {
            'total_signals': 0,
            'buy_signals': 0,
            'sell_signals': 0,
            'hold_signals': 0,
            'by_symbol': {},
            'by_exchange': {},
            'strength_distribution': {
                'high': 0,  # > 0.7
                'medium': 0,  # 0.4-0.7
                'low': 0  # < 0.4
            }
        }
    
    def on_signal(self, signal: Signal):
        """Met à jour les statistiques."""
        self.stats['total_signals'] += 1
        
        if signal.signal_type == 'BUY':
            self.stats['buy_signals'] += 1
        elif signal.signal_type == 'SELL':
            self.stats['sell_signals'] += 1
        else:
            self.stats['hold_signals'] += 1
        
        # Statistiques par symbole
        if signal.symbol not in self.stats['by_symbol']:
            self.stats['by_symbol'][signal.symbol] = {'buy': 0, 'sell': 0, 'hold': 0}
        self.stats['by_symbol'][signal.symbol][signal.signal_type.lower()] += 1
        
        # Statistiques par exchange
        if signal.exchange_id not in self.stats['by_exchange']:
            self.stats['by_exchange'][signal.exchange_id] = {'buy': 0, 'sell': 0, 'hold': 0}
        self.stats['by_exchange'][signal.exchange_id][signal.signal_type.lower()] += 1
        
        # Distribution de force
        if signal.strength > 0.7:
            self.stats['strength_distribution']['high'] += 1
        elif signal.strength >= 0.4:
            self.stats['strength_distribution']['medium'] += 1
        else:
            self.stats['strength_distribution']['low'] += 1
    
    def get_statistics(self) -> Dict:
        """Récupère les statistiques."""
        return self.stats.copy()
    
    def reset(self):
        """Réinitialise les statistiques."""
        self.__init__()

