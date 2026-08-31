# smc_fvg_scanner.py
import time
import requests
import json
import os
import pandas as pd
from typing import List, Dict

class MarketScanner:
    SCANNER_FILE = "scanner_state.json"

    def __init__(self, config, strategy, wallet, notifier):
        self.config = config
        self.strategy = strategy
        self.wallet = wallet
        self.notifier = notifier
        self.assets_state = {}
        self.load_scanner_state()

    def load_scanner_state(self):
        if os.path.exists(self.SCANNER_FILE):
            try:
                with open(self.SCANNER_FILE, 'r') as f:
                    data = json.load(f)
                    self.assets_state = data.get("assets", {})
            except Exception:
                self.assets_state = {}

    def save_scanner_state(self):
        try:
            with open(self.SCANNER_FILE, 'w') as f:
                json.dump({
                    "last_scan": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "assets": self.assets_state
                }, f, indent=4)
        except Exception as e:
            print(f"[Scanner] Error saving state: {e}")

    def get_candle_data(self, symbol: str, interval='1h', limit=250) -> pd.DataFrame:
        if self.config.MARKET_TYPE == "FUTURES":
            url = f"{self.config.BINANCE_FUTURES_URL}/fapi/v1/klines"
        else:
            url = f"{self.config.BINANCE_SPOT_URL}/api/v3/klines"
        params = {'symbol': symbol, 'interval': interval, 'limit': limit}
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code != 200: return None
            data = response.json()
            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_av', 'trades', 'tb_base_av', 'tb_quote_av', 'ignore'
            ])
            df['open'] = df['open'].astype(float)
            df['high'] = df['high'].astype(float)
            df['low'] = df['low'].astype(float)
            df['close'] = df['close'].astype(float)
            df['volume'] = df['volume'].astype(float)
            return df
        except Exception as e:
            print(f"[Scanner] Error fetching klines: {e}")
            return None

    def get_current_price(self, symbol: str) -> float:
        if self.config.MARKET_TYPE == "FUTURES":
            url = f"{self.config.BINANCE_FUTURES_URL}/fapi/v1/ticker/price"
        else:
            url = f"{self.config.BINANCE_SPOT_URL}/api/v3/ticker/price"
        params = {'symbol': symbol}
        try:
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200: return float(response.json()['price'])
        except Exception as e:
            print(f"[Scanner] Error getting current price: {e}")
        return 0.0

    def check_open_positions(self):
        active_symbols = list(self.wallet.active_positions.keys())
        if not active_symbols: return
        print(f"[Exits] Checking {len(active_symbols)} positions on {self.config.MARKET_TYPE}...")
        for symbol in active_symbols:
            current_price = self.get_current_price(symbol)
            if current_price <= 0: continue
            trade_record = self.wallet.update_positions(symbol, current_price)
            if trade_record:
                if trade_record.get("exit_reason") == "Break-Even Activated":
                    self.notifier.send_message(
                        f"🛡️ <b>RISK-FREE ACTIVATED: {symbol}</b>\n"
                        f"━━━━━━━━━━━━━━━━━━━━━\n"
                        f"Stop Loss moved to Entry: <b>{trade_record['entry']:.4f}</b>"
                    )
                else:
                    self.notifier.alert_exit(trade_record, self.wallet.balance)
                if symbol in self.assets_state:
                    self.assets_state[symbol]["status"] = "SCANNING"
                    self.save_scanner_state()

    def scan_new_signals(self):
        print(f"[Scanner] Scanning {len(self.config.SYMBOLS)} markets...")
        for symbol in self.config.SYMBOLS:
            if symbol in self.wallet.active_positions:
                self.assets_state[symbol] = {
                    "last_price": self.get_current_price(symbol),
                    "status": "POSITION_OPEN",
                    "trend": "STRONG_BULLISH" if self.wallet.active_positions[symbol]["direction"] == "LONG" else "STRONG_BEARISH"
                }
                continue
            df = self.get_candle_data(symbol)
            if df is None or len(df) < 50: continue
            close_series = df['close']
            ema20 = close_series.ewm(span=20, adjust=False).mean().iloc[-1]
            ema50 = close_series.ewm(span=50, adjust=False).mean().iloc[-1]
            ema100 = close_series.ewm(span=100, adjust=False).mean().iloc[-1]
            trend = "RANGING"
            if ema20 > ema50 > ema100: trend = "STRONG_BULLISH"
            elif ema20 < ema50 < ema100: trend = "STRONG_BEARISH"
            last_price = float(close_series.iloc[-1])
            self.assets_state[symbol] = { "last_price": last_price, "status": "SCANNING", "trend": trend }
            signal = self.strategy.analyze_signal(df)
            if signal:
                traded = self.wallet.execute_trade(symbol, signal)
                if traded:
                    self.assets_state[symbol]["status"] = "POSITION_OPEN"
                    self.notifier.alert_signal(symbol, signal, self.config.MARKET_TYPE)
            time.sleep(0.3)
        self.save_scanner_state()
