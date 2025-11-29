"""
Workers Dispy pour le calcul de stratégies de trading
Calculs d'indicateurs techniques et stratégies distribués
"""

# IMPORTANT: Ajouter le répertoire racine du projet au PYTHONPATH AVANT tous les autres imports
# pour que Dispy puisse importer ce module lors de la désérialisation
import sys
import os

# Ajouter /opt/cryptocluster au PYTHONPATH en premier (pour les nœuds distants)
if '/opt/cryptocluster' not in sys.path:
    sys.path.insert(0, '/opt/cryptocluster')

# Détecter le répertoire racine du projet (CryptoCluster)
try:
    _current_file = os.path.abspath(__file__)
    _project_root = os.path.dirname(os.path.dirname(_current_file))
    
    # Ajouter le répertoire racine au PYTHONPATH s'il n'y est pas déjà
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)
except:
    # Si __file__ n'est pas disponible (par exemple lors de la sérialisation Dispy),
    # utiliser /opt/cryptocluster comme fallback
    _project_root = '/opt/cryptocluster'
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)

import logging
import time
# Les imports spécifiques au projet seront faits dans les fonctions
# pour éviter que Dispy essaie de les résoudre lors de la sérialisation

# Configurer le logger pour journalctl (syslog)
logger = logging.getLogger('dispy_worker.strategy')
logger.setLevel(logging.DEBUG)

# Éviter les handlers dupliqués si le logger existe déjà
if not logger.handlers:
    # Ajouter un handler stdout pour que les logs soient visibles
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(asctime)s - [dispy_worker.strategy] - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)


