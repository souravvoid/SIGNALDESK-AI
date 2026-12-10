import { useState } from "react"
import type { Portfolio } from "../../lib/signaldesk/types"

interface Props {
  portfolio: Portfolio | null
  stocks: string[]
  message: string | null
  busy: boolean
  onOrder: (symbol: string, side: string, quantity: number) => void
}

const inr = (n: number) =>
  "₹" + n.toLocaleString("en-IN", { maximumFractionDigits: 0 })

export function PortfolioPanel({ portfolio, stocks, message, busy, onOrder }: Props) {
  const [symbol, setSymbol] = useState("RELIANCE")
  const [side, setSide] = useState("buy")
  const [qty, setQty] = useState("10")

  if (!portfolio) return null
  const rules = portfolio.rules

  return (
    <section className="sd-card">
      <p className="text-xs font-semibold tracking-widest" style={{ color: "var(--clay-muted)" }}>
        PAPER PORTFOLIO — DETERMINISTIC RULES, NO REAL MONEY
      </p>
      <h3 className="sd-display mt-2 text-2xl">
        Cash {inr(portfolio.cash_inr)} · Value {inr(portfolio.portfolio_value_inr)}
      </h3>
      <p className="mt-1 text-sm" style={{ color: "var(--clay-muted)" }}>
        Start ₹{rules.cash_start_inr.toLocaleString("en-IN")} · max {rules.max_positions}{" "}
        positions · max {rules.max_weight_pct}% per stock. The AI cannot
        override these — code rejects violations by name.
      </p>

      {portfolio.positions.length === 0 ? (
        <p className="mt-3 text-sm">No positions yet.</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {portfolio.positions.map((p) => (
            <li key={p.symbol} className="text-sm">
              <div className="flex justify-between">
                <span>
                  <strong>{p.symbol}</strong> × {p.quantity} @ avg{" "}
                  {inr(p.avg_cost_inr)}
                  {p.last_close_inr != null && (
                    <span style={{ color: "var(--clay-muted)" }}>
                      {" "}
                      · last {inr(p.last_close_inr)} ({p.last_close_as_of?.slice(0, 10)})
                    </span>
                  )}
                </span>
                <span>{p.weight_pct != null ? `${p.weight_pct}% of portfolio` : "—"}</span>
              </div>
              <div
                className="mt-1 h-2 rounded-full"
                style={{ background: "var(--clay-surface-card)" }}
              >
                <div
                  className="h-2 rounded-full"
                  style={{
                    width: `${Math.min(100, p.weight_pct ?? 0)}%`,
                    background:
                      (p.weight_pct ?? 0) > rules.max_weight_pct
                        ? "var(--clay-error)"
                        : "var(--clay-teal)",
                  }}
                />
              </div>
            </li>
          ))}
        </ul>
      )}

      <form
        className="mt-4 flex flex-wrap items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          onOrder(symbol, side, Number(qty))
        }}
      >
        <label className="text-sm">
          Symbol
          <select
            className="sd-input ml-2"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
          >
            {stocks.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm">
          Side
          <select
            className="sd-input ml-2"
            value={side}
            onChange={(e) => setSide(e.target.value)}
          >
            <option value="buy">Buy</option>
            <option value="sell">Sell</option>
          </select>
        </label>
        <label className="text-sm">
          Qty
          <input
            className="sd-input ml-2 w-24"
            type="number"
            min={1}
            value={qty}
            onChange={(e) => setQty(e.target.value)}
          />
        </label>
        <button type="submit" className="sd-btn-primary" disabled={busy}>
          Place paper order
        </button>
      </form>
      {message && <p className="mt-3 text-sm font-medium">{message}</p>}
    </section>
  )
}
