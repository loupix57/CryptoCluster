"""
Observers pour les notifications en temps réel
Pattern Observer pour notifier les changements
"""

from social_data.observers.social_observer import SocialObserver
from social_data.observers.social_subject import SocialSubject

__all__ = ["SocialObserver", "SocialSubject"]

