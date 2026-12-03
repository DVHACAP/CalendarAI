import { FormEvent, useEffect, useRef, useState } from "react";
import type { ApplyResult, EventItem } from "./api";
import { Repeat } from "./icons";
import { clock, datePart, longDay, range, toLocalInput, withOffset } from "./time";

type Props = {
  selected: EventItem | null;
  /** Evenimentele cu care cel selectat se suprapune deja în calendar. */
  selectedClashes: EventItem[];
  /** Un loc liber ales pe grilă; formularul trece pe „Creare” la ziua și ora lui. */
  slot: { day: string; time: string } | null;
  /** Lunea săptămânii afișate: ziua implicită pentru un eveniment nou. */
  monday: string;
  busy: boolean;
  /** Există o decizie în așteptare deasupra; când dispare, mesajul „alege mai sus” nu mai are sens. */
  hasPending: boolean;
  onSubmit: (operation: Record<string, string>) => Promise<ApplyResult | undefined>;
  onClear: () => void;
};

type Notice = { tone: "go" | "wait"; text: string };

const DONE: Record<string, string> = { create: "Adăugat", update: "Mutat", delete: "Șters" };

function toMinutes(time: string): number {
  const [h, m] = time.split(":").map(Number);
  return h * 60 + m;
}

function fromMinutes(total: number): string {
  const clamped = Math.min(Math.max(total, 0), 23 * 60 + 59);
  return `${String(Math.floor(clamped / 60)).padStart(2, "0")}:${String(clamped % 60).padStart(2, "0")}`;
}

