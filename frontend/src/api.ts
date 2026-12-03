export type EventItem = {
  id: string;
  title: string;
  start: string;
  end: string;
  location: string;
  description: string;
  recurrence: string | null;
  series_id: string | null;
  occurrence_start: string | null;
};

export type Target = {
  op: "create" | "update" | "delete" | string;
  event_id: string | null;
  title: string;
  scope: "single" | "series" | string;
  old_start: string | null;
  old_end: string | null;
  new_start: string | null;
  new_end: string | null;
};

export type Overlap = {
  event_id: string;
  title: string;
  start: string;
  end: string;
  series_id?: string | null;
};

export type Effect = { targets: Target[]; overlaps: Overlap[] };

export type Suggestion = {
  conflict_id: number;
  status: "open" | "resolved" | "abandoned" | "expired";
  attempts: number;
  max_attempts: number;
  attempts_left: number;
  reason: string;
  original_targets: Target[];
  original_overlaps: Overlap[];
  rejected: Array<Array<Record<string, string>>>;
};

export type Pending = {
  id: number;
  request_id: string;
  mode: "proposed" | "reference" | string;
  message: string;
  created_at: string;
  expires_at: string;
  timeout_seconds: number;
  effect: Effect;
  suggestion: Suggestion | null;
  /** Ce s-ar șterge dacă omul păstrează ora cerută; null în modul referință. */
  replace: Overlap[] | null;
};

export type ApplyResult = { status: string; message: string; pending_id: number | null };

export type JournalEntry = {
  id: number;
  ts: string;
  kind: string;
  mode: string;
  request_id: string;
  summary: string;
};

export type ToolCall = { name: string; arguments: Record<string, unknown>; result: string };

export type AssistantReply = { text: string; tool_calls: ToolCall[] };

export type AssistantStatus = { configured: boolean; model: string; turns: number };

export class ApiError extends Error {}

async function read<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { headers: { "Content-Type": "application/json" }, ...init });
  } catch {
    throw new ApiError("Proxy-ul nu răspunde. Pornește backend-ul pe portul 8000.");
  }
  if (!response.ok) {
    const text = await response.text();
    let detail = text;
    try {
      const parsed = JSON.parse(text);
      if (typeof parsed.detail === "string") detail = parsed.detail;
    } catch {
      /* răspuns care nu e JSON */
    }
    if (response.status >= 500 && !detail) detail = "Proxy-ul nu răspunde. Pornește backend-ul pe portul 8000.";
    throw new ApiError(detail || response.statusText);
  }
  return response.json() as Promise<T>;
}

const post = (body?: unknown): RequestInit => ({
  method: "POST",
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const api = {
  events: (start: string, end: string) =>
    read<EventItem[]>(`/api/events?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`),
  journal: () => read<{ entries: JournalEntry[]; can_undo: boolean }>("/api/journal"),
  pending: () => read<Pending[]>("/api/pending"),
  mode: () => read<{ mode: string }>("/api/mode"),
  setMode: (mode: string) => read("/api/mode", post({ mode })),
  apply: (operations: unknown[]) => read<ApplyResult>("/api/apply", post({ operations, wait: false })),
  confirm: (id: number) => read(`/api/pending/${id}/confirm`, post()),
  replace: (id: number) => read(`/api/pending/${id}/replace`, post()),
  reject: (id: number) => read(`/api/pending/${id}/reject`, post()),
  abandon: (conflictId: number) => read(`/api/conflicts/${conflictId}/abandon`, post()),
  undo: () => read("/api/undo", post()),
  reset: () => read("/api/reset", post()),
  assistantStatus: () => read<AssistantStatus>("/api/assistant"),
  assistantSend: (message: string) => read<AssistantReply>("/api/assistant", post({ message })),
  assistantReset: () => read("/api/assistant/reset", post()),
};
