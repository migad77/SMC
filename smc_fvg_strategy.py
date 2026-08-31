# smc_fvg_strategy.py
import pandas as pd
import numpy as np

class SMC_FVG_Strategy:
    def __init__(self, ema_fast=20, ema_med=50, ema_slow=100, ema_vslow=200, 
                 vol_ema_period=50, vol_multiplier=1.3, atr_period=14):
        self.ema_fast = ema_fast
        self.ema_med = ema_med
        self.ema_slow = ema_slow
        self.ema_vslow = ema_vslow
        self.vol_ema_period = vol_ema_period
        self.vol_multiplier = vol_multiplier
        self.atr_period = atr_period

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df['ema20'] = df['close'].ewm(span=self.ema_fast, adjust=False).mean()
        df['ema50'] = df['close'].ewm(span=self.ema_med, adjust=False).mean()
        df['ema100'] = df['close'].ewm(span=self.ema_slow, adjust=False).mean()
        df['ema200'] = df['close'].ewm(span=self.ema_vslow, adjust=False).mean()
        df['vol_ema'] = df['volume'].ewm(span=self.vol_ema_period, adjust=False).mean()
        df['high_volume'] = df['volume'] > (df['vol_ema'] * self.vol_multiplier)
        high_low = df['high'] - df['low']
        high_close = (df['high'] - df['close'].shift()).abs()
        low_close = (df['low'] - df['close'].shift()).abs()
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        df['atr'] = ranges.max(axis=1).rolling(self.atr_period).mean()
        return df

    def analyze_signal(self, df: pd.DataFrame) -> dict:
        if len(df) < 205: return None
        df = self.calculate_indicators(df)
        idx = -2
        close = df['close'].iloc[idx]
        open_val = df['open'].iloc[idx]
        high = df['high'].iloc[idx]
        low = df['low'].iloc[idx]
        atr = df['atr'].iloc[idx]
        ema20 = df['ema20'].iloc[idx]
        ema50 = df['ema50'].iloc[idx]
        ema100 = df['ema100'].iloc[idx]
        ema200 = df['ema200'].iloc[idx]
        is_high_volume = df['high_volume'].iloc[idx]
        bullish_trend = (ema20 > ema50) and (ema50 > ema100) and (ema100 > ema200)
        bearish_trend = (ema20 < ema50) and (ema50 < ema100) and (ema100 < ema200)
        long_pullback = (low <= ema20 * 1.002) and (low >= ema50 * 0.998) and (close > ema50)
        short_pullback = (high >= ema20 * 0.998) and (high <= ema50 * 1.002) and (close < ema50)
        has_bullish_fvg = df['low'].iloc[idx] > df['high'].iloc[idx-2]
        has_bearish_fvg = df['high'].iloc[idx] < df['low'].iloc[idx-2]
        long_signal = bullish_trend and (long_pullback or has_bullish_fvg) and is_high_volume and (close > open_val)
        short_signal = bearish_trend and (short_pullback or has_bearish_fvg) and is_high_volume and (close < open_val)
        if long_signal:
            sl_distance = float(atr * 2.0)
            return {
                "direction": "LONG", "entry": float(close),
                "stop_loss": round(close - sl_distance, 4),
                "take_profit": round(close + sl_distance, 4),
                "be_trigger": round(close + (sl_distance * 0.7), 4), "atr": float(atr)
            }
        elif short_signal:
            sl_distance = float(atr * 2.0)
            return {
                "direction": "SHORT", "entry": float(close),
                "stop_loss": round(close + sl_distance, 4),
                "take_profit": round(close - sl_distance, 4),
                "be_trigger": round(close - (sl_distance * 0.7), 4), "atr": float(atr)
            }
        return None
