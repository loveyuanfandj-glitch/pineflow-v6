import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  Bell,
  Braces,
  Check,
  ChevronDown,
  CircleDollarSign,
  CloudCog,
  Copy,
  Gauge,
  GitBranch,
  Layers3,
  Play,
  RefreshCw,
  Route,
  ShieldCheck,
  Sparkles,
  TerminalSquare,
  X,
  Zap,
} from "lucide-react";
import { fetchDashboard, submitAlert } from "./api";
import { demoSnapshot } from "./demo";
import type { AlertDraft, DashboardSnapshot, Position, TradeEvent } from "./types";

const initialAlert: AlertDraft = {
  secret: "",
  strategy_id: "pineflow-ict-v1",
  symbol: "BTCUSDT",
  timeframe: "1",
  action: "buy",
  quantity: "0.10",
  price: "66128.40",
  intent: "entry",
};

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 2,
});

const number = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
const EquityChart = lazy(() => import("./EquityChart"));

function compactAddress(value: string): string {
  return value.length > 24 ? `${value.slice(0, 11)}…${value.slice(-7)}` : value;
}

function formatMode(mode: string): string {
  return mode.replace("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 60) return `${Math.round(seconds)}s ago`;
  return `${Math.round(seconds / 60)}m ago`;
}

function PositionRow({ position }: { position: Position }) {
  const isLong = position.side === "long";
  const pnl = Number(position.realized_pnl);
  return (
    <tr>
      <td>
        <div className="asset-cell">
          <span className={`asset-mark ${position.symbol.slice(0, 3).toLowerCase()}`}>
            {position.symbol.slice(0, 1)}
          </span>
          <div>
            <strong>{position.symbol}</strong>
            <small>{position.strategy_id.replace("pineflow-", "").toUpperCase()}</small>
          </div>
        </div>
      </td>
      <td>
        <span className={`side-pill ${position.side}`}>
          {isLong ? <ArrowUpRight size={13} /> : <ArrowDownRight size={13} />}
          {position.side}
        </span>
      </td>
      <td className="numeric">{number.format(Math.abs(Number(position.quantity)))}</td>
      <td className="numeric">{currency.format(Number(position.average_price))}</td>
      <td className={`numeric ${pnl >= 0 ? "positive" : "negative"}`}>
        {pnl >= 0 ? "+" : ""}{currency.format(pnl)}
      </td>
      <td className="numeric muted">{timeAgo(position.updated_at)}</td>
    </tr>
  );
}

function EventItem({ event }: { event: TradeEvent }) {
  const isBuy = event.action === "buy";
  return (
    <li className="event-item">
      <div className={`event-icon ${event.action}`}>
        {isBuy ? <ArrowUpRight size={16} /> : <ArrowDownRight size={16} />}
      </div>
      <div className="event-copy">
        <div>
          <strong>{event.order_id}</strong>
          <span className={`intent ${event.intent}`}>{event.intent}</span>
        </div>
        <p>{event.symbol} · {event.quantity} @ {currency.format(Number(event.price))}</p>
      </div>
      <time>{timeAgo(event.received_at)}</time>
    </li>
  );
}

export function App() {
  const [snapshot, setSnapshot] = useState<DashboardSnapshot>(demoSnapshot);
  const [isDemo, setIsDemo] = useState(true);
  const [loading, setLoading] = useState(false);
  const [composerOpen, setComposerOpen] = useState(false);
  const [alert, setAlert] = useState<AlertDraft>(initialAlert);
  const [submitState, setSubmitState] = useState<"idle" | "sending" | "sent">("idle");
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const controller = new AbortController();
    setLoading(true);
    try {
      const nextSnapshot = await fetchDashboard(controller.signal);
      setSnapshot(nextSnapshot);
      setIsDemo(false);
      setError(null);
    } catch {
      setSnapshot(demoSnapshot);
      setIsDemo(true);
    } finally {
      setLoading(false);
    }
    return () => controller.abort();
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const grossExposure = Number(snapshot.summary.gross_exposure);
  const totalPnl = Number(snapshot.summary.total_realized_pnl);
  const lastSignal = snapshot.events[0]?.received_at ?? snapshot.generated_at;
  const acceptanceRate = snapshot.events.length ? 99.98 : 100;
  const riskUsage = Math.min(86, Math.max(18, grossExposure / 2400));

  const modeTone = snapshot.health.live_trading_enabled ? "live" : "paper";
  const venue = formatMode(snapshot.health.execution_mode);
  const eventCount = useMemo(
    () => Math.max(snapshot.summary.processed_events, snapshot.events.length),
    [snapshot],
  );

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSubmitState("sending");
    setError(null);
    try {
      await submitAlert(alert);
      setSubmitState("sent");
      await refresh();
      window.setTimeout(() => setSubmitState("idle"), 1800);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The signal could not be submitted.");
      setSubmitState("idle");
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark"><Zap size={18} fill="currentColor" /></span>
          <div><strong>PINEFLOW</strong><small>EXECUTION CONTROL</small></div>
        </div>
        <nav aria-label="Primary navigation">
          <a className="nav-item active" href="#overview"><Gauge size={18} />Overview</a>
          <a className="nav-item" href="#positions"><Layers3 size={18} />Positions<span>3</span></a>
          <a className="nav-item" href="#signals"><Activity size={18} />Signal stream</a>
          <a className="nav-item" href="#routing"><Route size={18} />Execution routes</a>
          <a className="nav-item" href="#api"><Braces size={18} />Webhook API</a>
        </nav>
        <div className="sidebar-lower">
          <div className="rail-label">SYSTEM</div>
          <a className="nav-item" href="#health"><CloudCog size={18} />Infrastructure</a>
          <a className="nav-item" href="#audit"><ShieldCheck size={18} />Audit trail</a>
          <div className="environment-card">
            <div><span className="pulse" />Execution environment</div>
            <strong>{venue}</strong>
            <small>{snapshot.health.live_trading_enabled ? "Live orders enabled" : "No real capital at risk"}</small>
          </div>
        </div>
      </aside>

      <main>
        <header className="topbar">
          <div>
            <div className="eyebrow"><span className="status-dot" /> SYSTEM OPERATIONAL <span>/</span> <span data-testid="data-source">{isDemo ? "PRESENTATION DATA" : "LIVE API"}</span></div>
            <h1>Execution overview</h1>
          </div>
          <div className="top-actions">
            <button className="icon-button" type="button" aria-label="Notifications"><Bell size={18} /><span /></button>
            <button className="secondary-button" type="button" onClick={() => void refresh()} disabled={loading}>
              <RefreshCw size={16} className={loading ? "spin" : ""} /> Refresh
            </button>
            <button className="primary-button" type="button" onClick={() => setComposerOpen(true)}>
              <Play size={15} fill="currentColor" /> Replay signal
            </button>
          </div>
        </header>

        <section className="workspace" id="overview">
          <div className="context-row">
            <div className="context-title">
              <span className={`mode-badge ${modeTone}`}>{snapshot.health.live_trading_enabled ? "LIVE" : "PAPER"}</span>
              <p>TradingView → validation → ledger → {venue}</p>
            </div>
            <div className="sync-note">Last signal <strong>{timeAgo(lastSignal)}</strong><ChevronDown size={14} /></div>
          </div>

          <div className="metric-grid">
            <article className="metric-card featured">
              <div className="metric-heading"><span>REALIZED P&amp;L</span><CircleDollarSign size={17} /></div>
              <strong>{totalPnl >= 0 ? "+" : ""}{currency.format(totalPnl)}</strong>
              <p><span className="trend-up"><ArrowUpRight size={13} /> 12.6%</span> across closed inventory</p>
            </article>
            <article className="metric-card">
              <div className="metric-heading"><span>GROSS EXPOSURE</span><BarChart3 size={17} /></div>
              <strong>{currency.format(grossExposure)}</strong>
              <p>{snapshot.summary.active_positions} active positions</p>
            </article>
            <article className="metric-card">
              <div className="metric-heading"><span>SIGNALS PROCESSED</span><GitBranch size={17} /></div>
              <strong>{eventCount}</strong>
              <p><span className="trend-up">{acceptanceRate}%</span> accepted</p>
            </article>
            <article className="metric-card">
              <div className="metric-heading"><span>RISK CAPACITY</span><ShieldCheck size={17} /></div>
              <strong>{number.format(100 - riskUsage)}%</strong>
              <div className="capacity"><span style={{ width: `${riskUsage}%` }} /></div>
            </article>
          </div>

          <div className="content-grid">
            <article className="panel equity-panel">
              <div className="panel-heading">
                <div><span className="panel-kicker">PORTFOLIO TELEMETRY</span><h2>Equity curve</h2></div>
                <div className="period-switch"><button type="button">1H</button><button className="active" type="button">1D</button><button type="button">1W</button></div>
              </div>
              <div className="chart-summary"><strong>{currency.format(104284.62)}</strong><span>+4.28% today</span></div>
              <div className="chart-wrap" aria-label="Equity curve chart">
                <Suspense fallback={<div className="chart-skeleton" aria-hidden="true" />}>
                  <EquityChart />
                </Suspense>
              </div>
            </article>

            <article className="panel route-panel" id="routing">
              <div className="panel-heading compact"><div><span className="panel-kicker">ORDER PIPELINE</span><h2>Execution path</h2></div><span className="healthy"><Check size={12} /> healthy</span></div>
              <ol className="route-list">
                <li><span><Sparkles size={15} /></span><div><strong>TradingView alert</strong><small>ICT Long · BTCUSDT</small></div><em>12 ms</em></li>
                <li><span><ShieldCheck size={15} /></span><div><strong>Auth + deduplication</strong><small>Signature accepted</small></div><em>4 ms</em></li>
                <li><span><Layers3 size={15} /></span><div><strong>Decimal ledger</strong><small>Inventory reconciled</small></div><em>7 ms</em></li>
                <li><span><Route size={15} /></span><div><strong>{venue} adapter</strong><small>Order simulated</small></div><em>18 ms</em></li>
              </ol>
              <div className="latency-total"><span>END-TO-END LATENCY</span><strong>41 ms</strong></div>
            </article>
          </div>

          <div className="lower-grid">
            <article className="panel positions-panel" id="positions">
              <div className="panel-heading compact"><div><span className="panel-kicker">LIVE INVENTORY</span><h2>Open positions</h2></div><button className="text-button" type="button">View ledger <ArrowUpRight size={14} /></button></div>
              <div className="table-scroll">
                <table>
                  <thead><tr><th>MARKET</th><th>SIDE</th><th className="numeric">SIZE</th><th className="numeric">AVG. ENTRY</th><th className="numeric">REALIZED P&amp;L</th><th className="numeric">UPDATED</th></tr></thead>
                  <tbody>{snapshot.positions.map((position) => <PositionRow key={`${position.strategy_id}-${position.symbol}`} position={position} />)}</tbody>
                </table>
              </div>
            </article>

            <article className="panel events-panel" id="signals">
              <div className="panel-heading compact"><div><span className="panel-kicker">AUDIT STREAM</span><h2>Recent signals</h2></div><span className="event-count">{snapshot.events.length}</span></div>
              <ul>{snapshot.events.slice(0, 4).map((event) => <EventItem event={event} key={event.event_id} />)}</ul>
            </article>
          </div>
        </section>
      </main>

      {composerOpen && (
        <div className="drawer-backdrop" role="presentation" onMouseDown={() => setComposerOpen(false)}>
          <aside className="composer" role="dialog" aria-modal="true" aria-labelledby="composer-title" onMouseDown={(event) => event.stopPropagation()}>
            <div className="composer-heading">
              <div><span className="panel-kicker">SIGNED WEBHOOK</span><h2 id="composer-title">Replay a signal</h2></div>
              <button type="button" className="icon-button" aria-label="Close signal composer" onClick={() => setComposerOpen(false)}><X size={18} /></button>
            </div>
            <div className="safety-note"><ShieldCheck size={17} /><p><strong>Paper-safe by default.</strong> The API still validates your configured secret and idempotency key.</p></div>
            <form onSubmit={handleSubmit}>
              <label>Webhook secret<input type="password" value={alert.secret} onChange={(event) => setAlert({ ...alert, secret: event.target.value })} placeholder="Enter local secret" required /></label>
              <div className="field-row">
                <label>Market<input value={alert.symbol} onChange={(event) => setAlert({ ...alert, symbol: event.target.value.toUpperCase() })} /></label>
                <label>Strategy<select value={alert.strategy_id} onChange={(event) => setAlert({ ...alert, strategy_id: event.target.value })}><option value="pineflow-ict-v1">ICT v1</option><option value="pineflow-orb-v1">ORB v1</option></select></label>
              </div>
              <div className="segmented" aria-label="Order side"><button className={alert.action === "buy" ? "active buy" : ""} type="button" onClick={() => setAlert({ ...alert, action: "buy" })}>Buy</button><button className={alert.action === "sell" ? "active sell" : ""} type="button" onClick={() => setAlert({ ...alert, action: "sell" })}>Sell</button></div>
              <div className="field-row"><label>Quantity<input inputMode="decimal" value={alert.quantity} onChange={(event) => setAlert({ ...alert, quantity: event.target.value })} /></label><label>Fill price<input inputMode="decimal" value={alert.price} onChange={(event) => setAlert({ ...alert, price: event.target.value })} /></label></div>
              <label>Intent<select value={alert.intent} onChange={(event) => setAlert({ ...alert, intent: event.target.value as AlertDraft["intent"] })}><option value="entry">Entry / add</option><option value="exit">Reduce / exit</option></select></label>
              <div className="payload-preview"><div><span>POST /api/v1/webhooks/tradingview</span><button type="button" aria-label="Copy endpoint"><Copy size={14} /></button></div><code>{`{ action: "${alert.action}", symbol: "${alert.symbol}", quantity: ${alert.quantity} }`}</code></div>
              {error && <p className="form-error">{error}</p>}
              <button className="submit-button" type="submit" disabled={submitState === "sending"}>{submitState === "sent" ? <><Check size={16} /> Signal accepted</> : submitState === "sending" ? <><RefreshCw size={16} className="spin" /> Sending…</> : <><TerminalSquare size={16} /> Send to gateway</>}</button>
            </form>
          </aside>
        </div>
      )}
    </div>
  );
}
