import type { CSSProperties } from "react";
import type { EventItem, Pending, Target } from "./api";
import { Repeat } from "./icons";
import { addDays, datePart, dayNumber, minutes, range, shortDay, weekday } from "./time";

const HOUR = 46; // px pe oră; aceeași valoare ca --hour din CSS

type Status = "moving" | "deleting" | "hit" | null;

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
  onSelect: (event: EventItem) => void;
};

export function eventKey(event: EventItem): string {
  return `${event.id}|${event.start}`;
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

export function WeekGrid({ monday, events, preview, selectedKey, onSelect }: Props) {
  const days = Array.from({ length: 7 }, (_, i) => addDays(monday, i));
  const targets = preview?.effect.targets ?? [];
  // La o sugestie, roșul arată cu ce se lovea cererea originală; sugestia e liberă.
  const requested = preview?.suggestion?.original_targets ?? [];
  const hits = preview?.suggestion ? preview.suggestion.original_overlaps : preview?.effect.overlaps ?? [];

  const blocks: Block[] = [];
  for (const event of events) {
    const day = datePart(event.start);
    if (!days.includes(day)) continue;
    let status: Status = null;
    if (hits.some((hit) => hit.event_id === event.id && hit.start === event.start)) status = "hit";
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

  const visibleHits = blocks.filter((b) => b.status === "hit").length;
  const hiddenHits = hits.length - visibleHits;

  let first = 7;
  let last = 22;
  for (const block of blocks) {
    first = Math.min(first, Math.floor(block.start / 60));
    last = Math.max(last, Math.ceil(block.end / 60));
  }
  last = Math.min(Math.max(last, first + 8), 24);
  const hours = Array.from({ length: last - first }, (_, i) => first + i);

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
          <div key={day} className={weekday(day) >= 5 ? "day-col weekend" : "day-col"} aria-label={day}>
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
                  aria-label={`${event.title}, ${range(event.start, event.end)}${event.location ? `, ${event.location}` : ""}`}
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
                  {block.status === "deleting" ? <span className="b-flag">se șterge</span> : null}
                </button>
              );
            })}
          </div>
        ))}
      </div>
      {preview && hiddenHits > 0 ? (
        <p className="grid-note">
          {hiddenHits === 1 ? "O suprapunere este" : `${hiddenHits} suprapuneri sunt`} în altă săptămână; vezi lista din decizie.
        </p>
      ) : null}
    </div>
  );
}
