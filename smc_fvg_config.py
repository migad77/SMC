# smc_fvg_config.py
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")
    INITIAL_BALANCE = float(os.getenv("INITIAL_BALANCE", 1000.0))
    RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", 10.0))
    MARKET_TYPE = os.getenv("MARKET_TYPE", "FUTURES")
    BINANCE_SPOT_URL = "https://api.binance.com"
    BINANCE_FUTURES_URL = "https://fapi.binance.com"
    SCAN_INTERVAL = int(os.getenv("SCAN_INTERVAL", 900))
    SYMBOLS = [
        'BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT', 
        'ADAUSDT', 'DOGEUSDT', 'AVAXUSDT', 'DOTUSDT', 'LINKUSDT',
        'TONUSDT', 'SHIBUSDT', 'LTCUSDT', 'NEARUSDT', 'UNIUSDT',
        'PEPEUSDT', 'APTUSDT', 'ICPUSDT', 'ETCUSDT', 'FILUSDT',
        'SUIUSDT', 'OPUSDT', 'HBARUSDT', 'RNDRUSDT', 'VETUSDT',
        'MKRUSDT', 'LDOUSDT', 'ARBUSDT', 'FTMUSDT', 'IMXUSDT',
        'INJUSDT', 'TIAUSDT', 'JUPUSDT', 'SEIUSDT', 'RUNEUSDT',
        'PYTHUSDT', 'FETUSDT', 'STXUSDT', 'AAVEUSDT', 'WIFUSDT',
        'GRTUSDT', 'THETAUSDT', 'FLOKIUSDT', 'BONKUSDT',
        'GALAUSDT', 'DYDXUSDT', 'EGLDUSDT', 'SANDUSDT'
    ]
    SYMBOLS = list(dict.fromkeys(SYMBOLS))

    @classmethod
    def validate(cls):
        if not cls.TELEGRAM_BOT_TOKEN or cls.TELEGRAM_BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
            print("[Warning] TELEGRAM_BOT_TOKEN is not set properly in .env")
        if not cls.TELEGRAM_CHAT_ID or cls.TELEGRAM_CHAT_ID == "YOUR_TELEGRAM_CHAT_ID":
            print("[Warning] TELEGRAM_CHAT_ID is not set properly in .env")
