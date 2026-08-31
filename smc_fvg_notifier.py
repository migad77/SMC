# smc_fvg_notifier.py
import requests
import time
from datetime import datetime, timezone

class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"

    def send_message(self, text: str) -> bool:
        if self.bot_token == "YOUR_TELEGRAM_BOT_TOKEN" or not self.bot_token:
            print("[Notifier] Telegram Token not configured. Suppressing alert.")
            return False
        payload = {"chat_id": self.chat_id, "text": text, "parse_mode": "HTML"}
        try:
            response = requests.post(self.api_url, json=payload, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"[Notifier] Failed to send message: {e}")
            return False

    def get_timestamps(self):
        utc_now = datetime.now(timezone.utc)
        local_now = datetime.now()
        utc_str = utc_now.strftime('%H:%M:%S')
        local_str = local_now.strftime('%H:%M:%S')
        return utc_str, local_str

    def alert_signal(self, symbol: str, signal: dict, market_type: str = "FUTURES"):
        utc_time, local_time = self.get_timestamps()
        msg = (
            f"🪙 <b>ASSET:</b> {symbol} ({market_type})\n"
            f"📈 <b>DIRECTION:</b> {signal['direction']}\n"
            f"⏰ <b>TIME:</b> {utc_time} (UTC) / {local_time} (LOCAL)\n\n"
            f"💵 <b>ENTRY:</b> {signal['entry']:.4f}\n"
            f"🛡 <b>STOP LOSS:</b> {signal['stop_loss']:.4f}\n\n"
            f"🎯 <b>TARGET LADDER:</b>\n"
            f"🔹 <b>TP1 (100% EXIT):</b> {signal['take_profit']:.4f}\n"
            f"🔹 <b>BE TRIGGER (70%):</b> {signal['be_trigger']:.4f}\n\n"
            f"<i>*Upgraded SMC FVG 1:1 Institutional Engine v11.0</i>"
        )
        self.send_message(msg)

    def alert_exit(self, trade_record: dict, wallet_balance: float):
        emoji = "🎯" if trade_record["exit_reason"] == "Take Profit Hit" else "🛡" if "Break-Even" in trade_record["exit_reason"] else "🚨"
        pnl_emoji = "🟢" if trade_record["pnl"] > 0 else "⚪" if trade_record["pnl"] == 0 else "🔴"
        pnl_text = f"+${trade_record['pnl']:.2f}" if trade_record["pnl"] >= 0 else f"-${abs(trade_record['pnl']):.2f}"
        msg = (
            f"{emoji} <b>POSITION CLOSED: {trade_record['symbol']}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"📈 <b>Direction:</b> {trade_record['direction']}\n"
            f"🚪 <b>Exit Reason:</b> {trade_record['exit_reason']}\n"
            f"💵 <b>Entry Price:</b> {trade_record['entry']:.4f}\n"
            f"🚪 <b>Exit Price:</b> {trade_record['exit']:.4f}\n\n"
            f"📊 <b>PnL Outcome:</b> {pnl_emoji} <b>{pnl_text}</b>\n"
            f"💼 <b>Wallet Balance:</b> ${wallet_balance:.2f}\n"
            f"⏰ <b>Closed At:</b> {trade_record.get('exit_time', time.strftime('%Y-%m-%d %H:%M:%S'))} UTC\n"
            f"━━━━━━━━━━━━━━━━━━━━━"
        )
        self.send_message(msg)
