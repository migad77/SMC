import React, { useState, useEffect, useRef } from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  Shield, 
  Wallet, 
  Activity, 
  RefreshCw, 
  History, 
  Settings, 
  CheckCircle, 
  XCircle, 
  Bell, 
  Database,
  Sliders,
  DollarSign,
  PieChart as PieIcon,
  Play,
  Check,
  ChevronLeft,
  ChevronRight,
  Terminal,
  Download,
  Copy,
  AlertTriangle,
  LineChart,
  Search
} from 'lucide-react';
import Chart from 'chart.js/auto';

interface TradeRecord {
  symbol: string;
  direction: 'LONG' | 'SHORT';
  entry: number;
  exit: number;
  exit_reason: string;
  pnl: number;
  entry_time: string;
  exit_time: string;
}

interface ActivePosition {
  direction: 'LONG' | 'SHORT';
  entry: number;
  stop_loss: number;
  take_profit: number;
  be_trigger: number;
  risk: number;
  break_even_activated: boolean;
  entry_time: string;
}

interface AssetState {
  last_price: number;
  status: string;
  trend: 'STRONG_BULLISH' | 'STRONG_BEARISH' | 'RANGING' | 'N/A';
}

interface WalletState {
  balance: number;
  initial_balance: number;
  net_pnl_usd: number;
  net_pnl_percent: number;
  total_trades: number;
  wins: number;
  losses: number;
  break_evens: number;
  direct_win_rate: number;
  active_positions_count: number;
  active_positions: Record<string, ActivePosition>;
  trade_history: TradeRecord[];
  consecutive_losses_alert: boolean;
}

interface ScannerState {
  last_scan: string;
  market_type: string;
  assets: Record<string, AssetState>;
}

interface BotSettings {
  initial_balance: number;
  risk_per_trade: number;
  market_type?: string;
  security_shield?: string;
}

