"""
Calcul batch d'indicateurs techniques et de labels d'entraînement
à partir des bougies stockées dans InfluxDB Historique.

Objectif:
- Lire les OHLCV historiques depuis Influx (base crypto_histo).
- Calculer un set large d'indicateurs pour nourrir les modèles.
- Générer des labels futurs (retours, classes) pour l'entraînement.
- Sauvegarder directement dans InfluxDB (measurement 'indicators').
"""

import os
import sys
import argparse
import logging
import subprocess
import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from influxdb import InfluxDBClient
import requests

# Assurer l'accès aux modules du projet
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.storage_config import get_influx_histo_config, get_candle_timeframes  # noqa: E402
from config.exchanges_config import PRIORITY_SYMBOLS  # noqa: E402
from inventory.nodes import get_workers  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    force=True,
)
logger = logging.getLogger(__name__)

# Forcer le flush pour voir les logs en direct
for handler in logging.getLogger().handlers:
    if isinstance(handler, logging.StreamHandler):
        handler.stream = sys.stdout
        handler.flush()

# Variable globale pour tracker si on a déjà affiché le message d'erreur de connexion
_connection_error_logged = False


# =========================
# Helpers indicateurs
# =========================
def _rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi


def _stoch_rsi(series, period=14, smooth_k=3, smooth_d=3):
    rsi = _rsi(series, period=period)
    min_rsi = rsi.rolling(period).min()
    max_rsi = rsi.rolling(period).max()
    denom = (max_rsi - min_rsi).replace(0, np.nan)
    stoch = (rsi - min_rsi) / denom
    k = stoch.rolling(smooth_k).mean()
    d = k.rolling(smooth_d).mean()
    return stoch * 100, k * 100, d * 100


def _wma(series, window):
    weights = np.arange(1, window + 1)
    return series.rolling(window).apply(lambda prices: np.dot(prices, weights) / weights.sum(), raw=True)


def _hma(series, window):
    half = int(window / 2)
    sqrt = int(np.sqrt(window))
    wma_half = _wma(series, half)
    wma_full = _wma(series, window)
    diff = 2 * wma_half - wma_full
    return _wma(diff, sqrt)


def _bollinger(series, period=20, std_dev=2):
    sma = series.rolling(period).mean()
    std = series.rolling(period).std()
    upper = sma + std * std_dev
    lower = sma - std * std_dev
    return sma, upper, lower


def _atr(df, period=14):
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def _donchian(df, period=20):
    upper = df["high"].rolling(period).max()
    lower = df["low"].rolling(period).min()
    return upper, lower, upper - lower


def _vwap(df):
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    cumulative_vp = (typical_price * df["volume"]).cumsum()
    cumulative_vol = df["volume"].cumsum().replace(0, np.nan)
    return cumulative_vp / cumulative_vol


def _obv(df):
    direction = np.sign(df["close"].diff()).replace(0, 0)
    return (direction * df["volume"]).fillna(0).cumsum()


def _macd(df, fast=12, slow=26, signal=9):
    """MACD (Moving Average Convergence Divergence)"""
    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def _adx(df, period=14):
    """ADX (Average Directional Index) - Force de la tendance"""
    high_diff = df["high"].diff()
    low_diff = -df["low"].diff()
    
    plus_dm = high_diff.copy()
    plus_dm[high_diff <= low_diff] = 0
    plus_dm[high_diff <= 0] = 0
    
    minus_dm = low_diff.copy()
    minus_dm[low_diff <= high_diff] = 0
    minus_dm[low_diff <= 0] = 0
    
    atr = _atr(df, period)
    plus_di = 100 * (plus_dm.rolling(period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(period).mean() / atr)
    
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = dx.rolling(period).mean()
    
    return adx, plus_di, minus_di


def _cci(df, period=20):
    """CCI (Commodity Channel Index)"""
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    sma_tp = typical_price.rolling(period).mean()
    mad = typical_price.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean())
    cci = (typical_price - sma_tp) / (0.015 * mad.replace(0, np.nan))
    return cci


def _williams_r(df, period=14):
    """Williams %R"""
    highest_high = df["high"].rolling(period).max()
    lowest_low = df["low"].rolling(period).min()
    wr = -100 * (highest_high - df["close"]) / (highest_high - lowest_low).replace(0, np.nan)
    return wr


def _pivot_points(df):
    """Calcule les points pivots (support/résistance)"""
    prev_high = df["high"].shift(1)
    prev_low = df["low"].shift(1)
    prev_close = df["close"].shift(1)
    
    pivot = (prev_high + prev_low + prev_close) / 3
    r1 = 2 * pivot - prev_low
    s1 = 2 * pivot - prev_high
    r2 = pivot + (prev_high - prev_low)
    s2 = pivot - (prev_high - prev_low)
    
    return pivot, r1, r2, s1, s2


def _divergence_rsi(df, period=14, lookback=5):
    """Détecte les divergences RSI (simplifié)"""
    rsi = _rsi(df["close"], period=period)
    price_high = df["close"].rolling(lookback).max()
    rsi_high = rsi.rolling(lookback).max()
    
    # Divergence baissière : prix fait un nouveau high mais RSI ne suit pas
    bearish_div = (
        (df["close"] >= price_high.shift(lookback)) &
        (rsi < rsi_high.shift(lookback))
    ).astype(int)
    
    price_low = df["close"].rolling(lookback).min()
    rsi_low = rsi.rolling(lookback).min()
    
    # Divergence haussière : prix fait un nouveau low mais RSI ne suit pas
    bullish_div = (
        (df["close"] <= price_low.shift(lookback)) &
        (rsi > rsi_low.shift(lookback))
    ).astype(int)
    
    return bullish_div, bearish_div


# =========================
# Patterns de chandelles
# =========================

def _detect_doji(df, threshold=0.1):
    """Détecte les Doji (open ≈ close)"""
    body = (df["close"] - df["open"]).abs()
    range_size = df["high"] - df["low"]
    body_ratio = body / range_size.replace(0, np.nan)
    return (body_ratio < threshold).astype(int)


def _detect_hammer(df):
    """Détecte Hammer (mèche inférieure longue, petit corps, pas de mèche supérieure)"""
    body = (df["close"] - df["open"]).abs()
    lower_shadow = df[["open", "close"]].min(axis=1) - df["low"]
    upper_shadow = df["high"] - df[["open", "close"]].max(axis=1)
    range_size = df["high"] - df["low"]
    
    # Mèche inférieure >= 2x le corps, mèche supérieure < 0.1x le corps
    condition = (
        (lower_shadow >= 2 * body) &
        (upper_shadow < 0.1 * body) &
        (range_size > 0)
    )
    return condition.astype(int)


