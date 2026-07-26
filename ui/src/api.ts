import type { AlertDraft, DashboardSnapshot } from "./types";

export async function fetchDashboard(signal?: AbortSignal): Promise<DashboardSnapshot> {
  const response = await fetch("/api/v1/dashboard", { signal });
  if (!response.ok) {
    throw new Error(`Dashboard request failed with ${response.status}`);
  }
  return response.json() as Promise<DashboardSnapshot>;
}

export async function submitAlert(draft: AlertDraft): Promise<void> {
  const timestamp = new Date().toISOString();
  const response = await fetch("/api/v1/webhooks/tradingview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ...draft,
      version: "2",
      event_id: `console-${draft.symbol}-${crypto.randomUUID()}`,
      timestamp,
      order_id: `Console ${draft.intent}`,
    }),
  });
  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(payload?.detail ?? `Webhook request failed with ${response.status}`);
  }
}
