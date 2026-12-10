import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"
import type { Statistics } from "../../lib/signaldesk/types"

interface Props {
  series: { date: string; close: number }[]
  statistics: Statistics
}

export function PriceChart({ series, statistics }: Props) {
  if (!series.length) {
    return (
      <div className="sd-card">
        <p className="font-semibold">Price history unavailable</p>
        <p className="text-sm" style={{ color: "var(--clay-muted)" }}>
          No dated price series was retrieved for this symbol.
        </p>
      </div>
    )
  }
  const data = series.map((p) => ({
    date: p.date.slice(0, 10),
    close: Math.round(p.close * 100) / 100,
  }))
  const rets = Object.entries(statistics.returns_pct ?? {})
  return (
    <div className="sd-card">
      <div className="flex flex-wrap items-baseline gap-3">
        <h3 className="sd-display text-xl">Price — last {data.length} sessions</h3>
        <span className="text-sm" style={{ color: "var(--clay-muted)" }}>
          as of {statistics.last_close_as_of?.slice(0, 10)}
        </span>
      </div>
      <div className="mt-3 h-56">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="#e5e5e5" strokeDasharray="3 3" />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 11 }}
              minTickGap={40}
            />
            <YAxis
              domain={["auto", "auto"]}
              tick={{ fontSize: 11 }}
              width={70}
            />
            <Tooltip />
            <Line
              type="monotone"
              dataKey="close"
              stroke="#1a3a3a"
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-3 flex flex-wrap gap-2 text-sm">
        {rets.map(([k, v]) => (
          <span key={k} className="sd-badge">
            {k}: {v > 0 ? "+" : ""}
            {v}%
          </span>
        ))}
        <span className="sd-badge">Volatility: {statistics.volatility_pct ?? "—"}%</span>
        <span className="sd-badge">
          Max drawdown: {statistics.max_drawdown_pct ?? "—"}%
        </span>
      </div>
    </div>
  )
}
