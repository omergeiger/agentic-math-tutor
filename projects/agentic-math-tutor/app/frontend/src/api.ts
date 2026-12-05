// Client for the local backend. No message content is ever written to storage, console or logs here.
import { readSse } from "./sse";
import type { Lang } from "./rendering/language";
import { isQuizPayload } from "./artifacts/QuickQuiz";
import type { QuizPayload, QuizSubmission } from "./artifacts/QuickQuiz";
import { isNumberLinePayload } from "./artifacts/NumberLine";
import type { NumberLinePayload, NumberLineSubmission } from "./artifacts/NumberLine";
import { isFunctionGrapherPayload } from "./artifacts/FunctionGrapher";
import type { FunctionGrapherPayload, GrapherSubmission } from "./artifacts/FunctionGrapher";
import { isEquationBalancerPayload } from "./artifacts/EquationBalancer";
import type {
  BalancerOutcome,
  BalancerSubmission,
  EquationBalancerPayload,
} from "./artifacts/EquationBalancer";
import { isGeometryPayload } from "./artifacts/GeometryConstruction";
import type { GeometryPayload, GeometrySubmission } from "./artifacts/GeometryConstruction";

/** An interactive artifact the server rendered; the chat picks the component by `template_id`. */
export type ArtifactPayload =
  QuizPayload | NumberLinePayload | FunctionGrapherPayload | EquationBalancerPayload | GeometryPayload;
export type ArtifactSubmission =
  QuizSubmission | NumberLineSubmission | GrapherSubmission | BalancerSubmission | GeometrySubmission;
/** The server's verdict: a quiz answers correct or incorrect; a number line or grapher also partial; `reset` acknowledges a
 * reset and `none` a committed interaction (nothing was evaluated). */
export type AnswerResult = "correct" | "incorrect" | "partial" | "reset" | "none";

export type Track = "basic" | "standard" | "advanced";
/** One row of a free-try offer: the ordinal the student can type or click, the skill name and a bank statement. */
export interface OfferRow {
  n: number;
  skill: string;
  problem: string;
}
/** One free-try tutor bubble: a string-table key (null = the bank statement alone), its parameters, an optional bank statement
 * and an optional offer list. The server sends keys and bank data only, never composed text (AC-14.4). */
export interface FreeTryMsg {
  key: string | null;
  params: Record<string, string>;
  problem: string | null;
  offer: OfferRow[];
  divider: boolean;
}
export interface SessionInfo {
  sessionId: string;
  grade: 7 | 8 | 9;
  track: Track;
  lang: Lang;
  scripted: boolean;
  opening: string; // a persona's first problem; empty for free try, which starts in the lobby
  freeTry?: FreeTryMsg[]; // the free-try lobby messages (welcome and an offer)
  /** O13: a scripted persona session of the mock: the next student reply is pre-filled and every student input is locked. */
  autofill?: boolean;
}
/** O13: the persona's next scripted reply and, for a deliberate mistake, the misconception name (tooltip). Presenter-facing only:
 * it is shown in the read-only text box and never stored, logged or sent anywhere except as the turn the presenter sends. */