def _detect_hanging_man(df):
    """Détecte Hanging Man (similaire à Hammer mais en tendance haussière)"""
    return _detect_hammer(df)  # Même pattern, contexte différent


def _detect_shooting_star(df):
    """Détecte Shooting Star (mèche supérieure longue, petit corps, pas de mèche inférieure)"""
    body = (df["close"] - df["open"]).abs()
    lower_shadow = df[["open", "close"]].min(axis=1) - df["low"]
    upper_shadow = df["high"] - df[["open", "close"]].max(axis=1)
    range_size = df["high"] - df["low"]
    
    # Mèche supérieure >= 2x le corps, mèche inférieure < 0.1x le corps
    condition = (
        (upper_shadow >= 2 * body) &
        (lower_shadow < 0.1 * body) &
        (range_size > 0)
    )
    return condition.astype(int)


def _detect_engulfing_bullish(df):
    """Détecte Bullish Engulfing (chandelle haussière englobe la précédente baissière)"""
    prev_open = df["open"].shift(1)
    prev_close = df["close"].shift(1)
    
    condition = (
        (prev_close < prev_open) &  # Chandelle précédente baissière
        (df["close"] > df["open"]) &  # Chandelle actuelle haussière
        (df["open"] < prev_close) &  # Open actuel < close précédent
        (df["close"] > prev_open)  # Close actuel > open précédent
    )
    return condition.astype(int)


def _detect_engulfing_bearish(df):
    """Détecte Bearish Engulfing (chandelle baissière englobe la précédente haussière)"""
    prev_open = df["open"].shift(1)
    prev_close = df["close"].shift(1)
    
    condition = (
        (prev_close > prev_open) &  # Chandelle précédente haussière
        (df["close"] < df["open"]) &  # Chandelle actuelle baissière
        (df["open"] > prev_close) &  # Open actuel > close précédent
        (df["close"] < prev_open)  # Close actuel < open précédent
    )
    return condition.astype(int)


def _detect_harami_bullish(df):
    """Détecte Bullish Harami (petite chandelle haussière dans le corps de la précédente baissière)"""
    prev_open = df["open"].shift(1)
    prev_close = df["close"].shift(1)
    
    condition = (
        (prev_close < prev_open) &  # Chandelle précédente baissière
        (df["close"] > df["open"]) &  # Chandelle actuelle haussière
        (df["open"] > prev_close) &  # Open actuel > close précédent
        (df["close"] < prev_open) &  # Close actuel < open précédent
        ((df["close"] - df["open"]) < (prev_open - prev_close) * 0.5)  # Corps actuel < 50% du précédent
    )
    return condition.astype(int)


def _detect_harami_bearish(df):
    """Détecte Bearish Harami (petite chandelle baissière dans le corps de la précédente haussière)"""
    prev_open = df["open"].shift(1)
    prev_close = df["close"].shift(1)
    
    condition = (
        (prev_close > prev_open) &  # Chandelle précédente haussière
        (df["close"] < df["open"]) &  # Chandelle actuelle baissière
        (df["open"] < prev_open) &  # Open actuel < open précédent
        (df["close"] > prev_close) &  # Close actuel > close précédent
        ((df["open"] - df["close"]) < (prev_close - prev_open) * 0.5)  # Corps actuel < 50% du précédent
    )
    return condition.astype(int)


def _detect_morning_star(df):
    """Détecte Morning Star (3 chandelles : baissière, petite, haussière)"""
    prev2_close = df["close"].shift(2)
    prev2_open = df["open"].shift(2)
    prev_close = df["close"].shift(1)
    prev_open = df["open"].shift(1)
    
    body_prev2 = (prev2_close - prev2_open).abs()
    body_prev = (prev_close - prev_open).abs()
    body_curr = (df["close"] - df["open"]).abs()
    
    condition = (
        (prev2_close < prev2_open) &  # Première chandelle baissière
        (body_prev < body_prev2 * 0.3) &  # Deuxième chandelle petite (gap)
        (df["close"] > df["open"]) &  # Troisième chandelle haussière
        (df["close"] > (prev2_open + prev2_close) / 2)  # Close actuel > milieu de la première
    )
    return condition.astype(int)


def _detect_evening_star(df):
    """Détecte Evening Star (3 chandelles : haussière, petite, baissière)"""
    prev2_close = df["close"].shift(2)
    prev2_open = df["open"].shift(2)
    prev_close = df["close"].shift(1)
    prev_open = df["open"].shift(1)
    
    body_prev2 = (prev2_close - prev2_open).abs()
    body_prev = (prev_close - prev_open).abs()
    
    condition = (
        (prev2_close > prev2_open) &  # Première chandelle haussière
        (body_prev < body_prev2 * 0.3) &  # Deuxième chandelle petite (gap)
        (df["close"] < df["open"]) &  # Troisième chandelle baissière
        (df["close"] < (prev2_open + prev2_close) / 2)  # Close actuel < milieu de la première
    )
    return condition.astype(int)


def _detect_three_white_soldiers(df):
    """Détecte Three White Soldiers (3 chandelles haussières consécutives)"""
    prev2_close = df["close"].shift(2)
    prev_close = df["close"].shift(1)
    
    condition = (
        (df["close"] > df["open"]) &  # Chandelle actuelle haussière
        (prev_close > df["open"].shift(1)) &  # Chandelle précédente haussière
        (prev2_close > df["open"].shift(2)) &  # Chandelle précédente-2 haussière
        (df["close"] > prev_close) &  # Close actuel > close précédent
        (prev_close > prev2_close)  # Close précédent > close précédent-2
    )
    return condition.astype(int)


def _detect_three_black_crows(df):
    """Détecte Three Black Crows (3 chandelles baissières consécutives)"""
    prev2_close = df["close"].shift(2)
    prev_close = df["close"].shift(1)
    
    condition = (
        (df["close"] < df["open"]) &  # Chandelle actuelle baissière
        (prev_close < df["open"].shift(1)) &  # Chandelle précédente baissière
        (prev2_close < df["open"].shift(2)) &  # Chandelle précédente-2 baissière
        (df["close"] < prev_close) &  # Close actuel < close précédent
        (prev_close < prev2_close)  # Close précédent < close précédent-2
    )
    return condition.astype(int)


