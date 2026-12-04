// Client for the local backend. No message content is ever written to storage, console or logs here.
import { readSse } from "./sse";
import type { Lang } from "./rendering/language";

export type Track = "basic" | "standard" | "advanced";
export interface SessionInfo {
  sessionId: string;
  grade: 7 | 8 | 9;
  track: Track;
  lang: Lang;
  scripted: boolean;
  opening: string;
}

export interface PersonaCard {
  id: string;
  label: string;
  grade: number;
  track: Track;
  lang: Lang;
}
/** Picker data: synthetic personas and free-try option lists, all from the curriculum files; no student data. */
export interface PickerData {
  personas: PersonaCard[];
  options: { grades: number[]; tracks: Track[]; languages: Lang[] };
  scripted: boolean;
}
export interface StartParams {
  grade: 7 | 8 | 9;
  track: Track;
  lang: Lang;
  personaId?: string;
}

export class ProviderError extends Error {}
export class SessionGoneError extends Error {}

/** Structure markers in a turn stream: a new tutor bubble starts, or the C-9 check divider is shown. Never carries text. */
export type TurnMarker = { marker: "message" } | { marker: "divider" };
export type TurnPart = string | TurnMarker;

export interface TutorApi {
  getPicker(): Promise<PickerData>;
  createSession(p: StartParams): Promise<SessionInfo>;
  streamTurn(sessionId: string, text: string, lang: Lang): AsyncGenerator<TurnPart>;
  endSession(sessionId: string): Promise<void>;
}

export function httpApi(fetchFn: typeof fetch = (...a) => fetch(...a)): TutorApi {
  const post = (url: string, body?: unknown) =>
    fetchFn(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
      credentials: "omit",
    });
  return {
    async getPicker() {
      const r = await fetchFn("/api/personas", { cache: "no-store", credentials: "omit" });
      if (!r.ok) throw new ProviderError("picker_failed");
      return (await r.json()) as PickerData;
    },
    async createSession(p) {
      const { personaId, ...rest } = p;
      const r = await post("/api/sessions", personaId ? { ...rest, persona_id: personaId } : rest);
      if (!r.ok) throw new ProviderError("create_failed");
      const j = (await r.json()) as {
        session_id: string;
        grade: 7 | 8 | 9;
        track: Track;
        lang: Lang;
        scripted: boolean;
        opening: string;
      };
      return {
        sessionId: j.session_id,
        grade: j.grade,
        track: j.track,
        lang: j.lang,
        scripted: j.scripted,
        opening: j.opening,
      };
    },
    async *streamTurn(sessionId, text, lang) {
      let r: Response;
      try {
        r = await post(`/api/sessions/${sessionId}/turns`, { text, lang });
      } catch {
        throw new ProviderError("network");
      }
      if (r.status === 410) throw new SessionGoneError("gone");
      if (!r.ok || !r.body) throw new ProviderError("http");
      for await (const e of readSse(r.body)) {
        if (e.event === "token") yield (JSON.parse(e.data) as { t: string }).t;
        else if (e.event === "message_start") yield { marker: "message" };
        else if (e.event === "divider") yield { marker: "divider" };
        else if (e.event === "error") throw new ProviderError("provider");
        else if (e.event === "done") return;
      }
    },
    async endSession(sessionId) {
      await post(`/api/sessions/${sessionId}/end`);
    },
  };
}