export interface NextReply {
  text: string;
  mistake: { name: string } | null;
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
export type TurnMarker =
  | { marker: "message" }
  | { marker: "divider" }
  | { marker: "artifact"; payload: ArtifactPayload } // a quiz replaces the text bubble just streamed; a number line follows its text
  | { marker: "free_try"; msg: FreeTryMsg } // a free-try tutor bubble built from a string key and bank data
  | { marker: "artifact_failed" }; // the build was refused (or the part was malformed): the text stays as the fallback

/** A teacher-view text: plain catalog text, a string-table key with parameters, an LTR-isolated ID or number, or a joined list.
 * The server never sends message content; every cell is a count, a key or a catalog name (ADR-0011). */
export type Msg =
  string | { s: string; p?: Record<string, Msg> } | { ltr: string } | { join: Msg[]; sep: string };

export interface TeacherHeader {
  status: "completed" | "in_progress";
  persona: string | null;
  grade: 7 | 8 | 9;
  track: Track;
  lang: Lang;
  curriculum_version: string;
  ladder_version: string;
  worked_example_badge: boolean;
}
export interface SummaryRow {
  skill: string;
  grade: number;
  solved_alone: number;
  solved_guided: number;
  solution_shown: number;
  not_secured: boolean;
  mastery: Msg;
  source: Msg;
}
export interface MisconceptionEntry {
  id: string;
  name: string;
  skill: string;
  count: number;
}
export interface PathRow {
  n: number;
  type: string;
  label: Msg;
  detail: Msg;
}
/** The teacher view of a live session (GET /teacher-view). `notice` set means nothing else is shown (W8a). */
export interface TeacherView {
  header: TeacherHeader;
  notice: string | null;
  summary?: SummaryRow[];
  misconceptions?: MisconceptionEntry[];
  path?: PathRow[];
}
export type TurnPart = string | TurnMarker;

export interface TutorApi {
  getPicker(): Promise<PickerData>;
  createSession(p: StartParams): Promise<SessionInfo>;
  streamTurn(sessionId: string, text: string, lang: Lang): AsyncGenerator<TurnPart>;
  endSession(sessionId: string): Promise<void>;
  /** Sends one committed artifact answer (or a reset); the server checks it and returns only the verdict. */
  answerArtifact(sessionId: string, s: ArtifactSubmission): Promise<AnswerResult>;
  /** Best effort: tells the server an artifact fell back to text (no body, no detail), for the teacher-view row (AC-20.4). */
  reportArtifactFailed?(sessionId: string, artifactId: string): Promise<void>;
  /** The equation balancer: the same endpoint, but the reply also carries the new line of an applied step. */
  answerBalancer(sessionId: string, s: BalancerSubmission): Promise<BalancerOutcome>;
  /** O13 autofill sessions only: the next scripted reply, or null once the script is over. */
  getNextReply?(sessionId: string, lang: Lang): Promise<NextReply | null>;
  /** Throws SessionGoneError once the session has ended (HTTP 410): nothing is shown then. */
  getTeacherView(sessionId: string, lang: Lang): Promise<TeacherView>;
}

/** Shape check for a free-try message from the server; anything else is dropped (the turn then shows nothing, never invented text). */
export function parseFreeTry(raw: unknown): FreeTryMsg | null {
  if (typeof raw !== "object" || raw === null) return null;
  const m = raw as Record<string, unknown>;
  const offer = Array.isArray(m.offer) ? m.offer : [];
  const rows = offer.filter(
    (o): o is OfferRow =>
      typeof o === "object" &&
      o !== null &&
      typeof (o as OfferRow).n === "number" &&
      typeof (o as OfferRow).skill === "string" &&
      typeof (o as OfferRow).problem === "string",
  );
  if ((m.key !== null && typeof m.key !== "string") || rows.length !== offer.length) return null;
  const params: Record<string, string> = {};
  if (typeof m.params === "object" && m.params !== null)
    for (const [k, v] of Object.entries(m.params)) if (typeof v === "string") params[k] = v;
  return {
    key: m.key as string | null,
    params,
    problem: typeof m.problem === "string" ? m.problem : null,
    offer: rows,
    divider: m.divider === true,
  };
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
  const postAnswer = async (sessionId: string, s: ArtifactSubmission): Promise<Record<string, unknown>> => {
    // the body is exactly the server's QuizAnswer model (kind plus the answer fields); the artifact id is in the path
    const body: Record<string, unknown> = { kind: s.kind };
    for (const k of [
      "option_id",
      "answer",
      "boundary",
      "closed",
      "direction",
      "handles",
      "point",
      "step",
      "values",
      "roles",
      "pairs",
    ] as const)
      if (k in s && (s as unknown as Record<string, unknown>)[k] !== undefined)
        body[k] = (s as unknown as Record<string, unknown>)[k];
    const r = await post(
      `/api/sessions/${sessionId}/artifacts/${encodeURIComponent(s.artifact_id)}/answer`,
      body,
    );
    if (r.status === 410) throw new SessionGoneError("gone");
    if (!r.ok) throw new ProviderError("answer_failed");
    return (await r.json()) as Record<string, unknown>;
  };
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
        free_try?: unknown[] | null;
        autofill?: boolean;
      };
      const freeTry = (j.free_try ?? []).map(parseFreeTry).filter((m): m is FreeTryMsg => m !== null);
      return {
        sessionId: j.session_id,
        grade: j.grade,
        track: j.track,
        lang: j.lang,
        scripted: j.scripted,
        opening: j.opening,
        ...(j.autofill ? { autofill: true } : {}),
        ...(freeTry.length > 0 ? { freeTry } : {}),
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
        else if (e.event === "free_try") {
          let msg: FreeTryMsg | null = null;
          try {
            msg = parseFreeTry(JSON.parse(e.data));
          } catch {
            /* malformed part: nothing is shown for it */
          }
          if (msg) yield { marker: "free_try", msg };
        } else if (e.event === "artifact") {
          let payload: unknown = null;
          try {
            payload = JSON.parse(e.data);
          } catch {
            /* malformed part: fall through to the text fallback */
          }
          yield isQuizPayload(payload) ||
          isNumberLinePayload(payload) ||
          isFunctionGrapherPayload(payload) ||
          isEquationBalancerPayload(payload) ||
          isGeometryPayload(payload)
            ? { marker: "artifact", payload }
            : { marker: "artifact_failed" };
        } else if (e.event === "artifact_failed") yield { marker: "artifact_failed" };
        else if (e.event === "error") throw new ProviderError("provider");
        else if (e.event === "done") return;
      }
    },
    async endSession(sessionId) {
      await post(`/api/sessions/${sessionId}/end`);
    },
    async answerArtifact(sessionId, s) {
      const j = await postAnswer(sessionId, s);
      if (
        j.result !== "correct" &&
        j.result !== "incorrect" &&
        j.result !== "partial" &&
        j.result !== "reset" &&
        j.result !== "none"
      )
        throw new ProviderError("answer_failed");
      return j.result;
    },
    async reportArtifactFailed(sessionId, artifactId) {
      await post(`/api/sessions/${sessionId}/artifacts/${encodeURIComponent(artifactId)}/render-failed`);
    },
    async answerBalancer(sessionId, s) {
      const j = await postAnswer(sessionId, s);
      const r = j.result;
      if (r !== "correct" && r !== "incorrect" && r !== "partial" && r !== "reset" && r !== "none")
        throw new ProviderError("answer_failed");
      const line = j.line as { n?: unknown; text?: unknown } | null | undefined;
      return {
        result: r,
        applied: j.applied === true,
        line:
          line && typeof line.n === "number" && typeof line.text === "string"
            ? { n: line.n, text: line.text }
            : null,
        locked: j.locked === true,
      };
    },
    async getNextReply(sessionId, lang) {
      const r = await fetchFn(`/api/sessions/${sessionId}/next-reply?lang=${lang}`, {
        cache: "no-store",
        credentials: "omit",
      });
      if (r.status === 410) throw new SessionGoneError("gone");
      if (!r.ok) throw new ProviderError("next_reply_failed");
      const j = (await r.json()) as { reply: { text?: unknown; mistake?: { name?: unknown } | null } | null };
      if (!j.reply || typeof j.reply.text !== "string") return null;
      const name = j.reply.mistake?.name;
      return {
        text: j.reply.text,
        mistake: j.reply.mistake ? { name: typeof name === "string" ? name : "" } : null,
      };
    },
    async getTeacherView(sessionId, lang) {
      const r = await fetchFn(`/api/sessions/${sessionId}/teacher-view?lang=${lang}`, {
        cache: "no-store",
        credentials: "omit",
      });
      if (r.status === 410) throw new SessionGoneError("gone");
      if (!r.ok) throw new ProviderError("teacher_view_failed");
      return (await r.json()) as TeacherView;
    },
  };
}