def _detect_marubozu_bullish(df):
    """Détecte Bullish Marubozu (chandelle haussière sans mèches)"""
    body = df["close"] - df["open"]
    lower_shadow = df[["open", "close"]].min(axis=1) - df["low"]
    upper_shadow = df["high"] - df[["open", "close"]].max(axis=1)
    
    condition = (
        (body > 0) &  # Chandelle haussière
        (lower_shadow < body * 0.05) &  # Mèche inférieure très petite
        (upper_shadow < body * 0.05)  # Mèche supérieure très petite
    )
    return condition.astype(int)


def _detect_marubozu_bearish(df):
    """Détecte Bearish Marubozu (chandelle baissière sans mèches)"""
    body = df["open"] - df["close"]
    lower_shadow = df[["open", "close"]].min(axis=1) - df["low"]
    upper_shadow = df["high"] - df[["open", "close"]].max(axis=1)
    
    condition = (
        (body > 0) &  # Chandelle baissière
        (lower_shadow < body * 0.05) &  # Mèche inférieure très petite
        (upper_shadow < body * 0.05)  # Mèche supérieure très petite
    )
    return condition.astype(int)


def _detect_spinning_top(df):
    """Détecte Spinning Top (petit corps, mèches supérieure et inférieure longues)"""
    body = (df["close"] - df["open"]).abs()
    lower_shadow = df[["open", "close"]].min(axis=1) - df["low"]
    upper_shadow = df["high"] - df[["open", "close"]].max(axis=1)
    range_size = df["high"] - df["low"]
    
    condition = (
        (body < range_size * 0.3) &  # Petit corps
        (lower_shadow > range_size * 0.3) &  # Mèche inférieure longue
        (upper_shadow > range_size * 0.3)  # Mèche supérieure longue
    )
    return condition.astype(int)


def _detect_piercing_pattern(df):
    """Détecte Piercing Pattern (chandelle haussière qui perce la moitié de la précédente baissière)"""
    prev_open = df["open"].shift(1)
    prev_close = df["close"].shift(1)
    prev_mid = (prev_open + prev_close) / 2
    
    condition = (
        (prev_close < prev_open) &  # Chandelle précédente baissière
        (df["close"] > df["open"]) &  # Chandelle actuelle haussière
        (df["open"] < prev_close) &  # Open actuel < close précédent
        (df["close"] > prev_mid) &  # Close actuel > milieu de la précédente
        (df["close"] < prev_open)  # Close actuel < open précédent
    )
    return condition.astype(int)


def _detect_dark_cloud_cover(df):
    """Détecte Dark Cloud Cover (chandelle baissière qui couvre la moitié de la précédente haussière)"""
    prev_open = df["open"].shift(1)
    prev_close = df["close"].shift(1)
    prev_mid = (prev_open + prev_close) / 2
    
    condition = (
        (prev_close > prev_open) &  # Chandelle précédente haussière
        (df["close"] < df["open"]) &  # Chandelle actuelle baissière
        (df["open"] > prev_close) &  # Open actuel > close précédent
        (df["close"] < prev_mid) &  # Close actuel < milieu de la précédente
        (df["close"] > prev_open)  # Close actuel > open précédent
    )
    return condition.astype(int)


