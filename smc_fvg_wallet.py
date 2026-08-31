# smc_fvg_wallet.py
import time
import json
import os

class PaperWallet:
    STATE_FILE = "wallet_state.json"

    def __init__(self, initial_balance=1000.0):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.active_positions = {}
        self.trade_history = []
        self.load_state()

    def load_state(self):
        if os.path.exists(self.STATE_FILE):
            try:
                with open(self.STATE_FILE, "r") as f:
                    data = json.load(f)
                    self.balance = data.get("balance", self.initial_balance)
                    self.active_positions = data.get("active_positions", {})
                    self.trade_history = data.get("trade_history", [])
            except Exception as e:
                print(f"[Wallet] Error loading state: {e}")

    def save_state(self):
        try:
            with open(self.STATE_FILE, "w") as f:
                json.dump({
                    "balance": self.balance,
                    "active_positions": self.active_positions,
                    "trade_history": self.trade_history
                }, f, indent=4)
        except Exception as e:
            print(f"[Wallet] Error saving state: {e}")

    def execute_trade(self, symbol: str, signal: dict) -> bool:
        if symbol in self.active_positions:
            return False
        risk_amount = 10.0
        if self.balance < risk_amount:
            print(f"[Wallet] Insufficient balance (${self.balance:.2f}) to open trade risking ${risk_amount}")
            return False
            
        # Deduct risk allocation upfront (margin hold)
        self.balance -= risk_amount
        self.active_positions[symbol] = {
            "direction": signal["direction"],
            "entry": signal["entry"],
            "stop_loss": signal["stop_loss"],
            "take_profit": signal["take_profit"],
            "be_trigger": signal["be_trigger"],
            "risk": risk_amount,
            "break_even_activated": False,
            "entry_time": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        self.save_state()
        print(f"[Wallet] Opened {symbol} {signal['direction']} @ {signal['entry']}. Deducted $10.0 margin. Balance is now ${self.balance:.2f}")
        return True

    def update_positions(self, symbol: str, current_price: float) -> dict:
        if symbol not in self.active_positions:
            return None
        pos = self.active_positions[symbol]
        direction = pos["direction"]
        entry = pos["entry"]
        stop_loss = pos["stop_loss"]
        take_profit = pos["take_profit"]
        be_trigger = pos["be_trigger"]
        be_active = pos["break_even_activated"]
        risk = pos["risk"]
        closed = False
        exit_reason = ""
        exit_price = current_price
        pnl = 0.0

        if direction == "LONG":
            if not be_active and current_price >= be_trigger:
                pos["break_even_activated"] = True
                pos["stop_loss"] = entry
                self.save_state()
                return {"symbol": symbol, "direction": "LONG", "entry": entry, "exit": current_price, "exit_reason": "Break-Even Activated", "pnl": 0.0}
            if current_price >= take_profit:
                closed = True
                exit_reason = "Take Profit Hit"
                exit_price = take_profit
                pnl = risk
            elif current_price <= stop_loss:
                closed = True
                exit_reason = "Break-Even Hit" if be_active else "Stop Loss Hit"
                exit_price = stop_loss
                pnl = 0.0 if be_active else -risk
        elif direction == "SHORT":
            if not be_active and current_price <= be_trigger:
                pos["break_even_activated"] = True
                pos["stop_loss"] = entry
                self.save_state()
                return {"symbol": symbol, "direction": "SHORT", "entry": entry, "exit": current_price, "exit_reason": "Break-Even Activated", "pnl": 0.0}
            if current_price <= take_profit:
                closed = True
                exit_reason = "Take Profit Hit"
                exit_price = take_profit
                pnl = risk
            elif current_price >= stop_loss:
                closed = True
                exit_reason = "Break-Even Hit" if be_active else "Stop Loss Hit"
                exit_price = stop_loss
                pnl = 0.0 if be_active else -risk

        if closed:
            # Apply margin-hold return logic
            if exit_reason == "Take Profit Hit":
                self.balance += (risk + pnl)  # Return $10.0 margin + $10.0 profit = $20.0
            elif exit_reason == "Break-Even Hit":
                self.balance += risk          # Return $10.0 margin = $10.0
            elif exit_reason == "Stop Loss Hit":
                self.balance += 0.0           # Margin is completely lost ($10.0 is gone)
                
            trade_record = {
                "symbol": symbol,
                "direction": direction,
                "entry": entry,
                "exit": exit_price,
                "exit_reason": exit_reason,
                "pnl": pnl,
                "entry_time": pos["entry_time"],
                "exit_time": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            self.trade_history.append(trade_record)
            del self.active_positions[symbol]
            self.save_state()
            return trade_record
        return None
