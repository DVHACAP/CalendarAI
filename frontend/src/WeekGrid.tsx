import type { CSSProperties, MouseEvent } from "react";
import type { EventItem, Overlap, Pending, Target } from "./api";
import { Repeat } from "./icons";
import { addDays, datePart, dayNumber, longDay, minutes, range, shortDay, weekday } from "./time";

const HOUR = 46; // px pe oră; aceeași valoare ca --hour din CSS

type Status = "moving" | "deleting" | "hit" | "clash" | null;

type Block = {
  key: string;
  day: string;
  start: number;
  end: number;
  ghost?: { target: Target; series: boolean; requested?: boolean };
  event?: EventItem;
  status?: Status;
  col?: number;
  cols?: number;
};

type Props = {
  monday: string;
  events: EventItem[];
  preview: Pending | null;
  selectedKey: string;
  /** Evenimentele care s-ar șterge, cât timp omul confirmă „Păstrează ora cerută”. */
  replacing?: Overlap[] | null;
  onSelect: (event: EventItem) => void;
  /** Clic pe un loc gol din grilă: ziua și ora, rotunjită la jumătate de oră. */
  onPickSlot?: (day: string, time: string) => void;
  /** Evenimente deja în calendar care se suprapun între ele (vezi findClashes). */
  clashes?: Map<string, EventItem[]>;
};

export function eventKey(event: EventItem): string {
  return `${event.id}|${event.start}`;
}

/**
 * Suprapunerile care există deja în calendar, fără nicio cerere: pentru fiecare
 * eveniment, celelalte evenimente cu care se suprapune. Capetele care se ating
 * (unul se termină la 15:00, altul începe la 15:00) nu sunt suprapunere.
 */
export function findClashes(events: EventItem[]): Map<string, EventItem[]> {
  const spans = events.map((event) => ({ event, start: Date.parse(event.start), end: Date.parse(event.end) }));
  spans.sort((a, b) => a.start - b.start);
  const found = new Map<string, EventItem[]>();
  const add = (a: EventItem, b: EventItem) => {
    const list = found.get(eventKey(a)) ?? [];
    list.push(b);
    found.set(eventKey(a), list);
  };
  for (let i = 0; i < spans.length; i++) {
    for (let j = i + 1; j < spans.length && spans[j].start < spans[i].end; j++) {
      if (spans[i].start < spans[j].end) {
        add(spans[i].event, spans[j].event);
        add(spans[j].event, spans[i].event);
      }
    }
  }
  return found;
}

function targetsEvent(target: Target, event: EventItem): boolean {
  if (!target.event_id) return false;
  const sameSeries = event.id === target.event_id || event.series_id === target.event_id;
  if (!sameSeries) return false;
  if (target.scope === "series") return true;
  // O apariție: aceeași începere ca intervalul vechi (sau evenimentul simplu).
  return !target.old_start || event.start === target.old_start || event.id === target.event_id && !event.series_id;
}

/** Așază blocurile unei zile în coloane când se suprapun. */
function layout(blocks: Block[]): Block[] {
  const sorted = [...blocks].sort((a, b) => a.start - b.start || b.end - a.end);
  const out: Block[] = [];
  let cluster: Block[] = [];
  let clusterEnd = -1;
  const flush = () => {
    const ends: number[] = [];
    for (const block of cluster) {
      let col = ends.findIndex((end) => end <= block.start);
      if (col === -1) {
        col = ends.length;
        ends.push(block.end);
      } else {
        ends[col] = block.end;
      }
      block.col = col;
    }
    for (const block of cluster) block.cols = ends.length;
    out.push(...cluster);
    cluster = [];
  };
  for (const block of sorted) {
    if (cluster.length && block.start >= clusterEnd) flush();
    cluster.push(block);
    clusterEnd = Math.max(clusterEnd, block.end);
  }
  if (cluster.length) flush();
  return out;
}

