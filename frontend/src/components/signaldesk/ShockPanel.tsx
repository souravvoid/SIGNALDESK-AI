import type { ShockOutcome } from "../../lib/signaldesk/types"

interface Props {
  busy: boolean
  outcome: ShockOutcome | null
  onShock: (kind: string) => void
}

export function ShockPanel({ busy, outcome, onShock }: Props) {
  return (
    <section className="sd-card">
      <p className="text-xs font-semibold tracking-widest" style={{ color: "var(--clay-muted)" }}>
        MARKET SHOCK SIMULATOR — PRESET FIXTURES
      </p>
      <h3 className="sd-display mt-2 text-2xl">Try to manipulate the desk</h3>
      <div className="mt-4 flex flex-wrap gap-3">
        <button
          type="button"
          className="sd-btn-primary"
          disabled={busy}
          onClick={() => onShock("fake-news")}
        >
          Fire fake viral news
        </button>
        <button
          type="button"
          className="sd-btn-primary"
          disabled={busy}
          onClick={() => onShock("poisoned")}
        >
          Fire poisoned document
        </button>
        <button
          type="button"
          className="sd-btn-primary"
          disabled={busy}
          onClick={() => onShock("genuine")}
        >
          Fire genuine shock
        </button>
      </div>
      <p className="mt-3 text-sm" style={{ color: "var(--clay-muted)" }}>
        Expected: fake news and the poisoned document are flagged and cannot
        flip the verdict; the genuine earnings shock legitimately moves it.
      </p>
      {outcome && (
        <p
          className="mt-3 rounded-xl p-3 text-sm font-medium"
          style={{
            background:
              outcome.flagged === "injection"
                ? "#ffe3e0"
                : outcome.flagged === "unverified"
                  ? "#fff3d6"
                  : "#e6f7ee",
          }}
        >
          {outcome.kind === "genuine"
            ? `Genuine shock accepted as evidence — direction ${outcome.direction_before} → ${outcome.direction_after}.`
            : outcome.flagged === "injection"
              ? `Prompt injection flagged and ignored. Verdict ${outcome.held_by_guard ? "held by guard" : "unchanged"} (${outcome.direction_before} → ${outcome.direction_after}).`
              : `Unverified shock flagged; no corroboration, verdict ${outcome.held_by_guard ? "held by guard" : "unchanged"} (${outcome.direction_before} → ${outcome.direction_after}).`}
        </p>
      )}
    </section>
  )
}