def compute_indicators(df):
    """
    Calcule un set large d'indicateurs pour enrichir les features.
    On privilégie des indicateurs courants pour couvrir tendance, momentum,
    volatilité, volume et price action.
    """
    out = pd.DataFrame(index=df.index)
    out["open"] = df["open"]
    out["high"] = df["high"]
    out["low"] = df["low"]
    out["close"] = df["close"]
    out["volume"] = df["volume"]

    # Tendance
    out["sma_9"] = df["close"].rolling(9).mean()
    out["sma_20"] = df["close"].rolling(20).mean()
    out["sma_50"] = df["close"].rolling(50).mean()
    out["ema_9"] = df["close"].ewm(span=9, adjust=False).mean()
    out["ema_20"] = df["close"].ewm(span=20, adjust=False).mean()
    out["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()
    out["wma_20"] = _wma(df["close"], 20)
    out["hma_20"] = _hma(df["close"], 20)

    # Momentum
    out["rsi_14"] = _rsi(df["close"], period=14)
    stoch_rsi, stoch_k, stoch_d = _stoch_rsi(df["close"], period=14, smooth_k=3, smooth_d=3)
    out["stoch_rsi"] = stoch_rsi
    out["stoch_k"] = stoch_k
    out["stoch_d"] = stoch_d
    out["roc_12"] = df["close"].pct_change(periods=12)

    # Volatilité
    mid, bb_up, bb_low = _bollinger(df["close"], period=20, std_dev=2)
    out["bb_mid_20"] = mid
    out["bb_up_20"] = bb_up
    out["bb_low_20"] = bb_low
    out["atr_14"] = _atr(df, period=14)

    # Price action et ranges
    donchian_high, donchian_low, donchian_range = _donchian(df, period=20)
    out["donchian_high_20"] = donchian_high
    out["donchian_low_20"] = donchian_low
    out["donchian_range_20"] = donchian_range
    out["range"] = df["high"] - df["low"]
    out["body"] = (df["close"] - df["open"]).abs()
    out["upper_shadow"] = df["high"] - df[["open", "close"]].max(axis=1)
    out["lower_shadow"] = df[["open", "close"]].min(axis=1) - df["low"]
    out["body_ratio"] = out["body"] / out["range"].replace(0, np.nan)
    out["shadow_upper_ratio"] = out["upper_shadow"] / out["range"].replace(0, np.nan)
    out["shadow_lower_ratio"] = out["lower_shadow"] / out["range"].replace(0, np.nan)

    # Volume
    out["vwap"] = _vwap(df)
    out["obv"] = _obv(df)
    out["vol_ma_20"] = df["volume"].rolling(20).mean()

    # Ratios de tendance pour lisser les signaux de breakout
    out["close_over_sma20"] = df["close"] / out["sma_20"]
    out["close_over_sma50"] = df["close"] / out["sma_50"]
    out["close_over_bb_up"] = df["close"] / out["bb_up_20"]
    out["close_over_bb_low"] = df["close"] / out["bb_low_20"]

    # Patterns de chandelles (candlestick patterns)
    # Patterns simples (1 chandelle)
    out["pattern_doji"] = _detect_doji(df)
    out["pattern_hammer"] = _detect_hammer(df)
    out["pattern_hanging_man"] = _detect_hanging_man(df)
    out["pattern_shooting_star"] = _detect_shooting_star(df)
    out["pattern_marubozu_bullish"] = _detect_marubozu_bullish(df)
    out["pattern_marubozu_bearish"] = _detect_marubozu_bearish(df)
    out["pattern_spinning_top"] = _detect_spinning_top(df)
    
    # Patterns complexes (2 chandelles)
    out["pattern_engulfing_bullish"] = _detect_engulfing_bullish(df)
    out["pattern_engulfing_bearish"] = _detect_engulfing_bearish(df)
    out["pattern_harami_bullish"] = _detect_harami_bullish(df)
    out["pattern_harami_bearish"] = _detect_harami_bearish(df)
    out["pattern_piercing"] = _detect_piercing_pattern(df)
    out["pattern_dark_cloud"] = _detect_dark_cloud_cover(df)
    
    # Patterns complexes (3 chandelles)
    out["pattern_morning_star"] = _detect_morning_star(df)
    out["pattern_evening_star"] = _detect_evening_star(df)
    out["pattern_three_white_soldiers"] = _detect_three_white_soldiers(df)
    out["pattern_three_black_crows"] = _detect_three_black_crows(df)

    # Indicateurs avancés pour l'IA
    # MACD
    macd_line, signal_line, histogram = _macd(df)
    out["macd"] = macd_line
    out["macd_signal"] = signal_line
    out["macd_histogram"] = histogram
    
    # ADX (force de la tendance)
    adx, plus_di, minus_di = _adx(df)
    out["adx_14"] = adx
    out["adx_plus_di"] = plus_di
    out["adx_minus_di"] = minus_di
    
    # CCI (Commodity Channel Index)
    out["cci_20"] = _cci(df, period=20)
    
    # Williams %R
    out["williams_r_14"] = _williams_r(df, period=14)
    
    # Points pivots (support/résistance)
    pivot, r1, r2, s1, s2 = _pivot_points(df)
    out["pivot"] = pivot
    out["pivot_r1"] = r1
    out["pivot_r2"] = r2
    out["pivot_s1"] = s1
    out["pivot_s2"] = s2
    # Distance aux pivots (normalisée)
    out["close_to_pivot"] = (df["close"] - pivot) / pivot.replace(0, np.nan)
    out["close_to_r1"] = (df["close"] - r1) / r1.replace(0, np.nan)
    out["close_to_s1"] = (df["close"] - s1) / s1.replace(0, np.nan)
    
    # Divergences RSI
    bullish_div, bearish_div = _divergence_rsi(df)
    out["divergence_rsi_bullish"] = bullish_div
    out["divergence_rsi_bearish"] = bearish_div
    
    # Features temporelles (très importantes pour l'IA)
    # Ces features aident le modèle à comprendre les patterns temporels
    out["hour"] = df.index.hour  # 0-23
    out["day_of_week"] = df.index.dayofweek  # 0=Monday, 6=Sunday
    out["day_of_month"] = df.index.day  # 1-31
    out["month"] = df.index.month  # 1-12
    # Encodage cyclique pour les features temporelles (meilleur pour l'IA)
    out["hour_sin"] = np.sin(2 * np.pi * df.index.hour / 24)
    out["hour_cos"] = np.cos(2 * np.pi * df.index.hour / 24)
    out["day_sin"] = np.sin(2 * np.pi * df.index.dayofweek / 7)
    out["day_cos"] = np.cos(2 * np.pi * df.index.dayofweek / 7)
    out["month_sin"] = np.sin(2 * np.pi * df.index.month / 12)
    out["month_cos"] = np.cos(2 * np.pi * df.index.month / 12)
    
    # Features de momentum avancées
    out["momentum_5"] = df["close"].pct_change(periods=5)
    out["momentum_10"] = df["close"].pct_change(periods=10)
    out["momentum_20"] = df["close"].pct_change(periods=20)
    
    # Features de volatilité avancées
    out["volatility_5"] = df["close"].pct_change().rolling(5).std()
    out["volatility_20"] = df["close"].pct_change().rolling(20).std()
    out["volatility_ratio"] = out["volatility_5"] / out["volatility_20"].replace(0, np.nan)
    
    # Features de volume avancées
    out["volume_ratio"] = df["volume"] / out["vol_ma_20"].replace(0, np.nan)
    out["volume_price_trend"] = (df["close"].pct_change() * df["volume"]).cumsum()
    
    # Features de tendance (slope)
    out["sma20_slope"] = out["sma_20"].diff(5) / out["sma_20"].shift(5)
    out["ema20_slope"] = out["ema_20"].diff(5) / out["ema_20"].shift(5)
    
    # Features de distance aux moyennes mobiles
    out["distance_to_sma20"] = (df["close"] - out["sma_20"]) / out["sma_20"].replace(0, np.nan)
    out["distance_to_ema20"] = (df["close"] - out["ema_20"]) / out["ema_20"].replace(0, np.nan)
    out["distance_to_bb_mid"] = (df["close"] - out["bb_mid_20"]) / out["bb_mid_20"].replace(0, np.nan)
    
    # Features de croisement de moyennes
    out["sma_cross"] = ((out["sma_9"] > out["sma_20"]) & (out["sma_9"].shift(1) <= out["sma_20"].shift(1))).astype(int)
    out["ema_cross"] = ((out["ema_9"] > out["ema_20"]) & (out["ema_9"].shift(1) <= out["ema_20"].shift(1))).astype(int)
    out["macd_cross"] = ((macd_line > signal_line) & (macd_line.shift(1) <= signal_line.shift(1))).astype(int)

    # Défragmenter le DataFrame pour améliorer les performances
    return out.copy()


def add_labels(df, horizons, cls_threshold=0.001):
    """
    Ajoute des labels futurs pour l'entraînement.
    - ret: retour futur sur N barres.
    - cls3: classe -1/0/1 selon un seuil modéré.
    """
    # Créer toutes les colonnes en une fois pour éviter la fragmentation
    label_data = {}
    for horizon in horizons:
        col_ret = f"label_ret_{horizon}"
        future_close = df["close"].shift(-horizon)
        ret_values = (future_close - df["close"]) / df["close"]
        label_data[col_ret] = ret_values

        col_cls = f"label_cls3_{horizon}"
        # Créer la colonne de classe directement avec np.where pour plus d'efficacité
        label_data[col_cls] = np.where(
            ret_values > cls_threshold, 1,
            np.where(ret_values < -cls_threshold, -1, 0)
        )
    
    # Créer un DataFrame avec toutes les colonnes et les concaténer
    labels_df = pd.DataFrame(label_data, index=df.index)
    return pd.concat([df, labels_df], axis=1)


def restart_dispy_workers(no_logs=False):
    """
    Redémarre les services dispy_worker sur tous les nœuds workers.
    
    Utilise SSH pour exécuter 'sudo systemctl restart dispy_worker' sur chaque nœud.
    
    Args:
        no_logs (bool): Si True, affiche une barre de progression sur stdout au lieu des logs
    """
    workers = get_workers()
    if not workers:
        if not no_logs:
            logger.warning("Aucun worker trouvé dans la configuration")
        return False
    
    total_workers = len(workers)
    success_count = 0
    fail_count = 0
    
    if no_logs:
        sys.stdout.write(f"\nRedémarrage de {total_workers} workers...\n")
        sys.stdout.flush()
    else:
        logger.info("Redémarrage des services dispy_worker...")
    
    for index, node in enumerate(workers, 1):
        try:
            if not no_logs:
                logger.info(f"  -> Redémarrage sur {node}...")
            
            # Exécuter la commande SSH pour redémarrer le service
            cmd = ['ssh', '-o', 'StrictHostKeyChecking=no', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', 
                   f'pi@{node}', 'sudo systemctl restart dispy_worker']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                success_count += 1
                if not no_logs:
                    logger.info(f"  OK {node} redémarré")
                else:
                    bar_length = 40
                    filled = int(bar_length * index / total_workers)
                    bar = '█' * filled + '░' * (bar_length - filled)
                    percent = (index / total_workers) * 100
                    sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - OK {node}")
                    sys.stdout.flush()
            else:
                fail_count += 1
                if not no_logs:
                    logger.warning(f"  ERREUR {node} : {result.stderr.strip()}")
                else:
                    bar_length = 40
                    filled = int(bar_length * index / total_workers)
                    bar = '█' * filled + '░' * (bar_length - filled)
                    percent = (index / total_workers) * 100
                    sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - ERREUR {node}")
                    sys.stdout.flush()
        except subprocess.TimeoutExpired:
            fail_count += 1
            if not no_logs:
                logger.warning(f"  ERREUR {node} : timeout")
            else:
                bar_length = 40
                filled = int(bar_length * index / total_workers)
                bar = '█' * filled + '░' * (bar_length - filled)
                percent = (index / total_workers) * 100
                sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - ERREUR {node} (timeout)")
                sys.stdout.flush()
        except Exception as e:
            fail_count += 1
            if not no_logs:
                logger.warning(f"  ERREUR {node} : {e}")
            else:
                bar_length = 40
                filled = int(bar_length * index / total_workers)
                bar = '█' * filled + '░' * (bar_length - filled)
                percent = (index / total_workers) * 100
                sys.stdout.write(f"\r  [{bar}] {index}/{total_workers} ({percent:.0f}%) - ERREUR {node} (erreur)")
                sys.stdout.flush()
    
    # Afficher le résultat final
    if no_logs:
        sys.stdout.write("\r" + " " * 100 + "\r")
        sys.stdout.flush()
        if success_count == total_workers:
            sys.stdout.write(f"OK {success_count}/{total_workers} workers redémarrés avec succès\n")
        else:
            sys.stdout.write(f"ATTENTION {success_count}/{total_workers} workers redémarrés, {fail_count} erreurs\n")
        sys.stdout.flush()
    else:
        logger.info(f"Redémarrage terminé : {success_count} succès, {fail_count} échecs")
    
    return fail_count == 0


def clear_indicators_from_influxdb(influx_cfg):
    """
    Supprime toutes les measurements d'indicateurs/features/labels de InfluxDB.
    Ne touche pas aux bougies (measurement 'candles').
    """
    client = None
    try:
        client = InfluxDBClient(
            host=influx_cfg['host'],
            port=influx_cfg['port'],
            database=influx_cfg['database'],
            timeout=60
        )
        
        # Vérifier que la base existe
        try:
            databases = client.get_list_database()
            db_exists = any(db['name'] == influx_cfg['database'] for db in databases)
            if not db_exists:
                logger.warning(f"La base {influx_cfg['database']} n'existe pas. Rien à supprimer.")
                return True
        except Exception as exc:
            logger.error(f"Erreur lors de la vérification de la base: {exc}")
            return False
        
        # Liste de toutes les measurements à supprimer
        measurements_to_drop = [
            "indicators_trend",
            "indicators_momentum",
            "indicators_volatility",
            "indicators_volume",
            "patterns_candlestick",
            "features_price_action",
            "features_temporal",
            "features_derived",
            "labels",
            "indicators"  # Ancienne measurement (pour compatibilité)
        ]
        
        dropped_count = 0
        for measurement in measurements_to_drop:
            query = f'DROP MEASUREMENT "{measurement}"'
            try:
                client.query(query)
                logger.info(f"✓ Measurement '{measurement}' supprimée")
                dropped_count += 1
            except Exception as exc:
                # Si la measurement n'existe pas, ce n'est pas grave
                error_str = str(exc).lower()
                if "measurement not found" in error_str or "does not exist" in error_str or "not found" in error_str:
                    # Pas besoin de logger, c'est normal si la measurement n'existe pas
                    pass
                else:
                    logger.warning(f"Erreur lors de la suppression de '{measurement}': {exc}")
        
        if dropped_count > 0:
            logger.info(f"✓ {dropped_count} measurement(s) supprimée(s) de {influx_cfg['database']}")
        else:
            logger.info("Aucune measurement d'indicateurs trouvée. Rien à supprimer.")
        return True
        
    except (ConnectionRefusedError, ConnectionError, OSError) as exc:
        logger.error(f"Erreur de connexion InfluxDB ({influx_cfg['host']}:{influx_cfg['port']}): {exc}")
        return False
    except requests.exceptions.RequestException as exc:
        logger.error(f"Erreur de requête InfluxDB: {exc}")
        return False
    except Exception as exc:
        logger.error(f"Erreur lors de la suppression des indicateurs: {exc}")
        return False
    finally:
        if client:
            try:
                client.close()
            except Exception:
                pass


def build_chunks(start_dt, end_dt, chunk_by):
    """
    Construit des intervalles pour éviter de charger toute l'histoire d'un coup.
    chunk_by peut être 'year', 'month' ou None.
    """
    if not chunk_by:
        return [(start_dt, end_dt)]

    chunks = []
    current = start_dt
    while current < end_dt:
        if chunk_by == "year":
            next_dt = min(current + timedelta(days=365), end_dt)
        elif chunk_by == "month":
            next_dt = min(current + timedelta(days=30), end_dt)
        else:
            next_dt = end_dt
        chunks.append((current, next_dt))
        current = next_dt
    return chunks


def query_influx(exchange, symbol, timeframe, start_dt, end_dt, influx_cfg):
    """
    Lit les bougies depuis InfluxDB Historique.
    On limite la requête à la plage demandée pour ne pas charger inutilement.
    Retourne un DataFrame vide en cas d'erreur de connexion.
    """
    global _connection_error_logged
    
    client = None
    try:
        client = InfluxDBClient(
            host=influx_cfg["host"],
            port=influx_cfg["port"],
            username=influx_cfg.get("username") or None,
            password=influx_cfg.get("password") or None,
            database=influx_cfg["database"],
            timeout=10,
        )
    except (ConnectionRefusedError, ConnectionError, OSError) as exc:
        if not _connection_error_logged:
            logger.error(f"Impossible de se connecter à InfluxDB ({influx_cfg['host']}:{influx_cfg['port']}): {exc}")
            logger.error("Vérifie que InfluxDB est démarré et accessible depuis cette machine.")
            logger.error("Si tu es sur Windows, tu peux exécuter ce script depuis un worker Linux via SSH.")
            logger.warning("Les erreurs de connexion suivantes seront silencieuses pour éviter le spam de logs.")
            _connection_error_logged = True
        return pd.DataFrame()
    except requests.exceptions.RequestException as exc:
        if not _connection_error_logged:
            logger.error(f"Impossible de se connecter à InfluxDB ({influx_cfg['host']}:{influx_cfg['port']}): {exc}")
            logger.error("Vérifie que InfluxDB est démarré et accessible depuis cette machine.")
            logger.warning("Les erreurs de connexion suivantes seront silencieuses pour éviter le spam de logs.")
            _connection_error_logged = True
        return pd.DataFrame()
    except Exception as exc:
        logger.error(f"Erreur lors de la création du client InfluxDB: {exc}")
        return pd.DataFrame()

    start_iso = start_dt.isoformat() + "Z"
    end_iso = end_dt.isoformat() + "Z"

    query = (
        "SELECT time, open, high, low, close, volume "
        "FROM candles "
        f"WHERE exchange = '{exchange}' AND symbol = '{symbol}' "
        f"AND timeframe = '{timeframe}' "
        f"AND time >= '{start_iso}' AND time <= '{end_iso}' "
        "ORDER BY time ASC"
    )

    try:
        result = client.query(query)
        points = list(result.get_points())
    except (ConnectionRefusedError, ConnectionError, OSError) as exc:
        if not _connection_error_logged:
            logger.error(f"Erreur de connexion lors de la requête InfluxDB ({influx_cfg['host']}:{influx_cfg['port']}): {exc}")
            logger.error("Vérifie que InfluxDB est démarré et accessible depuis cette machine.")
            logger.warning("Les erreurs de connexion suivantes seront silencieuses pour éviter le spam de logs.")
            _connection_error_logged = True
        return pd.DataFrame()
    except requests.exceptions.RequestException as exc:
        if not _connection_error_logged:
            logger.error(f"Erreur de connexion lors de la requête InfluxDB ({influx_cfg['host']}:{influx_cfg['port']}): {exc}")
            logger.warning("Les erreurs de connexion suivantes seront silencieuses pour éviter le spam de logs.")
            _connection_error_logged = True
        return pd.DataFrame()
    except Exception as exc:
        # Catch toutes les autres exceptions pour éviter les crashes
        logger.error(f"Erreur lors de la requête InfluxDB pour {exchange}/{symbol}/{timeframe}: {exc}")
        return pd.DataFrame()
    finally:
        if client:
            try:
                client.close()
            except Exception:
                pass

    if not points:
        return pd.DataFrame()

    df = pd.DataFrame(points)
    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values("time")
    df = df.set_index("time")
    return df[["open", "high", "low", "close", "volume"]]


def parse_range(args):
    """
    Détermine la plage temporelle à traiter.
    On suit la même logique que le script d'historique: priorité start/end,
    sinon on recule avec years/months/days, sinon défaut 1 an.
    """
    end_dt = datetime.utcnow()
    if args.end_date:
        end_dt = datetime.strptime(args.end_date, "%Y-%m-%d")

    if args.start_date:
        start_dt = datetime.strptime(args.start_date, "%Y-%m-%d")
    elif args.days:
        start_dt = end_dt - timedelta(days=args.days)
    elif args.months:
        start_dt = end_dt - timedelta(days=30 * args.months)
    elif args.years:
        start_dt = end_dt - timedelta(days=365 * args.years)
    else:
        start_dt = end_dt - timedelta(days=365)

    if start_dt >= end_dt:
        raise ValueError("La date de début doit être avant la date de fin.")

    return start_dt, end_dt


def _split_dataframe_by_family(df):
    """
    Sépare le DataFrame en différentes familles d'indicateurs/features.
    Retourne un dictionnaire {measurement_name: DataFrame}
    """
    families = {
        "indicators_trend": [
            "open", "high", "low", "close", "volume",  # OHLCV de base
            "sma_9", "sma_20", "sma_50",
            "ema_9", "ema_20", "ema_50",
            "wma_20", "hma_20",
            "vwap",
            "pivot", "pivot_r1", "pivot_r2", "pivot_s1", "pivot_s2",
            "close_to_pivot", "close_to_r1", "close_to_s1",
            "sma20_slope", "ema20_slope",
            "distance_to_sma20", "distance_to_ema20",
            "close_over_sma20", "close_over_sma50"
        ],
        "indicators_momentum": [
            "rsi_14",
            "stoch_rsi", "stoch_k", "stoch_d",
            "roc_12",
            "macd", "macd_signal", "macd_histogram",
            "adx_14", "adx_plus_di", "adx_minus_di",
            "cci_20",
            "williams_r_14",
            "momentum_5", "momentum_10", "momentum_20",
            "divergence_rsi_bullish", "divergence_rsi_bearish",
            "macd_cross"
        ],
        "indicators_volatility": [
            "bb_mid_20", "bb_up_20", "bb_low_20",
            "atr_14",
            "donchian_high_20", "donchian_low_20", "donchian_range_20",
            "volatility_5", "volatility_20", "volatility_ratio",
            "close_over_bb_up", "close_over_bb_low",
            "distance_to_bb_mid"
        ],
        "indicators_volume": [
            "obv",
            "vol_ma_20",
            "volume_ratio",
            "volume_price_trend"
        ],
        "patterns_candlestick": [
            "pattern_doji", "pattern_hammer", "pattern_hanging_man",
            "pattern_shooting_star", "pattern_marubozu_bullish",
            "pattern_marubozu_bearish", "pattern_spinning_top",
            "pattern_engulfing_bullish", "pattern_engulfing_bearish",
            "pattern_harami_bullish", "pattern_harami_bearish",
            "pattern_piercing", "pattern_dark_cloud",
            "pattern_morning_star", "pattern_evening_star",
            "pattern_three_white_soldiers", "pattern_three_black_crows"
        ],
        "features_price_action": [
            "range", "body", "upper_shadow", "lower_shadow",
            "body_ratio", "shadow_upper_ratio", "shadow_lower_ratio"
        ],
        "features_temporal": [
            "hour", "day_of_week", "day_of_month", "month",
            "hour_sin", "hour_cos",
            "day_sin", "day_cos",
            "month_sin", "month_cos"
        ],
        "features_derived": [
            "sma_cross", "ema_cross"
        ],
        "labels": [
            col for col in df.columns if col.startswith("label_")
        ]
    }
    
    result = {}
    for measurement, columns in families.items():
        # Filtrer les colonnes qui existent dans le DataFrame
        existing_cols = [col for col in columns if col in df.columns]
        if existing_cols:
            result[measurement] = df[existing_cols].copy()
    
    return result


def _write_measurement_to_influxdb(df, measurement_name, influx_cfg, exchange, symbol, timeframe, client):
    """
    Écrit un DataFrame dans une measurement spécifique d'InfluxDB.
    """
    if df.empty:
        return 0
    
    points = []
    for timestamp, row in df.iterrows():
        # Convertir le timestamp en millisecondes Unix pour InfluxDB
        if isinstance(timestamp, pd.Timestamp):
            time_ms = int(timestamp.timestamp() * 1000)
        else:
            time_ms = int(pd.Timestamp(timestamp).timestamp() * 1000)
        
        # Créer le point avec tags et fields
        point = {
            "measurement": measurement_name,
            "tags": {
                "exchange": exchange,
                "symbol": symbol,
                "timeframe": timeframe
            },
            "time": time_ms,
            "fields": {}
        }
        
        # Ajouter tous les indicateurs comme fields
        for col in df.columns:
            value = row[col]
            # InfluxDB ne supporte que les types numériques, booléens et strings
            if pd.notna(value):
                if isinstance(value, (int, float)):
                    # Vérifier que la valeur est finie (pas inf ou nan)
                    if np.isfinite(value):
                        point["fields"][col] = float(value)
                    # Ignorer inf et nan
                elif isinstance(value, bool):
                    point["fields"][col] = value
                elif isinstance(value, str):
                    point["fields"][col] = value
                # Ignorer les autres types (NaN, etc.)
        
        if point["fields"]:  # Ne pas ajouter de point vide
            points.append(point)
    
    if not points:
        return 0
    
    # Écrire par batch pour optimiser les performances
    batch_size = 5000
    total_written = 0
    
    for i in range(0, len(points), batch_size):
        batch = points[i:i + batch_size]
        try:
            client.write_points(batch, time_precision='ms')
            total_written += len(batch)
        except Exception as exc:
            logger.error(f"Erreur lors de l'écriture batch {i//batch_size + 1} pour {measurement_name}: {exc}")
            # Continuer avec le batch suivant
            continue
    
    return total_written


def save_to_influxdb(df, influx_cfg, exchange, symbol, timeframe):
    """
    Écrit les indicateurs calculés dans InfluxDB, séparés par famille.
    
    Structure:
    - Measurements séparées: indicators_trend, indicators_momentum, indicators_volatility,
      indicators_volume, patterns_candlestick, features_price_action, features_temporal,
      features_derived, labels
    - Tags: exchange, symbol, timeframe
    - Fields: indicateurs/features de chaque famille
    - Time: index du DataFrame (timestamp)
    """
    if df.empty:
        return 0
    
    client = None
    try:
        client = InfluxDBClient(
            host=influx_cfg['host'],
            port=influx_cfg['port'],
            database=influx_cfg['database'],
            timeout=60
        )
        
        # Créer la base si elle n'existe pas
        try:
            client.create_database(influx_cfg['database'])
        except Exception:
            pass  # La base existe déjà
        
        # Séparer le DataFrame par famille
        families = _split_dataframe_by_family(df)
        
        total_written = 0
        for measurement_name, family_df in families.items():
            written = _write_measurement_to_influxdb(
                family_df, measurement_name, influx_cfg, exchange, symbol, timeframe, client
            )
            total_written += written
            if written > 0:
                logger.debug(f"Écrit {written} points dans {measurement_name}")
        
        return total_written
        
    except (ConnectionRefusedError, ConnectionError, OSError) as exc:
        logger.error(f"Erreur de connexion InfluxDB ({influx_cfg['host']}:{influx_cfg['port']}): {exc}")
        return 0
    except requests.exceptions.RequestException as exc:
        logger.error(f"Erreur de requête InfluxDB: {exc}")
        return 0
    except Exception as exc:
        logger.error(f"Erreur lors de l'écriture dans InfluxDB: {exc}")
        return 0
    finally:
        if client:
            try:
                client.close()
            except Exception:
                pass


def process_symbol_timeframe(exchange, symbol, timeframe, start_dt, end_dt, chunk_by, horizons, cls_threshold):
    influx_cfg = get_influx_histo_config()
    chunks = build_chunks(start_dt, end_dt, chunk_by)
    total_points_written = 0

    for chunk_start, chunk_end in chunks:
        logger.debug(f"{exchange}/{symbol}/{timeframe} -> chunk {chunk_start.date()} à {chunk_end.date()}")
        candles = query_influx(exchange, symbol, timeframe, chunk_start, chunk_end, influx_cfg)

        if candles.empty:
            logger.debug(f"Aucune donnée pour {symbol} {timeframe} sur cette plage (ou erreur de connexion).")
            continue

        try:
            indicators = compute_indicators(candles)
            full = add_labels(indicators, horizons=horizons, cls_threshold=cls_threshold)
            full = full.dropna()

            if full.empty:
                logger.info(f"Rien à sauvegarder (trop de NaN après calcul) pour {symbol} {timeframe}.")
                continue

            points_written = save_to_influxdb(full, influx_cfg, exchange, symbol, timeframe)
            total_points_written += points_written
            if points_written > 0:
                logger.info(f"Écrit {points_written} points dans InfluxDB pour {exchange}/{symbol}/{timeframe}")
        except Exception as exc:
            logger.error(f"Erreur lors du calcul des indicateurs pour {exchange}/{symbol}/{timeframe}: {exc}")
            logger.warning(f"On passe au chunk suivant...")
            continue

    return total_points_written


def parse_args():
    parser = argparse.ArgumentParser(
        description="Calcule des indicateurs et labels depuis InfluxDB Historique.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  # Calculer pour toutes les paires de l'ENV, timeframes par défaut, 1 an
  python scripts/tools/compute_indicators.py --exchange binance --years 1

  # Calculer 90 jours pour 1m et 5m sur BTC/EUR et ETH/EUR
  python scripts/tools/compute_indicators.py --exchange binance --symbols BTC/EUR ETH/EUR --timeframes 1m 5m --days 90

  # Calculer 6 mois de données
  python scripts/tools/compute_indicators.py --exchange binance --months 6
        """,
    )

    parser.add_argument("--exchange", default="binance", help="Identifiant exchange (tag Influx).")
    parser.add_argument("--symbols", nargs="+", help="Liste de paires. Par défaut: PRIORITY_SYMBOLS du .env.")
    parser.add_argument("--timeframes", nargs="+", help="Liste de timeframes. Par défaut: CANDLE_TIMEFRAMES du .env.")
    parser.add_argument("--start-date", help="Date de début YYYY-MM-DD.")
    parser.add_argument("--end-date", help="Date de fin YYYY-MM-DD. Par défaut: maintenant.")
    parser.add_argument("--days", type=int, help="Période en jours si pas de start-date.")
    parser.add_argument("--months", type=int, help="Période en mois si pas de start-date.")
    parser.add_argument("--years", type=int, help="Période en années si pas de start-date.")
    parser.add_argument("--chunk-by", choices=["year", "month"], default="year", help="Découpage pour limiter la RAM.")
    parser.add_argument("--label-horizons", nargs="+", type=int, default=[1, 3, 12, 24], help="Horizons pour les labels futurs.")
    parser.add_argument("--label-threshold", type=float, default=0.001, help="Seuil absolu pour la classe buy/sell/flat.")
    parser.add_argument("--restart-workers", action="store_true", help="Redémarrer les services dispy_worker avant de commencer.")
    parser.add_argument("--clear-db", action="store_true", help="Supprimer tous les indicateurs (measurement 'indicators') de InfluxDB avant de commencer.")

    return parser.parse_args()


def main():
    args = parse_args()

    # Redémarrer les workers si demandé
    if args.restart_workers:
        logger.info("Redémarrage des workers Dispy...")
        restart_dispy_workers(no_logs=False)
        logger.info("Attente de 5 secondes pour que les workers se stabilisent...")
        time.sleep(5)
        sys.stdout.flush()

    symbols = args.symbols if args.symbols else PRIORITY_SYMBOLS
    timeframes = args.timeframes if args.timeframes else get_candle_timeframes()

    if not symbols:
        logger.error("Aucune paire fournie. Vérifie AUTO_PAIR_ASSETS ou PRIORITY_SYMBOLS.")
        sys.exit(1)

    try:
        start_dt, end_dt = parse_range(args)
    except Exception as exc:
        logger.error(f"Plage temporelle invalide: {exc}")
        sys.exit(1)

    influx_cfg = get_influx_histo_config()
    
    # Supprimer les indicateurs si demandé
    if args.clear_db:
        logger.warning("============================================================")
        logger.warning("SUPPRESSION DES INDICATEURS DE INFLUXDB")
        logger.warning("============================================================")
        logger.warning("Cette opération va supprimer TOUTES les measurements d'indicateurs:")
        logger.warning("  - indicators_trend, indicators_momentum, indicators_volatility")
        logger.warning("  - indicators_volume, patterns_candlestick")
        logger.warning("  - features_price_action, features_temporal, features_derived")
        logger.warning("  - labels")
        logger.warning("Les bougies (measurement 'candles') ne seront PAS affectées.")
        logger.warning("============================================================")
        
        if clear_indicators_from_influxdb(influx_cfg):
            logger.info("✓ Indicateurs supprimés avec succès")
        else:
            logger.error("✗ Erreur lors de la suppression des indicateurs")
            sys.exit(1)
        
        logger.info("")
        sys.stdout.flush()
    
    logger.info("============================================================")
    logger.info("CALCUL INDICATEURS / LABELS (Influx -> InfluxDB)")
    logger.info(f"Exchange: {args.exchange}")
    logger.info(f"Paires: {len(symbols)}")
    logger.info(f"Timeframes: {', '.join(timeframes)}")
    logger.info(f"Période: {start_dt.date()} -> {end_dt.date()}")
    logger.info(f"Chunk: {args.chunk_by}")
    logger.info(f"Horizons labels: {args.label_horizons}")
    logger.info(f"InfluxDB: {influx_cfg['host']}:{influx_cfg['port']}/{influx_cfg['database']}")
    logger.info("============================================================")
    sys.stdout.flush()

    total_points_written = 0
    errors = []
    total_combinations = len(symbols) * len(timeframes)
    processed = 0

    for symbol in symbols:
        for timeframe in timeframes:
            processed += 1
            logger.info(f"[{processed}/{total_combinations}] Traitement {args.exchange}/{symbol}/{timeframe}...")
            try:
                points_written = process_symbol_timeframe(
                    exchange=args.exchange,
                    symbol=symbol,
                    timeframe=timeframe,
                    start_dt=start_dt,
                    end_dt=end_dt,
                    chunk_by=args.chunk_by,
                    horizons=args.label_horizons,
                    cls_threshold=args.label_threshold,
                )
                total_points_written += points_written
            except Exception as exc:
                error_msg = f"{args.exchange}/{symbol}/{timeframe}: {exc}"
                logger.error(f"Erreur pour {error_msg}")
                errors.append(error_msg)
                continue

    logger.info("============================================================")
    logger.info("RÉSUMÉ")
    logger.info("============================================================")
    if total_points_written == 0:
        logger.warning("Aucun point écrit dans InfluxDB (pas de données ou erreurs de connexion).")
    else:
        logger.info(f"Points écrits dans InfluxDB: {total_points_written}")
        logger.info("Measurements:")
        logger.info("  - indicators_trend (SMA, EMA, VWAP, pivots, etc.)")
        logger.info("  - indicators_momentum (RSI, MACD, ADX, etc.)")
        logger.info("  - indicators_volatility (Bollinger, ATR, Donchian, etc.)")
        logger.info("  - indicators_volume (OBV, Volume MA, etc.)")
        logger.info("  - patterns_candlestick (tous les patterns)")
        logger.info("  - features_price_action (range, body, shadows, etc.)")
        logger.info("  - features_temporal (hour, day, month, encodages cycliques)")
        logger.info("  - features_derived (croisements, ratios, etc.)")
        logger.info("  - labels (labels de training)")
        logger.info(f"Tags: exchange, symbol, timeframe")

    if errors:
        logger.warning(f"Erreurs rencontrées: {len(errors)}")
        for err in errors:
            logger.warning(f"  - {err}")
        logger.warning("Vérifie que InfluxDB est accessible et que les données existent.")


if __name__ == "__main__":
    main()

