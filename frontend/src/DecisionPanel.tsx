import { useEffect, useState, type ReactNode } from "react";
import { api, type Overlap, type Pending, type Suggestion, type Target } from "./api";
import { ArrowRight, Check, Cross } from "./icons";
import { addDays, datePart, longDay, minutes, OFFSET, range } from "./time";

type Props = {
  pending: Pending;
  queued: number;
  busy: boolean;
  /** Omul a apăsat „Păstrează ora cerută” și i se cere confirmarea. */
  armed: boolean;
  onArm: (armed: boolean) => void;
  onConfirm: () => void;
  onReject: () => void;
  onReplace: () => void;
  /** Renunță la cererea în așteptare și trimite-o din nou la ora liberă găsită. */
  onMoveTo: (operation: Record<string, string>) => void;
  onAbandon: (conflictId: number) => void;
};

type FreeSlot = { start: string; end: string; operation: Record<string, string> };

const DAY_FROM = 7 * 60;
const DAY_TO = 22 * 60;

function hhmm(total: number): string {
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

/**
 * Pentru o cerere manuală care se suprapune: cel mai apropiat interval liber din
 * aceeași zi, cu aceeași durată. Doar pentru un singur eveniment, nu o serie.
 */
function useFreeSlot(pending: Pending, enabled: boolean): FreeSlot | null {
  const [slot, setSlot] = useState<FreeSlot | null>(null);
  useEffect(() => {
    setSlot(null);
    const targets = pending.effect.targets;
    const target = targets.length === 1 ? targets[0] : null;
    if (!enabled || !target || target.scope === "series" || !target.new_start || !target.new_end) return;
    if (target.op !== "create" && target.op !== "update") return;
    const day = datePart(target.new_start);
    const wanted = minutes(target.new_start);
    const duration = minutes(target.new_end) - wanted;
    if (datePart(target.new_end) !== day || duration <= 0) return;
    let stop = false;
    api
      .events(`${day}T00:00:00${OFFSET}`, `${addDays(day, 1)}T00:00:00${OFFSET}`)
      .then((events) => {
        if (stop) return;
        const self = events.find((event) => target.event_id && event.id === target.event_id && (!event.series_id || event.start === target.old_start))
          ?? events.find((event) => target.event_id && event.series_id === target.event_id && event.start === target.old_start);
        const edge = (iso: string) => (datePart(iso) < day ? 0 : datePart(iso) > day ? 24 * 60 : minutes(iso));
        const busy = events.filter((event) => event !== self).map((event) => [edge(event.start), edge(event.end)] as const);
        const free = (start: number) => busy.every(([a, b]) => !(start < b && a < start + duration));
        for (let step = 15; step <= 24 * 60; step += 15) {
          for (const start of [wanted + step, wanted - step]) {
            if (start < DAY_FROM || start + duration > DAY_TO || !free(start)) continue;
            const iso = (value: number) => `${day}T${hhmm(value)}:00${OFFSET}`;
            const operation: Record<string, string> =
              target.op === "create"
                ? { op: "create", title: target.title, start: iso(start), end: iso(start + duration) }
                : { op: "update", event_id: target.event_id ?? "", scope: "single", start: iso(start), end: iso(start + duration) };
            if (target.op === "update" && self?.series_id && target.old_start) operation.occurrence_start = target.old_start;
            setSlot({ start: iso(start), end: iso(start + duration), operation });
            return;
          }
        }
      })
      .catch(() => undefined);
    return () => {
      stop = true;
    };
  }, [pending.id, enabled]); // eslint-disable-line react-hooks/exhaustive-deps
  return slot;
}

const VERB: Record<string, string> = { create: "Creează", update: "Mută", delete: "Șterge" };
const NOUN: Record<string, string> = { create: "creare", update: "mutare", delete: "ștergere" };

const weekdayLong = new Intl.DateTimeFormat("ro-RO", { weekday: "long", timeZone: "UTC" });

function when(start: string | null | undefined, end: string | null | undefined, series = false): string {
  if (!start) return "";
  if (series) return `în fiecare ${weekdayLong.format(new Date(`${datePart(start)}T12:00:00Z`))}, ${range(start, end ?? null)}`;
  return `${longDay(datePart(start))} ${range(start, end ?? null)}`;
}

function useRemaining(expiresAt: string): number {
  const deadline = new Date(expiresAt).getTime();
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(timer);
  }, [expiresAt]);
  return Math.max(0, Math.round((deadline - now) / 1000));
}

function unique(hits: Overlap[]): Overlap[] {
  return hits.filter(
    (hit, index, all) => all.findIndex((other) => other.event_id === hit.event_id && other.start === hit.start) === index,
  );
}

