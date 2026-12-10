import { createFileRoute } from "@tanstack/react-router"
import { useCallback, useEffect, useRef, useState } from "react"
import { DebateCards } from "../components/signaldesk/DebateCards"
import { EvidencePanel } from "../components/signaldesk/EvidencePanel"
import { PortfolioPanel } from "../components/signaldesk/PortfolioPanel"
import { PriceChart } from "../components/signaldesk/PriceChart"
import { ShockPanel } from "../components/signaldesk/ShockPanel"
import { VerdictCard } from "../components/signaldesk/VerdictCard"
import { api } from "../lib/signaldesk/api"
import type {
  EvidenceItem,
  Portfolio,
  Report,
  Snapshot,
  Stock,
} from "../lib/signaldesk/types"

function SignalDeskPage() {
  const [featured, setFeatured] = useState<Stock[]>([])
  const [allStocks, setAllStocks] = useState<Stock[]>([])
  const [prices, setPrices] = useState<Record<string, Snapshot>>({})
  const [selected, setSelected] = useState("RELIANCE")
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [evidence, setEvidence] = useState<EvidenceItem[]>([])
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null)
  const [highlight, setHighlight] = useState<string[]>([])
  const [busy, setBusy] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [orderMsg, setOrderMsg] = useState<string | null>(null)
  const [mockMode, setMockMode] = useState<boolean | null>(null)
  const evidenceRef = useRef<HTMLDivElement>(null)

  const refreshPortfolio = useCallback(async () => {
    try {
      setPortfolio(await api.portfolio())
    } catch {
      setPortfolio(null)
    }
  }, [])

  const loadSnapshot = useCallback(async (symbol: string) => {
    try {
      const snap = await api.snapshot(symbol)
      setSnapshot(snap)
      setPrices((p) => ({ ...p, [symbol]: snap }))
      return snap
    } catch (e) {
      setError(e instanceof Error ? e.message : "snapshot failed")
      return null
    }
  }, [])

  useEffect(() => {
    void (async () => {
      try {
        const health = await api.health()
        setMockMode(health.mock_mode)
      } catch {
        setMockMode(null)
      }
      try {
        const uni = await api.universe()
        setFeatured(uni.featured)
        setAllStocks(uni.all)
        // Featured prices (US6): backend cache makes repeats cheap.
        const snaps = await Promise.allSettled(
          uni.featured.map((s) => api.snapshot(s.symbol)),
        )
        const map: Record<string, Snapshot> = {}
        for (const r of snaps) if (r.status === "fulfilled") map[r.value.symbol] = r.value
        setPrices(map)
      } catch (e) {
        setError(e instanceof Error ? e.message : "failed to load universe")
      }
      await loadSnapshot("RELIANCE")
      await refreshPortfolio()
    })()
  }, [loadSnapshot, refreshPortfolio])

  const pick = async (symbol: string) => {
    setSelected(symbol)
    setReport(null)
    setEvidence([])
    setError(null)
    await loadSnapshot(symbol)
  }

  const analyze = async () => {
    setBusy("Gathering evidence → bull/bear debate → judge…")
    setError(null)
    try {
      const created = await api.createReport(selected)
      setReport(created)
      const ev = await api.evidence(created.id)
      setEvidence(ev.items)
      await refreshPortfolio()
    } catch (e) {
      setError(e instanceof Error ? e.message : "analysis failed")
    } finally {
      setBusy("")
    }
  }

  const shock = async (kind: string) => {
    if (!report) return
    setBusy("Applying shock and re-running debate…")
    setError(null)
    try {
      const updated = await api.shock(report.id, kind)
      setReport(updated)
      const ev = await api.evidence(report.id)
      setEvidence(ev.items)
    } catch (e) {
      setError(e instanceof Error ? e.message : "shock failed")
    } finally {
      setBusy("")
    }
  }

  const order = async (symbol: string, side: string, quantity: number) => {
    setBusy("Placing paper order…")
    setOrderMsg(null)
    try {
      const res = await api.order({ symbol, side, quantity })
      setPortfolio(res.portfolio)
      setOrderMsg(
        res.status === "filled"
          ? `Filled: ${side} ${quantity} × ${symbol} @ ₹${res.applied_price_inr?.toLocaleString("en-IN")}`
          : `Rejected by risk rule: ${res.reject_rule}`,
      )
    } catch (e) {
      setOrderMsg(e instanceof Error ? e.message : "order failed")
    } finally {
      setBusy("")
    }
  }

  const onCite = (ids: string[]) => {
    setHighlight(ids)
    evidenceRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })
  }

  const stats = snapshot?.statistics ?? report?.statistics
  const series = snapshot?.series ?? []

  return (
    <div className="signaldesk-root">
      <div className="mx-auto max-w-6xl px-4 py-10">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold tracking-widest" style={{ color: "var(--clay-muted)" }}>
              PROMPTWAVES 2026 · EVIDENCE-BACKED RESEARCH DESK
            </p>
            <h1 className="sd-display mt-2 text-5xl">SignalDesk AI</h1>
            <p className="mt-2 max-w-2xl" style={{ color: "var(--clay-body)" }}>
              Pick a NIFTY 50 stock. We retrieve dated evidence, argue bull vs
              bear with citations, and let a judge price the next 30 trading
              days — then you can try to manipulate it.
            </p>
          </div>
          {mockMode === true && (
            <span className="sd-badge" style={{ background: "var(--clay-ochre)" }}>
              MOCK MODE — NO LIVE MODEL KEY
            </span>
          )}
          {mockMode === false && (
            <span className="sd-badge" style={{ background: "var(--clay-mint)" }}>
              LIVE MODEL
            </span>
          )}
        </header>

        {error && (
          <p className="mt-4 rounded-xl p-3 text-sm font-medium" style={{ background: "#ffe3e0" }}>
            {error}
          </p>
        )}

        <section className="mt-8">
          <h2 className="sd-display text-xl">Featured NIFTY 50</h2>
          <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5">
            {featured.map((s) => {
              const p = prices[s.symbol]
              const active = selected === s.symbol
              return (
                <button
                  key={s.symbol}
                  type="button"
                  onClick={() => void pick(s.symbol)}
                  className="sd-card text-left"
                  style={{
                    padding: 16,
                    borderWidth: active ? 2 : 1,
                    borderColor: active ? "var(--clay-ink)" : "var(--clay-hairline)",
                  }}
                >
                  <div className="font-bold">{s.symbol}</div>
                  <div className="truncate text-xs" style={{ color: "var(--clay-muted)" }}>
                    {s.company_name}
                  </div>
                  <div className="mt-1 text-sm font-semibold">
                    {p?.last_close != null
                      ? `₹${p.last_close.toLocaleString("en-IN")}`
                      : "—"}
                    <span className="ml-1 text-xs font-normal" style={{ color: "var(--clay-muted)" }}>
                      {p?.last_close_as_of?.slice(0, 10) ?? ""}
                    </span>
                  </div>
                </button>
              )
            })}
          </div>
          <label className="mt-4 block text-sm">
            Or any NIFTY 50 symbol:{" "}
            <select
              className="sd-input ml-2"
              value={selected}
              onChange={(e) => void pick(e.target.value)}
            >
              {allStocks.map((s) => (
                <option key={s.symbol} value={s.symbol}>
                  {s.symbol} — {s.company_name}
                </option>
              ))}
            </select>
          </label>
        </section>

        {snapshot && stats && (
          <section className="mt-8 space-y-4">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h2 className="sd-display text-3xl">
                  {snapshot.symbol}
                  <span className="ml-3 text-lg font-normal" style={{ color: "var(--clay-muted)" }}>
                    {snapshot.company_name}
                  </span>
                </h2>
                {snapshot.gaps.length > 0 && (
                  <p className="mt-1 text-sm" style={{ color: "var(--clay-error)" }}>
                    Data gaps: {snapshot.gaps.join("; ")}
                  </p>
                )}
              </div>
              <button
                type="button"
                className="sd-btn-primary"
                disabled={!!busy}
                onClick={() => void analyze()}
              >
                {busy || "Run evidence-backed analysis"}
              </button>
            </div>
            <PriceChart series={series} statistics={stats} />
          </section>
        )}

        {report?.status === "insufficient_evidence" && (
          <section className="sd-card mt-8" style={{ background: "#fff3d6" }}>
            <h3 className="sd-display text-2xl">Insufficient evidence</h3>
            <p className="mt-2 text-sm">
              SignalDesk will not invent a verdict for this stock right now.
              Missing: {report.gaps.join("; ")}
            </p>
          </section>
        )}

        {report?.verdict && (
          <div className="mt-8 space-y-4">
            <VerdictCard
              verdict={report.verdict}
              provenance={report.provenance}
              heldByGuard={report.held_by_guard}
              onCite={onCite}
            />
            <DebateCards bull={report.bull} bear={report.bear} onCite={onCite} />
            {report.risk && (report.risk.risks.length > 0 || report.risk.conflicts.length > 0) && (
              <section className="sd-card sd-peach">
                <h3 className="sd-display text-xl">Risk agent</h3>
                <ul className="mt-2 list-inside list-disc text-sm">
                  {report.risk.risks.map((r, i) => (
                    <li key={i}>
                      [{r.severity}] {r.text}{" "}
                      {r.evidence_ids.map((eid) => (
                        <span key={eid} className="sd-badge">{eid}</span>
                      ))}
                    </li>
                  ))}
                  {report.risk.conflicts.map((c, i) => (
                    <li key={`c${i}`}>Conflict: {c.text}</li>
                  ))}
                </ul>
              </section>
            )}
            <ShockPanel busy={!!busy} outcome={report.shock_outcome} onShock={(k) => void shock(k)} />
          </div>
        )}

        <div ref={evidenceRef} className="mt-8 scroll-mt-6">
          <EvidencePanel items={evidence} highlightIds={highlight} />
        </div>

        <div className="mt-8">
          <PortfolioPanel
            portfolio={portfolio}
            stocks={allStocks.map((s) => s.symbol)}
            message={orderMsg}
            busy={!!busy}
            onOrder={(s, side, q) => void order(s, side, q)}
          />
        </div>

        <footer className="mt-12 text-center text-sm" style={{ color: "var(--clay-muted)" }}>
          Paper trading only · Delayed/EOD data with timestamps · Probabilities
          are scenario estimates, not investment advice.
        </footer>
      </div>
    </div>
  )
}

export const Route = createFileRoute("/signaldesk")({
  component: SignalDeskPage,
})
