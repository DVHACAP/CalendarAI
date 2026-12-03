import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, EventItem, JournalEntry, Pending } from "./api";
import { AssistantPanel } from "./AssistantPanel";
import { DecisionPanel } from "./DecisionPanel";
import { ChevronLeft, ChevronRight, Mark, Reset } from "./icons";
import { JournalPanel } from "./JournalPanel";
import { ManualPanel } from "./ManualPanel";
import { addDays, OFFSET, weekTitle } from "./time";
import { eventKey, findClashes, WeekGrid } from "./WeekGrid";

const DEMO_WEEK = "2026-12-07";

type Tab = "assistant" | "journal" | "manual";

export function App() {
  const [monday, setMonday] = useState(DEMO_WEEK);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [journal, setJournal] = useState<JournalEntry[]>([]);
  const [canUndo, setCanUndo] = useState(false);
  const [pending, setPending] = useState<Pending[]>([]);
  const [mode, setMode] = useState("proposed");
  const [loaded, setLoaded] = useState(false);
  const [offline, setOffline] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState<Tab>("assistant");
  const [selected, setSelected] = useState<EventItem | null>(null);
  const [armedReset, setArmedReset] = useState(false);
  // Cererea pentru care omul a apăsat „Păstrează ora cerută” și i se cere „Ești sigur?”.
  const [armedReplace, setArmedReplace] = useState<number | null>(null);
  // Un interval liber ales pe grilă, ca formularul manual să creeze acolo.
  const [slot, setSlot] = useState<{ day: string; time: string } | null>(null);
  const mondayRef = useRef(monday);
  mondayRef.current = monday;

  const refresh = useCallback(async () => {
    const week = mondayRef.current;
    const [nextEvents, nextJournal, nextPending, nextMode] = await Promise.all([
      api.events(`${week}T00:00:00${OFFSET}`, `${addDays(week, 7)}T00:00:00${OFFSET}`),
      api.journal(),
      api.pending(),
      api.mode(),
    ]);
    if (week !== mondayRef.current) return;
    setEvents(nextEvents);
    setJournal(nextJournal.entries);
    setCanUndo(nextJournal.can_undo);
    setPending(nextPending);
    setMode(nextMode.mode);
    setLoaded(true);
    setOffline("");
  }, []);

  useEffect(() => {
    let stop = false;
    const tick = () =>
      refresh().catch((err: Error) => {
        if (!stop) setOffline(err.message);
      });
    void tick();
    const timer = window.setInterval(tick, 1000);
    return () => {
      stop = true;
      window.clearInterval(timer);
    };
  }, [monday, refresh]);

  useEffect(() => {
    if (!armedReset) return;
    const timer = window.setTimeout(() => setArmedReset(false), 3000);
    return () => window.clearTimeout(timer);
  }, [armedReset]);

  async function run<T>(action: () => Promise<T>): Promise<T | undefined> {
    setError("");
    setBusy(true);
    try {
      const result = await action();
      await refresh();
      return result;
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return undefined;
    } finally {
      setBusy(false);
    }
  }

  function select(event: EventItem) {
    setSelected(event);
    setTab("manual");
  }

  function pickSlot(day: string, time: string) {
    setSelected(null);
    setSlot({ day, time });
    setTab("manual");
  }

  function reset() {
    if (!armedReset) {
      setArmedReset(true);
      return;
    }
    setArmedReset(false);
    setSelected(null);
    void run(() => api.reset());
  }

  const current = pending[0] ?? null;
  const preview = current && current.mode === "proposed" ? current : null;
  const replacing = current && armedReplace === current.id ? current.replace : null;
  const clashes = useMemo(() => findClashes(events), [events]);
  const autoCount = journal.filter((entry) => entry.kind === "executat automat").length;

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <Mark />
          <span className="brand-name">Poarta</span>
          <span className="brand-sub">proxy MCP pentru calendar</span>
        </div>

        <nav className="week-nav" aria-label="Săptămâna">
          <button type="button" className="btn icon-only quiet" onClick={() => setMonday(addDays(monday, -7))} aria-label="Săptămâna anterioară">
            <ChevronLeft />
          </button>
          <h1 className="week-title">{weekTitle(monday)}</h1>
          <button type="button" className="btn icon-only quiet" onClick={() => setMonday(addDays(monday, 7))} aria-label="Săptămâna următoare">
            <ChevronRight />
          </button>
          {monday !== DEMO_WEEK ? (
            <button type="button" className="btn small quiet week-jump" onClick={() => setMonday(DEMO_WEEK)} aria-label="Înapoi la săptămâna demo">
              <span className="jump-long">Săptămâna demo</span>
              <span className="jump-short">Demo</span>
            </button>
          ) : null}
        </nav>

        <div className="controls">
          <div className="mode" role="radiogroup" aria-label="Modul porții">
            <button
              type="button"
              role="radio"
              aria-checked={mode === "proposed"}
              className={mode === "proposed" ? "on" : ""}
              onClick={() => void run(() => api.setMode("proposed"))}
              title="Execută singur pe interval liber; oprește doar la suprapunere."
            >
              Propus
            </button>
            <button
              type="button"
              role="radio"
              aria-checked={mode === "reference"}
              className={mode === "reference" ? "on" : ""}
              onClick={() => void run(() => api.setMode("reference"))}
              title="Referința: întreabă „Continui? Da sau nu” la orice scriere."
            >
              Referință
            </button>
          </div>
          <button type="button" className={armedReset ? "btn small danger" : "btn small quiet"} onClick={reset} disabled={busy}>
            <Reset size={14} />
            {armedReset ? "Sigur? Apasă din nou" : "Resetează"}
          </button>
        </div>
      </header>

      {offline ? (
        <p className="banner stop" role="alert">{offline}</p>
      ) : error ? (
        <p className="banner stop" role="alert">
          {error}
          <button type="button" className="link" onClick={() => setError("")}>Închide</button>
        </p>
      ) : null}

      <main className="workspace">
        <section className="calendar" aria-label="Săptămâna în calendar">
          {loaded ? (
            <WeekGrid
              monday={monday}
              events={events}
              preview={preview}
              selectedKey={selected ? eventKey(selected) : ""}
              replacing={replacing}
              onSelect={select}
              onPickSlot={pickSlot}
              clashes={clashes}
            />
          ) : (
            <div className="grid skeleton" aria-busy="true" />
          )}
          <p className="legend">
            {mode === "proposed" ? (
              <>
                <span className="key ghost-key" /> propus
                {preview?.suggestion ? (
                  <>
                    <span className="key requested-key" /> cerut
                  </>
                ) : null}
                <span className="key hit-key" /> suprapunere
                {clashes.size ? (
                  <>
                    <span className="key clash-key" /> deja suprapuse
                  </>
                ) : null}
                <span className="sep" />
              </>
            ) : null}
            {mode === "proposed"
              ? `Mod propus: ${autoCount} ${autoCount === 1 ? "execuție automată" : "execuții automate"}, întrebare doar la suprapunere.`
              : "Mod referință: orice scriere așteaptă „Da sau nu”, fără detalii."}
          </p>
        </section>

        <aside className="rail">
          {current ? (
            <DecisionPanel
              key={current.id}
              pending={current}
              queued={pending.length - 1}
              busy={busy}
              armed={armedReplace === current.id}
              onArm={(armed) => setArmedReplace(armed ? current.id : null)}
              onConfirm={() => void run(() => api.confirm(current.id))}
              onReject={() => void run(() => api.reject(current.id))}
              onMoveTo={(operation) =>
                void run(async () => {
                  await api.reject(current.id);
                  return api.apply([operation]);
                })
              }
              onReplace={() => {
                setArmedReplace(null);
                void run(() => api.replace(current.id));
              }}
              onAbandon={(conflictId) => void run(() => api.abandon(conflictId))}
            />
          ) : null}

          <div className="panel">
            <div className="tabs" role="tablist" aria-label="Panou">
              {(
                [
                  ["assistant", "Asistent"],
                  ["journal", "Jurnal"],
                  ["manual", "Manual"],
                ] as const
              ).map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  role="tab"
                  id={`tab-${value}`}
                  aria-selected={tab === value}
                  aria-controls={`pane-${value}`}
                  className={tab === value ? "tab on" : "tab"}
                  onClick={() => setTab(value)}
                >
                  {label}
                  {value === "journal" && journal.length ? <span className="count">{new Set(journal.map((j) => j.request_id)).size}</span> : null}
                </button>
              ))}
            </div>
            <div className="pane" role="tabpanel" id={`pane-${tab}`} aria-labelledby={`tab-${tab}`}>
              <div hidden={tab !== "assistant"} className="pane-fill">
                <AssistantPanel
                  waitingFor={current ? (current.suggestion && current.mode === "proposed" ? "suggestion" : "decision") : null}
                  onActivity={() => void refresh().catch(() => undefined)}
                />
              </div>
              {tab === "journal" ? (
                <JournalPanel entries={journal} canUndo={canUndo} busy={busy} onUndo={() => void run(() => api.undo())} />
              ) : null}
              {tab === "manual" ? (
                <ManualPanel
                  selected={selected}
                  selectedClashes={selected ? clashes.get(eventKey(selected)) ?? [] : []}
                  slot={slot}
                  monday={monday}
                  busy={busy}
                  hasPending={pending.length > 0}
                  onSubmit={(operation) => run(() => api.apply([operation]))}
                  onClear={() => setSelected(null)}
                />
              ) : null}
            </div>
          </div>
        </aside>
      </main>
    </div>
  );
}
