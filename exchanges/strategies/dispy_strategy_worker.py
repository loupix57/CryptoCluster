"""
Worker Dispy pour exécuter des stratégies avec la nouvelle architecture
"""

import logging
import pandas as pd
import time
from influxdb import InfluxDBClient
from .strategy_factory import StrategyFactory
from .base_strategy import Signal

logger = logging.getLogger(__name__)


def execute_strategy_worker(
    exchange_id,
    symbol,
    strategy_name,
    timeframe='1m',
    lookback=100,
    influx_host='localhost',
    influx_port=8086,
    influx_database='crypto',
    strategy_params=None
):
    """
    Worker pour exécuter une stratégie avec la nouvelle architecture.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        strategy_name: Nom de la stratégie
        timeframe: Timeframe des bougies
        lookback: Nombre de périodes à récupérer
        influx_host: Host InfluxDB local
        influx_port: Port InfluxDB
        influx_database: Nom de la base de données
        strategy_params: Paramètres de la stratégie
    
    Returns:
        Dictionnaire avec success, signal, strategy_info
    """
    try:
        # Connexion InfluxDB local
        influx = InfluxDBClient(host=influx_host, port=influx_port, database=influx_database)
        
        # Requête pour récupérer les bougies
        query = f'''
        SELECT open, high, low, close, volume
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
        
        df = pd.DataFrame(points)
        df['time'] = pd.to_datetime(df['time'])
        df = df.sort_values('time')
        df = df.set_index('time')
        
        # Ajouter les métadonnées
        df['symbol'] = symbol
        df['exchange_id'] = exchange_id
        
        # Créer la stratégie via la factory
        strategy = StrategyFactory.create(strategy_name, strategy_params)
        
        if strategy is None:
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': f'Stratégie "{strategy_name}" non trouvée'
            }
        
        # Valider les données
        if not strategy.validate_data(df):
            return {
                'success': False,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'error': 'Données insuffisantes pour la stratégie'
            }
        
        # Générer le signal (dernière période)
        current_index = len(df) - 1
        signal = strategy.generate_signal(df, current_index)
        
        if signal is None:
            return {
                'success': True,
                'exchange_id': exchange_id,
                'symbol': symbol,
                'strategy_name': strategy_name,
                'signal': None,
                'signal_type': 'HOLD',
                'last_price': float(df['close'].iloc[-1])
            }
        
        # Convertir le signal en dictionnaire
        signal_dict = {
            'symbol': signal.symbol,
            'exchange_id': signal.exchange_id,
            'signal_type': signal.signal_type,
            'strength': float(signal.strength),
            'price': float(signal.price),
            'timestamp': signal.timestamp.isoformat() if hasattr(signal.timestamp, 'isoformat') else str(signal.timestamp),
            'reason': signal.reason,
            'metadata': signal.metadata or {}
        }
        
        # Stocker le signal dans RedisTimeSeries si possible
        # Note: On pourrait aussi stocker les indicateurs calculés ici
        try:
            from exchanges.workers.indicator_storage_worker import store_signal_worker
            timestamp_ms = int(signal.timestamp.timestamp() * 1000) if hasattr(signal.timestamp, 'timestamp') else int(time.time() * 1000)
            store_signal_worker(
                exchange_id=exchange_id,
                symbol=symbol,
                strategy_name=strategy_name,
                signal_type=signal.signal_type,
                signal_strength=float(signal.strength),
                price=float(signal.price),
                timestamp_ms=timestamp_ms
            )
        except Exception as e:
            # Ne pas faire échouer le worker si le stockage échoue
            logger.debug(f"Impossible de stocker le signal dans RedisTimeSeries: {e}")
        
        return {
            'success': True,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'strategy_name': strategy_name,
            'signal': signal_dict,
            'signal_type': signal.signal_type,
            'last_price': float(df['close'].iloc[-1])
        }
        
    except Exception as e:
        logger.error(f"Erreur execute_strategy_worker {exchange_id}/{symbol}/{strategy_name}: {e}")
        return {
            'success': False,
            'exchange_id': exchange_id,
            'symbol': symbol,
            'strategy_name': strategy_name,
            'error': str(e)
        }


def backtest_strategy_worker(
    exchange_id,
    symbol,
    strategy_name,
    start_date,
    end_date,
    timeframe='1h',
    initial_capital=10000.0,
    influx_host='localhost',
    influx_port=8086,
    influx_database='crypto',
    strategy_params=None
):
    """
    Worker pour exécuter un backtest de stratégie.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole de trading
        strategy_name: Nom de la stratégie
        start_date: Date de début (format 'YYYY-MM-DD')
        end_date: Date de fin (format 'YYYY-MM-DD')
        timeframe: Timeframe des bougies
        initial_capital: Capital initial
        influx_host: Host InfluxDB local
        influx_port: Port InfluxDB
        influx_database: Nom de la base de données
        strategy_params: Paramètres de la stratégie
    
    Returns:
        Dictionnaire avec success, trades, metrics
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
        
        # Ajouter les métadonnées
        df['symbol'] = symbol
        df['exchange_id'] = exchange_id
        
        # Créer la stratégie via la factory
        strategy = StrategyFactory.create(strategy_name, strategy_params)
        
        if strategy is None:
            return {
                'success': False,
                'error': f'Stratégie "{strategy_name}" non trouvée'
            }
        
        # Exécuter le backtest
        trades, equity_curve = strategy.backtest(df, initial_capital)
        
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
        total_pnl = equity_curve.iloc[-1] - initial_capital
        returns = equity_curve.pct_change().dropna()
        
        import numpy as np
        sharpe_ratio = np.sqrt(252) * returns.mean() / returns.std() if returns.std() > 0 else 0
        
        winning_trades = [t for t in trades if t.pnl > 0]
        win_rate = len(winning_trades) / len(trades) if trades else 0
        
        # Convertir les trades en dictionnaires
        trades_dict = [
            {
                'entry_time': str(t.entry_time),
                'exit_time': str(t.exit_time),
                'entry_price': float(t.entry_price),
                'exit_price': float(t.exit_price),
                'amount': float(t.amount),
                'pnl': float(t.pnl),
                'pnl_percent': float(t.pnl_percent)
            }
            for t in trades
        ]
        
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
            'final_capital': float(equity_curve.iloc[-1]),
            'trades': trades_dict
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