def calculate_indicator_worker(exchange_id, symbol, indicator_type, timeframe,
                               lookback, influx_host='localhost', influx_port=8086,
                               influx_database='crypto', redis_host='localhost', redis_port=6379):
    """
    Calcule un indicateur technique depuis les données InfluxDB locales.
    
    Optimisé avec cache : ne recalcule que si la bougie a changé.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        indicator_type: Type d'indicateur ('RSI', 'MACD', 'BB', 'SMA', 'EMA')
        timeframe: Timeframe des bougies à utiliser ('1m', '5m', '1h', etc.)
        lookback: Nombre de périodes à utiliser pour le calcul
        influx_host: Host InfluxDB local (généralement 'localhost')
        influx_port: Port InfluxDB
        influx_database: Nom de la base de données
        redis_host: Host Redis pour le cache
        redis_port: Port Redis
    
    Returns:
        Dictionnaire avec success, indicator, signal ('BUY', 'SELL', 'HOLD')
    """
    # Imports nécessaires pour le logger (doivent être au début)
    import logging
    import sys
    
    # S'assurer que le logger est disponible (au cas où Dispy ne le transmet pas)
    try:
        _logger = logger
    except NameError:
        _logger = logging.getLogger('dispy_worker.strategy')
        if not _logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(logging.Formatter('%(asctime)s - [dispy_worker.strategy] - %(levelname)s - %(message)s'))
            _logger.addHandler(handler)
            _logger.setLevel(logging.INFO)
    
    try:
        # Imports à l'intérieur de la fonction pour éviter les problèmes de sérialisation Dispy
        from influxdb import InfluxDBClient
        import pandas as pd
        import numpy as np
        from datetime import datetime, timedelta
        
        # Vérifier le cache avant de calculer
        from exchanges.workers.indicator_cache import IndicatorCache
        cache = IndicatorCache(redis_host=redis_host, redis_port=redis_port)
        
        # Connexion InfluxDB local
        influx = InfluxDBClient(host=influx_host, port=influx_port, database=influx_database, timeout=10)
        
        # Requête pour récupérer les bougies (seulement les dernières)
        query = f'''
        SELECT open, high, low, close, volume, time
        FROM candles
        WHERE exchange = '{exchange_id}' AND symbol = '{symbol}' AND timeframe = '{timeframe}'
        ORDER BY time DESC
        LIMIT {lookback + 10}
        '''
        
        result = influx.query(query)
        
        if not result:
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': 'Aucune donnée disponible'
            }
        
        # Convertir en DataFrame pandas
        points = list(result.get_points())
        if not points:
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': 'Aucune bougie trouvée'
            }
        
        # Récupérer la dernière bougie pour vérifier si elle a changé
        last_candle = points[0]  # La plus récente (ORDER BY time DESC)
        
        # Vérifier si la bougie a changé
        if not cache.has_candle_changed(exchange_id, symbol, timeframe, last_candle):
            # La bougie n'a pas changé, récupérer depuis le cache
            cached = cache.get_cached_indicator(exchange_id, symbol, timeframe, indicator_type)
            if cached:
                _logger.debug(f"Cache hit pour {exchange_id}/{symbol}/{indicator_type}")
                return {
                    'success': True,
                    'exchange_id': exchange_id,
                    'symbol': symbol,
                    'indicator_type': indicator_type,
                    'timeframe': timeframe,
                    'indicator': cached['indicator_value'],
                    'signal': cached['signal'],
                    'last_price': cached['price'],
                    'cached': True
                }
        
        # La bougie a changé ou pas de cache, recalculer
        df = pd.DataFrame(points)
        df['time'] = pd.to_datetime(df['time'])
        df = df.sort_values('time')
        df = df.set_index('time')
        
        # Calculer l'indicateur selon le type
        indicator_value = None
        signal = 'HOLD'
        
        if indicator_type == 'RSI':
            indicator_value, signal = _calculate_rsi(df['close'], lookback)
        
        elif indicator_type == 'MACD':
            indicator_value, signal = _calculate_macd(df['close'])
        
        elif indicator_type == 'BB':  # Bollinger Bands
            indicator_value, signal = _calculate_bollinger(df['close'], lookback)
        
        elif indicator_type == 'SMA':
            indicator_value, signal = _calculate_sma_crossover(df['close'], lookback)
        
        elif indicator_type == 'EMA':
            indicator_value, signal = _calculate_ema_crossover(df['close'], lookback)
        
        else:
            return {
                'success': False,
                'error': f'Indicateur inconnu: {indicator_type}'
            }
        
        last_price = float(df['close'].iloc[-1])
        timestamp_ms = int(time.time() * 1000)
        
        # Stocker l'indicateur dans RedisTimeSeries
        try:
            from exchanges.workers.indicator_storage_worker import store_indicator_worker
            store_indicator_worker(
                exchange_id=exchange_id,
                symbol=symbol,
                indicator_name=indicator_type,
                indicator_value=indicator_value,
                timestamp_ms=timestamp_ms
            )
        except Exception as e:
            # Ne pas faire échouer le worker si le stockage échoue
            _logger.debug(f"Impossible de stocker l'indicateur dans RedisTimeSeries: {e}")
        
        # Mettre à jour le cache
        try:
            cache.set_cached_indicator(
                exchange_id=exchange_id,
                symbol=symbol,
                timeframe=timeframe,
                indicator_name=indicator_type,
                indicator_value=indicator_value,
                signal=signal,
                price=last_price,
                timestamp_ms=timestamp_ms
            )
            # Mettre à jour le hash de la bougie
            cache.update_candle_hash(exchange_id, symbol, timeframe, last_candle)
        except Exception as e:
            _logger.debug(f"Erreur mise à jour cache: {e}")
        
        # Fermer la connexion InfluxDB proprement
        try:
            influx.close()
        except Exception as e:
            _logger.debug(f"Erreur lors de la fermeture de la connexion InfluxDB: {e}")
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'indicator_type': indicator_type,
            'timeframe': timeframe,
            'indicator': indicator_value,
            'signal': signal,
            'last_price': last_price,
            'cached': False
        }
        
    except Exception as e:
        # Imports nécessaires pour le logger (au cas où l'erreur se produit avant les imports)
        import logging
        import sys
        
        # S'assurer que le logger est disponible même en cas d'erreur
        try:
            _logger = logger
        except NameError:
            _logger = logging.getLogger('dispy_worker.strategy')
            if not _logger.handlers:
                handler = logging.StreamHandler(sys.stdout)
                handler.setFormatter(logging.Formatter('%(asctime)s - [dispy_worker.strategy] - %(levelname)s - %(message)s'))
                _logger.addHandler(handler)
                _logger.setLevel(logging.INFO)
        
        _logger.error(f"Erreur calculate_indicator_worker {exchange_id}/{symbol}/{indicator_type}: {e}", exc_info=True)
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }


def backtest_strategy_worker(strategy_name, exchange_id, symbol, start_date, end_date,
                             influx_host='localhost', influx_port=8086,
                             influx_database='crypto', timeframe='1h', initial_capital=10000):
    """
    Exécute un backtest de stratégie sur les données historiques locales.
    
    Args:
        strategy_name: Nom de la stratégie ('MA_crossover', 'RSI_oversold', 'MACD_crossover')
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        start_date: Date de début (format 'YYYY-MM-DD')
        end_date: Date de fin (format 'YYYY-MM-DD')
        influx_host: Host InfluxDB local
        influx_port: Port InfluxDB
        influx_database: Nom de la base de données
        timeframe: Timeframe des bougies à utiliser
        initial_capital: Capital initial pour le backtest
    
    Returns:
        Dictionnaire avec success, pnl, sharpe_ratio, total_trades, win_rate
    """
    try:
        # Connexion InfluxDB local
        influx = InfluxDBClient(host=influx_host, port=influx_port, database=influx_database)
        
        # Requête pour récupérer les bougies
        query = f'''
        SELECT open, high, low, close, volume, time
        FROM candles
        WHERE exchange = '{exchange_id}' AND symbol = '{symbol}' AND timeframe = '{timeframe}'
        AND time >= '{start_date}T00:00:00Z' AND time <= '{end_date}T23:59:59Z'
        ORDER BY time ASC
        '''
        
        result = influx.query(query)
        
        if not result:
            return {
                'success': False,
                'error': 'Aucune donnée disponible pour la période'
            }
        
        # Convertir en DataFrame
        points = list(result.get_points())
        if not points:
            return {
                'success': False,
                'error': 'Aucune bougie trouvée'
            }
        
        df = pd.DataFrame(points)
        df['time'] = pd.to_datetime(df['time'])
        df = df.sort_values('time')
        df = df.set_index('time')
        
        # Exécuter la stratégie
        trades, equity_curve = _execute_strategy(strategy_name, df, initial_capital)
        
        if not trades:
            return {
                'success': True,
                'strategy_name': strategy_name,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'pnl': 0,
                'total_trades': 0,
                'message': 'Aucun trade généré'
            }
        
        # Calculer les métriques
        total_pnl = equity_curve[-1] - initial_capital
        returns = pd.Series(equity_curve).pct_change().dropna()
        sharpe_ratio = np.sqrt(252) * returns.mean() / returns.std() if returns.std() > 0 else 0
        
        winning_trades = [t for t in trades if t['pnl'] > 0]
        win_rate = len(winning_trades) / len(trades) if trades else 0
        
        return {
            'success': True,
            'strategy_name': strategy_name,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'pnl': float(total_pnl),
            'pnl_percent': float((total_pnl / initial_capital) * 100),
            'sharpe_ratio': float(sharpe_ratio),
            'total_trades': len(trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(trades) - len(winning_trades),
            'win_rate': float(win_rate),
            'initial_capital': initial_capital,
            'final_capital': float(equity_curve[-1])
        }
        
    except Exception as e:
        logger.error(f"Erreur backtest_strategy_worker {strategy_name}/{exchange_id}/{symbol}: {e}")
        return {
            'success': False,
            'strategy_name': strategy_name,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'error': str(e)
        }


# ============================================================================
# Fonctions utilitaires pour les indicateurs
# ============================================================================

def _calculate_rsi(prices, period=14):
    """Calcule le RSI (Relative Strength Index)."""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    current_rsi = rsi.iloc[-1]
    
    # Générer signal
    if current_rsi > 70:
        signal = 'SELL'  # Survente
    elif current_rsi < 30:
        signal = 'BUY'  # Surchauffe
    else:
        signal = 'HOLD'
    
    return float(current_rsi), signal


def _calculate_macd(prices, fast=12, slow=26, signal=9):
    """Calcule le MACD (Moving Average Convergence Divergence)."""
    ema_fast = prices.ewm(span=fast).mean()
    ema_slow = prices.ewm(span=slow).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal).mean()
    histogram = macd_line - signal_line
    
    current_macd = macd_line.iloc[-1]
    current_signal = signal_line.iloc[-1]
    
    # Générer signal
    if macd_line.iloc[-1] > signal_line.iloc[-1] and macd_line.iloc[-2] <= signal_line.iloc[-2]:
        signal = 'BUY'  # Crossover haussier
    elif macd_line.iloc[-1] < signal_line.iloc[-1] and macd_line.iloc[-2] >= signal_line.iloc[-2]:
        signal = 'SELL'  # Crossover baissier
    else:
        signal = 'HOLD'
    
    return {
        'macd': float(current_macd),
        'signal': float(current_signal),
        'histogram': float(histogram.iloc[-1])
    }, signal


def _calculate_bollinger(prices, period=20, std_dev=2):
    """Calcule les Bandes de Bollinger."""
    sma = prices.rolling(window=period).mean()
    std = prices.rolling(window=period).std()
    
    upper_band = sma + (std * std_dev)
    lower_band = sma - (std * std_dev)
    
    current_price = prices.iloc[-1]
    current_upper = upper_band.iloc[-1]
    current_lower = lower_band.iloc[-1]
    current_sma = sma.iloc[-1]
    
    # Générer signal
    if current_price > current_upper:
        signal = 'SELL'  # Prix au-dessus de la bande supérieure
    elif current_price < current_lower:
        signal = 'BUY'  # Prix sous la bande inférieure
    else:
        signal = 'HOLD'
    
    return {
        'upper': float(current_upper),
        'middle': float(current_sma),
        'lower': float(current_lower),
        'price': float(current_price)
    }, signal