export function WeekGrid({ monday, events, preview, selectedKey, replacing, onSelect, onPickSlot, clashes }: Props) {
  const days = Array.from({ length: 7 }, (_, i) => addDays(monday, i));
  const targets = preview?.effect.targets ?? [];
  // La o sugestie, roșul arată cu ce se lovea cererea originală; sugestia e liberă.
  const requested = preview?.suggestion?.original_targets ?? [];
  const hits = preview?.suggestion ? preview.suggestion.original_overlaps : preview?.effect.overlaps ?? [];

  const blocks: Block[] = [];
  for (const event of events) {
    const day = datePart(event.start);
    if (!days.includes(day)) continue;
    let status: Status = clashes?.has(eventKey(event)) ? "clash" : null;
    if (hits.some((hit) => hit.event_id === event.id && hit.start === event.start)) status = "hit";
    if (replacing?.some((hit) => hit.event_id === event.id && hit.start === event.start)) status = "deleting";
    for (const target of targets) {
      if (target.op !== "create" && targetsEvent(target, event)) {
        status = target.op === "delete" ? "deleting" : "moving";
      }
    }
    const start = minutes(event.start);
    const end = datePart(event.end) === day ? minutes(event.end) : 24 * 60;
    blocks.push({ key: eventKey(event), day, start, end: Math.max(end, start + 15), event, status });
  }

  const addGhost = (target: Target, key: string, isRequested: boolean) => {
    if (target.op === "delete" || !target.new_start || !target.new_end) return;
    const series = target.scope === "series";
    const day = series ? addDays(monday, weekday(datePart(target.new_start))) : datePart(target.new_start);
    if (!days.includes(day)) return;
    const start = minutes(target.new_start);
    blocks.push({
      key,
      day,
      start,
      end: Math.max(minutes(target.new_end), start + 15),
      ghost: { target, series, requested: isRequested },
    });
  };
  requested.forEach((target, index) => addGhost(target, `requested-${index}`, true));
  targets.forEach((target, index) => addGhost(target, `ghost-${index}`, false));

  const visibleHits = blocks.filter((b) => b.event && hits.some((hit) => hit.event_id === b.event!.id && hit.start === b.event!.start)).length;
  const hiddenHits = hits.length - visibleHits;

  let first = 7;
  let last = 22;
  for (const block of blocks) {
    first = Math.min(first, Math.floor(block.start / 60));
    last = Math.max(last, Math.ceil(block.end / 60));
  }
  last = Math.min(Math.max(last, first + 8), 24);
  const hours = Array.from({ length: last - first }, (_, i) => first + i);

  const pick = (day: string) => (click: MouseEvent<HTMLDivElement>) => {
    if (!onPickSlot || click.target !== click.currentTarget) return;
    const offset = click.clientY - click.currentTarget.getBoundingClientRect().top;
    const half = Math.floor((first * 60 + (offset / HOUR) * 60) / 30) * 30;
    const clamped = Math.min(Math.max(half, 0), 23 * 60);
    const time = `${String(Math.floor(clamped / 60)).padStart(2, "0")}:${String(clamped % 60).padStart(2, "0")}`;
    onPickSlot(day, time);
  };

  // Perechile din săptămâna afișată, o singură dată fiecare.
  const pairs: Array<[EventItem, EventItem]> = [];
  for (const event of events) {
    if (!days.includes(datePart(event.start))) continue;
    for (const other of clashes?.get(eventKey(event)) ?? []) {
      if (eventKey(event) < eventKey(other)) pairs.push([event, other]);
    }
  }

  const byDay = new Map<string, Block[]>();
  for (const day of days) byDay.set(day, layout(blocks.filter((b) => b.day === day)));

  return (
    <div className="grid" style={{ "--hours": hours.length } as CSSProperties}>
      <div className="grid-head" role="row">
        <div className="gutter" />
        {days.map((day) => (
          <div key={day} className={weekday(day) >= 5 ? "day-head weekend" : "day-head"} role="columnheader">
            <span className="day-name">{shortDay(day)}</span>
            <span className="day-num">{dayNumber(day)}</span>
          </div>
        ))}
      </div>
      <div className="grid-body">
        <div className="gutter hours" aria-hidden="true">
          {hours.map((hour) => (
            <span key={hour} style={{ top: (hour - first) * HOUR }}>{String(hour).padStart(2, "0")}:00</span>
          ))}
        </div>
        {days.map((day) => (
          <div
            key={day}
            className={`${weekday(day) >= 5 ? "day-col weekend" : "day-col"}${onPickSlot ? " pickable" : ""}`}
            aria-label={day}
            onClick={pick(day)}
          >
            {(byDay.get(day) ?? []).map((block) => {
              const style = {
                top: ((block.start - first * 60) / 60) * HOUR,
                height: Math.max(((block.end - block.start) / 60) * HOUR - 2, 18),
                left: `calc(${((block.col ?? 0) / (block.cols ?? 1)) * 100}% + 2px)`,
                width: `calc(${100 / (block.cols ?? 1)}% - 4px)`,
              } satisfies CSSProperties;
              const short = block.end - block.start < 50;
              const tight = (block.cols ?? 1) >= 3 ? " tight" : "";
              if (block.ghost) {
                const { target, series, requested: isRequested } = block.ghost;
                const kind = isRequested ? "requested" : "ghost";
                return (
                  <div key={block.key} className={`block ${kind}${short ? " short" : ""}${tight}${(block.cols ?? 1) > 1 ? " split" : ""}`} style={style}>
                    <span className="b-title"><span className="t">{target.title}</span></span>
                    <span className="b-time">
                      {isRequested ? "cerut · se suprapune" : `${target.op === "create" ? "nou" : "mutat"} · ${range(target.new_start, target.new_end)}`}
                      {series ? " · toată seria" : ""}
                    </span>
                  </div>
                );
              }
              const event = block.event!;
              const cls = ["block", "event", block.status ?? "", short ? "short" : "", tight.trim(), (block.cols ?? 1) > 1 ? "split" : "", selectedKey === block.key ? "selected" : ""]
                .filter(Boolean)
                .join(" ");
              return (
                <button
                  key={block.key}
                  type="button"
                  className={cls}
                  style={style}
                  onClick={() => onSelect(event)}
                  aria-pressed={selectedKey === block.key}
                  aria-label={`${event.title}, ${range(event.start, event.end)}${event.location ? `, ${event.location}` : ""}${block.status === "clash" ? ", se suprapune cu alt eveniment" : ""}`}
                >
                  <span className="b-title">
                    {event.series_id ? <Repeat size={11} className="b-repeat" /> : null}
                    <span className="t">{event.title}</span>
                  </span>
                  <span className="b-time">
                    {range(event.start, event.end)}
                    {!short && event.location ? <span className="b-loc"> · {event.location}</span> : null}
                  </span>
                  {block.status === "hit" ? <span className="b-flag">suprapunere</span> : null}
                  {block.status === "clash" ? <span className="b-flag">se suprapune</span> : null}
                  {block.status === "deleting" ? <span className="b-flag">se șterge</span> : null}
                </button>
              );
            })}
          </div>
        ))}
      </div>
      {pairs.length ? (
        <p className="grid-note clash-note">
          {pairs.length === 1 ? "Suprapunere deja în calendar: " : "Suprapuneri deja în calendar: "}
          {pairs.map(([a, b], index) => (
            <span key={`${eventKey(a)}~${eventKey(b)}`}>
              {index ? "; " : ""}
              {longDay(datePart(a.start))}{" "}
              <button type="button" className="link" onClick={() => onSelect(a)}>{a.title}</button> ({range(a.start, a.end)}) și{" "}
              <button type="button" className="link" onClick={() => onSelect(b)}>{b.title}</button> ({range(b.start, b.end)})
            </span>
          ))}
          . Alege unul ca să-l muți sau să-l ștergi.
        </p>
      ) : null}
      {preview && hiddenHits > 0 ? (
        <p className="grid-note">
          {hiddenHits === 1 ? "O suprapunere este" : `${hiddenHits} suprapuneri sunt`} în altă săptămână; vezi lista din decizie.
        </p>
      ) : null}
    </div>
  );
}
