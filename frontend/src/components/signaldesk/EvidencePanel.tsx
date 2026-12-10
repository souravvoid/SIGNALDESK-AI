import type { EvidenceItem } from "../../lib/signaldesk/types"

interface Props {
  items: EvidenceItem[]
  highlightIds?: string[]
}

const TRUST_STYLE: Record<string, string> = {
  official: "var(--clay-teal)",
  market: "#2563eb",
  news: "var(--clay-ochre)",
  "shock-unverified": "var(--clay-coral)",
  "shock-injected": "var(--clay-coral)",
  "shock-genuine": "var(--clay-peach)",
}

export function EvidencePanel({ items, highlightIds = [] }: Props) {
  if (!items.length) return null
  const accepted = items.filter((i) => !i.rejected)
  const rejected = items.filter((i) => i.rejected)

  const row = (i: EvidenceItem) => (
    <li
      key={i.evidence_id}
      className="rounded-xl border p-3"
      style={{
        borderColor: highlightIds.includes(i.evidence_id)
          ? "var(--clay-ink)"
          : "var(--clay-hairline)",
        borderWidth: highlightIds.includes(i.evidence_id) ? 2 : 1,
        background: "#ffffff",
      }}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="sd-badge">{i.evidence_id}</span>
        <span
          className="sd-badge"
          style={{ background: TRUST_STYLE[i.trust] ?? "#e5e5e5", color: "#ffffff" }}
        >
          {i.trust}
        </span>
        <span className="text-xs" style={{ color: "var(--clay-muted)" }}>
          {i.kind} · {i.source}
          {i.observed_at ? ` · ${i.observed_at.slice(0, 10)}` : ""}
        </span>
      </div>
      <p className="mt-1 text-sm font-medium">{i.title}</p>
      {i.source_url && (
        <a
          className="text-xs underline"
          href={i.source_url}
          target="_blank"
          rel="noreferrer"
        >
          open source
        </a>
      )}
      {i.rejected && (
        <p className="mt-1 text-xs font-semibold" style={{ color: "var(--clay-error)" }}>
          REJECTED — {i.reason}
        </p>
      )}
    </li>
  )

  return (
    <section className="sd-card sd-cream">
      <h3 className="sd-display text-2xl">Evidence</h3>
      <p className="mt-1 text-sm" style={{ color: "var(--clay-muted)" }}>
        Every material claim cites items from this bundle. Rejected items stay
        visible with reasons — that is the manipulation-resistance audit trail.
      </p>
      <h4 className="mt-4 font-semibold">Accepted ({accepted.length})</h4>
      <ul className="mt-2 space-y-2">{accepted.map(row)}</ul>
      {rejected.length > 0 && (
        <>
          <h4 className="mt-4 font-semibold">Rejected / flagged ({rejected.length})</h4>
          <ul className="mt-2 space-y-2">{rejected.map(row)}</ul>
        </>
      )}
    </section>
  )
}