export function ManualPanel({ selected, selectedClashes, slot, monday, busy, hasPending, onSubmit, onClear }: Props) {
  const [op, setOp] = useState("create");
  const [title, setTitle] = useState("");
  const [eventId, setEventId] = useState("");
  const [scope, setScope] = useState("single");
  const [day, setDay] = useState(monday);
  const [from, setFrom] = useState("10:00");
  const [to, setTo] = useState("11:00");
  const [occurrence, setOccurrence] = useState("");
  const [problem, setProblem] = useState("");
  const [notice, setNotice] = useState<Notice | null>(null);
  const titleRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!selected) return;
    setOp((current) => (current === "create" ? "update" : current));
    setEventId(selected.id);
    setTitle(selected.title);
    setDay(datePart(selected.start));
    setFrom(clock(selected.start));
    setTo(clock(selected.end));
    setOccurrence(selected.series_id ? toLocalInput(selected.occurrence_start ?? selected.start) : "");
    setScope("single");
    setProblem("");
    setNotice(null);
  }, [selected]);

  useEffect(() => {
    if (!slot) return;
    setOp("create");
    setTitle("");
    setEventId("");
    setScope("single");
    setOccurrence("");
    setDay(slot.day);
    setFrom(slot.time);
    setTo(fromMinutes(toMinutes(slot.time) + 60));
    setProblem("");
    setNotice(null);
    titleRef.current?.focus();
  }, [slot]);

  // Fără selecție, un eveniment nou pleacă din săptămâna afișată.
  useEffect(() => {
    if (!selected && !slot) setDay(monday);
  }, [monday]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!hasPending) setNotice((current) => (current?.tone === "wait" ? null : current));
  }, [hasPending]);

  /** Mutarea orei de început păstrează durata. */
  function changeFrom(value: string) {
    if (value && from && to) {
      const duration = toMinutes(to) - toMinutes(from);
      if (duration > 0) setTo(fromMinutes(toMinutes(value) + duration));
    }
    setFrom(value);
  }

  const needsTime = op !== "delete";
  const needsTarget = op !== "create";
  const start = day && from ? withOffset(`${day}T${from}`) : "";
  const end = day && to ? withOffset(`${day}T${to}`) : "";

  function check(): string {
    if (op === "create" && !title.trim()) return "Scrie un titlu pentru eveniment.";
    if (needsTarget && !eventId.trim()) return "Alege pe grilă evenimentul pe care vrei să-l muți sau să-l ștergi.";
    if (needsTime) {
      if (!day) return "Alege ziua.";
      if (!from || !to) return "Completează ora de început și ora de sfârșit.";
      if (toMinutes(to) <= toMinutes(from)) return "Ora de sfârșit trebuie să fie după ora de început.";
    }
    return "";
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    const issue = check();
    setProblem(issue);
    setNotice(null);
    if (issue) return;
    const operation: Record<string, string> = { op, scope };
    if (title.trim() && op !== "delete") operation.title = title.trim();
    if (eventId && op !== "create") operation.event_id = eventId;
    if (needsTime) {
      operation.start = start;
      operation.end = end;
    }
    if (occurrence && op !== "create" && scope === "single") operation.occurrence_start = withOffset(occurrence);
    const result = await onSubmit(operation);
    if (!result) return;
    const what = op === "delete" ? selected?.title ?? eventId : title.trim();
    if (result.status === "executed_auto") {
      const when = needsTime ? `, ${longDay(day)} ${range(start, end)}` : "";
      setNotice({ tone: "go", text: `${DONE[op]}: ${what}${when}. ${op === "delete" ? "" : "Intervalul era liber."}`.trim() });
      if (op === "create") setTitle("");
    } else if (result.status === "pending") {
      setNotice({
        tone: "wait",
        text: result.message.startsWith("Suprapunere")
          ? `${result.message}. Nu s-a scris încă nimic: alege mai sus ce faci.`
          : "Așteaptă răspunsul tău mai sus.",
      });
    }
  }

  function startNew() {
    onClear();
    setOp("create");
    setTitle("");
    setEventId("");
    setScope("single");
    setOccurrence("");
    setProblem("");
    setNotice(null);
  }

  // O mutare fără nicio schimbare nu are ce executa; poarta o refuză oricum.
  const unchanged =
    op === "update" &&
    selected !== null &&
    eventId === selected.id &&
    title === selected.title &&
    start === selected.start &&
    end === selected.end;

  return (
    <div className="manual">
      {selected ? (
        <article className="detail">
          <div className="detail-head">
            <h3>
              {selected.series_id ? <Repeat size={13} className="b-repeat" /> : null}
              {selected.title}
            </h3>
            <button type="button" className="link" onClick={startNew}>Eveniment nou</button>
          </div>
          <p className="detail-when">
            {longDay(datePart(selected.start))} · {range(selected.start, selected.end)}
            {selected.location ? ` · ${selected.location}` : ""}
          </p>
          <p className="detail-meta">
            <code>{selected.id}</code>
            {selected.series_id ? " · serie săptămânală" : ""}
          </p>
          {selectedClashes.length ? (
            <p className="detail-clash">
              Se suprapune deja cu {selectedClashes.map((other) => `${other.title} (${range(other.start, other.end)})`).join(", ")}. Mută-l
              sau șterge-l pe unul dintre ele.
            </p>
          ) : null}
          {selected.description ? (
            <blockquote className="detail-desc">
              <span className="desc-label">Descriere, așa cum o citește asistentul</span>
              {selected.description}
            </blockquote>
          ) : null}
        </article>
      ) : (
        <p className="empty">
          Completează formularul sau dă clic pe un loc liber din grilă ca să adaugi un eveniment. Alege un eveniment existent ca
          să-l muți sau să-l ștergi. Operația trece prin aceeași poartă ca asistentul.
        </p>
      )}

      <form className="op-form" onSubmit={(event) => void submit(event)} noValidate>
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
              onClick={() => {
                setOp(value);
                setProblem("");
              }}
            >
              {label}
            </button>
          ))}
        </div>

        {op !== "delete" ? (
          <label className="field">
            <span>Titlu</span>
            <input
              ref={titleRef}
              value={title}
              placeholder={op === "create" ? "De exemplu: Cafea cu Ana" : ""}
              onChange={(event) => setTitle(event.target.value)}
            />
          </label>
        ) : null}

        {needsTarget ? (
          <div className="row">
            <label className="field">
              <span>Id eveniment</span>
              <input className="mono" value={eventId} placeholder="alege pe grilă" onChange={(event) => setEventId(event.target.value)} />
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
          <>
            <label className="field">
              <span>Ziua</span>
              <input type="date" value={day} onChange={(event) => setDay(event.target.value)} />
            </label>
            <div className="row">
              <label className="field">
                <span>De la</span>
                <input type="time" step={300} value={from} onChange={(event) => changeFrom(event.target.value)} />
              </label>
              <label className="field">
                <span>Până la</span>
                <input type="time" step={300} value={to} onChange={(event) => setTo(event.target.value)} />
              </label>
            </div>
          </>
        ) : null}

        {needsTarget && scope === "single" && occurrence ? (
          <label className="field">
            <span>Apariția vizată (începutul ei original)</span>
            <input type="datetime-local" value={occurrence} onChange={(event) => setOccurrence(event.target.value)} />
          </label>
        ) : null}

        <div className="submit-bar">
          {problem ? (
            <p className="form-error" role="alert">{problem}</p>
          ) : notice ? (
            <p className={`form-notice ${notice.tone}`} role="status">{notice.text}</p>
          ) : unchanged ? (
            <p className="form-hint">Intervalul și titlul sunt cele de acum. Schimbă ora sau titlul ca să muți evenimentul.</p>
          ) : null}
          <button type="submit" className="btn primary wide" disabled={busy || unchanged}>
            {op === "create" ? "Adaugă prin poartă" : op === "update" ? "Mută prin poartă" : "Șterge prin poartă"}
          </button>
        </div>
      </form>
    </div>
  );
}
