import { useEffect, useState } from "react";
import type { Overlap, Pending, Suggestion, Target } from "./api";
import { ArrowRight, Check, Cross } from "./icons";
import { datePart, longDay, range } from "./time";

type Props = {
  pending: Pending;
  queued: number;
  busy: boolean;
  onConfirm: () => void;
  onReject: () => void;
  onAbandon: (conflictId: number) => void;
};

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

function SuggestionBody({ suggestion, pending }: { suggestion: Suggestion; pending: Pending }) {
  return (
    <>
      <div className="asked">
        <h3>Ai cerut</h3>
        <p className="asked-line">{requested(suggestion.original_targets)}</p>
        <p className="asked-hits">
          se suprapunea cu {unique(suggestion.original_overlaps).map((hit) => hit.title).filter((t, i, a) => a.indexOf(t) === i).join(", ")}
        </p>
      </div>
      <div className="proposal">
        <h3>Asistentul propune</h3>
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

export function DecisionPanel({ pending, queued, busy, onConfirm, onReject, onAbandon }: Props) {
  const reference = pending.mode === "reference";
  const suggestion = !reference ? pending.suggestion : null;
  const hits = unique(pending.effect.overlaps);

  const title = reference ? "Continui?" : suggestion ? "Sugestia asistentului" : "Suprapunere. Confirmi?";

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
        <SuggestionBody suggestion={suggestion} pending={pending} />
      ) : (
        <>
          <ul className="targets">
            {pending.effect.targets.map((target, index) => <TargetRow key={index} target={target} />)}
          </ul>
          <HitList hits={hits} title="Se suprapune cu" />
        </>
      )}

      <div className="decision-actions">
        <button type="button" className="btn primary" disabled={busy} onClick={onConfirm}>
          <Check size={15} />
          {reference ? "Da" : suggestion ? "Acceptă sugestia" : "Confirmă suprapunerea"}
        </button>
        <button type="button" className="btn" disabled={busy} onClick={onReject}>
          <Cross size={15} />
          {reference ? "Nu" : suggestion ? (suggestion.attempts_left > 0 ? "Respinge, cere alta" : "Respinge") : "Respinge"}
        </button>
      </div>
      {suggestion ? (
        <p className="decision-foot">
          {suggestion.attempts_left > 0
            ? `La respingere, asistentul mai poate încerca de ${suggestion.attempts_left} ${suggestion.attempts_left === 1 ? "dată" : "ori"}.`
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
