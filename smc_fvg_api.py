# smc_fvg_api.py
import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(
    title="SMC FVG Trading Bot API",
    description="REST API for the Institutional SMC FVG 1:1 Trading Bot and Paper Wallet",
    version="11.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATE_FILE = "wallet_state.json"
SCANNER_FILE = "scanner_state.json"
LOG_FILE = "bot_logs.txt"
ENV_FILE = ".env"

class SettingsUpdate(BaseModel):
    risk_per_trade: float
    initial_balance: float

def read_json_safe(filepath, default_val):
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return default_val
    return default_val

@app.get("/api/health")
def health_check():
    return {"status": "running", "timestamp": os.path.getmtime(STATE_FILE) if os.path.exists(STATE_FILE) else None}

@app.get("/api/wallet")
def get_wallet():
    default_state = {"balance": 1000.0, "initial_balance": 1000.0, "active_positions": {}, "trade_history": []}
    state = read_json_safe(STATE_FILE, default_state)
    
    balance = state.get("balance", 1000.0)
    initial_balance = state.get("initial_balance", 1000.0)
    active_positions = state.get("active_positions", {})
    trade_history = state.get("trade_history", [])
    
    total_trades = len(trade_history)
    wins = sum(1 for t in trade_history if t.get("pnl", 0.0) > 0.0)
    losses = sum(1 for t in trade_history if t.get("pnl", 0.0) < 0.0)
    break_evens = sum(1 for t in trade_history if t.get("pnl", 0.0) == 0.0)
    
    direct_win_rate = (wins / (wins + losses) * 100.0) if (wins + losses) > 0 else 0.0
    net_pnl = sum(t.get("pnl", 0.0) for t in trade_history)
    
    # Calculate consecutive losses streak
    consecutive_losses = 0
    for t in reversed(trade_history):
        pnl_val = t.get("pnl", 0.0)
        if pnl_val < 0.0:
            consecutive_losses += 1
        elif pnl_val > 0.0:
            break
        else: # Break-even counts as resetting the loss streak
            break
            
    consecutive_losses_alert = (consecutive_losses >= 4)
    
    return {
        "balance": balance,
        "initial_balance": initial_balance,
        "net_pnl_usd": net_pnl,
        "net_pnl_percent": (net_pnl / initial_balance) * 100 if initial_balance > 0 else 0.0,
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "break_evens": break_evens,
        "direct_win_rate": round(direct_win_rate, 2),
        "active_positions_count": len(active_positions),
        "active_positions": active_positions,
        "trade_history": trade_history[-100:],
        "consecutive_losses_alert": consecutive_losses_alert
    }

@app.get("/api/scanner")
def get_scanner_state():
    default_scanner = {"last_scan": "Never", "market_type": "FUTURES", "assets": {}}
    state = read_json_safe(SCANNER_FILE, default_scanner)
    state["market_type"] = os.getenv("MARKET_TYPE", "FUTURES")
    return state

@app.get("/api/logs")
def get_live_logs():
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            return {"logs": "".join(lines[-100:])}
        except Exception as e:
            return {"logs": f"[Error] Failed to read live log stream: {e}"}
    return {"logs": "[System] Terminal initialized. Awaiting logs..."}

@app.get("/api/settings")
def get_settings():
    risk = 10.0
    init_bal = 1000.0
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, 'r') as f:
            for line in f:
                if "=" in line:
                    key, val = line.strip().split("=", 1)
                    if key == "RISK_PER_TRADE":
                        try: risk = float(val)
                        except ValueError: pass
                    elif key == "INITIAL_BALANCE":
                        try: init_bal = float(val)
                        except ValueError: pass
    return {
        "initial_balance": init_bal,
        "risk_per_trade": risk,
        "security_shield": "ACTIVE"
    }

@app.post("/api/settings")
def save_settings(settings: SettingsUpdate):
    telegram_bot_token = ""
    telegram_chat_id = ""
    market_type = "FUTURES"
    
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, 'r') as f:
            for line in f:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    if k == "TELEGRAM_BOT_TOKEN": telegram_bot_token = v
                    elif k == "TELEGRAM_CHAT_ID": telegram_chat_id = v
                    elif k == "MARKET_TYPE": market_type = v

    with open(ENV_FILE, 'w') as f:
        f.write(f"TELEGRAM_BOT_TOKEN={telegram_bot_token}\n")
        f.write(f"TELEGRAM_CHAT_ID={telegram_chat_id}\n")
        f.write(f"INITIAL_BALANCE={settings.initial_balance}\n")
        f.write(f"RISK_PER_TRADE={settings.risk_per_trade}\n")
        f.write(f"MARKET_TYPE={market_type}\n")
        
    return {"status": "success", "message": "Settings updated safely."}

