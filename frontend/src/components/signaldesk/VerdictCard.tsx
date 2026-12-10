import type { Claim, Verdict } from "../../lib/signaldesk/types"

interface Props {
  verdict: Verdict
  provenance: string
  heldByGuard?: boolean
  onCite?: (ids: string[]) => void
}

function Bar({ label, value, color }: { label: string; value: number; color: string }) {
  const pct = Math.round(value * 100)
  return (
    <div>
      <div className="flex justify-between text-sm">
        <span>{label}</span>
        <span>{pct}%</span>
      </div>
      <div className="h-3 rounded-full" style={{ background: "rgba(255,255,255,0.25)" }}>
        <div
          className="h-3 rounded-full"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
    </div>
  )
}

function Items({ claims, onCite }: { claims: Claim[]; onCite?: (ids: string[]) => void }) {
  return (
    <ul className="list-inside list-disc space-y-1 text-sm">
      {claims.map((c, i) => (
        <li key={i}>
          {c.text}{" "}
          {c.evidence_ids.map((eid) => (
            <button
              key={eid}
              type="button"
              className="sd-badge"
              onClick={() => onCite?.(c.evidence_ids)}
            >
              {eid}
            </button>
          ))}
        </li>
      ))}
    </ul>
  )
}

export function VerdictCard({ verdict, provenance, heldByGuard, onCite }: Props) {
  const pPct = Math.round(verdict.p_up_30d * 100)
  return (
    <section className="sd-feature sd-teal">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-xs font-semibold tracking-widest">JUDGE VERDICT · 30 TRADING DAYS</p>
        {provenance === "mock" && (
          <span
            className="sd-badge"
            style={{ background: "var(--clay-ochre)", color: "var(--clay-ink)" }}
          >
            MOCK — DEMO ANALYSIS
          </span>
        )}
        {heldByGuard && (
          <span
            className="sd-badge"
            style={{ background: "var(--clay-peach)", color: "var(--clay-ink)" }}
          >
            VERDICT HELD — UNCORROBORATED SHOCK
          </span>
        )}
      </div>
      <div className="mt-4 flex flex-wrap items-end gap-6">
        <div>
          <div className="sd-display text-6xl">{pPct}%</div>
          <p className="text-sm" style={{ color: "#a0a0a0" }}>
            probability of rising over next 30 trading days · lean:{" "}
            <strong>{verdict.direction}</strong>
          </p>
        </div>
        <div className="min-w-56 flex-1 space-y-2">
          <Bar label="Bull scenario" value={verdict.scenarios.bull} color="#a4d4c5" />
          <Bar label="Base scenario" value={verdict.scenarios.base} color="#fffaf0" />
          <Bar label="Bear scenario" value={verdict.scenarios.bear} color="#ff6b5a" />
        </div>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <div>
          <h4 className="font-semibold">Why</h4>
          <Items claims={verdict.reasons} onCite={onCite} />
        </div>
        <div>
          <h4 className="font-semibold">Risks</h4>
          <Items claims={verdict.risks} onCite={onCite} />
        </div>
      </div>
      {verdict.disagreement_notes.length > 0 && (
        <ul className="mt-3 list-inside list-disc text-sm" style={{ color: "#a0a0a0" }}>
          {verdict.disagreement_notes.map((n, i) => (
            <li key={i}>{n}</li>
          ))}
        </ul>
      )}
      <p className="mt-4 text-xs" style={{ color: "#a0a0a0" }}>
        {verdict.disclaimer}
        {verdict.normalized_weights
          ? " Scenario weights were normalised by a fixed rounding rule."
          : ""}
      </p>
    </section>
  )
}
