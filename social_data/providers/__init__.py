"""
Providers de données sociales
"""

# Les providers seront importés ici pour être enregistrés dans la factory
from social_data.providers.twitter_provider import TwitterProvider
from social_data.providers.reddit_provider import RedditProvider
from social_data.providers.articles_provider import ArticlesProvider
from social_data.providers.cryptopanic_provider import CryptoPanicProvider
from social_data.providers.coingecko_news_provider import CoinGeckoNewsProvider
from social_data.providers.reddit_crypto_provider import RedditCryptoProvider

# Enregistrement automatique dans la factory
from social_data.core.social_factory import SocialFactory

SocialFactory.register_provider("twitter", TwitterProvider)
SocialFactory.register_provider("reddit", RedditProvider)
SocialFactory.register_provider("articles", ArticlesProvider)
SocialFactory.register_provider("cryptopanic", CryptoPanicProvider)
SocialFactory.register_provider("coingecko_news", CoinGeckoNewsProvider)
SocialFactory.register_provider("reddit_crypto", RedditCryptoProvider)

__all__ = [
    "TwitterProvider",
    "RedditProvider",
    "ArticlesProvider",
    "CryptoPanicProvider",
    "CoinGeckoNewsProvider",
    "RedditCryptoProvider"
]