@app.get("/", response_class=HTMLResponse)
def get_dashboard():
    html_content = """<!DOCTYPE html>
<html lang="fa" dir="ltr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SMC FVG 1:1 Live System Dashboard</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <!-- TradingView Widget Script -->
    <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
    <!-- Google Fonts for digital feel -->
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;700&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <script>
        tailwind.config = {
            theme: {
                extend: {
                    fontFamily: {
                        sans: ['Plus Jakarta Sans', 'sans-serif'],
                        mono: ['JetBrains Mono', 'monospace'],
                    }
                }
            }
        }
    </script>

    <style>
        /* Shifting Liquid Gradient Background */
        body {
            background: linear-gradient(-45deg, #090d16, #0f1626, #140b24, #081120);
            background-size: 400% 400%;
            animation: gradientBG 20s ease infinite;
            font-family: 'Plus Jakarta Sans', sans-serif;
            overflow-x: hidden;
        }

        @keyframes gradientBG {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }

        /* iOS 26 style Liquid Glassmorphism */
        .liquid-glass {
            background: rgba(15, 23, 42, 0.45);
            backdrop-filter: blur(25px) saturate(190%);
            -webkit-backdrop-filter: blur(25px) saturate(190%);
            border: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.05), 0 10px 30px -10px rgba(0, 0, 0, 0.5);
            transition: border-color 0.3s ease, box-shadow 0.3s ease, transform 0.2s ease;
        }

        .liquid-glass:hover {
            border-color: rgba(0, 217, 255, 0.25);
            box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.08), 0 15px 35px -5px rgba(0, 217, 255, 0.08);
        }

        /* Custom Scrollbars */
        ::-webkit-scrollbar {
            width: 6px;
            height: 6px;
        }
        ::-webkit-scrollbar-track {
            background: rgba(15, 23, 42, 0.2);
        }
        ::-webkit-scrollbar-thumb {
            background: rgba(0, 217, 255, 0.3);
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: rgba(0, 217, 255, 0.6);
        }

        /* Animated pulsing dot */
        .pulse-cyan {
            box-shadow: 0 0 0 0 rgba(0, 217, 255, 0.7);
            animation: pulse-c 2s infinite;
        }
        @keyframes pulse-c {
            0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(0, 217, 255, 0.7); }
            70% { transform: scale(1); box-shadow: 0 0 0 8px rgba(0, 217, 255, 0); }
            100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(0, 217, 255, 0); }
        }

        .pulse-red {
            animation: pulse-r 1.5s infinite;
        }
        @keyframes pulse-r {
            0% { border-color: rgba(239, 68, 68, 0.2); }
            50% { border-color: rgba(239, 68, 68, 0.6); box-shadow: 0 0 15px rgba(239, 68, 68, 0.2); }
            100% { border-color: rgba(239, 68, 68, 0.2); }
        }
    </style>
</head>
<body class=\"text-slate-100 min-h-screen\">

    <!-- Synthesis App Sound System -->
    <script>
        // Web Audio API Synthesizer
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        let audioCtx = null;

        function initAudio() {
            try {
                if (!audioCtx) {
                    audioCtx = new AudioContextClass();
                }
            } catch (e) {
                console.error("Audio Context Init Failed:", e);
            }
        }

        function playSynthSound(type) {
            try {
                initAudio();
                if (!audioCtx) return;

                const now = audioCtx.currentTime;

                if (type === 'entry') {
                    // Ascending C-Major scale crystal chord
                    const notes = [261.63, 329.63, 392.00, 523.25]; // C4, E4, G4, C5
                    notes.forEach((freq, idx) => {
                        const osc = audioCtx.createOscillator();
                        const gain = audioCtx.createGain();
                        osc.type = 'triangle';
                        osc.frequency.setValueAtTime(freq, now + idx * 0.1);
                        
                        gain.gain.setValueAtTime(0.12, now + idx * 0.1);
                        gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.1 + 0.6);
                        
                        osc.connect(gain);
                        gain.connect(audioCtx.destination);
                        
                        osc.start(now + idx * 0.1);
                        osc.stop(now + idx * 0.1 + 0.6);
                    });
                } else if (type === 'tp') {
                    // Twin glass bell rings
                    const freqs = [880.00, 1320.00]; // A5, E6
                    freqs.forEach((freq, idx) => {
                        const osc = audioCtx.createOscillator();
                        const gain = audioCtx.createGain();
                        osc.type = 'sine';
                        osc.frequency.setValueAtTime(freq, now + idx * 0.08);
                        
                        gain.gain.setValueAtTime(0.15, now + idx * 0.08);
                        gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.08 + 0.8);
                        
                        osc.connect(gain);
                        gain.connect(audioCtx.destination);
                        
                        osc.start(now + idx * 0.08);
                        osc.stop(now + idx * 0.08 + 0.8);
                    });
                } else if (type === 'be') {
                    // Sci-Fi space sweep radar sweep
                    const osc = audioCtx.createOscillator();
                    const gain = audioCtx.createGain();
                    osc.type = 'sine';
                    osc.frequency.setValueAtTime(600, now);
                    osc.frequency.exponentialRampToValueAtTime(1200, now + 0.3);
                    
                    gain.gain.setValueAtTime(0.1, now);
                    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
                    
                    osc.connect(gain);
                    gain.connect(audioCtx.destination);
                    osc.start(now);
                    osc.stop(now + 0.35);
                } else if (type === 'sl') {
                    // Low harmonic warning sweep
                    const osc = audioCtx.createOscillator();
                    const gain = audioCtx.createGain();
                    osc.type = 'sawtooth';
                    osc.frequency.setValueAtTime(180, now);
                    osc.frequency.linearRampToValueAtTime(110, now + 0.5);
                    
                    const filter = audioCtx.createBiquadFilter();
                    filter.type = 'lowpass';
                    filter.frequency.setValueAtTime(300, now);
                    
                    gain.gain.setValueAtTime(0.08, now);
                    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.5);
                    
                    osc.connect(filter);
                    filter.connect(gain);
                    gain.connect(audioCtx.destination);
                    osc.start(now);
                    osc.stop(now + 0.5);
                }
            } catch (err) {
                console.error("playSynthSound failed:", err);
            }
        }
    </script>

    <!-- Top Navigation Bar -->
    <header class=\"border-b border-white/5 bg-slate-950/40 backdrop-blur-xl sticky top-0 z-50 px-6 py-4 flex items-center justify-between\">
        <div class=\"flex items-center gap-3\">
            <div class=\"h-10 w-10 rounded-xl bg-gradient-to-tr from-[#00d9ff] to-[#10b981] flex items-center justify-center shadow-lg shadow-[#00d9ff]/20\">
                <svg class=\"h-6 w-6 text-[#090d16] stroke-[2.5]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75z\"/></svg>
            </div>
            <div>
                <h1 class=\"text-lg font-bold tracking-tight bg-gradient-to-r from-white via-slate-200 to-[#00d9ff] bg-clip-text text-transparent\">
                    SMC FVG Trading System
                </h1>
                <p class=\"text-[10px] text-slate-500 font-mono tracking-wider\">INSTITUTIONAL QUANT ENGINE v11.0</p>
            </div>
        </div>

        <div class=\"flex items-center gap-3\">
            <div class=\"flex items-center gap-1.5 bg-slate-900/60 px-3 py-1.5 rounded-xl border border-white/5 text-xs\">
                <span class=\"h-2 w-2 rounded-full bg-[#00d9ff] pulse-cyan\"></span>
                <span class=\"font-mono text-slate-400\" id=\"header-market-type\">FUTURES MODE</span>
            </div>
            <div class=\"flex items-center gap-1.5 bg-slate-900/60 px-3 py-1.5 rounded-xl border border-white/5 text-xs text-slate-400 font-mono\">
                Uptime: <b class=\"text-white\" id=\"uptime-state\">Checking...</b>
            </div>
        </div>
    </header>

    <div class=\"flex min-h-[calc(100vh-73px)]\">
        <!-- Collapsible Elegant Sidebar -->
        <aside id=\"sidebar\" class=\"bg-slate-950/40 border-r border-white/5 flex flex-col justify-between transition-all duration-350 ease-out p-4 relative\" style=\"width: 240px;\">
            <div class=\"space-y-2\">
                <button onclick=\"switchTab('overview')\" id=\"tab-overview\" class=\"flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition bg-[#00d9ff]/10 text-[#00d9ff] border border-[#00d9ff]/20\">
                    <svg class=\"h-5 w-5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M11 3.055A9.003 9.003 0 1020.945 13H11V3.055z\"/><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z\"/></svg>
                    <span class=\"sidebar-text\">Overview</span>
                </button>
                <button onclick=\"switchTab('scanner')\" id=\"tab-scanner\" class=\"flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition text-slate-400 hover:bg-white/5 hover:text-white\">
                    <svg class=\"h-5 w-5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z\"/></svg>
                    <span class=\"sidebar-text\">Market Scanner</span>
                </button>
                <button onclick=\"switchTab('history')\" id=\"tab-history\" class=\"flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition text-slate-400 hover:bg-white/5 hover:text-white\">
                    <svg class=\"h-5 w-5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z\"/></svg>
                    <span class=\"sidebar-text\">Trade History</span>
                </button>
                <button onclick=\"switchTab('terminal')\" id=\"tab-terminal\" class=\"flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition text-slate-400 hover:bg-white/5 hover:text-white\">
                    <svg class=\"h-5 w-5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2.5\" d=\"M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z\"/></svg>
                    <span class=\"sidebar-text\">Terminal Logs</span>
                </button>
                <button onclick=\"switchTab('settings')\" id=\"tab-settings\" class=\"flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition text-slate-400 hover:bg-white/5 hover:text-white\">
                    <svg class=\"h-5 w-5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4\"/></svg>
                    <span class=\"sidebar-text\">Settings</span>
                </button>
            </div>

            <!-- Toggle Button on border edge -->
            <button onclick=\"toggleSidebar()\" class=\"absolute -right-3 top-1/2 -translate-y-1/2 h-6 w-6 rounded-full bg-slate-900 border border-white/10 flex items-center justify-center hover:bg-slate-800 shadow-md text-slate-400 hover:text-white transition cursor-pointer z-50\">
                <svg id=\"sidebar-toggle-icon\" class=\"h-4 w-4\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2.5\" d=\"M15 19l-7-7 7-7\"/></svg>
            </button>
        </aside>

        <!-- Main Workspace -->
        <main class=\"flex-1 p-6 overflow-y-auto\">
            
            <!-- Consecutive Losses Warning Banner (Pulsing Red) -->
            <div id=\"drawdown-warning\" class=\"mb-6 rounded-xl border border-red-500/30 bg-red-950/25 p-4 flex items-center gap-3 pulse-red hidden\">
                <div class=\"h-10 w-10 rounded-lg bg-red-500/20 flex items-center justify-center text-red-500 shrink-0\">
                    <svg class=\"h-6 w-6\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z\"/></svg>
                </div>
                <div>
                    <h4 class=\"text-sm font-bold text-red-400\">🚨 RISK WARNING: 4 CONSECUTIVE LOSSES DETECTED!</h4>
                    <p class=\"text-xs text-red-300/80 leading-relaxed\">The bot has closed 4 consecutive trades with losses in this session. Market conditions may be unstable. Trading remains active, please monitor closely.</p>
                </div>
            </div>

            <!-- Tab: Overview -->
            <section id=\"content-overview\" class=\"space-y-6\">
                <!-- KPI metrics cards -->
                <div class=\"grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6\">
                    <div class=\"liquid-glass rounded-2xl p-5 flex items-center justify-between\">
                        <div>
                            <span class=\"text-xs text-slate-400\">Account Balance</span>
                            <h3 class=\"text-2xl font-bold font-mono text-white mt-1\" id=\"kpi-balance\">$1000.00</h3>
                            <span class=\"text-[10px] text-slate-500\" id=\"kpi-initial-bal\">Initial: $1000.00</span>
                        </div>
                        <div class=\"h-11 w-11 rounded-xl bg-[#00d9ff]/10 flex items-center justify-center\">
                            <svg class=\"h-6 w-6 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z\"/></svg>
                        </div>
                    </div>

                    <div class=\"liquid-glass rounded-2xl p-5 flex items-center justify-between\">
                        <div>
                            <span class=\"text-xs text-slate-400\">Net ROI PnL</span>
                            <h3 class=\"text-2xl font-bold font-mono mt-1\" id=\"kpi-pnl\">$0.00</h3>
                            <span class=\"text-[10px]\" id=\"kpi-pnl-percent\">0.00%</span>
                        </div>
                        <div class=\"h-11 w-11 rounded-xl flex items-center justify-center\" id=\"kpi-pnl-icon-container\">
                            <svg class=\"h-6 w-6\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M13 7h8m0 0v8m0-8l-8 8-4-4-6 6\"/></svg>
                        </div>
                    </div>

                    <div class=\"liquid-glass rounded-2xl p-5 flex items-center justify-between\">
                        <div>
                            <span class=\"text-xs text-slate-400\">Direct Win Rate</span>
                            <h3 class=\"text-2xl font-bold font-mono text-[#00d9ff] mt-1\" id=\"kpi-winrate\">0.0%</h3>
                            <span class=\"text-[10px] text-slate-500\" id=\"kpi-winloss-ratio\">Wins: 0 | Losses: 0</span>
                        </div>
                        <div class=\"h-11 w-11 rounded-xl bg-[#00d9ff]/10 flex items-center justify-center\">
                            <svg class=\"h-6 w-6 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M11 3.055A9.003 9.003 0 1020.945 13H11V3.055z\"/></svg>
                        </div>
                    </div>

                    <div class=\"liquid-glass rounded-2xl p-5 flex items-center justify-between\">
                        <div>
                            <span class=\"text-xs text-slate-400\">Activity Matrix</span>\n                            <h3 class=\"text-2xl font-bold font-mono text-white mt-1\" id=\"kpi-total-trades\">0 Trades</h3>
                            <span class=\"text-[10px] text-slate-500\" id=\"kpi-be\">Scratches (BE): 0</span>
                        </div>
                        <div class=\"h-11 w-11 rounded-xl bg-white/5 flex items-center justify-center\">
                            <svg class=\"h-6 w-6 text-slate-400\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M13 10V3L4 14h7v7l9-11h-7z\"/></svg>
                        </div>
                    </div>
                </div>

                <!-- Chart & Ratio Panel -->
                <div class=\"grid grid-cols-1 lg:grid-cols-3 gap-6\">
                    <div class=\"liquid-glass rounded-2xl p-5 lg:col-span-2\">
                        <h3 class=\"text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2\">
                            <svg class=\"h-4 w-4 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M2.25 18L9 11.25l4.306 4.307L21.75 6.75\"/></svg>
                            Live Performance Equity Tracker
                        </h3>
                        <div class=\"h-60 relative\">
                            <canvas id=\"equityChart\"></canvas>
                        </div>
                    </div>

                    <div class=\"liquid-glass rounded-2xl p-5 flex flex-col justify-between\">
                        <div>
                            <h3 class=\"text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2\">
                                <svg class=\"h-4 w-4 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M10.5 6a7.5 7.5 0 107.5 7.5h-7.5V6z\"/></svg>
                                Outcome Ratio Breakdown
                            </h3>
                            <div class=\"h-40 relative flex items-center justify-center\">
                                <canvas id=\"ratioChart\"></canvas>
                            </div>
                        </div>
                        <div class=\"space-y-1.5 text-xs border-t border-white/5 pt-3 mt-3\">
                            <div class=\"flex justify-between text-[#10b981] font-mono\">
                                <span>Take Profits (TP)</span>
                                <span id=\"donut-wins\">0</span>
                            </div>
                            <div class=\"flex justify-between text-[#f43f5e] font-mono\">
                                <span>Stop Losses (SL)</span>\n                                <span id=\"donut-losses\">0</span>
                            </div>
                            <div class=\"flex justify-between text-[#00d9ff] font-mono\">
                                <span>Break-Evens (BE)</span>
                                <span id=\"donut-be\">0</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Active Positions -->
                <div class=\"liquid-glass rounded-2xl overflow-hidden\">
                    <div class=\"px-5 py-4 border-b border-white/5 bg-slate-950/20 flex items-center justify-between\">
                        <h3 class=\"text-sm font-semibold text-white\">Active Positions (<span id=\"active-count\">0</span>)</h3>
                        <span class=\"px-2 py-0.5 text-[9px] font-mono font-bold bg-[#00d9ff]/15 text-[#00d9ff] rounded-md border border-[#00d9ff]/20\">REAL-TIME MONITOR</span>
                    </div>
                    <div class=\"overflow-x-auto\">
                        <table class=\"w-full text-left border-collapse text-xs font-mono\">
                            <thead>
                                <tr class=\"bg-slate-950/40 text-slate-400 uppercase tracking-wider text-[9px] border-b border-white/5\">
                                    <th class=\"py-3 px-4\">Asset</th>
                                    <th class=\"py-3 px-4\">Direction</th>
                                    <th class=\"py-3 px-4\">Entry Price</th>
                                    <th class=\"py-3 px-4\">Stop Loss</th>\n                                    <th class=\"py-3 px-4\">Take Profit</th>\n                                    <th class=\"py-3 px-4\">BE Trigger</th>\n                                    <th class=\"py-3 px-4\">Protection</th>\n                                    <th class=\"py-3 px-4\">Margin Locked</th>\n                                </tr>\n                            </thead>\n                            <tbody id=\"active-positions-table\" class=\"divide-y divide-white/5 text-slate-300\">\n                                <!-- Dynamic rows -->\n                            </tbody>\n                        </table>\n                        <div id=\"no-active-pos-msg\" class=\"p-8 text-center text-slate-500 font-sans\">\n                            <svg class=\"h-10 w-10 text-slate-800 mx-auto mb-2\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z\"/></svg>\n                            <p class=\"text-xs\">No active positions open. The engine is monitoring the markets.</p>\n                        </div>\n                    </div>\n                </div>\n            </section>\n\n            <!-- Tab: Market Scanner -->\n            <section id=\"content-scanner\" class=\"hidden space-y-6\">\n                \n                <!-- Dynamic TradingView Widget Box -->\n                <div id=\"tv-chart-container-box\" class=\"liquid-glass rounded-2xl p-5 border border-[#00d9ff]/20 shadow-lg shadow-[#00d9ff]/5 hidden\">\n                    <div class=\"flex items-center justify-between mb-4 border-b border-white/5 pb-3\">\n                        <div class=\"flex items-center gap-2\">\n                            <svg class=\"h-5 w-5 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M7 12l3-3 3 3 4-4M8 21h8a2 2 0 002-2V5a2 2 0 00-2-2H8a2 2 0 00-2 2v14a2 2 0 002 2z\"/></svg>\n                            <h4 class=\"text-sm font-bold text-white uppercase tracking-wider\">TradingView Live Feed: <span id=\"tv-selected-symbol-title\" class=\"text-[#00d9ff] font-extrabold\"></span></h4>\n                        </div>\n                        <button onclick=\"closeTradingView()\" class=\"px-3 py-1.5 rounded-lg bg-rose-500/10 text-rose-400 border border-rose-500/20 hover:bg-rose-500/20 text-xs font-bold uppercase transition\">\n                            Close Chart\n                        </button>\n                    </div>\n                    <div class=\"w-full rounded-xl overflow-hidden border border-white/5 bg-[#090d16]\" style=\"height: 450px;\">\n                        <div id=\"tv_chart_container\" class=\"h-full w-full\"></div>\n                    </div>\n                </div>\n\n                <div class=\"liquid-glass rounded-2xl p-5\">\n                    <div class=\"flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6\">\n                        <div>\n                            <h3 class=\"text-base font-bold text-white\">Top 50 Cryptocurrency Markets</h3>\n                            <p class=\"text-xs text-slate-400 mt-1 font-mono\">Binance Futures Live Trend and FVG Matrix (Click on cards to load Interactive TradingView Chart)</p>\n                        </div>\n                        <div class=\"flex flex-col sm:flex-row items-center gap-3\">\n                            <!-- Live Search Input -->\n                            <div class=\"flex items-center gap-2 bg-slate-950/40 border border-white/5 px-3 py-1.5 rounded-xl text-xs w-48 sm:w-64\">\n                                <svg class=\"h-3.5 w-3.5 text-slate-500\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z\"/></svg>\n                                <input id=\"scanner-search-input\" oninput=\"filterScanner()\" type=\"text\" placeholder=\"Filter asset (e.g. BTC, SOL)...\" class=\"bg-transparent border-none text-white outline-none w-full\" />\n                            </div>\n                            <div class=\"bg-slate-950/40 border border-white/5 px-3 py-2 rounded-xl text-[10px] font-mono text-slate-400 flex items-center gap-2\">\n                                <svg class=\"h-3.5 w-3.5 text-[#00d9ff] animate-spin\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182m0-4.991v4.99\"/></svg>\n                                <span>Last scan: <b class=\"text-white\" id=\"scanner-last-scan\">Never</b></span>\n                            </div>\n                        </div>\n                    </div>\n\n                    <div id=\"scanner-grid\" class=\"grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4\">\n                        <!-- Dynamic grid -->\n                    </div>\n                </div>\n            </section>\n\n            <!-- Tab: History -->\n            <section id=\"content-history\" class=\"hidden space-y-6\">\n                <div class=\"liquid-glass rounded-2xl overflow-hidden\">\n                    <div class=\"px-5 py-4 border-b border-white/5 bg-slate-950/20 flex items-center justify-between\">\n                        <h3 class=\"text-sm font-semibold text-white\">Closed Executions Ledger</h3>\n                        <button onclick=\"exportTradeHistoryToCSV()\" id=\"export-history-btn\" class=\"flex items-center gap-1.5 px-3 py-1.5 bg-[#00d9ff]/10 hover:bg-[#00d9ff]/20 text-[#00d9ff] border border-[#00d9ff]/20 rounded-lg text-xs font-bold uppercase transition hidden\">\n                            <svg class=\"h-3.5 w-3.5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4\"/></svg>\n                            Export Trade ledger\n                        </button>\n                    </div>\n                    <div class=\"overflow-x-auto\">\n                        <table class=\"w-full text-left border-collapse text-xs font-mono\">\n                            <thead>\n                                <tr class=\"bg-slate-950/40 text-slate-400 uppercase tracking-wider text-[9px] border-b border-white/5\">\n                                    <th class=\"py-3 px-4\">Asset</th>\n                                    <th class=\"py-3 px-4\">Direction</th>\n                                    <th class=\"py-3 px-4\">Entry Price</th>\n                                    <th class=\"py-3 px-4\">Exit Price</th>\n                                    <th class=\"py-3 px-4\">Exit Reason</th>\n                                    <th class=\"py-3 px-4\">Profit/Loss</th>\n                                    <th class=\"py-3 px-4\">Close Timestamp</th>\n                                </tr>\n                            </thead>\n                            <tbody id=\"trade-history-table\" class=\"divide-y divide-white/5 text-slate-300\">\n                                <!-- Dynamic history rows -->\n                            </tbody>\n                        </table>\n                        <div id=\"no-history-msg\" class=\"p-8 text-center text-slate-500 font-sans\">\n                            <svg class=\"h-10 w-10 text-slate-800 mx-auto mb-2\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253\"/></svg>\n                            <p class=\"text-xs\">No closed executions recorded in this session yet.</p>\n                        </div>\n                    </div>\n                </div>\n            </section>\n\n            <!-- Tab: Live Terminal Logs -->\n            <section id=\"content-terminal\" class=\"hidden space-y-6\">\n                <div class=\"liquid-glass rounded-2xl overflow-hidden flex flex-col h-[520px]\">\n                    <div class=\"px-5 py-3 border-b border-[#10b981]/20 flex items-center justify-between bg-black/60\">\n                        <div class=\"flex items-center gap-2\">\n                            <span class=\"h-3 w-3 rounded-full bg-red-500\"></span>\n                            <span class=\"h-3 w-3 rounded-full bg-yellow-500\"></span>\n                            <span class=\"h-3 w-3 rounded-full bg-green-500\"></span>\n                            <span class=\"text-[10px] text-emerald-400 font-mono tracking-widest uppercase ml-2\">SMC_SYSTEM_SHELL_v11.0</span>\n                        </div>\n                        <button onclick=\"copyLogsToClipboard()\" class=\"flex items-center gap-1.5 px-3 py-1.5 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 rounded-lg text-[10px] font-mono font-bold uppercase transition cursor-pointer\">\n                            <svg class=\"h-3.5 w-3.5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3\"/></svg>\n                            Copy Shell Logs\n                        </button>\n                    </div>\n                    \n                    <div id=\"terminal-logs-box\" class=\"flex-1 p-5 overflow-y-auto font-mono text-emerald-400 text-xs font-medium space-y-1 leading-relaxed bg-black/95 select-text\">\n                        <!-- Real-time logs roll here -->\n                    </div>\n                </div>\n            </section>\n\n            <!-- Tab: Settings -->\n            <section id=\"content-settings\" class=\"hidden max-w-2xl mx-auto space-y-6\">\n                <div class=\"liquid-glass rounded-2xl p-6 space-y-6\">\n                    <div class=\"flex items-center gap-3 border-b border-white/5 pb-4\">\n                        <svg class=\"h-5 w-5 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z\"/><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M15 12a3 3 0 11-6 0 3 3 0 016 0z\"/></svg>\n                        <h3 class=\"text-base font-bold text-white\">Engine Allocation Parameters</h3>\n                    </div>\n\n                    <form id=\"settings-form\" onsubmit=\"saveSettings(event)\" class=\"space-y-4 text-sm font-sans\">\n                        <div class=\"grid grid-cols-1 sm:grid-cols-2 gap-4\">\n                            <div class=\"space-y-1.5\">\n                                <label class=\"text-xs text-slate-400\">Account Size Allocation ($)</label>\n                                <div class=\"flex items-center bg-slate-950/40 rounded-xl border border-white/5 px-3 py-2.5\">\n                                    <span class=\"text-slate-500 font-mono text-xs mr-2\">$</span>\n                                    <input type=\"number\" id=\"setting-initial\" step=\"any\" required class=\"bg-transparent border-none text-white outline-none w-full font-mono text-xs\" />\n                                </div>\n                            </div>\n                            <div class=\"space-y-1.5\">\n                                <label class=\"text-xs text-slate-400\">Risk Allocation Per Trade ($)</label>\n                                <div class=\"flex items-center bg-slate-950/40 rounded-xl border border-white/5 px-3 py-2.5\">\n                                    <span class=\"text-slate-500 font-mono text-xs mr-2\">$</span>\n                                    <input type=\"number\" id=\"setting-risk\" step=\"any\" required class=\"bg-transparent border-none text-white outline-none w-full font-mono text-xs\" />\n                                </div>\n                            </div>\n                        </div>\n\n                        <div class=\"flex justify-end gap-3 items-center pt-3 border-t border-white/5\">\n                            <span id=\"save-status\" class=\"text-xs font-mono hidden\"></span>\n                            <button type=\"submit\" class=\"px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#00d9ff] to-[#10b981] text-slate-950 font-bold hover:shadow-lg hover:shadow-[#00d9ff]/20 transition duration-200 cursor-pointer text-xs\">\n                                Save Configurations\n                            </button>\n                        </div>\n                    </form>\n                </div>\n\n                <!-- Web Audio API Synthesizer Tester -->\n                <div class=\"liquid-glass rounded-2xl p-6 space-y-4\">\n                    <div class=\"flex items-center gap-3 border-b border-white/5 pb-4\">\n                        <svg class=\"h-5 w-5 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z\"/></svg>\n                        <h3 class=\"text-base font-bold text-white\">Web Audio Synthesizer Interface</h3>\n                    </div>\n                    <p class=\"text-xs text-slate-400 leading-relaxed\">\n                        This panel uses the advanced <b>Web Audio API</b> browser synthesizer engine. It generates high-fidelity trading sound harmonics directly on your hardware on state transitions. Click below to test individual wave frequencies.\n                    </p>\n                    <div class=\"grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2\">\n                        <button onclick=\"playSynthSound('entry')\" class=\"py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#00d9ff]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer\">\n                            📢 New Entry (C-Major)\n                        </button>\n                        <button onclick=\"playSynthSound('tp')\" class=\"py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#10b981]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer\">\n                            🔔 TP Hit (Double Ring)\n                        </button>\n                        <button onclick=\"playSynthSound('be')\" class=\"py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#00d9ff]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer\">\n                            🛡️ BE Trigger (Radar)\n                        </button>\n                        <button onclick=\"playSynthSound('sl')\" class=\"py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#f43f5e]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer\">\n                            🚨 SL Hit (Mellow Sweep)\n                        </button>\n                    </div>\n                </div>\n\n                <!-- Telegram credentials Security Shield -->\n                <div class=\"liquid-glass rounded-2xl p-6 border-cyan-500/10 shadow-lg shadow-[#00d9ff]/3\">\n                    <div class=\"flex items-center gap-3\">\n                        <div class=\"h-10 w-10 rounded-xl bg-[#00d9ff]/10 flex items-center justify-center\">\n                            <svg class=\"h-5 w-5 text-[#00d9ff]\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z\"/></svg>\n                        </div>\n                        <div>\n                            <h4 class=\"text-sm font-bold text-white\">🔐 Telegram Security Shield Active</h4>\n                            <p class=\"text-xs text-slate-400 mt-0.5 leading-relaxed\">\n                                Under elite quant security protocols, Telegram API tokens are kept 100% isolated on your hosting environment's <b>.env file</b>. They are never sent to or configurable through the web browser to prevent credential hijacking or scraping.\n                            </p>\n                        </div>\n                    </div>\n                </div>\n            </section>\n        </main>\n    </div>\n\n    <!-- UI Core Logic and Charts Initialization -->\n    <script>\n        let currentTab = 'overview';\n        let sidebarOpen = true;\n        let lastHistoryCount = 0;\n        let lastActiveKeys = [];\n        let beActivatedSymbols = [];\n        let selectedSymbol = null;\n        let localTradeHistory = [];\n\n        // Chart instances\n        let equityChart = null;\n        let ratioChart = null;\n\n        function switchTab(tabId) {\n            try {\n                const prevContent = document.getElementById(`content-${currentTab}`);\n                const prevTabBtn = document.getElementById(`tab-${currentTab}`);\n                if (prevContent) prevContent.classList.add('hidden');\n                if (prevTabBtn) prevTabBtn.className = \"flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition text-slate-400 hover:bg-white/5 hover:text-white\";\n                \n                const nextContent = document.getElementById(`content-${tabId}`);\n                const nextTabBtn = document.getElementById(`tab-${tabId}`);\n                if (nextContent) nextContent.classList.remove('hidden');\n                if (nextTabBtn) nextTabBtn.className = \"flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition bg-[#00d9ff]/10 text-[#00d9ff] border border-[#00d9ff]/20\";\n                \n                currentTab = tabId;\n                if (tabId === 'overview') {\n                    setTimeout(initCharts, 50);\n                } else if (tabId === 'scanner' && selectedSymbol) {\n                    setTimeout(() => loadTradingViewChart(selectedSymbol), 50);\n                }\n            } catch (err) {\n                console.error(\"switchTab failed:\", err);\n            }\n        }\n\n        function toggleSidebar() {\n            try {\n                const sidebar = document.getElementById('sidebar');\n                const texts = document.querySelectorAll('.sidebar-text');\n                const icon = document.getElementById('sidebar-toggle-icon');\n                \n                if (sidebarOpen) {\n                    if (sidebar) sidebar.style.width = '72px';\n                    texts.forEach(el => el.classList.add('hidden'));\n                    if (icon) icon.innerHTML = `<path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2.5\" d=\"M9 5l7 7-7 7\"/>`;\n                    sidebarOpen = false;\n                } else {\n                    if (sidebar) sidebar.style.width = '240px';\n                    texts.forEach(el => el.classList.remove('hidden'));\n                    if (icon) icon.innerHTML = `<path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2.5\" d=\"M15 19l-7-7 7-7\"/>`;\n                    sidebarOpen = true;\n                }\n            } catch (err) {\n                console.error(\"toggleSidebar failed:\", err);\n            }\n        }\n\n        // Search feature on matrix scanner\n        let cachedAssets = {};\n        function filterScanner() {\n            try {\n                const input = document.getElementById('scanner-search-input');\n                if (!input) return;\n                const query = input.value.toUpperCase().trim();\n                renderScannerGrid(cachedAssets, query);\n            } catch (err) {\n                console.error(\"filterScanner failed:\", err);\n            }\n        }\n\n        function renderScannerGrid(assets, query = '') {\n            try {\n                const grid = document.getElementById('scanner-grid');\n                if (!grid) return;\n                grid.innerHTML = '';\n                \n                const entries = Object.entries(assets);\n                let matchCount = 0;\n\n                entries.forEach(([symbol, asset]) => {\n                    const displayName = symbol.replace('USDT', '');\n                    if (query && !displayName.includes(query) && !symbol.includes(query)) return;\n\n                    matchCount++;\n                    const card = document.createElement('div');\n                    const isSelected = selectedSymbol === symbol;\n                    const borderClass = isSelected ? 'border-[#00d9ff] bg-[#00d9ff]/5' : 'border-white/5 bg-white/[0.02] hover:bg-white/[0.05]';\n                    \n                    card.className = `scanner-card rounded-xl p-4 flex flex-col justify-between transition-all duration-300 border cursor-pointer ${borderClass}`;\n                    card.setAttribute('data-symbol', symbol);\n                    card.setAttribute('onclick', `selectAssetForChart('${symbol}')`);\n                    \n                    let trendBadge = \"Ranging\";\n                    let trendColor = \"text-slate-400 bg-slate-400/5 border-slate-400/10\";\n                    \n                    if (asset.trend === \"STRONG_BULLISH\") {\n                        trendBadge = \"Bullish\";\n                        trendColor = \"text-[#10b981] bg-[#10b981]/10 border-[#10b981]/20\";\n                    } else if (asset.trend === \"STRONG_BEARISH\") {\n                        trendBadge = \"Bearish\";\n                        trendColor = \"text-[#f43f5e] bg-[#f43f5e]/10 border-[#f43f5e]/20\";\n                    }\n\n                    let statusBadge = \"Scanning\";\n                    let statusColor = \"bg-[#10b981]/15 text-[#10b981] border-[#10b981]/20\";\n                    if (asset.status === \"POSITION_OPEN\") {\n                        statusBadge = \"Position Open\";\n                        statusColor = \"bg-[#00d9ff]/15 text-[#00d9ff] border-[#00d9ff]/20\";\n                    }\n\n                    card.innerHTML = `\n                        <div class=\"flex items-center justify-between border-b border-white/5 pb-2.5 mb-2.5\">\n                            <span class=\"font-bold text-sm text-white font-mono\">${displayName}</span>\n                            <span class=\"text-[10px] font-bold text-[#00d9ff] flex items-center gap-0.5\">Chart <svg class=\"h-3 w-3\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2.5\" d=\"M9 5l7 7-7 7\"/></svg></span>\n                        </div>\n                        <div class=\"space-y-1.5 text-xs font-mono\">\n                            <div class=\"flex justify-between\">\n                                <span class=\"text-slate-500 text-[10px]\">Price:</span>\n                                <span class=\"text-slate-100\">$${asset.last_price.toFixed(4)}</span>\n                            </div>\n                            <div class=\"flex justify-between\">\n                                <span class=\"text-slate-500 text-[10px]\">SMC Trend:</span>\n                                <span class=\"px-1.5 py-0.5 rounded text-[9px] font-bold border ${trendColor}\">${trendBadge}</span>\n                            </div>\n                        </div>\n                        <div class=\"mt-4 pt-2.5 border-t border-white/5 flex items-center justify-between\">\n                            <span class=\"text-[9px] font-mono text-slate-500\">ENGINE STATUS</span>\n                            <span class=\"px-1.5 py-0.5 rounded text-[9px] font-bold border font-mono ${statusColor}\">${statusBadge}</span>\n                        </div>\n                    `;\n                    grid.appendChild(card);\n                });\n\n                if (matchCount === 0) {\n                    grid.innerHTML = `\n                        <div class=\"col-span-full py-12 text-center text-slate-500\">\n                            <p class=\"text-xs\">No assets match your filter query.</p>\n                        </div>\n                    `;\n                }\n            } catch (err) {\n                console.error(\"renderScannerGrid failed:\", err);\n            }\n        }\n\n        // TradingView Widget Loader\n        function selectAssetForChart(symbol) { \n            try {\n                selectedSymbol = symbol;\n                \n                const containerBox = document.getElementById('tv-chart-container-box');\n                if (containerBox) containerBox.classList.remove('hidden');\n                \n                const titleEl = document.getElementById('tv-selected-symbol-title');\n                if (titleEl) titleEl.innerText = symbol;\n                \n                document.querySelectorAll('.scanner-card').forEach(card => {\n                    const cardSymbol = card.getAttribute('data-symbol');\n                    if (cardSymbol === symbol) {\n                        card.classList.add('border-[#00d9ff]', 'bg-[#00d9ff]/5');\n                    } else {\n                        card.classList.remove('border-[#00d9ff]', 'bg-[#00d9ff]/5');\n                    }\n                });\n\n                loadTradingViewChart(symbol);\n                if (containerBox) containerBox.scrollIntoView({ behavior: 'smooth', block: 'start' });\n            } catch (err) {\n                console.error(\"selectAssetForChart failed:\", err);\n            }\n        }\n\n        function loadTradingViewChart(symbol) {\n            try {\n                if (typeof TradingView === 'undefined') {\n                    console.warn(\"TradingView Widget is not loaded or completely offline.\");\n                    return;\n                }\n                const container = document.getElementById('tv_chart_container');\n                if (!container) return;\n                \n                new TradingView.widget({\n                    \"width\": \"100%\",\n                    \"height\": 450,\n                    \"symbol\": \"BINANCE:\" + symbol,\n                    \"interval\": \"60\",\n                    \"timezone\": \"Etc/UTC\",\n                    \"theme\": \"dark\",\n                    \"style\": \"1\",\n                    \"locale\": \"en\",\n                    \"enable_publishing\": false,\n                    \"hide_side_toolbar\": false,\n                    \"allow_symbol_change\": true,\n                    \"container_id\": \"tv_chart_container\"\n                });\n            } catch (err) {\n                console.error(\"loadTradingViewChart failed:\", err);\n            }\n        }\n\n        function closeTradingView() {\n            try {\n                const containerBox = document.getElementById('tv-chart-container-box');\n                if (containerBox) containerBox.classList.add('hidden');\n                selectedSymbol = null;\n                filterScanner();\n            } catch (err) {\n                console.error(\"closeTradingView failed:\", err);\n            }\n        }\n\n        // Copy Logs to Clipboard\n        function copyLogsToClipboard() {\n            try {\n                const logsBox = document.getElementById('terminal-logs-box');\n                if (!logsBox) return;\n                const text = logsBox.innerText;\n                navigator.clipboard.writeText(text).then(() => {\n                    alert(\"Terminal logs copied to clipboard!\");\n                }).catch(err => {\n                    console.error(\"Copy failed: \", err);\n                });\n            } catch (err) {\n                console.error(err);\n            }\n        }\n\n        // CSV Exporter for Trade History\n        function exportTradeHistoryToCSV() {\n            try {\n                if (!localTradeHistory || localTradeHistory.length === 0) return;\n                \n                let csvContent = \"data:text/csv;charset=utf-8,\";\n                csvContent += \"Asset,Direction,Entry Price,Exit Price,Exit Reason,PnL (USD),Closed At\\r\\n\";\n                \n                localTradeHistory.forEach(trade => {\n                    const row = [\n                        trade.symbol,\n                        trade.direction,\n                        trade.entry,\n                        trade.exit,\n                        trade.exit_reason,\n                        trade.pnl,\n                        trade.exit_time\n                    ].join(\",\");\n                    csvContent += row + \"\\r\\n\";\n                });\n                \n                const encodedUri = encodeURI(csvContent);\n                const link = document.createElement(\"a\");\n                link.setAttribute(\"href\", encodedUri);\n                link.setAttribute(\"download\", `SMC_Futures_TradeLedger_${new Date().toISOString().slice(0,10)}.csv`);\n                document.body.appendChild(link);\n                link.click();\n                document.body.removeChild(link);\n            } catch (err) {\n                console.error(\"exportTradeHistoryToCSV failed:\", err);\n            }\n        }\n\n        // Chart Drawing with Chart.js\n        function initCharts(equityHistory = [1000]) {\n            try {\n                if (typeof Chart === 'undefined') {\n                    console.warn(\"Chart.js is not loaded.\");\n                    return;\n                }\n                const canvas = document.getElementById('equityChart');\n                if (!canvas) return;\n                const equityCtx = canvas.getContext('2d');\n                if (equityChart) equityChart.destroy();\n                \n                const labels = equityHistory.map((_, i) => i === 0 ? \"Initial\" : `T${i}`);\n                const gradient = equityCtx.createLinearGradient(0, 0, 0, 240);\n                gradient.addColorStop(0, 'rgba(0, 217, 255, 0.2)');\n                gradient.addColorStop(1, 'rgba(0, 217, 255, 0.0)');\n\n                equityChart = new Chart(equityCtx, {\n                    type: 'line',\n                    data: {\n                        labels: labels,\n                        datasets: [{\n                            label: 'Portfolio Equity ($)',\n                            data: equityHistory,\n                            borderColor: '#00d9ff',\n                            borderWidth: 2,\n                            pointBackgroundColor: '#090d16',\n                            pointBorderColor: '#00d9ff',\n                            pointHoverRadius: 5,\n                            fill: true,\n                            backgroundColor: gradient,\n                            tension: 0.2\n                        }]\n                    },\n                    options: {\n                        responsive: true,\n                        maintainAspectRatio: false,\n                        plugins: { legend: { display: false } },\n                        scales: {\n                            x: { grid: { display: false }, ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 9 } } },\n                            y: { grid: { color: 'rgba(255, 255, 255, 0.04)' }, ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 9 } } }\n                        }\n                    }\n                });\n            } catch (err) {\n                console.error(\"initCharts failed:\", err);\n            }\n        }\n\n        function initRatioChart(wins = 0, losses = 0, be = 0) { \n            try {\n                if (typeof Chart === 'undefined') {\n                    console.warn(\"Chart.js is not loaded.\");\n                    return;\n                }\n                const canvas = document.getElementById('ratioChart');\n                if (!canvas) return;\n                const ratioCtx = canvas.getContext('2d');\n                if (ratioChart) ratioChart.destroy();\n\n                const isEmpty = wins === 0 && losses === 0 && be === 0;\n                const data = isEmpty ? [1] : [wins, losses, be];\n                const colors = isEmpty ? ['rgba(255,255,255,0.06)'] : ['#10b981', '#f43f5e', '#00d9ff'];\n                const labels = isEmpty ? ['No Trades'] : ['TP Hits', 'Stop Losses', 'Break-Evens'];\n\n                ratioChart = new Chart(ratioCtx, {\n                    type: 'doughnut',\n                    data: {\n                        labels: labels,\n                        datasets: [{\n                            data: data,\n                            backgroundColor: colors,\n                            borderWidth: 0,\n                            hoverOffset: 4\n                        }]\n                    },\n                    options: {\n                        responsive: true,\n                        maintainAspectRatio: false,\n                        plugins: { legend: { display: false } },\n                        cutout: '72%'\n                    }\n                });\n            } catch (err) {\n                console.error(\"initRatioChart failed:\", err);\n            }\n        }\n\n        // Live Synchronizer Engine (Polling)\n        async function fetchSystemState() {\n            try {\n                // 1. Fetch Wallet and trade statistics\n                const walletRes = await fetch('/api/wallet');\n                if (walletRes.ok) {\n                    const wallet = await walletRes.json();\n                    \n                    const kpiBal = document.getElementById('kpi-balance');\n                    const kpiInit = document.getElementById('kpi-initial-bal');\n                    if (kpiBal) kpiBal.innerText = `$${wallet.balance.toFixed(2)}`;\n                    if (kpiInit) kpiInit.innerText = `Initial: $${wallet.initial_balance.toFixed(2)}`;\n                    \n                    const netPnL = wallet.net_pnl_usd;\n                    const pnlElem = document.getElementById('kpi-pnl');\n                    const percentElem = document.getElementById('kpi-pnl-percent');\n                    const iconElem = document.getElementById('kpi-pnl-icon-container');\n                    \n                    if (pnlElem) pnlElem.innerText = `${netPnL >= 0 ? '+' : ''}$${netPnL.toFixed(2)}`;\n                    if (percentElem) percentElem.innerText = `${netPnL >= 0 ? '▲' : '▼'} ${wallet.net_pnl_percent.toFixed(2)}%`;\n                    \n                    if (netPnL >= 0) {\n                        if (pnlElem) pnlElem.className = \"text-2xl font-bold font-mono mt-1 text-[#10b981]\";\n                        if (percentElem) percentElem.className = \"text-[10px] text-[#10b981]\";\n                        if (iconElem) iconElem.className = \"h-11 w-11 rounded-xl bg-[#10b981]/10 flex items-center justify-center text-[#10b981]\";\n                    } else {\n                        if (pnlElem) pnlElem.className = \"text-2xl font-bold font-mono mt-1 text-[#f43f5e]\";\n                        if (percentElem) percentElem.className = \"text-[10px] text-[#f43f5e]\";\n                        if (iconElem) iconElem.className = \"h-11 w-11 rounded-xl bg-[#f43f5e]/10 flex items-center justify-center text-[#f43f5e]\";\n                    }\n\n                    const kpiWin = document.getElementById('kpi-winrate');\n                    const kpiWinLoss = document.getElementById('kpi-winloss-ratio');\n                    const kpiTotal = document.getElementById('kpi-total-trades');\n                    const kpiBE = document.getElementById('kpi-be');\n                    \n                    if (kpiWin) kpiWin.innerText = `${wallet.direct_win_rate}%`;\n                    if (kpiWinLoss) kpiWinLoss.innerText = `Wins: ${wallet.wins} | Losses: ${wallet.losses}`;\n                    if (kpiTotal) kpiTotal.innerText = `${wallet.total_trades} Trades`;\n                    if (kpiBE) kpiBE.innerText = `Scratches (BE): ${wallet.break_evens}`;\n\n                    // Circular breakdown stats\n                    const donWins = document.getElementById('donut-wins');\n                    const donLosses = document.getElementById('donut-losses');\n                    const donBE = document.getElementById('donut-be');\n                    \n                    if (donWins) donWins.innerText = wallet.wins;\n                    if (donLosses) donLosses.innerText = wallet.losses;\n                    if (donBE) donBE.innerText = wallet.break_evens;\n\n                    localTradeHistory = wallet.trade_history;\n                    \n                    // Show or hide export button based on trade count\n                    const exportBtn = document.getElementById('export-history-btn');\n                    if (exportBtn) {\n                        if (wallet.trade_history && wallet.trade_history.length > 0) {\n                            exportBtn.classList.remove('hidden');\n                        } else {\n                            exportBtn.classList.add('hidden');\n                        }\n                    }\n\n                    // Pulse consecutive losses alert banner\n                    const drawdownBanner = document.getElementById('drawdown-warning');\n                    if (drawdownBanner) {\n                        if (wallet.consecutive_losses_alert) {\n                            drawdownBanner.classList.remove('hidden');\n                        } else {\n                            drawdownBanner.classList.add('hidden');\n                        }\n                    }\n\n                    // Trigger sound effects dynamically based on state transitions\n                    const historyCount = wallet.trade_history.length;\n                    if (lastHistoryCount > 0 && historyCount > lastHistoryCount) {\n                        const lastTrade = wallet.trade_history[historyCount - 1];\n                        if (lastTrade.exit_reason === 'Take Profit Hit') {\n                            playSynthSound('tp');\n                        } else if (lastTrade.exit_reason === 'Stop Loss Hit') {\n                            playSynthSound('sl');\n                        } else {\n                            playSynthSound('be');\n                        }\n                    }\n                    lastHistoryCount = historyCount;\n\n                    // Redraw active positions\n                    const activeTable = document.getElementById('active-positions-table');\n                    if (activeTable) {\n                        activeTable.innerHTML = '';\n                        const activeKeys = Object.keys(wallet.active_positions);\n                        \n                        const activeCountEl = document.getElementById('active-count');\n                        if (activeCountEl) activeCountEl.innerText = wallet.active_positions_count;\n\n                        if (activeKeys.length > 0) {\n                            const noPosMsg = document.getElementById('no-active-pos-msg');\n                            if (noPosMsg) noPosMsg.classList.add('hidden');\n                            \n                            if (lastActiveKeys.length > 0) {\n                                activeKeys.forEach(k => {\n                                    if (!lastActiveKeys.includes(k)) {\n                                        playSynthSound('entry');\n                                    }\n                                });\n                            }\n\n                            activeKeys.forEach(symbol => {\n                                const pos = wallet.active_positions[symbol];\n                                const row = document.createElement('tr');\n                                row.className = \"hover:bg-white/3 font-mono border-b border-white/5\";\n                                \n                                if (pos.break_even_activated && !beActivatedSymbols.includes(symbol)) {\n                                    playSynthSound('be');\n                                    beActivatedSymbols.push(symbol);\n                                }\n\n                                const typeBadge = pos.direction === 'LONG' \n                                    ? `<span class=\"px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#10b981]/15 text-[#10b981] border border-[#10b981]/20\">LONG</span>`\n                                    : `<span class=\"px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#f43f5e]/15 text-[#f43f5e] border border-[#f43f5e]/20\">SHORT</span>`;\n\n                                const beBadge = pos.break_even_activated\n                                    ? `<span class=\"flex items-center gap-1 text-[#00d9ff] text-[10px]\"><svg class=\"h-3.5 w-3.5\" fill=\"none\" stroke=\"currentColor\" viewBox=\"0 0 24 24\"><path stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"2\" d=\"M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z\"/></svg> Risk Free</span>`\n                                    : `<span class=\"text-slate-500 text-[10px]\">Standard SL</span>`;\n\n                                row.innerHTML = `\n                                    <td class=\"py-3 px-4 font-bold text-white\">${symbol}</td>\n                                    <td class=\"py-3 px-4\">${typeBadge}</td>\n                                    <td class=\"py-3 px-4\">${pos.entry.toFixed(4)}</td>\n                                    <td class=\"py-3 px-4 text-[#f43f5e] font-semibold\">${pos.stop_loss.toFixed(4)}</td>\n                                    <td class=\"py-3 px-4 text-[#10b981] font-semibold\">${pos.take_profit.toFixed(4)}</td>\n                                    <td class=\"py-3 px-4 text-[#00d9ff] font-semibold\">${pos.be_trigger.toFixed(4)}</td>\n                                    <td class=\"py-3 px-4\">${beBadge}</td>\n                                    <td class=\"py-3 px-4 text-white font-bold\">$${pos.risk.toFixed(2)}</td>\n                                `;\n                                activeTable.appendChild(row);\n                            });\n                        } else {\n                            const noPosMsg = document.getElementById('no-active-pos-msg');\n                            if (noPosMsg) noPosMsg.classList.remove('hidden');\n                            beActivatedSymbols = [];\n                        }\n                        lastActiveKeys = activeKeys;\n                    }\n\n                    // Populate history ledger\n                    const historyTable = document.getElementById('trade-history-table');\n                    if (historyTable) {\n                        historyTable.innerHTML = '';\n                        const noHistMsg = document.getElementById('no-history-msg');\n                        \n                        if (wallet.trade_history && wallet.trade_history.length > 0) {\n                            if (noHistMsg) noHistMsg.classList.add('hidden');\n                            wallet.trade_history.slice().reverse().forEach(t => {\n                                const row = document.createElement('tr');\n                                row.className = \"hover:bg-white/3 font-mono border-b border-white/5\";\n\n                                const typeBadge = t.direction === 'LONG' \n                                    ? `<span class=\"px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#10b981]/15 text-[#10b981] border border-[#10b981]/20\">LONG</span>`\n                                    : `<span class=\"px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#f43f5e]/15 text-[#f43f5e] border border-[#f43f5e]/20\">SHORT</span>`;\n\n                                let reasonBadge = `<span class=\"px-1.5 py-0.5 rounded text-[9px] bg-slate-800 text-slate-300\">${t.exit_reason}</span>`;\n                                if (t.exit_reason === 'Take Profit Hit') {\n                                    reasonBadge = `<span class=\"px-1.5 py-0.5 rounded text-[9px] bg-[#10b981]/15 text-[#10b981] border border-[#10b981]/20 font-bold\">Take Profit Hit</span>`;\n                                } else if (t.exit_reason === 'Break-Even Hit') {\n                                    reasonBadge = `<span class=\"px-1.5 py-0.5 rounded text-[9px] bg-[#00d9ff]/15 text-[#00d9ff] border border-[#00d9ff]/20 font-bold\">Break-Even Hit</span>`;\n                                } else if (t.exit_reason === 'Stop Loss Hit') {\n                                    reasonBadge = `<span class=\"px-1.5 py-0.5 rounded text-[9px] bg-[#f43f5e]/15 text-[#f43f5e] border border-[#f43f5e]/20 font-bold\">Stop Loss Hit</span>`;\n                                }\n\n                                const pnlColor = t.pnl > 0 ? 'text-[#10b981]' : t.pnl === 0 ? 'text-[#00d9ff]' : 'text-[#f43f5e]';\n                                const pnlSign = t.pnl > 0 ? '+' : '';\n\n                                row.innerHTML = `\n                                    <td class=\"py-3 px-4 font-bold text-white\">${t.symbol}</td>\n                                    <td class=\"py-3 px-4\">${typeBadge}</td>\n                                    <td class=\"py-3 px-4\">${t.entry.toFixed(4)}</td>\n                                    <td class=\"py-3 px-4\">${t.exit.toFixed(4)}</td>\n                                    <td class=\"py-3 px-4\">${reasonBadge}</td>\n                                    <td class=\"py-3 px-4 font-extrabold ${pnlColor}\">${pnlSign}$${t.pnl.toFixed(2)}</td>\n                                    <td class=\"py-3 px-4 text-slate-500 font-sans text-[10px]\">${t.exit_time}</td>\n                                `;\n                                historyTable.appendChild(row);\n                            });\n                        } else {\n                            if (noHistMsg) noHistMsg.classList.remove('hidden');\n                        }\n                    }\n\n                    // Draw curves\n                    const equityHistoryPoints = [wallet.initial_balance];\n                    let runningBal = wallet.initial_balance;\n                    if (wallet.trade_history) {\n                        wallet.trade_history.forEach(t => {\n                            runningBal += t.pnl;\n                            equityHistoryPoints.push(runningBal);\n                        });\n                    }\n\n                    if (currentTab === 'overview') {\n                        initCharts(equityHistoryPoints);\n                        initRatioChart(wallet.wins, wallet.losses, wallet.break_evens);\n                    }\n                }\n\n                // 2. Fetch Scanner states\n                const scannerRes = await fetch('/api/scanner');\n                if (scannerRes.ok) {\n                    const scannerState = await scannerRes.json();\n                    const lastScanEl = document.getElementById('scanner-last-scan');\n                    const marketTypeEl = document.getElementById('header-market-type');\n                    if (lastScanEl) lastScanEl.innerText = scannerState.last_scan;\n                    if (marketTypeEl) marketTypeEl.innerText = `${scannerState.market_type} MODE`;\n                    cachedAssets = scannerState.assets || {};\n                    if (currentTab === 'scanner') {\n                        filterScanner();\n                    }\n                }\n            } catch (err) {\n                console.error(\"API Fetch Synch Error: \", err);\n            }\n        }\n\n        // Live Log Poller for Hacker terminal\n        async function fetchLiveLogs() { \n            try {\n                const res = await fetch('/api/logs');\n                if (res.ok) {\n                    const data = await res.json();\n                    const terminal = document.getElementById('terminal-logs-box');\n                    if (!terminal) return;\n                    \n                    const isScrolledToBottom = terminal.scrollHeight - terminal.clientHeight <= terminal.scrollTop + 50;\n                    \n                    let htmlLines = '';\n                    if (data && data.logs) {\n                        data.logs.split('\\n').forEach(line => {\n                            if (!line.trim()) return;\n                            \n                            let colorClass = 'text-emerald-400';\n                            if (line.includes('[Warning]') || line.includes('moved to BE')) {\n                                colorClass = 'text-yellow-400';\n                            } else if (line.includes('[Error]') || line.includes('CRITICAL')) {\n                                colorClass = 'text-red-400';\n                            } else if (line.includes('Opened LONG') || line.includes('Take Profit Hit')) {\n                                colorClass = 'text-emerald-300 font-bold';\n                            } else if (line.includes('[Exits]')) {\n                                colorClass = 'text-cyan-400';\n                            } else if (line.includes('[System]')) {\n                                colorClass = 'text-white font-semibold';\n                            }\n                            \n                            htmlLines += `<div class=\"${colorClass}\"><span class=\"text-emerald-600/60 select-none mr-2\">$</span>${escapeHTML(line)}</div>`;\n                        });\n                    }\n                    \n                    terminal.innerHTML = htmlLines;\n                    if (isScrolledToBottom) {\n                        terminal.scrollTop = terminal.scrollHeight;\n                    }\n                }\n            } catch (err) {\n                console.error(\"fetchLiveLogs failed:\", err);\n            }\n        }\n        \n        function escapeHTML(str) {\n            return str.replace(/&/g, \"&amp;\").replace(/</g, \"&lt;\").replace(/>/g, \"&gt;\").replace(/\"/g, \"&quot;\").replace(/'/g, \"&#039;\");\n        }\n\n        // Fetch settings from environment\n        async function fetchSettings() { \n            try {\n                const res = await fetch('/api/settings');\n                if (res.ok) {\n                    const settingsState = await res.json();\n                    const initEl = document.getElementById('setting-initial');\n                    const riskEl = document.getElementById('setting-risk');\n                    if (initEl) initEl.value = settingsState.initial_balance;\n                    if (riskEl) riskEl.value = settingsState.risk_per_trade;\n                }\n            } catch (err) {\n                console.error(\"fetchSettings failed:\", err);\n            }\n        }\n\n        // Save Settings (safe parameters only)\n        async function saveSettings(e) { \n            try {\n                e.preventDefault();\n                const initial_balance = parseFloat(document.getElementById('setting-initial').value);\n                const risk_per_trade = parseFloat(document.getElementById('setting-risk').value);\n\n                const status = document.getElementById('save-status');\n                if (status) {\n                    status.className = \"text-xs font-mono text-slate-400\";\n                    status.innerText = \"Saving settings...\";\n                    status.classList.remove('hidden');\n                }\n\n                const res = await fetch('/api/settings', {\n                    method: 'POST',\n                    headers: { 'Content-Type': 'application/json' },\n                    body: JSON.stringify({ initial_balance, risk_per_trade })\n                });\n                \n                if (status) {\n                    if (res.ok) {\n                        status.className = \"text-xs font-mono text-[#10b981]\";\n                        status.innerText = \"✓ Config saved. Restart bot to apply.\";\n                        fetchSystemState();\n                    } else {\n                        status.className = \"text-xs font-mono text-[#f43f5e]\";\n                        status.innerText = \"✗ Failed to save.\";\n                    }\n                }\n                setTimeout(() => { if (status) status.classList.add('hidden'); }, 4000);\n            } catch (err) {\n                console.error(\"saveSettings failed:\", err);\n            }\n        }\n\n        // Monitor connection health\n        async function checkHealth() { \n            try {\n                const res = await fetch('/api/health');\n                const uptimeEl = document.getElementById('uptime-state');\n                if (res.ok) {\n                    if (uptimeEl) {\n                        uptimeEl.innerText = \"ONLINE\";\n                        uptimeEl.className = \"text-[#10b981]\";\n                    }\n                } else {\n                    throw new Error();\n                }\n            } catch {\n                const uptimeEl = document.getElementById('uptime-state');\n                if (uptimeEl) {\n                    uptimeEl.innerText = \"DISCONNECTED\";\n                    uptimeEl.className = \"text-[#f43f5e]\";\n                }\n            }\n        }\n\n        // Initialize loops\n        window.onload = function() { \n            try {\n                fetchSettings();\n                fetchSystemState();\n                checkHealth();\n                fetchLiveLogs();\n                \n                // Draw default empty charts\n                initCharts();\n                initRatioChart();\n\n                // Interval timers\n                setInterval(fetchSystemState, 4500); \n                setInterval(fetchLiveLogs, 3000); \n                setInterval(checkHealth, 10000);\n            } catch (err) {\n                console.error(\"onload lifecycle crashed:\", err);\n            }\n        }\n    </script>\n</body>\n</html>"""
    return HTMLResponse(content=html_content, status_code=200)
