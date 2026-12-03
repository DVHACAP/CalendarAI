import type { JournalEntry } from "./api";
import { Undo } from "./icons";
import { stamp } from "./time";

type Props = {
  entries: JournalEntry[];
  canUndo: boolean;
  busy: boolean;
  onUndo: () => void;
};

const TONE: Record<string, string> = {
  propus: "neutral",
  "executat automat": "go",
  confirmat: "go",
  executat: "go",
  respins: "stop",
  expirare: "stop",
  anulat: "muted",
  suprapunere: "wait",
  sugestie: "wait",
  "sugestie suprapusă": "stop",
  renunțat: "muted",
};

const OUTCOME: Record<string, string> = {
  "executat automat": "Executat automat",
  executat: "Confirmat și executat",
  confirmat: "Confirmat",
  respins: "Respins",
  expirare: "Expirat fără răspuns",
  anulat: "Anulat",
  propus: "În așteptare",
  suprapunere: "Oprit: suprapunere",
  sugestie: "Sugestie în așteptare",
  "sugestie suprapusă": "Sugestie suprapusă",
  renunțat: "Renunțat",
};

type Group = { id: string; mode: string; summary: string; ts: string; kinds: string[] };

function group(entries: JournalEntry[]): Group[] {
  const map = new Map<string, Group>();
  for (const entry of entries) {
    let item = map.get(entry.request_id);
    if (!item) {
      item = { id: entry.request_id, mode: entry.mode, summary: entry.summary, ts: entry.ts, kinds: [] };
      map.set(entry.request_id, item);
    }
    if (entry.kind === "propus" || !item.summary) item.summary = entry.summary;
    // O înlocuire: rezumatul execuției spune și ce s-a șters ca să facă loc.
    if (entry.kind === "executat" && entry.summary.includes("; șters ")) item.summary = entry.summary;
    item.kinds.push(entry.kind);
  }
  return [...map.values()].reverse();
}

function describe(summary: string): string {
  return summary
    .split("; ")
    .map((part) => part.replace(/^create /, "Creare: ").replace(/^update /, "Mutare: ").replace(/^delete /, "Ștergere: ").replace(/^șters /, "Șters: "))
    .join(" · ");
}

/** Traseul unei cereri; o buclă lungă de sugestii se scurtează la un număr. */
function trail(kinds: string[]): string {
  const suggestions = kinds.filter((kind) => kind === "sugestie").length;
  if (suggestions < 3) return kinds.join(" → ");
  const head = kinds.slice(0, kinds.indexOf("sugestie"));
  const tail = kinds.slice(kinds.lastIndexOf("sugestie") + 1);
  return [...head, `${suggestions} sugestii`, ...tail].join(" → ");
}

export function JournalPanel({ entries, canUndo, busy, onUndo }: Props) {
  const groups = group(entries);
  return (
    <div className="journal">
      <div className="journal-bar">
        <p className="journal-count">
          {groups.length ? `${groups.length} ${groups.length === 1 ? "cerere" : "cereri"}` : "Nicio cerere încă"}
        </p>
        <button type="button" className="btn small" disabled={!canUndo || busy} onClick={onUndo}>
          <Undo size={14} />
          Anulează ultima acțiune
        </button>
      </div>
      {groups.length === 0 ? (
        <p className="empty">
          Fiecare cerere trimisă la calendar apare aici: propusă, apoi executată automat, confirmată, respinsă sau expirată.
          O execuție se poate anula de aici.
        </p>
      ) : (
        <ol className="journal-list">
          {groups.map((item) => {
            const last = item.kinds[item.kinds.length - 1];
            const undone = item.kinds.includes("anulat");
            return (
              <li key={item.id} className={undone ? "undone" : ""}>
                <div className="j-line">
                  <span className={`chip ${TONE[last] ?? "neutral"}`}>{OUTCOME[last] ?? last}</span>
                  <time className="j-time">{stamp(item.ts)}</time>
                </div>
                <p className="j-summary">{describe(item.summary)}</p>
                <p className="j-trail">
                  {trail(item.kinds)}
                  {item.mode === "reference" ? " · mod referință" : ""}
                </p>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
