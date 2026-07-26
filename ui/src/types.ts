export type ExecutionMode = "paper" | "binance_futures" | "futu";
export type PositionSide = "long" | "short" | "flat";
export type AlertAction = "buy" | "sell";
export type OrderIntent = "entry" | "exit";

export interface Health {
  status: "ok";
  execution_mode: ExecutionMode;
  live_trading_enabled: boolean;
}

export interface DashboardSummary {
  processed_events: number;
  active_positions: number;
  total_realized_pnl: string;
  gross_exposure: string;
}

export interface Position {
  strategy_id: string;
  symbol: string;
  side: PositionSide;
  quantity: string;
  average_price: string;
  realized_pnl: string;
  updated_at: string;
}

export interface TradeEvent {
  event_id: string;
  strategy_id: string;
  symbol: string;
  timeframe: string;
  action: AlertAction;
  quantity: string;
  price: string;
  source_timestamp: string;
  received_at: string;
  order_id: string;
  intent: OrderIntent;
}

export interface DashboardSnapshot {
  generated_at: string;
  health: Health;
  summary: DashboardSummary;
  positions: Position[];
  events: TradeEvent[];
}

export interface AlertDraft {
  secret: string;
  strategy_id: string;
  symbol: string;
  timeframe: string;
  action: AlertAction;
  quantity: string;
  price: string;
  intent: OrderIntent;
}
