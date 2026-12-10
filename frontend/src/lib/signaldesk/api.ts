// Typed fetch wrapper for docs/API_CONTRACTS.md (no auth — public demo route).

import type { EvidenceItem, OrderResult, Portfolio, Report, Snapshot, Stock } from "./types"

const BASE = `${import.meta.env.VITE_API_URL ?? "http://localhost:8000"}/api/v1/signaldesk`

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  })
  if (!res.ok) {
    let detail = `HTTP ${res.status}`
    try {
      const body = await res.json()
      detail = body.detail ?? detail
    } catch {
      // keep HTTP status detail
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () => req<{ status: string; mock_mode: boolean; model_id: string | null }>("/health"),
  universe: () =>
    req<{ featured: Stock[]; all: Stock[] }>("/universe"),
  snapshot: (symbol: string) =>
    req<Snapshot>(`/stocks/${encodeURIComponent(symbol)}/snapshot`),
  createReport: (symbol: string) =>
    req<Report>("/reports", {
      method: "POST",
      body: JSON.stringify({ symbol }),
    }),
  getReport: (id: string) => req<Report>(`/reports/${id}`),
  evidence: (id: string) =>
    req<{ items: EvidenceItem[] }>(`/reports/${id}/evidence`),
  shock: (id: string, kind: string) =>
    req<Report>(`/reports/${id}/shocks`, {
      method: "POST",
      body: JSON.stringify({ kind }),
    }),
  portfolio: () => req<Portfolio>("/portfolio"),
  order: (body: { symbol: string; side: string; quantity: number }) =>
    req<OrderResult>("/portfolio/orders", {
      method: "POST",
      body: JSON.stringify(body),
    }),
}
