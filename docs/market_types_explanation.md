# Types de marchés sur les exchanges de cryptomonnaies

## Vue d'ensemble

Les exchanges de cryptomonnaies proposent différents types de marchés. Chaque type a ses propres caractéristiques, risques et utilisations.

## 1. SPOT (Marché au comptant)

**C'est quoi ?**
- Le marché **spot** est le marché classique où tu achètes et vends des cryptomonnaies **immédiatement** au prix actuel
- Tu possèdes réellement les cryptomonnaies que tu achètes
- C'est le marché le plus simple et le plus courant

**Exemple :**
- Tu achètes 1 BTC pour 50 000 EUR → tu possèdes 1 BTC
- Tu vends 1 BTC pour 52 000 EUR → tu récupères 52 000 EUR

**Caractéristiques :**
- ✅ Simple à comprendre
- ✅ Pas d'effet de levier (tu ne peux trader que ce que tu as)
- ✅ Moins risqué
- ✅ Idéal pour les débutants
- ✅ Utilisé pour la collecte de données historiques (notre cas)

**Dans notre code :**
```python
'options': {'defaultType': 'spot'}  # On utilise le marché spot
```

## 2. FUTURES (Contrats à terme)

**C'est quoi ?**
- Les **futures** sont des contrats qui t'engagent à acheter ou vendre une cryptomonnaie à un prix fixé à une date future
- Tu ne possèdes pas réellement la cryptomonnaie, tu paries sur son prix futur
- Tu peux utiliser un **effet de levier** (emprunter de l'argent pour trader plus)

**Exemple :**
- Tu achètes un contrat future BTC à 50 000 EUR avec un levier x10
- Si le prix monte à 51 000 EUR, tu gagnes 10 000 EUR (x10)
- Si le prix baisse à 49 000 EUR, tu perds 10 000 EUR (x10)

**Caractéristiques :**
- ⚠️ Plus risqué (effet de levier)
- ⚠️ Peut entraîner des pertes importantes
- ✅ Permet de spéculer sur les prix futurs
- ✅ Permet de se couvrir (hedging)

**Types de futures :**
- **Perpetual futures** : contrats sans date d'expiration
- **Quarterly futures** : contrats qui expirent chaque trimestre

## 3. MARGIN (Trading sur marge)

**C'est quoi ?**
- Le trading sur **margin** te permet d'emprunter de l'argent à l'exchange pour trader plus que ce que tu possèdes
- Tu utilises tes cryptomonnaies comme garantie (collateral)
- Tu paies des intérêts sur l'argent emprunté

**Exemple :**
- Tu as 10 000 EUR
- Tu empruntes 20 000 EUR supplémentaires (marge x3)
- Tu peux trader avec 30 000 EUR au total
- Si tu perds, l'exchange peut liquider ta position

**Caractéristiques :**
- ⚠️ Risque de liquidation si le prix va contre toi
- ⚠️ Tu paies des intérêts
- ✅ Permet d'amplifier tes gains
- ⚠️ Peut amplifier tes pertes

## 4. OPTIONS

**C'est quoi ?**
- Les **options** te donnent le droit (mais pas l'obligation) d'acheter ou vendre à un prix fixé
- Tu paies une prime pour avoir ce droit
- Plus complexe que les futures

**Exemple :**
- Tu achètes une option d'achat (call) BTC à 50 000 EUR pour 1 000 EUR
- Si le prix monte à 55 000 EUR, tu peux exercer l'option et gagner
- Si le prix reste à 50 000 EUR, tu perds juste la prime (1 000 EUR)

**Caractéristiques :**
- ⚠️ Très complexe
- ⚠️ Risque limité à la prime payée
- ✅ Stratégies avancées possibles

## 5. DÉRIVÉS (Autres)

Certains exchanges proposent aussi :
- **Swaps** : échange de cryptomonnaies
- **Staking** : mise en gage pour gagner des intérêts
- **Lending** : prêt de cryptomonnaies

## Pourquoi on utilise SPOT dans notre projet ?

Dans notre code, on utilise **uniquement le marché spot** car :

1. **Collecte de données historiques** : On veut récupérer les prix réels des cryptomonnaies, pas les prix des contrats à terme
2. **Simplicité** : Le marché spot est le plus simple et le plus fiable
3. **Pas de trading** : On ne fait pas de trading, juste de la collecte de données
4. **Moins de risques** : Pas besoin d'effet de levier ou de contrats complexes

## Comment changer le type de marché dans CCXT ?

Si tu voulais utiliser un autre type de marché (ce qui n'est pas recommandé pour notre cas) :

```python
# Spot (par défaut, ce qu'on utilise)
exchange = ccxt.binance({
    'options': {'defaultType': 'spot'}
})

# Futures
exchange = ccxt.binance({
    'options': {'defaultType': 'future'}  # ou 'futures'
})

# Margin
exchange = ccxt.binance({
    'options': {'defaultType': 'margin'}
})
```

## Résumé

| Type | Complexité | Risque | Effet de levier | Utilisation |
|------|------------|--------|-----------------|-------------|
| **SPOT** | ⭐ Simple | ⭐ Faible | ❌ Non | ✅ Collecte de données, trading classique |
| **FUTURES** | ⭐⭐ Moyen | ⭐⭐⭐ Élevé | ✅ Oui | Spéculation, hedging |
| **MARGIN** | ⭐⭐ Moyen | ⭐⭐⭐ Élevé | ✅ Oui | Trading amplifié |
| **OPTIONS** | ⭐⭐⭐ Complexe | ⭐⭐ Moyen | ❌ Non | Stratégies avancées |

**Pour notre projet CryptoCluster : on reste sur SPOT !** ✅

