# smc_fvg_main.py

import os
import time
import sys
import threading
import uvicorn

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
                f.write(
                    f"[System] System initialized at "
                    f"{time.strftime('%Y-%m-%d %H:%M:%S')} UTC\n"
                )

        except Exception as e:
            print(
                f"[Error] Failed to initialize log file: {e}",
                file=self.terminal
            )

    def write(self, message):
        self.terminal.write(message)
        self.terminal.flush()

        if message.strip():
            try:
                timestamp = time.strftime('%H:%M:%S')
                clean_msg = message.strip()

                if not clean_msg.startswith("["):
                    clean_msg = f"[System] {clean_msg}"

                with open(
                    self.filepath,
                    'a',
                    encoding='utf-8'
                ) as f:
                    f.write(
                        f"[{timestamp}] {clean_msg}\n"
                    )

            except Exception:
                pass

    def flush(self):
        self.terminal.flush()

    def isatty(self):
        return (
            hasattr(self.terminal, 'isatty')
            and self.terminal.isatty()
        )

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
    print(
        "[Thread] Candle Scanner Thread "
        f"({Config.SCAN_INTERVAL}s) initialized."
    )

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


def main():

    print("==================================================")
    print("   SMC FVG 1:1 INSTITUTIONAL TRADING BOT v11.0")
    print("==================================================")

    # Redirect stdout to file for Web UI Terminal Logs
    sys.stdout = DualLogger(
        "bot_logs.txt",
        sys.__stdout__
    )

    Config.validate()

    # Initialize core system
    strategy = SMC_FVG_Strategy()

    wallet = PaperWallet()

    notifier = TelegramNotifier(
        Config.TELEGRAM_BOT_TOKEN,
        Config.TELEGRAM_CHAT_ID
    )

    scanner = MarketScanner(
        Config,
        strategy,
        wallet,
        notifier
    )

    # Startup Telegram notification
    startup_msg = (
        "🤖 <b>SMC FVG Trading Bot v11.0 Successfully Initialized.</b>\n"
        f"Scanning top 50 crypto markets ({Config.MARKET_TYPE} mode).\n"
        f"💼 Initial Account Balance: ${wallet.balance:.2f}"
    )

    notifier.send_message(startup_msg)

    print(
        f"[System] Bot started. "
        f"Active balance: ${wallet.balance:.2f} "
        f"({Config.MARKET_TYPE} Mode)"
    )

    # ==========================================
    # Background system threads
    # ==========================================

    t_exit = threading.Thread(
        target=exit_monitor_loop,
        args=(scanner,),
        daemon=True
    )

    t_scan = threading.Thread(
        target=candle_scanner_loop,
        args=(scanner,),
        daemon=True
    )

    t_exit.start()
    t_scan.start()

    # ==========================================
    # Render / Web Server configuration
    # ==========================================

    # Dynamic import to avoid circular dependency
    from smc_fvg_api import app

    # Render provides the PORT environment variable.
    # Local development falls back to port 8000.
    port = int(
        os.environ.get("PORT", 8000)
    )

    print(
        f"[System] Starting Uvicorn server on "
        f"http://0.0.0.0:{port}"
    )

    try:

        uvicorn.run(
            app,
            host="0.0.0.0",
            port=port,
            log_level="info"
        )

    except KeyboardInterrupt:

        print(
            "\n[System] Shutdown initiated. "
            "Saving state..."
        )

        sys.exit(0)

    except Exception as e:

        print(
            f"[System] Uvicorn failed to start: {e}"
        )

        raise


if __name__ == "__main__":
    main()