# Intégration CCXT - Support de tous les exchanges

## Qu'est-ce que CCXT ?

**CCXT** (CryptoCurrency eXchange Trading Library) est une bibliothèque open source Python (et aussi JavaScript, PHP, C#, Go) qui fournit une **interface unifiée** pour se connecter à plus de 100 exchanges de cryptomonnaies.

### Avantages de CCXT

- **Interface unifiée** : même code pour tous les exchanges
- **100+ exchanges supportés** : Binance, Coinbase, Kraken, Bybit, KuCoin, OKX, etc.
- **Fonctionnalités complètes** : récupération de prix, trades, carnets d'ordres, historique, trading, etc.
- **Maintenu activement** : communauté importante (39k+ stars sur GitHub)
- **Documentation complète** : [docs.ccxt.com](https://docs.ccxt.com)

## Ce qui a été fait

### 1. Installation de CCXT

CCXT est installé dans l'environnement conda `cryptocluster` :
```bash
pip install ccxt
```

### 2. Détection automatique de tous les exchanges

Le code a été modifié pour **détecter automatiquement TOUS les exchanges disponibles** dans CCXT, au lieu d'utiliser une liste fixe.

**Fichier modifié : `exchanges/exchange_factory.py`**

- Nouvelle méthode `get_all_ccxt_exchanges()` : détecte automatiquement tous les exchanges
- Méthode `is_exchange_available()` : vérifie si un exchange est disponible
- Méthode `create()` améliorée : supporte maintenant n'importe quel exchange CCXT

### 3. Liste complète des exchanges

**106 exchanges sont disponibles** dans CCXT, notamment :

- Binance, Binance US, Binance Coin-M, Binance USD-M
- Coinbase, Coinbase Pro, Coinbase Advanced, Coinbase International
- Kraken, Kraken Futures
- Bybit, KuCoin, KuCoin Futures
- OKX, OKX US
- Bitget, Gate.io, Huobi, MEXC, BingX
- Bitfinex, Bitstamp, Gemini, Poloniex
- Et bien d'autres...

Voir la liste complète avec :
```bash
python -m exchanges.list_all_exchanges
```

## Utilisation

### Lister tous les exchanges disponibles

```python
from exchanges.exchange_factory import ExchangeFactory

# Récupérer tous les exchanges
exchanges = ExchangeFactory.get_all_ccxt_exchanges()
print(f"Nombre d'exchanges: {len(exchanges)}")
print(exchanges)
```

### Utiliser n'importe quel exchange

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()

# Utiliser n'importe quel exchange de CCXT
exchange = manager.register_exchange('binance')        # Binance
exchange = manager.register_exchange('kraken')         # Kraken
exchange = manager.register_exchange('bitfinex')       # Bitfinex
exchange = manager.register_exchange('coinbasepro')    # Coinbase Pro
# etc. - n'importe quel des 106 exchanges !
```

### Vérifier si un exchange est disponible

```python
from exchanges.exchange_factory import ExchangeFactory

if ExchangeFactory.is_exchange_available('binance'):
    print("Binance est disponible !")
```

## Configuration

Pour utiliser un exchange, tu dois configurer ses clés API dans le fichier `.env` :

```bash
# Exemple pour Binance
BINANCE_API_KEY=ta_cle_api
BINANCE_API_SECRET=ton_secret

# Exemple pour Kraken
KRAKEN_API_KEY=ta_cle_api
KRAKEN_API_SECRET=ton_secret

# Pour un exchange non listé, utilise la convention :
# {EXCHANGE_ID}_API_KEY et {EXCHANGE_ID}_API_SECRET
# Exemple pour Bitfinex :
BITFINEX_API_KEY=ta_cle_api
BITFINEX_API_SECRET=ton_secret
```

## Différences avec l'ancienne version

### Avant
- Liste fixe de ~17 exchanges
- Impossible d'utiliser un exchange non listé
- Nécessitait de modifier le code pour ajouter un exchange

### Maintenant
- **106 exchanges automatiquement détectés**
- Utilise n'importe quel exchange CCXT directement
- Pas besoin de modifier le code pour ajouter un exchange
- Détection dynamique à partir de CCXT

## Liens utiles

- [CCXT GitHub](https://github.com/ccxt/ccxt) - 39k+ stars
- [CCXT Documentation](https://docs.ccxt.com) - Documentation officielle
- [Liste des exchanges CCXT](https://docs.ccxt.com/#/README?id=supported-cryptocurrency-exchange-markets)

## Notes importantes

1. **Pas de copie du code source CCXT** : On utilise CCXT comme bibliothèque via `pip install ccxt`. Pas besoin de copier le code source.

2. **Mise à jour automatique** : Quand CCXT ajoute un nouvel exchange, il sera automatiquement disponible sans modifier notre code.

3. **Clés API** : Chaque exchange nécessite ses propres clés API. Certains exchanges nécessitent aussi un passphrase (Coinbase, KuCoin, OKX, Bitget).

4. **Sandbox/Testnet** : Beaucoup d'exchanges supportent un mode sandbox pour tester sans risques.