export default function SMCTradingDashboard() {
  const [wallet, setWallet] = useState<WalletState>({
    balance: 1000.0,
    initial_balance: 1000.0,
    net_pnl_usd: 0.0,
    net_pnl_percent: 0.0,
    total_trades: 0,
    wins: 0,
    losses: 0,
    break_evens: 0,
    direct_win_rate: 0.0,
    active_positions_count: 0,
    active_positions: {},
    trade_history: [],
    consecutive_losses_alert: false
  });

  const [scanner, setScanner] = useState<ScannerState>({
    last_scan: 'Never',
    market_type: 'FUTURES',
    assets: {}
  });

  const [settings, setSettings] = useState<BotSettings>({
    initial_balance: 1000.0,
    risk_per_trade: 10.0,
    market_type: 'FUTURES',
    security_shield: 'ACTIVE'
  });

  const [logs, setLogs] = useState<string>('[System] Terminal initialized. Awaiting logs...');
  const [activeTab, setActiveTab] = useState<'overview' | 'scanner' | 'history' | 'terminal' | 'settings'>('overview');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<string | null>(null);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [apiUrl, setApiUrl] = useState('');

  // Refs for Charts and Terminal
  const chartRef = useRef<HTMLCanvasElement | null>(null);
  const donutRef = useRef<HTMLCanvasElement | null>(null);
  const terminalRef = useRef<HTMLDivElement | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);

  const equityChartInstance = useRef<Chart | null>(null);
  const donutChartInstance = useRef<Chart | null>(null);

  const lastHistoryCount = useRef(0);
  const lastActiveKeys = useRef<string[]>([]);
  const beActivatedSymbols = useRef<string[]>([]);

  // Initialize API URL dynamically on mount
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const origin = window.location.origin;
      // If we are running on local dev server (port 3000), point to 8000.
      setApiUrl(origin.includes(':3000') ? 'http://localhost:8000' : origin);
    }
  }, []);

  // Web Audio Synthesizer sound generator
  const playSynthSound = (type: 'entry' | 'tp' | 'be' | 'sl') => {
    try {
      if (!audioContextRef.current) {
        const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
        if (AudioCtx) {
          audioContextRef.current = new AudioCtx();
        }
      }
      
      const ctx = audioContextRef.current;
      if (!ctx) return;
      
      if (ctx.state === 'suspended') {
        ctx.resume();
      }
      
      const now = ctx.currentTime;

      if (type === 'entry') {
        const notes = [261.63, 329.63, 392.00, 523.25]; // C-Major Crystal chord
        notes.forEach((freq, idx) => {
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(freq, now + idx * 0.1);
          
          gain.gain.setValueAtTime(0.12, now + idx * 0.1);
          gain.gain.exponentialRampToValueAtTime(0.01, now + idx * 0.1 + 0.4);
          
          osc.connect(gain);
          gain.connect(ctx.destination);
          
          osc.start(now + idx * 0.1);
          osc.stop(now + idx * 0.1 + 0.45);
        });
      } else if (type === 'tp') {
        const freqs = [880.00, 1318.51]; // Double glass bell ring
        freqs.forEach((freq, idx) => {
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(freq, now + idx * 0.05);
          
          gain.gain.setValueAtTime(0.15, now + idx * 0.05);
          gain.gain.exponentialRampToValueAtTime(0.01, now + idx * 0.05 + 0.6);
          
          osc.connect(gain);
          gain.connect(ctx.destination);
          
          osc.start(now + idx * 0.05);
          osc.stop(now + idx * 0.05 + 0.65);
        });
      } else if (type === 'be') {
        // Radar sweep
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(600, now);
        osc.frequency.exponentialRampToValueAtTime(1200, now + 0.28);
        
        gain.gain.setValueAtTime(0.1, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
        
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now);
        osc.stop(now + 0.3);
      } else if (type === 'sl') {
        // Warm low sawtooth sweep
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(180, now);
        osc.frequency.linearRampToValueAtTime(110, now + 0.45);
        
        const filter = ctx.createBiquadFilter();
        filter.type = 'lowpass';
        filter.frequency.setValueAtTime(280, now);
        
        gain.gain.setValueAtTime(0.08, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.48);
        
        osc.connect(filter);
        filter.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now);
        osc.stop(now + 0.5);
      }
    } catch (e) {
      console.error("Synthesizer failed:", e);
    }
  };

  // Poll server state
  const fetchStateData = async () => {
    if (!apiUrl) return;
    try {
      // 1. Fetch Wallet Stats
      const walletRes = await fetch(`${apiUrl}/api/wallet`);
      if (walletRes.ok) {
        const walletData = await walletRes.json();
        setWallet(walletData);
        setIsLoading(false);

        // Sound triggers based on state changes
        const historyCount = walletData.trade_history ? walletData.trade_history.length : 0;
        if (lastHistoryCount.current > 0 && historyCount > lastHistoryCount.current) {
          const lastTrade = walletData.trade_history[historyCount - 1];
          if (lastTrade.exit_reason === 'Take Profit Hit') {
            playSynthSound('tp');
          } else if (lastTrade.exit_reason === 'Stop Loss Hit') {
            playSynthSound('sl');
          } else {
            playSynthSound('be');
          }
        }
        lastHistoryCount.current = historyCount;

        // Position entry sound trigger
        const activeKeys = walletData.active_positions ? Object.keys(walletData.active_positions) : [];
        if (lastActiveKeys.current.length > 0) {
          activeKeys.forEach(k => {
            if (!lastActiveKeys.current.includes(k)) {
              playSynthSound('entry');
            }
          });
        }
        lastActiveKeys.current = activeKeys;

        // Break-even transition sound trigger
        activeKeys.forEach(symbol => {
          const pos = walletData.active_positions[symbol];
          if (pos.break_even_activated && !beActivatedSymbols.current.includes(symbol)) {
            playSynthSound('be');
            beActivatedSymbols.current.push(symbol);
          }
        });
      }

      // 2. Fetch Scanner State
      const scannerRes = await fetch(`${apiUrl}/api/scanner`);
      if (scannerRes.ok) {
        const scannerData = await scannerRes.json();
        setScanner(scannerData);
      }
    } catch (error) {
      console.error("Fetch Synch Error:", error);
    }
  };

  // Poll terminal logs
  const fetchTerminalLogs = async () => {
    if (!apiUrl || activeTab !== 'terminal') return;
    try {
      const res = await fetch(`${apiUrl}/api/logs`);
      if (res.ok) {
        const data = await res.json();
        setLogs(data.logs || '');
      }
    } catch (err) {
      console.error("fetchTerminalLogs error:", err);
    }
  };

  // Poll settings
  const fetchSettings = async () => {
    if (!apiUrl) return;
    try {
      const res = await fetch(`${apiUrl}/api/settings`);
      if (res.ok) {
        const data = await res.json();
        setSettings(data);
      }
    } catch (err) {
      console.error(err);
    }
  };

  // Settings form submission
  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!apiUrl) return;
    setIsSaving(true);
    setSaveStatus(null);
    try {
      const res = await fetch(`${apiUrl}/api/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          initial_balance: settings.initial_balance,
          risk_per_trade: settings.risk_per_trade
        })
      });
      if (res.ok) {
        setSaveStatus('success');
        fetchStateData();
      } else {
        setSaveStatus('error');
      }
    } catch (err) {
      setSaveStatus('error');
    } finally {
      setIsSaving(false);
      setTimeout(() => setSaveStatus(null), 4000);
    }
  };

  // Setup loop pollers
  useEffect(() => {
    if (!apiUrl) return;
    fetchSettings();
    fetchStateData();
    fetchTerminalLogs();

    const stateInterval = setInterval(fetchStateData, 4500);
    const logsInterval = setInterval(fetchTerminalLogs, 3000);

    return () => {
      clearInterval(stateInterval);
      clearInterval(logsInterval);
    };
  }, [apiUrl, activeTab]);

  // Handle Chart.js drawing
  useEffect(() => {
    if (activeTab !== 'overview' || isLoading) return;

    // 1. Draw Equity Curve Chart
    if (chartRef.current) {
      const ctx = chartRef.current.getContext('2d');
      if (ctx) {
        if (equityChartInstance.current) {
          equityChartInstance.current.destroy();
        }

        const equityPoints = [wallet.initial_balance];
        let runningBal = wallet.initial_balance;
        wallet.trade_history.forEach(t => {
          runningBal += t.pnl;
          equityPoints.push(runningBal);
        });

        const labels = equityPoints.map((_, i) => i === 0 ? "Initial" : `T${i}`);
        const gradient = ctx.createLinearGradient(0, 0, 0, 240);
        gradient.addColorStop(0, 'rgba(0, 217, 255, 0.2)');
        gradient.addColorStop(1, 'rgba(0, 217, 255, 0.0)');

        equityChartInstance.current = new Chart(ctx, {
          type: 'line',
          data: {
            labels: labels,
            datasets: [{
              label: 'Portfolio Equity ($)',
              data: equityPoints,
              borderColor: '#00d9ff',
              borderWidth: 2,
              pointBackgroundColor: '#090d16',
              pointBorderColor: '#00d9ff',
              pointHoverRadius: 5,
              fill: true,
              backgroundColor: gradient,
              tension: 0.2
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              x: { grid: { display: false }, ticks: { color: '#64748b', font: { size: 9 } } },
              y: { grid: { color: 'rgba(255, 255, 255, 0.04)' }, ticks: { color: '#64748b', font: { size: 9 } } }
            }
          }
        });
      }
    }

    // 2. Draw Donut breakdown Chart
    if (donutRef.current) {
      const ctx = donutRef.current.getContext('2d');
      if (ctx) {
        if (donutChartInstance.current) {
          donutChartInstance.current.destroy();
        }

        const isEmpty = wallet.wins === 0 && wallet.losses === 0 && wallet.break_evens === 0;
        const chartData = isEmpty ? [1] : [wallet.wins, wallet.losses, wallet.break_evens];
        const chartColors = isEmpty ? ['rgba(255,255,255,0.06)'] : ['#10b981', '#f43f5e', '#00d9ff'];
        const chartLabels = isEmpty ? ['No Trades'] : ['TP Hits', 'Stop Losses', 'Break-Evens'];

        donutChartInstance.current = new Chart(ctx, {
          type: 'doughnut',
          data: {
            labels: chartLabels,
            datasets: [{
              data: chartData,
              backgroundColor: chartColors,
              borderWidth: 0,
              hoverOffset: 4
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            cutout: '72%'
          }
        });
      }
    }
  }, [activeTab, isLoading, wallet.trade_history]);

  // Load TradingView widget when asset selected
  useEffect(() => {
    if (activeTab === 'scanner' && selectedSymbol && (window as any).TradingView) {
      new (window as any).TradingView.widget({
        "width": "100%",
        "height": 450,
        "symbol": "BINANCE:" + selectedSymbol,
        "interval": "60",
        "timezone": "Etc/UTC",
        "theme": "dark",
        "style": "1",
        "locale": "en",
        "enable_publishing": false,
        "hide_side_toolbar": false,
        "allow_symbol_change": true,
        "container_id": "tv_chart_container"
      });
    }
  }, [selectedSymbol, activeTab]);

  // Auto scroll terminal logs
  useEffect(() => {
    if (activeTab === 'terminal' && terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
    }
  }, [logs, activeTab]);

  // Select asset for TV chart in matrix
  const handleSelectAsset = (symbol: string) => {
    setSelectedSymbol(symbol);
    setTimeout(() => {
      const el = document.getElementById('tv-chart-container-box');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
  };

  // Copy Logs to Clipboard
  const handleCopyLogs = () => {
    if (terminalRef.current) {
      navigator.clipboard.writeText(terminalRef.current.innerText).then(() => {
        alert("Terminal logs successfully copied to clipboard!");
      });
    }
  };

  // CSV Exporter
  const handleExportCSV = () => {
    if (wallet.trade_history.length === 0) return;
    let csvContent = "data:text/csv;charset=utf-8,";
    csvContent += "Asset,Direction,Entry Price,Exit Price,Exit Reason,PnL (USD),Closed At\\r\\n";
    
    wallet.trade_history.forEach(trade => {
      const row = [
        trade.symbol,
        trade.direction,
        trade.entry,
        trade.exit,
        trade.exit_reason,
        trade.pnl,
        trade.exit_time
      ].join(",");
      csvContent += row + "\\r\\n";
    });
    
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `SMC_Futures_TradeLedger_${new Date().toISOString().slice(0,10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // Filter Assets State
  const filteredAssets = Object.entries(scanner.assets).filter(([symbol]) => 
    symbol.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex-1 flex flex-col md:flex-row min-h-screen bg-[#070b13] text-[#e2e8f0]">
      
      {/* Collapsible Sidebar Navigation */}
      <aside 
        id="sidebar" 
        className="bg-slate-950/40 border-r border-white/5 flex flex-col justify-between transition-all duration-300 p-4 relative" 
        style={{ width: isSidebarCollapsed ? '72px' : '240px' }}
      >
        <div className="space-y-2">
          <button 
            onClick={() => setActiveTab('overview')} 
            className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition ${activeTab === 'overview' ? 'bg-[#00d9ff]/10 text-[#00d9ff] border border-[#00d9ff]/20' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`}
          >
            <Wallet className="h-5 w-5" />
            {!isSidebarCollapsed && <span className="sidebar-text">Overview</span>}
          </button>
          
          <button 
            onClick={() => setActiveTab('scanner')} 
            className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition ${activeTab === 'scanner' ? 'bg-[#00d9ff]/10 text-[#00d9ff] border border-[#00d9ff]/20' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`}
          >
            <Activity className="h-5 w-5" />
            {!isSidebarCollapsed && <span className="sidebar-text">Market Scanner</span>}
          </button>

          <button 
            onClick={() => setActiveTab('history')} 
            className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition ${activeTab === 'history' ? 'bg-[#00d9ff]/10 text-[#00d9ff] border border-[#00d9ff]/20' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`}
          >
            <History className="h-5 w-5" />
            {!isSidebarCollapsed && <span className="sidebar-text">Trade History</span>}
          </button>

          <button 
            onClick={() => setActiveTab('terminal')} 
            className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition ${activeTab === 'terminal' ? 'bg-[#10b981]/10 text-[#10b981] border border-[#10b981]/20' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`}
          >
            <Terminal className="h-5 w-5" />
            {!isSidebarCollapsed && <span className="sidebar-text">Terminal Logs</span>}
          </button>

          <button 
            onClick={() => setActiveTab('settings')} 
            className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium w-full transition ${activeTab === 'settings' ? 'bg-[#00d9ff]/10 text-[#00d9ff] border border-[#00d9ff]/20' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`}
          >
            <Settings className="h-5 w-5" />
            {!isSidebarCollapsed && <span className="sidebar-text">Settings</span>}
          </button>
        </div>

        {/* Toggle Button */}
        <button 
          onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)} 
          className="absolute -right-3 top-1/2 -translate-y-1/2 h-6 w-6 rounded-full bg-slate-900 border border-white/10 flex items-center justify-center hover:bg-slate-800 shadow-md text-slate-400 hover:text-white transition cursor-pointer z-50"
        >
          {isSidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </aside>

      {/* Main Workspace Area */}
      <main className="flex-1 p-6 overflow-y-auto">
        
        {/* Consecutive Losses Warning Banner (Pulsing Red) */}
        {wallet.consecutive_losses_alert && (
          <div id="drawdown-warning" className="mb-6 rounded-xl border border-red-500/30 bg-red-950/25 p-4 flex items-center gap-3 animate-pulse">
            <div className="h-10 w-10 rounded-lg bg-red-500/20 flex items-center justify-center text-red-500 shrink-0">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-red-400">🚨 RISK WARNING: 4 CONSECUTIVE LOSSES DETECTED!</h4>
              <p className="text-xs text-red-300/80 leading-relaxed">The bot has closed 4 consecutive trades with losses in this session. Market conditions may be unstable. Trading remains active, please monitor closely.</p>
            </div>
          </div>
        )}

        {/* Tab Content Dispatcher */}
        {isLoading ? (
          <div className="flex-1 flex items-center justify-center flex-col gap-3 py-40">
            <RefreshCw className="h-10 w-10 text-[#00d9ff] animate-spin" />
            <span className="text-xs text-slate-500">Connecting to secure local back-end...</span>
          </div>
        ) : (
          <div>
            
            {/* TAB 1: OVERVIEW */}
            {activeTab === 'overview' && (
              <div className="space-y-6">
                
                {/* KPI metrics cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                  
                  <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs text-slate-400">Account Balance</span>
                      <h3 className="text-2xl font-bold font-mono text-white mt-1">${wallet.balance.toFixed(2)}</h3>
                      <span className="text-[10px] text-slate-500">Initial: ${wallet.initial_balance.toFixed(2)}</span>
                    </div>
                    <div className="h-11 w-11 rounded-xl bg-[#00d9ff]/10 flex items-center justify-center">
                      <Wallet className="h-6 w-6 text-[#00d9ff]" />
                    </div>
                  </div>

                  <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs text-slate-400">Net ROI PnL</span>
                      <h3 className={`text-2xl font-bold font-mono mt-1 ${wallet.net_pnl_usd >= 0 ? 'text-[#10b981]' : 'text-[#f43f5e]'}`}>
                        {wallet.net_pnl_usd >= 0 ? '+' : ''}${wallet.net_pnl_usd.toFixed(2)}
                      </h3>
                      <span className={`text-[10px] ${wallet.net_pnl_usd >= 0 ? 'text-[#10b981]' : 'text-[#f43f5e]'}`}>
                        {wallet.net_pnl_usd >= 0 ? '▲' : '▼'} {wallet.net_pnl_percent.toFixed(2)}%
                      </span>
                    </div>
                    <div className={`h-11 w-11 rounded-xl flex items-center justify-center ${wallet.net_pnl_usd >= 0 ? 'bg-[#10b981]/10 text-[#10b981]' : 'bg-[#f43f5e]/10 text-[#f43f5e]'}`}>
                      {wallet.net_pnl_usd >= 0 ? <TrendingUp className="h-6 w-6" /> : <TrendingDown className="h-6 w-6" />}
                    </div>
                  </div>

                  <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs text-slate-400">Direct Win Rate</span>
                      <h3 className="text-2xl font-bold font-mono text-[#00d9ff] mt-1">{wallet.direct_win_rate}%</h3>
                      <span className="text-[10px] text-slate-500">Wins: {wallet.wins} | Losses: {wallet.losses}</span>
                    </div>
                    <div className="h-11 w-11 rounded-xl bg-[#00d9ff]/10 flex items-center justify-center">
                      <PieIcon className="h-6 w-6 text-[#00d9ff]" />
                    </div>
                  </div>

                  <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs text-slate-400">Activity Matrix</span>
                      <h3 className="text-2xl font-bold font-mono text-white mt-1">{wallet.total_trades} Trades</h3>
                      <span className="text-[10px] text-slate-500">Scratches (BE): {wallet.break_evens}</span>
                    </div>
                    <div className="h-11 w-11 rounded-xl bg-white/5 flex items-center justify-center">
                      <Activity className="h-6 w-6 text-slate-400" />
                    </div>
                  </div>

                </div>

                {/* Chart & Ratio Panel */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                  
                  <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-5 lg:col-span-2">
                    <h3 className="text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2">
                      <LineChart className="h-4 w-4 text-[#00d9ff]" />
                      Live Performance Equity Tracker
                    </h3>
                    <div className="h-60 relative">
                      <canvas ref={chartRef} id="equityChart"></canvas>
                    </div>
                  </div>

                  <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-5 flex flex-col justify-between">
                    <div>
                      <h3 className="text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2">
                        <PieIcon className="h-4 w-4 text-[#00d9ff]" />
                        Outcome Ratio Breakdown
                      </h3>
                      <div className="h-40 relative flex items-center justify-center">
                        <canvas ref={donutRef} id="ratioChart"></canvas>
                      </div>
                    </div>
                    <div className="space-y-1.5 text-xs border-t border-white/5 pt-3 mt-3">
                      <div className="flex justify-between text-[#10b981] font-mono">
                        <span>Take Profits (TP)</span>
                        <span>{wallet.wins}</span>
                      </div>
                      <div className="flex justify-between text-[#f43f5e] font-mono">
                        <span>Stop Losses (SL)</span>
                        <span>{wallet.losses}</span>
                      </div>
                      <div className="flex justify-between text-[#00d9ff] font-mono">
                        <span>Break-Evens (BE)</span>
                        <span>{wallet.break_evens}</span>
                      </div>
                    </div>
                  </div>

                </div>

                {/* Active Positions Table */}
                <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl overflow-hidden">
                  <div className="px-5 py-4 border-b border-white/5 bg-slate-950/20 flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Active Positions ({wallet.active_positions_count})</h3>
                    <span className="px-2 py-0.5 text-[9px] font-mono font-bold bg-[#00d9ff]/15 text-[#00d9ff] rounded-md border border-[#00d9ff]/20">REAL-TIME MONITOR</span>
                  </div>
                  
                  <div className="overflow-x-auto">
                    {wallet.active_positions_count === 0 ? (
                      <div className="p-8 text-center text-slate-500 font-sans">
                        <Shield className="h-10 w-10 text-slate-800 mx-auto mb-2" />
                        <p className="text-xs">No active positions open. The engine is monitoring the markets.</p>
                      </div>
                    ) : (
                      <table className="w-full text-left border-collapse text-xs font-mono">
                        <thead>
                          <tr className="bg-slate-950/40 text-slate-400 uppercase tracking-wider text-[9px] border-b border-white/5">
                            <th className="py-3 px-4">Asset</th>
                            <th className="py-3 px-4">Direction</th>
                            <th className="py-3 px-4">Entry Price</th>
                            <th className="py-3 px-4">Stop Loss</th>
                            <th className="py-3 px-4">Take Profit</th>
                            <th className="py-3 px-4">BE Trigger</th>
                            <th className="py-3 px-4">Protection</th>
                            <th className="py-3 px-4">Margin Locked</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5 text-slate-300">
                          {Object.entries(wallet.active_positions).map(([symbol, pos]) => (
                            <tr key={symbol} className="hover:bg-white/3 font-mono">
                              <td className="py-3 px-4 font-bold text-white">{symbol}</td>
                              <td className="py-3 px-4">
                                {pos.direction === 'LONG' ? (
                                  <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#10b981]/15 text-[#10b981] border border-[#10b981]/20">LONG</span>
                                ) : (
                                  <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#f43f5e]/15 text-[#f43f5e] border border-[#f43f5e]/20">SHORT</span>
                                )}
                              </td>
                              <td className="py-3 px-4">{pos.entry.toFixed(4)}</td>
                              <td className="py-3 px-4 text-[#f43f5e] font-semibold">{pos.stop_loss.toFixed(4)}</td>
                              <td className="py-3 px-4 text-[#10b981] font-semibold">{pos.take_profit.toFixed(4)}</td>
                              <td className="py-3 px-4 text-[#00d9ff] font-semibold">{pos.be_trigger.toFixed(4)}</td>
                              <td className="py-3 px-4">
                                {pos.break_even_activated ? (
                                  <span className="flex items-center gap-1 text-[#00d9ff] text-[10px]">
                                    <Shield className="h-3.5 w-3.5" /> Risk Free
                                  </span>
                                ) : (
                                  <span className="text-slate-500 text-[10px]">Standard SL</span>
                                )}
                              </td>
                              <td className="py-3 px-4 text-white font-bold">${pos.risk.toFixed(2)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}
                  </div>
                </div>

              </div>
            )}

            {/* TAB 2: MARKET SCANNER */}
            {activeTab === 'scanner' && (
              <div className="space-y-6">
                
                {/* Dynamic TradingView Widget Box */}
                <div 
                  id="tv-chart-container-box" 
                  className={`bg-slate-900/50 backdrop-blur rounded-2xl p-5 border border-[#00d9ff]/20 shadow-lg shadow-[#00d9ff]/5 ${selectedSymbol ? '' : 'hidden'}`}
                >
                  <div className="flex items-center justify-between mb-4 border-b border-white/5 pb-3">
                    <div className="flex items-center gap-2">
                      <LineChart className="h-5 w-5 text-[#00d9ff]" />
                      <h4 className="text-sm font-bold text-white uppercase tracking-wider">TradingView Live Feed: <span className="text-[#00d9ff] font-extrabold">{selectedSymbol}</span></h4>
                    </div>
                    <button 
                      onClick={() => setSelectedSymbol(null)} 
                      className="px-3 py-1.5 rounded-lg bg-rose-500/10 text-rose-400 border border-rose-500/20 hover:bg-rose-500/20 text-xs font-bold uppercase transition"
                    >
                      Close Chart
                    </button>
                  </div>
                  <div className="w-full rounded-xl overflow-hidden border border-white/5 bg-[#090d16]" style={{ height: '450px' }}>
                    <div id="tv_chart_container" className="h-full w-full"></div>
                  </div>
                </div>

                <div className="bg-slate-900/50 backdrop-blur rounded-2xl p-5">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
                    <div>
                      <h3 className="text-base font-bold text-white">Top 50 Cryptocurrency Markets</h3>
                      <p className="text-xs text-slate-400 mt-1 font-mono">Binance Futures Live Trend and FVG Detection Matrix (Click on cards to load Interactive TradingView Chart)</p>
                    </div>
                    <div className="flex flex-col sm:flex-row items-center gap-3">
                      {/* Live Search Input */}
                      <div className="flex items-center gap-2 bg-slate-950/40 border border-white/5 px-3 py-1.5 rounded-xl text-xs w-48 sm:w-64">
                        <Search className="h-3.5 w-3.5 text-slate-500" />
                        <input 
                          value={searchQuery}
                          onChange={(e) => setSearchQuery(e.target.value)}
                          type="text" 
                          placeholder="Filter asset (e.g. BTC, SOL)..." 
                          className="bg-transparent border-none text-white outline-none w-full" 
                        />
                      </div>
                      <div className="bg-slate-950/40 border border-white/5 px-3 py-2 rounded-xl text-[10px] font-mono text-slate-400 flex items-center gap-2">
                        <RefreshCw className="h-3.5 w-3.5 text-[#00d9ff] animate-spin" />
                        <span>Last scan: <b className="text-white">{scanner.last_scan}</b></span>
                      </div>
                    </div>
                  </div>

                  <div id="scanner-grid" className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
                    {filteredAssets.map(([symbol, asset]) => {
                      const displayName = symbol.replace('USDT', '');
                      const trendClass = asset.trend === 'STRONG_BULLISH' ? 'text-[#10b981] bg-[#10b981]/10 border-[#10b981]/20' : asset.trend === 'STRONG_BEARISH' ? 'text-[#f43f5e] bg-[#f43f5e]/10 border-[#f43f5e]/20' : 'text-slate-400 bg-slate-400/5 border-slate-400/10';
                      const statusBadgeClass = asset.status === 'POSITION_OPEN' ? 'bg-[#00d9ff]/15 text-[#00d9ff] border-[#00d9ff]/20' : 'bg-[#10b981]/15 text-[#10b981] border-[#10b981]/20';
                      
                      return (
                        <div 
                          key={symbol}
                          onClick={() => handleSelectAsset(symbol)}
                          className={`bg-white/[0.02] hover:bg-white/[0.05] rounded-xl p-4 border border-white/5 flex flex-col justify-between transition-all duration-300 cursor-pointer ${selectedSymbol === symbol ? 'border-[#00d9ff] bg-[#00d9ff]/5' : ''}`}
                        >
                          <div className="flex items-center justify-between border-b border-white/5 pb-2.5 mb-2.5">
                            <span className="font-extrabold text-sm text-white font-mono">{displayName}</span>
                            <span className="text-[10px] font-bold text-[#00d9ff] flex items-center gap-0.5">Chart <ChevronRight className="h-3 w-3" /></span>
                          </div>
                          <div className="my-2 space-y-1.5 text-xs font-mono">
                            <div className="flex justify-between">
                              <span className="text-slate-500 text-[10px]">Price:</span>
                              <span className="text-slate-100">${asset.last_price.toFixed(4)}</span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-slate-500 text-[10px]">SMC Trend:</span>
                              <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold border ${trendClass}`}>
                                {asset.trend === 'STRONG_BULLISH' ? 'Bullish' : asset.trend === 'STRONG_BEARISH' ? 'Bearish' : 'Ranging'}
                              </span>
                            </div>
                          </div>
                          <div className="mt-4 pt-2.5 border-t border-white/5 flex items-center justify-between">
                            <span className="text-[9px] font-mono text-slate-500 font-bold">ENGINE STATUS</span>
                            <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold border font-mono ${statusBadgeClass}`}>
                              {asset.status === 'POSITION_OPEN' ? 'Position Open' : 'Scanning'}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

              </div>
            )}

            {/* TAB 3: HISTORY */}
            {activeTab === 'history' && (
              <div className="space-y-6">
                <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl overflow-hidden">
                  <div className="px-5 py-4 border-b border-white/5 bg-slate-950/20 flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Closed Executions Ledger</h3>
                    {wallet.trade_history.length > 0 && (
                      <button 
                        onClick={handleExportCSV} 
                        className="flex items-center gap-1.5 px-3 py-1.5 bg-[#00d9ff]/10 hover:bg-[#00d9ff]/20 text-[#00d9ff] border border-[#00d9ff]/20 rounded-lg text-xs font-bold uppercase transition"
                      >
                        <Download className="h-3.5 w-3.5" />
                        Export Trade ledger
                      </button>
                    )}
                  </div>
                  
                  <div className="overflow-x-auto">
                    {wallet.trade_history.length === 0 ? (
                      <div className="p-8 text-center text-slate-500 font-sans">
                        <History className="h-10 w-10 text-slate-800 mx-auto mb-2" />
                        <p className="text-xs">No closed executions recorded in this session yet.</p>
                      </div>
                    ) : (
                      <table className="w-full text-left border-collapse text-xs font-mono">
                        <thead>
                          <tr className="bg-slate-950/40 text-slate-400 uppercase tracking-wider text-[9px] border-b border-white/5">
                            <th className="py-3 px-4">Asset</th>
                            <th className="py-3 px-4">Direction</th>
                            <th className="py-3 px-4">Entry Price</th>
                            <th className="py-3 px-4">Exit Price</th>
                            <th className="py-3 px-4">Exit Reason</th>
                            <th className="py-3 px-4">Profit/Loss</th>
                            <th className="py-3 px-4">Close Timestamp</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5 text-slate-300">
                          {wallet.trade_history.slice().reverse().map((t, idx) => {
                            const pnlColor = t.pnl > 0 ? 'text-[#10b981]' : t.pnl === 0 ? 'text-[#00d9ff]' : 'text-[#f43f5e]';
                            const pnlSign = t.pnl > 0 ? '+' : '';
                            const reasonClass = t.exit_reason === 'Take Profit Hit' ? 'bg-[#10b981]/15 text-[#10b981] border border-[#10b981]/20 font-bold' : t.exit_reason === 'Break-Even Hit' ? 'bg-[#00d9ff]/15 text-[#00d9ff] border border-[#00d9ff]/20 font-bold' : 'bg-[#f43f5e]/15 text-[#f43f5e] border border-[#f43f5e]/20 font-bold';
                            
                            return (
                              <tr key={idx} className="hover:bg-white/3 font-mono border-b border-white/5">
                                <td className="py-3 px-4 font-bold text-white">{t.symbol}</td>
                                <td className="py-3 px-4">
                                  {t.direction === 'LONG' ? (
                                    <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#10b981]/15 text-[#10b981] border border-[#10b981]/20">LONG</span>
                                  ) : (
                                    <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#f43f5e]/15 text-[#f43f5e] border border-[#f43f5e]/20">SHORT</span>
                                  )}
                                </td>
                                <td className="py-3 px-4">{t.entry.toFixed(4)}</td>
                                <td className="py-3 px-4">{t.exit.toFixed(4)}</td>
                                <td className="py-3 px-4">
                                  <span className={`px-1.5 py-0.5 rounded text-[9px] ${reasonClass}`}>{t.exit_reason}</span>
                                </td>
                                <td className={`py-3 px-4 font-extrabold ${pnlColor}`}>{pnlSign}${t.pnl.toFixed(2)}</td>
                                <td className="py-3 px-4 text-slate-500 font-sans text-[10px]">{t.exit_time}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 4: LIVE TERMINAL LOGS */}
            {activeTab === 'terminal' && (
              <div className="space-y-6">
                <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl overflow-hidden flex flex-col h-[520px]">
                  <div className="px-5 py-3 border-b border-[#10b981]/20 flex items-center justify-between bg-black/60">
                    <div className="flex items-center gap-2">
                      <span className="h-3 w-3 rounded-full bg-red-500"></span>
                      <span className="h-3 w-3 rounded-full bg-yellow-500"></span>
                      <span className="h-3 w-3 rounded-full bg-green-500"></span>
                      <span className="text-[10px] text-emerald-400 font-mono tracking-widest uppercase ml-2">SMC_SYSTEM_SHELL_v11.0</span>
                    </div>
                    <button 
                      onClick={handleCopyLogs} 
                      className="flex items-center gap-1.5 px-3 py-1.5 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 rounded-lg text-[10px] font-mono font-bold uppercase transition cursor-pointer"
                    >
                      <Copy className="h-3.5 w-3.5" />
                      Copy Shell Logs
                    </button>
                  </div>
                  
                  <div 
                    ref={terminalRef} 
                    className="flex-1 p-5 overflow-y-auto font-mono text-emerald-400 text-xs font-medium space-y-1 leading-relaxed bg-black/95 select-text"
                  >
                    {logs.split('\\n').map((line, idx) => {
                      if (!line.trim()) return null;
                      let colorClass = 'text-emerald-400';
                      if (line.includes('[Warning]') || line.includes('moved to BE')) {
                        colorClass = 'text-yellow-400';
                      } else if (line.includes('[Error]') || line.includes('CRITICAL')) {
                        colorClass = 'text-red-400';
                      } else if (line.includes('Opened LONG') || line.includes('Take Profit Hit')) {
                        colorClass = 'text-emerald-300 font-bold';
                      } else if (line.includes('[Exits]')) {
                        colorClass = 'text-cyan-400';
                      } else if (line.includes('[System]')) {
                        colorClass = 'text-white font-semibold';
                      }
                      return (
                        <div key={idx} className={colorClass}>
                          <span className="text-emerald-600/60 select-none mr-2">$</span>
                          {line}
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 5: SETTINGS */}
            {activeTab === 'settings' && (
              <div className="max-w-2xl mx-auto space-y-6">
                
                <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-6 space-y-6">
                  <div className="flex items-center gap-3 border-b border-white/5 pb-4">
                    <Sliders className="h-5 w-5 text-[#00d9ff]" />
                    <h3 className="text-base font-bold text-white">Engine Allocation Parameters</h3>
                  </div>

                  <form onSubmit={handleSaveSettings} className="space-y-4 text-sm font-sans">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="space-y-1.5">
                        <label className="text-xs text-slate-400">Account Size Allocation ($)</label>
                        <div className="flex items-center bg-slate-950/40 rounded-xl border border-white/5 px-3 py-2.5">
                          <span className="text-slate-500 font-mono text-xs mr-2">$</span>
                          <input 
                            type="number" 
                            step="any" 
                            required 
                            value={settings.initial_balance} 
                            onChange={(e) => setSettings({ ...settings, initial_balance: parseFloat(e.target.value) })}
                            className="bg-transparent border-none text-white outline-none w-full font-mono text-xs" 
                          />
                        </div>
                      </div>
                      <div className="space-y-1.5">
                        <label className="text-xs text-slate-400">Risk Allocation Per Trade ($)</label>
                        <div className="flex items-center bg-slate-950/40 rounded-xl border border-white/5 px-3 py-2.5">
                          <span className="text-slate-500 font-mono text-xs mr-2">$</span>
                          <input 
                            type="number" 
                            step="any" 
                            required 
                            value={settings.risk_per_trade} 
                            onChange={(e) => setSettings({ ...settings, risk_per_trade: parseFloat(e.target.value) })}
                            className="bg-transparent border-none text-white outline-none w-full font-mono text-xs" 
                          />
                        </div>
                      </div>
                    </div>

                    <div className="flex justify-end gap-3 items-center pt-3 border-t border-white/5">
                      {saveStatus === 'success' && (
                        <span className="text-xs font-mono text-[#10b981] font-bold">✓ Config saved. Restart bot to apply.</span>
                      )}
                      {saveStatus === 'error' && (
                        <span className="text-xs font-mono text-[#f43f5e] font-bold">✗ Failed to save settings.</span>
                      )}
                      <button 
                        type="submit" 
                        disabled={isSaving}
                        className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#00d9ff] to-[#10b981] text-slate-950 font-bold hover:shadow-lg hover:shadow-[#00d9ff]/20 transition duration-200 cursor-pointer text-xs disabled:opacity-50"
                      >
                        {isSaving ? 'Saving...' : 'Save Configurations'}
                      </button>
                    </div>
                  </form>
                </div>

                {/* Synthesizer Panel */}
                <div className="bg-slate-900/50 backdrop-blur border border-white/5 rounded-2xl p-6 space-y-4">
                  <div className="flex items-center gap-3 border-b border-white/5 pb-4">
                    <Bell className="h-5 w-5 text-[#00d9ff]" />
                    <h3 className="text-base font-bold text-white">Web Audio Synthesizer Interface</h3>
                  </div>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    This panel uses the advanced <b>Web Audio API</b> browser synthesizer engine. It generates high-fidelity trading sound harmonics directly on your hardware on state transitions. Click below to test individual wave frequencies.
                  </p>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
                    <button onClick={() => playSynthSound('entry')} className="py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#00d9ff]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer">
                      📢 New Entry (C-Major)
                    </button>
                    <button onClick={() => playSynthSound('tp')} className="py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#10b981]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer">
                      🔔 TP Hit (Double Ring)
                    </button>
                    <button onClick={() => playSynthSound('be')} className="py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#00d9ff]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer">
                      🛡️ BE Trigger (Radar)
                    </button>
                    <button onClick={() => playSynthSound('sl')} className="py-2 px-3 rounded-xl bg-slate-900 border border-white/5 hover:border-[#f43f5e]/30 text-xs text-slate-300 font-mono hover:text-white transition cursor-pointer">
                      🚨 SL Hit (Mellow Sweep)
                    </button>
                  </div>
                </div>

                {/* Security Shield */}
                <div className="bg-slate-900/50 backdrop-blur rounded-2xl p-6 border-cyan-500/10 shadow-lg shadow-[#00d9ff]/3">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-xl bg-[#00d9ff]/10 flex items-center justify-center">
                      <Shield className="h-5 w-5 text-[#00d9ff]" />
                    </div>
                    <div>
                      <h4 className="text-sm font-bold text-white">🔐 Telegram Security Shield Active</h4>
                      <p className="text-xs text-slate-400 mt-0.5 leading-relaxed">
                        Under elite quant security protocols, Telegram API tokens are kept 100% isolated on your hosting environment's <b>.env file</b>. They are never sent to or configurable through the web browser to prevent credential hijacking or scraping.
                      </p>
                    </div>
                  </div>
                </div>

              </div>
            )}

          </div>
        )}

      </main>
    </div>
  );
}
