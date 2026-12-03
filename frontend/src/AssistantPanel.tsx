import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import { api, AssistantStatus, ToolCall } from "./api";
import { Send } from "./icons";
import { datePart, longDay, range } from "./time";

type Message =
  | { role: "user"; text: string }
  | { role: "assistant"; text: string; calls: ToolCall[] }
  | { role: "error"; text: string };

type Props = {
  /** Ce așteaptă pagina de la om cât timp asistentul lucrează. */
  waitingFor: "decision" | "suggestion" | null;
  onActivity: () => void;
};

const STORE = "poarta.chat";

const SUGGESTIONS = [
  "Pune o cafea cu Ana marți 8 decembrie la 13.",
  "Miercuri 9 decembrie, înot de la 18:30.",
  "Mută ședința de vineri.",
];

const STATUS: Record<string, { label: string; tone: string }> = {
  executed_auto: { label: "executat automat", tone: "go" },
  executed: { label: "confirmat și executat", tone: "go" },
  rejected: { label: "respins", tone: "stop" },
  expired: { label: "expirat", tone: "stop" },
  pending: { label: "în așteptare", tone: "wait" },
  conflict: { label: "suprapunere, nu s-a scris", tone: "stop" },
};

const SUGGESTION_STATUS: Record<string, { label: string; tone: string }> = {
  executed: { label: "acceptată", tone: "go" },
  replaced: { label: "ai păstrat ora cerută", tone: "muted" },
  rejected: { label: "respinsă", tone: "stop" },
  still_overlaps: { label: "se suprapune, nu a ajuns la tine", tone: "stop" },
  abandoned: { label: "renunțat", tone: "muted" },
  expired: { label: "fără răspuns", tone: "stop" },
  pending: { label: "în așteptare", tone: "wait" },
  error: { label: "refuzată de poartă", tone: "stop" },
};

const VERB: Record<string, string> = { create: "Creare", update: "Mutare", delete: "Ștergere" };

function day(value: unknown): string {
  return typeof value === "string" && value.length >= 10 ? longDay(datePart(value)) : "";
}

function CallLine({ call }: { call: ToolCall }) {
  if (call.name === "list_events") {
    const from = day(call.arguments.start);
    const to = day(call.arguments.end);
    return <li className="call">A citit calendarul{from ? `: ${from}${to && to !== from ? ` – ${to}` : ""}` : ""}</li>;
  }
  if (call.name === "get_event") {
    return <li className="call">A citit evenimentul <code>{String(call.arguments.event_id ?? "")}</code></li>;
  }
  if (call.name === "apply_changes" || call.name === "suggest_alternative") {
    const isSuggestion = call.name === "suggest_alternative";
    let ops: Array<Record<string, string>> = [];
    try {
      ops = JSON.parse(String(call.arguments.operations_json ?? "[]"));
    } catch {
      /* argument invalid; modelul a primit eroarea */
    }
    let status = "";
    let attempt = 0;
    try {
      const parsed = JSON.parse(call.result);
      status = parsed.status ?? "";
      attempt = parsed.conflict?.attempts ?? 0;
    } catch {
      status = "";
    }
    const tone = (isSuggestion ? SUGGESTION_STATUS : STATUS)[status];
    return (
      <li className={isSuggestion ? "call proposal alternative" : "call proposal"}>
        <span>
          {isSuggestion ? `Sugestia ${attempt || "?"}: ` : "A propus "}
          {ops.length
            ? ops
                .map((op) => {
                  const what = op.title || op.event_id || "";
                  const span = op.start ? ` ${day(op.start)} ${range(op.start, op.end ?? null)}` : "";
                  const scope = op.scope === "series" ? " (toată seria)" : "";
                  return `${VERB[op.op] ?? op.op}: ${what}${span}${scope}`;
                })
                .join(" · ")
              : "o modificare"}
        </span>
        {tone ? <span className={`chip ${tone.tone}`}>{tone.label}</span> : <span className="chip stop">eroare</span>}
      </li>
    );
  }
  return <li className="call">{call.name}</li>;
}

