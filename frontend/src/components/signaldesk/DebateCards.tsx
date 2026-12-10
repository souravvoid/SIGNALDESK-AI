import type { Claim, Stance } from "../../lib/signaldesk/types"

interface Props {
  bull: Stance | null
  bear: Stance | null
  onCite?: (ids: string[]) => void
}

function Claims({ claims, onCite }: { claims: Claim[]; onCite?: (ids: string[]) => void }) {
  return (
    <ul className="mt-3 space-y-2 text-sm">
      {claims.map((c, i) => (
        <li key={i}>
          {c.text}{" "}
          <span className="inline-flex flex-wrap gap-1 align-middle">
            {c.evidence_ids.map((eid) => (
              <button
                key={eid}
                type="button"
                className="sd-badge"
                onClick={() => onCite?.(c.evidence_ids)}
                title="Highlight evidence"
              >
                {eid}
              </button>
            ))}
          </span>
        </li>
      ))}
    </ul>
  )
}

export function DebateCards({ bull, bear, onCite }: Props) {
  if (!bull && !bear) return null
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <section className="sd-feature sd-mint">
        <p className="text-xs font-semibold tracking-widest">BULL AGENT · CLICK E# TO INSPECT</p>
        <h3 className="sd-display mt-2 text-2xl">The bull case</h3>
        <p className="mt-2 font-medium">{bull?.stance_summary}</p>
        {bull && <Claims claims={bull.claims} onCite={onCite} />}
      </section>
      <section className="sd-feature sd-coral">
        <p className="text-xs font-semibold tracking-widest">BEAR AGENT · CLICK E# TO INSPECT</p>
        <h3 className="sd-display mt-2 text-2xl">The bear case</h3>
        <p className="mt-2 font-medium">{bear?.stance_summary}</p>
        {bear && <Claims claims={bear.claims} onCite={onCite} />}
      </section>
    </div>
  )
}