function TargetRow({ target }: { target: Target }) {
  const series = target.scope === "series";
  return (
    <li className="target">
      <div className="target-head">
        <span className="verb">{VERB[target.op] ?? target.op}</span>
        <span className="target-title">{target.title}</span>
        <span className={series ? "scope series" : "scope"}>{series ? "toată seria" : "o apariție"}</span>
      </div>
      {target.op === "create" ? (
        <div className="span-line"><span className="new">{when(target.new_start, target.new_end, series)}</span></div>
      ) : target.op === "delete" ? (
        <div className="span-line"><span className="old struck">{when(target.old_start, target.old_end, series)}</span></div>
      ) : (
        <div className="span-line">
          <span className="old">{when(target.old_start, target.old_end, series)}</span>
          <ArrowRight size={13} className="arrow" />
          <span className="new">{when(target.new_start, target.new_end, series)}</span>
        </div>
      )}
    </li>
  );
}

function HitList({ hits, title }: { hits: Overlap[]; title: string }) {
  if (!hits.length) return null;
  return (
    <div className="hits">
      <h3>{title}</h3>
      <ul>
        {hits.map((hit) => (
          <li key={`${hit.event_id}|${hit.start}`}>
            <span className="hit-title">{hit.title}</span>
            <span className="hit-when">{when(hit.start, hit.end)}</span>
            <code className="hit-id">{hit.event_id}</code>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Ce a cerut utilizatorul, pe scurt: „Creare Inot, mie. 9 dec. 18:30–19:30”. */
function requested(targets: Target[]): string {
  return targets
    .map((target) => {
      const start = target.op === "delete" ? target.old_start : target.new_start;
      const end = target.op === "delete" ? target.old_end : target.new_end;
      return `${VERB[target.op] ?? target.op} ${target.title}, ${when(start, end, target.scope === "series")}`;
    })
    .join(" · ");
}

function rejectedLine(group: Array<Record<string, string>>): string {
  return group
    .map((op) => {
      const what = op.title || op.event_id || "";
      const span = op.start ? when(op.start, op.end, op.scope === "series") : "";
      return `${NOUN[op.op] ?? op.op} ${what}${span ? `, ${span}` : ""}`;
    })
    .join(" · ");
}

function Expiry({ pending }: { pending: Pending }) {
  const remaining = useRemaining(pending.expires_at);
  const total = pending.timeout_seconds || 120;
  const share = Math.min(1, remaining / total);
  const minutesLeft = Math.floor(remaining / 60);
  const secondsLeft = String(remaining % 60).padStart(2, "0");
  return (
    <div className="expiry">
      <div className="expiry-track" aria-hidden="true">
        <div className="expiry-fill" style={{ transform: `scaleX(${share})` }} />
      </div>
      <p>
        Expiră în <span className="num">{minutesLeft}:{secondsLeft}</span>.{" "}
        {pending.suggestion ? "Fără răspuns, cererea se oprește și nu se adaugă nimic." : "Fără răspuns, calendarul rămâne neschimbat."}
      </p>
    </div>
  );
}

type ConsequenceProps = {
  removed: Overlap[];
  targets: Target[];
  busy: boolean;
  armed: boolean;
  onArm: (armed: boolean) => void;
  onReplace: () => void;
};

/** Ce se pierde dacă omul își păstrează cererea la ora ei: evenimentele lovite se șterg. */
function Consequences({ removed, targets, busy, armed, onArm, onReplace }: ConsequenceProps) {
  const kept = targets.map((target) => target.title).filter((t, i, a) => t && a.indexOf(t) === i).join(", ");
  const count = removed.length;
  return (
    <div className={armed ? "consequence armed" : "consequence"}>
      <h3>Se suprapune cu</h3>
      <ul>
        {removed.map((hit) => (
          <li key={`${hit.event_id}|${hit.start}`}>
            <span className="hit-title">{hit.title}</span>
            <span className="hit-when">
              {when(hit.start, hit.end)}
              {hit.series_id ? " · doar această apariție" : ""}
            </span>
          </li>
        ))}
      </ul>
      <p className="consequence-note">
        Dacă fixezi evenimentul la ora cerută, {count === 1 ? "acesta se șterge" : `toate ${count} se șterg`}.
      </p>
      {armed ? (
        <div className="sure" role="alertdialog" aria-labelledby="sure-q">
          <p id="sure-q">
            <strong>Ești sigur?</strong> {count === 1 ? "Evenimentul de mai sus se șterge" : `Cele ${count} evenimente de mai sus se șterg`}
            {kept ? `, iar ${kept} rămâne la ora cerută` : ""}. Poți reveni din Jurnal, cu Anulează.
          </p>
          <div className="sure-actions">
            <button type="button" className="btn danger" disabled={busy} onClick={onReplace}>
              Da, fixează și șterge
            </button>
            <button type="button" className="btn" disabled={busy} onClick={() => onArm(false)}>
              Nu, înapoi
            </button>
          </div>
        </div>
      ) : (
        <button type="button" className="btn replace" disabled={busy} onClick={() => onArm(true)}>
          Fixează la ora cerută și {count === 1 ? "șterge-l" : `șterge-le pe cele ${count}`}…
        </button>
      )}
    </div>
  );
}

function SuggestionBody({ suggestion, pending, consequences }: { suggestion: Suggestion; pending: Pending; consequences: ReactNode }) {
  return (
    <>
      <div className="asked">
        <h3>Ai cerut</h3>
        <p className={consequences ? "asked-line live" : "asked-line"}>{requested(suggestion.original_targets)}</p>
        {consequences ? null : (
          <p className="asked-hits">
            se suprapunea cu {unique(suggestion.original_overlaps).map((hit) => hit.title).filter((t, i, a) => a.indexOf(t) === i).join(", ")}
          </p>
        )}
      </div>
      {consequences}
      <div className="proposal">
        <h3>{consequences ? "Altfel, asistentul propune altă oră" : "Asistentul propune"}</h3>
        <ul className="targets">
          {pending.effect.targets.map((target, index) => <TargetRow key={index} target={target} />)}
        </ul>
        <p className="free-note">
          <Check size={13} /> interval liber
        </p>
        {suggestion.reason ? <blockquote className="reason">{suggestion.reason}</blockquote> : null}
      </div>
      {suggestion.rejected.length ? (
        <details className="rejected">
          <summary>
            {suggestion.rejected.length === 1 ? "O variantă refuzată" : `${suggestion.rejected.length} variante refuzate`}
          </summary>
          <ol>
            {suggestion.rejected.map((group, index) => (
              <li key={index}>{rejectedLine(group)}</li>
            ))}
          </ol>
        </details>
      ) : null}
    </>
  );
}

export function DecisionPanel({ pending, queued, busy, armed, onArm, onConfirm, onReject, onReplace, onMoveTo, onAbandon }: Props) {
  const reference = pending.mode === "reference";
  const suggestion = !reference ? pending.suggestion : null;
  const hits = unique(pending.effect.overlaps);
  const removed = !reference && pending.replace?.length ? pending.replace : null;
  const freeSlot = useFreeSlot(pending, !reference && !suggestion);
  const consequences = removed ? (
    <Consequences
      removed={removed}
      targets={suggestion ? suggestion.original_targets : pending.effect.targets}
      busy={busy}
      armed={armed}
      onArm={onArm}
      onReplace={onReplace}
    />
  ) : null;

  const title = reference
    ? "Continui?"
    : suggestion
      ? removed
        ? "Se suprapune. Ce alegi?"
        : "Sugestia asistentului"
      : removed
        ? "Suprapunere. Ce alegi?"
        : "Suprapunere. Confirmi?";

  return (
    <section
      className={reference ? "decision reference" : suggestion ? "decision suggestion" : "decision"}
      aria-labelledby="decision-title"
      aria-live="polite"
    >
      <div className="decision-top">
        <h2 id="decision-title">{title}</h2>
        {suggestion ? (
          <span className="attempt" title={`${suggestion.attempts_left} încercări rămase după aceasta`}>
            <span className="num">{suggestion.attempts}</span> din <span className="num">{suggestion.max_attempts}</span>
          </span>
        ) : queued > 0 ? (
          <span className="queued">încă {queued} în așteptare</span>
        ) : null}
      </div>

      {reference ? (
        <p className="decision-lead">Da sau nu.</p>
      ) : suggestion ? (
        <SuggestionBody suggestion={suggestion} pending={pending} consequences={consequences} />
      ) : (
        <>
          <ul className="targets">
            {pending.effect.targets.map((target, index) => <TargetRow key={index} target={target} />)}
          </ul>
          {consequences ?? <HitList hits={hits} title="Se suprapune cu" />}
          {freeSlot ? (
            <div className="proposal free-slot">
              <h3>Altfel, cea mai apropiată oră liberă</h3>
              <div className="span-line">
                <span className="new">{when(freeSlot.start, freeSlot.end)}</span>
              </div>
              <button type="button" className="btn primary wide" disabled={busy || armed} onClick={() => onMoveTo(freeSlot.operation)}>
                Pune-l la {range(freeSlot.start, freeSlot.end)}
              </button>
            </div>
          ) : null}
          {consequences ? <h3 className="or-heading">{freeSlot ? "Sau" : "Altfel"}</h3> : null}
        </>
      )}

      <div className="decision-actions">
        <button type="button" className={removed && !suggestion ? "btn" : "btn primary"} disabled={busy || armed} onClick={onConfirm}>
          <Check size={15} />
          {reference ? "Da" : suggestion ? "Acceptă sugestia" : removed ? "Păstrează ambele" : "Confirmă suprapunerea"}
        </button>
        <button type="button" className="btn" disabled={busy || armed} onClick={onReject}>
          <Cross size={15} />
          {reference
            ? "Nu"
            : suggestion
              ? suggestion.attempts_left > 0
                ? "Altă oră"
                : "Respinge"
              : removed
                ? "Renunță"
                : "Respinge"}
        </button>
      </div>
      {suggestion ? (
        <p className="decision-foot">
          {suggestion.attempts_left > 0
            ? `La „Altă oră”, asistentul mai poate încerca de ${suggestion.attempts_left} ${suggestion.attempts_left === 1 ? "dată" : "ori"}.`
            : "Este ultima încercare: la respingere, evenimentul nu se adaugă."}{" "}
          <button type="button" className="link" disabled={busy} onClick={() => onAbandon(suggestion.conflict_id)}>
            Renunță la cerere
          </button>
        </p>
      ) : null}

      <Expiry pending={pending} />
    </section>
  );
}
