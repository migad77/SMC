# smc_fvg_main.py
import time
import sys
import threading
import uvicorn
import webbrowser
from smc_fvg_config import Config
from smc_fvg_strategy import SMC_FVG_Strategy
from smc_fvg_wallet import PaperWallet
from smc_fvg_notifier import TelegramNotifier
from smc_fvg_scanner import MarketScanner

class DualLogger:
    def __init__(self, filepath, terminal):
        self.filepath = filepath
        self.terminal = terminal
        try:
            # Create or clear log file at startup
            with open(self.filepath, 'w', encoding='utf-8') as f:
                f.write(f"[System] System initialized at {time.strftime('%Y-%m-%d %H:%M:%S')} UTC\n")
        except Exception as e:
            print(f"[Error] Failed to initialize log file: {e}", file=self.terminal)

    def write(self, message):
        self.terminal.write(message)
        self.terminal.flush()
        
        if message.strip():
            try:
                timestamp = time.strftime('%H:%M:%S')
                clean_msg = message.strip()
                if not clean_msg.startswith("["):
                    clean_msg = f"[System] {clean_msg}"
                with open(self.filepath, 'a', encoding='utf-8') as f:
                    f.write(f"[{timestamp}] {clean_msg}\n")
            except Exception:
                pass

    def flush(self):
        self.terminal.flush()

    def isatty(self):
        return hasattr(self.terminal, 'isatty') and self.terminal.isatty()

    def __getattr__(self, name):
        return getattr(self.terminal, name)

def exit_monitor_loop(scanner):
    print("[Thread] Exit Monitor Thread (3s) initialized.")
    while True:
        try:
            scanner.check_open_positions()
        except Exception as e:
            print(f"[Exit Monitor Error] {e}")
        time.sleep(3)

def candle_scanner_loop(scanner):
    print("[Thread] Candle Scanner Thread (15m) initialized.")
    try:
        scanner.scan_new_signals()
    except Exception as e:
        print(f"[Scanner Error] {e}")
        
    while True:
        time.sleep(Config.SCAN_INTERVAL)
        try:
            scanner.scan_new_signals()
        except Exception as e:
            print(f"[Scanner Error] {e}")

def auto_launch_browser():
    time.sleep(2.5)
    print("[System] Launching management dashboard in default browser...")
    try:
        webbrowser.open("http://127.0.0.1:8000")
    except Exception as e:
        print(f"[System] Failed to auto-launch browser: {e}")

def main():
    print("==================================================")
    print("   SMC FVG 1:1 INSTITUTIONAL TRADING BOT v11.0")
    print("==================================================")
    
    # 1. Redirect standard stdout to file for Web UI Terminal Logs tab
    sys.stdout = DualLogger("bot_logs.txt", sys.__stdout__)
    
    Config.validate()
    
    strategy = SMC_FVG_Strategy()
    wallet = PaperWallet()
    notifier = TelegramNotifier(Config.TELEGRAM_BOT_TOKEN, Config.TELEGRAM_CHAT_ID)
    scanner = MarketScanner(Config, strategy, wallet, notifier)
    
    # Startup Telegram
    startup_msg = (
        "🤖 <b>SMC FVG Trading Bot v11.0 Successfully Initialized.</b>\n"
        f"Scanning top 50 crypto markets ({Config.MARKET_TYPE} mode).\n"
        f"💼 Initial Account Balance: ${wallet.balance:.2f}"
    )
    notifier.send_message(startup_msg)
    print(f"[System] Bot started. Active balance: ${wallet.balance:.2f} ({Config.MARKET_TYPE} Mode)")
    
    # Background loops
    t_exit = threading.Thread(target=exit_monitor_loop, args=(scanner,), daemon=True)
    t_scan = threading.Thread(target=candle_scanner_loop, args=(scanner,), daemon=True)
    t_browser = threading.Thread(target=auto_launch_browser, daemon=True)
    
    t_exit.start()
    t_scan.start()
    t_browser.start()
    
    print("[System] Launching Web Server on http://127.0.0.1:8000")
    # Dynamic import to avoid circular dependency
    from smc_fvg_api import app
    try:
        uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
    except KeyboardInterrupt:
        print("\n[System] Shutdown initiated. Saving state...")
        sys.exit(0)

if __name__ == "__main__":
    main()