export function AssistantPanel({ waitingFor, onActivity }: Props) {
  const [status, setStatus] = useState<AssistantStatus | null>(null);
  const [messages, setMessages] = useState<Message[]>(() => {
    try {
      return JSON.parse(sessionStorage.getItem(STORE) ?? "[]");
    } catch {
      return [];
    }
  });
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.assistantStatus().then(setStatus).catch(() => setStatus(null));
  }, []);

  useEffect(() => {
    sessionStorage.setItem(STORE, JSON.stringify(messages));
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [messages, sending]);

  async function send(text: string) {
    const message = text.trim();
    if (!message || sending) return;
    setDraft("");
    setMessages((list) => [...list, { role: "user", text: message }]);
    setSending(true);
    try {
      const reply = await api.assistantSend(message);
      setMessages((list) => [...list, { role: "assistant", text: reply.text, calls: reply.tool_calls }]);
    } catch (err) {
      setMessages((list) => [...list, { role: "error", text: err instanceof Error ? err.message : String(err) }]);
    } finally {
      setSending(false);
      onActivity();
    }
  }

  async function restart() {
    await api.assistantReset().catch(() => undefined);
    setMessages([]);
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void send(draft);
  }

  function onKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void send(draft);
    }
  }

  if (status && !status.configured) {
    return (
      <div className="assistant">
        <div className="empty setup">
          <p><strong>Asistentul nu are cheie.</strong></p>
          <p>
            Pune cheia Gemini la <code>GEMINI_API_KEY=</code> în fișierul <code>.env</code> din rădăcina proiectului, apoi
            repornește proxy-ul.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="assistant">
      <div className="chat-log" ref={logRef} aria-live="polite">
        {messages.length === 0 ? (
          <div className="empty">
            <p>
              Scrie o cerere ca unui asistent. El citește calendarul și propune modificarea. Pe o oră liberă, proxy-ul o
              execută singur; la suprapunere se oprește, iar conflictul apare deasupra și pe grilă.
            </p>
            <div className="suggestions">
              {SUGGESTIONS.map((text) => (
                <button key={text} type="button" className="suggestion" onClick={() => void send(text)}>
                  {text}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((message, index) => {
            if (message.role === "user") return <p key={index} className="msg user">{message.text}</p>;
            if (message.role === "error") return <p key={index} className="msg error" role="alert">{message.text}</p>;
            return (
              <div key={index} className="msg bot">
                {message.calls.length ? (
                  <ul className="calls">{message.calls.map((call, i) => <CallLine key={i} call={call} />)}</ul>
                ) : null}
                {message.text ? <p>{message.text}</p> : null}
              </div>
            );
          })
        )}
        {sending ? (
          <p className={waitingFor ? "msg thinking waiting" : "msg thinking"}>
            {waitingFor === "suggestion"
              ? "Asistentul a propus o alternativă. Așteaptă decizia ta."
              : waitingFor === "decision"
                ? "Proxy-ul a oprit cererea. Așteaptă decizia ta."
                : "Asistentul lucrează"}
            <span className="dots" aria-hidden="true"><i /><i /><i /></span>
          </p>
        ) : null}
      </div>

      <form className="composer" onSubmit={onSubmit}>
        <label className="sr-only" htmlFor="chat-input">Mesaj pentru asistent</label>
        <textarea
          id="chat-input"
          rows={2}
          value={draft}
          placeholder="De exemplu: mută dentistul pe 8 decembrie la 10:00"
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={onKey}
          disabled={sending}
        />
        <button type="submit" className="btn primary icon-only" disabled={sending || !draft.trim()} aria-label="Trimite">
          <Send size={16} />
        </button>
      </form>
      <div className="composer-foot">
        <span>{status ? status.model : ""}</span>
        <button type="button" className="link" onClick={() => void restart()} disabled={sending || messages.length === 0}>
          Conversație nouă
        </button>
      </div>
    </div>
  );
}
