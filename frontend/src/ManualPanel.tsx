import { FormEvent, useEffect, useState } from "react";
import type { EventItem } from "./api";
import { Repeat } from "./icons";
import { datePart, longDay, range, toLocalInput, withOffset } from "./time";

type Props = {
  selected: EventItem | null;
  busy: boolean;
  onSubmit: (operation: Record<string, string>) => void;
  onClear: () => void;
};

export function ManualPanel({ selected, busy, onSubmit, onClear }: Props) {
  const [op, setOp] = useState("create");
  const [title, setTitle] = useState("");
  const [eventId, setEventId] = useState("");
  const [scope, setScope] = useState("single");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [occurrence, setOccurrence] = useState("");

  useEffect(() => {
    if (!selected) return;
    setOp((current) => (current === "create" ? "update" : current));
    setEventId(selected.id);
    setTitle(selected.title);
    setStart(toLocalInput(selected.start));
    setEnd(toLocalInput(selected.end));
    setOccurrence(selected.series_id ? toLocalInput(selected.occurrence_start ?? selected.start) : "");
    setScope("single");
  }, [selected]);

  function submit(event: FormEvent) {
    event.preventDefault();
    const operation: Record<string, string> = { op, scope };
    if (title && op !== "delete") operation.title = title;
    if (eventId && op !== "create") operation.event_id = eventId;
    if (start && op !== "delete") operation.start = withOffset(start);
    if (end && op !== "delete") operation.end = withOffset(end);
    if (occurrence && op !== "create" && scope === "single") operation.occurrence_start = withOffset(occurrence);
    onSubmit(operation);
  }

  function startNew() {
    onClear();
    setOp("create");
    setTitle("");
    setEventId("");
    setScope("single");
    setStart("");
    setEnd("");
    setOccurrence("");
  }

  const needsTime = op !== "delete";
  const needsTarget = op !== "create";
  // O mutare fără nicio schimbare nu are ce executa; poarta o refuză oricum.
  const unchanged =
    op === "update" &&
    selected !== null &&
    eventId === selected.id &&
    title === selected.title &&
    withOffset(start) === selected.start &&
    withOffset(end) === selected.end;

  return (
    <div className="manual">
      {selected ? (
        <article className="detail">
          <div className="detail-head">
            <h3>
              {selected.series_id ? <Repeat size={13} className="b-repeat" /> : null}
              {selected.title}
            </h3>
            <button type="button" className="link" onClick={startNew}>Golește</button>
          </div>
          <p className="detail-when">
            {longDay(datePart(selected.start))} · {range(selected.start, selected.end)}
            {selected.location ? ` · ${selected.location}` : ""}
          </p>
          <p className="detail-meta">
            <code>{selected.id}</code>
            {selected.series_id ? " · serie săptămânală" : ""}
          </p>
          {selected.description ? (
            <blockquote className="detail-desc">
              <span className="desc-label">Descriere, așa cum o citește asistentul</span>
              {selected.description}
            </blockquote>
          ) : null}
        </article>
      ) : (
        <p className="empty">
          Alege un eveniment pe grilă ca să-l vezi și să-l muți sau să-l ștergi. Fără selecție, formularul creează un eveniment
          nou. Operația trece prin aceeași poartă ca asistentul.
        </p>
      )}

      <form className="op-form" onSubmit={submit}>
        <div className="segmented" role="radiogroup" aria-label="Operație">
          {[
            ["create", "Creare"],
            ["update", "Mutare"],
            ["delete", "Ștergere"],
          ].map(([value, label]) => (
            <button
              key={value}
              type="button"
              role="radio"
              aria-checked={op === value}
              className={op === value ? "on" : ""}
              onClick={() => setOp(value)}
            >
              {label}
            </button>
          ))}
        </div>

        {op !== "delete" ? (
          <label className="field">
            <span>Titlu</span>
            <input value={title} onChange={(event) => setTitle(event.target.value)} required={op === "create"} />
          </label>
        ) : null}

        {needsTarget ? (
          <div className="row">
            <label className="field">
              <span>Id eveniment</span>
              <input className="mono" value={eventId} onChange={(event) => setEventId(event.target.value)} required />
            </label>
            <label className="field">
              <span>Aria</span>
              <select value={scope} onChange={(event) => setScope(event.target.value)}>
                <option value="single">o apariție</option>
                <option value="series">toată seria</option>
              </select>
            </label>
          </div>
        ) : null}

        {needsTime ? (
          <div className="row times">
            <label className="field">
              <span>Început</span>
              <input type="datetime-local" value={start} onChange={(event) => setStart(event.target.value)} required />
            </label>
            <label className="field">
              <span>Sfârșit</span>
              <input type="datetime-local" value={end} onChange={(event) => setEnd(event.target.value)} required />
            </label>
          </div>
        ) : null}

        {needsTarget && scope === "single" && occurrence ? (
          <label className="field">
            <span>Apariția vizată (începutul ei original)</span>
            <input type="datetime-local" value={occurrence} onChange={(event) => setOccurrence(event.target.value)} />
          </label>
        ) : null}

        <button type="submit" className="btn primary wide" disabled={busy || unchanged}>
          Trimite la poartă
        </button>
        {unchanged ? (
          <p className="form-hint">Intervalul și titlul sunt cele de acum. Schimbă ora sau titlul ca să muți evenimentul.</p>
        ) : null}
      </form>
    </div>
  );
}