def _calculate_sma_crossover(prices, period=50):
    """Calcule un crossover SMA."""
    sma_fast = prices.rolling(window=period // 2).mean()
    sma_slow = prices.rolling(window=period).mean()
    
    current_fast = sma_fast.iloc[-1]
    current_slow = sma_slow.iloc[-1]
    prev_fast = sma_fast.iloc[-2]
    prev_slow = sma_slow.iloc[-2]
    
    # Générer signal
    if current_fast > current_slow and prev_fast <= prev_slow:
        signal = 'BUY'  # Crossover haussier
    elif current_fast < current_slow and prev_fast >= prev_slow:
        signal = 'SELL'  # Crossover baissier
    else:
        signal = 'HOLD'
    
    return {
        'sma_fast': float(current_fast),
        'sma_slow': float(current_slow)
    }, signal


def _calculate_ema_crossover(prices, period=50):
    """Calcule un crossover EMA."""
    ema_fast = prices.ewm(span=period // 2).mean()
    ema_slow = prices.ewm(span=period).mean()
    
    current_fast = ema_fast.iloc[-1]
    current_slow = ema_slow.iloc[-1]
    prev_fast = ema_fast.iloc[-2]
    prev_slow = ema_slow.iloc[-2]
    
    # Générer signal
    if current_fast > current_slow and prev_fast <= prev_slow:
        signal = 'BUY'
    elif current_fast < current_slow and prev_fast >= prev_slow:
        signal = 'SELL'
    else:
        signal = 'HOLD'
    
    return {
        'ema_fast': float(current_fast),
        'ema_slow': float(current_slow)
    }, signal


def _execute_strategy(strategy_name, df, initial_capital):
    """
    Exécute une stratégie de trading sur les données.
    
    Stratégies supportées:
    - MA_crossover: Crossover de moyennes mobiles simples
    - EMA_crossover: Crossover de moyennes mobiles exponentielles
    - RSI_oversold: Achat quand RSI < 30, vente quand RSI > 70
    - MACD_crossover: Crossover MACD
    - BB_mean_reversion: Mean reversion avec Bandes de Bollinger
    - RSI_MACD_combo: Combinaison RSI + MACD
    """
    capital = initial_capital
    position = None  # None, 'LONG', ou 'SHORT'
    trades = []
    equity_curve = [initial_capital]
    
    # Stratégie MA crossover
    if strategy_name == 'MA_crossover':
        sma_fast = df['close'].rolling(window=20).mean()
        sma_slow = df['close'].rolling(window=50).mean()
        
        for i in range(1, len(df)):
            price = df['close'].iloc[i]
            prev_fast = sma_fast.iloc[i-1]
            prev_slow = sma_slow.iloc[i-1]
            curr_fast = sma_fast.iloc[i]
            curr_slow = sma_slow.iloc[i]
            
            # Signal d'achat
            if position is None and curr_fast > curr_slow and prev_fast <= prev_slow:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
            
            # Signal de vente
            elif position == 'LONG' and curr_fast < curr_slow and prev_fast >= prev_slow:
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * capital
                capital += pnl
                
                trades.append({
                    'entry_time': str(entry_time),
                    'exit_time': str(exit_time),
                    'entry_price': float(entry_price),
                    'exit_price': float(exit_price),
                    'pnl': float(pnl)
                })
                
                position = None
            
            equity_curve.append(capital)
    
    # Stratégie EMA crossover
    elif strategy_name == 'EMA_crossover':
        ema_fast = df['close'].ewm(span=12).mean()
        ema_slow = df['close'].ewm(span=26).mean()
        
        for i in range(1, len(df)):
            price = df['close'].iloc[i]
            prev_fast = ema_fast.iloc[i-1]
            prev_slow = ema_slow.iloc[i-1]
            curr_fast = ema_fast.iloc[i]
            curr_slow = ema_slow.iloc[i]
            
            # Signal d'achat
            if position is None and curr_fast > curr_slow and prev_fast <= prev_slow:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
            
            # Signal de vente
            elif position == 'LONG' and curr_fast < curr_slow and prev_fast >= prev_slow:
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * capital
                capital += pnl
                
                trades.append({
                    'entry_time': str(entry_time),
                    'exit_time': str(exit_time),
                    'entry_price': float(entry_price),
                    'exit_price': float(exit_price),
                    'pnl': float(pnl)
                })
                
                position = None
            
            equity_curve.append(capital)
    
    # Stratégie RSI oversold/overbought
    elif strategy_name == 'RSI_oversold':
        # Calculer RSI correctement
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        for i in range(1, len(df)):
            price = df['close'].iloc[i]
            current_rsi = rsi.iloc[i]
            
            # Signal d'achat (RSI < 30 = survente)
            if position is None and current_rsi < 30:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
            
            # Signal de vente (RSI > 70 = surachat)
            elif position == 'LONG' and current_rsi > 70:
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * capital
                capital += pnl
                
                trades.append({
                    'entry_time': str(entry_time),
                    'exit_time': str(exit_time),
                    'entry_price': float(entry_price),
                    'exit_price': float(exit_price),
                    'pnl': float(pnl)
                })
                
                position = None
            
            equity_curve.append(capital)
    
    # Stratégie MACD crossover
    elif strategy_name == 'MACD_crossover':
        ema_fast = df['close'].ewm(span=12).mean()
        ema_slow = df['close'].ewm(span=26).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=9).mean()
        
        for i in range(2, len(df)):
            price = df['close'].iloc[i]
            prev_macd = macd_line.iloc[i-1]
            prev_signal = signal_line.iloc[i-1]
            curr_macd = macd_line.iloc[i]
            curr_signal = signal_line.iloc[i]
            
            # Signal d'achat (crossover haussier)
            if position is None and curr_macd > curr_signal and prev_macd <= prev_signal:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
            
            # Signal de vente (crossover baissier)
            elif position == 'LONG' and curr_macd < curr_signal and prev_macd >= prev_signal:
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * capital
                capital += pnl
                
                trades.append({
                    'entry_time': str(entry_time),
                    'exit_time': str(exit_time),
                    'entry_price': float(entry_price),
                    'exit_price': float(exit_price),
                    'pnl': float(pnl)
                })
                
                position = None
            
            equity_curve.append(capital)
    
    # Stratégie Bollinger Bands mean reversion
    elif strategy_name == 'BB_mean_reversion':
        sma = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        upper_band = sma + (std * 2)
        lower_band = sma - (std * 2)
        
        for i in range(20, len(df)):  # Commencer après la période de calcul
            price = df['close'].iloc[i]
            current_upper = upper_band.iloc[i]
            current_lower = lower_band.iloc[i]
            current_sma = sma.iloc[i]
            
            # Signal d'achat (prix sous la bande inférieure = survente)
            if position is None and price < current_lower:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
            
            # Signal de vente (prix au-dessus de la bande supérieure OU retour à la moyenne)
            elif position == 'LONG' and (price > current_upper or price >= current_sma):
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * capital
                capital += pnl
                
                trades.append({
                    'entry_time': str(entry_time),
                    'exit_time': str(exit_time),
                    'entry_price': float(entry_price),
                    'exit_price': float(exit_price),
                    'pnl': float(pnl)
                })
                
                position = None
            
            equity_curve.append(capital)
    
    # Stratégie combinée RSI + MACD
    elif strategy_name == 'RSI_MACD_combo':
        # Calculer RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        # Calculer MACD
        ema_fast = df['close'].ewm(span=12).mean()
        ema_slow = df['close'].ewm(span=26).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=9).mean()
        
        for i in range(26, len(df)):  # Commencer après la période de calcul
            price = df['close'].iloc[i]
            current_rsi = rsi.iloc[i]
            prev_macd = macd_line.iloc[i-1]
            prev_signal = signal_line.iloc[i-1]
            curr_macd = macd_line.iloc[i]
            curr_signal = signal_line.iloc[i]
            
            # Signal d'achat: RSI < 40 ET MACD crossover haussier
            if position is None and current_rsi < 40 and curr_macd > curr_signal and prev_macd <= prev_signal:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
            
            # Signal de vente: RSI > 60 OU MACD crossover baissier
            elif position == 'LONG' and (current_rsi > 60 or (curr_macd < curr_signal and prev_macd >= prev_signal)):
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * capital
                capital += pnl
                
                trades.append({
                    'entry_time': str(entry_time),
                    'exit_time': str(exit_time),
                    'entry_price': float(entry_price),
                    'exit_price': float(exit_price),
                    'pnl': float(pnl)
                })
                
                position = None
            
            equity_curve.append(capital)
    
    else:
        # Stratégie inconnue
        logger.warning(f"Stratégie inconnue: {strategy_name}")
        return trades, equity_curve
    
    return trades, equity_curve

