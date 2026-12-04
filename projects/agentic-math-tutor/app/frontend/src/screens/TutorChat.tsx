// Student chat screen (wireframes W2, W3, W4, W9, W10). Mock provider only, nothing persisted, no content in logs.
import { useCallback, useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { MessageBubble } from "../components/MessageBubble";
import type { ChatMessage } from "../components/MessageBubble";
import { FormulaPreview } from "../components/FormulaPreview";
import { TeacherArtifactRows } from "../components/TeacherArtifactRows";
import { QuickQuiz } from "../artifacts/QuickQuiz";
import type { QuizResult, QuizSubmission } from "../artifacts/QuickQuiz";
import { t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf, detectStudentLang } from "../rendering/language";
import type { Lang } from "../rendering/language";
import { typedToMessage } from "../rendering/typedInput";
import type { SessionInfo, StartParams, TeacherRow, TutorApi } from "../api";
import { SessionGoneError } from "../api";

interface Props {
  api: TutorApi;
  initialLang?: Lang;
  /** What the picker chose; defaults keep the chat usable on its own (tests, dev). The language follows the live switch. */
  params?: Omit<StartParams, "lang">;
  /** Back to the start screen, offered once the conversation has ended (its data is already dropped). */
  onBack?: () => void;
}
type Phase = "starting" | "chat" | "confirm-end" | "ended" | "failed";

export function TutorChat({ api, initialLang = "he", params, onBack }: Props) {
  const [lang, setLang] = useState<Lang>(initialLang);
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [phase, setPhase] = useState<Phase>("starting");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [retry, setRetry] = useState<{ text: string; lang: Lang } | null>(null);
  const [teacherOpen, setTeacherOpen] = useState(false);
  const [teacherRows, setTeacherRows] = useState<TeacherRow[] | null>(null); // null: not loaded, [] loaded and empty
  const [teacherFailed, setTeacherFailed] = useState(false);
  const [teacherTick, setTeacherTick] = useState(0); // bumped after each turn and answer so an open view refreshes
  const nextId = useRef(1);
  const listRef = useRef<HTMLDivElement>(null);
  const sessionRef = useRef<SessionInfo | null>(null);
  const langRef = useRef(lang);
  langRef.current = lang;
  const dir = dirOf(lang);
  const paramsRef = useRef(params);
  paramsRef.current = params;

  // document root follows the session language (AC-17.1); the choice is in memory only
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = dir;
  }, [lang, dir]);

  const start = useCallback(async () => {
    setPhase("starting");
    setMessages([]);
    setRetry(null);
    setInput("");
    setTeacherOpen(false);
    setTeacherRows(null);
    try {
      const s = await api.createSession({
        grade: paramsRef.current?.grade ?? 8,
        track: paramsRef.current?.track ?? "standard",
        personaId: paramsRef.current?.personaId,
        lang: langRef.current,
      });
      sessionRef.current = s;
      setSession(s);
      setMessages([{ id: nextId.current++, role: "tutor", text: s.opening, lang: s.lang }]);
      setPhase("chat");
    } catch {
      setPhase("failed");
    }
  }, [api]);

  useEffect(() => {
    void start();
  }, [start]);

  // D-S1-02 / OQ-24: leaving the page ends the session, so warn while the conversation has started. The browser shows its own
  // generic text (custom text is ignored), which is why there is no string-table entry. Nothing is read from the content.
  const activeRef = useRef(false);
  activeRef.current =
    session !== null &&
    (phase === "chat" || phase === "confirm-end") &&
    (input.trim() !== "" || messages.some((m) => m.role === "student"));
  useEffect(() => {
    const onBeforeUnload = (ev: BeforeUnloadEvent) => {
      if (!activeRef.current) return;
      ev.preventDefault();
      ev.returnValue = "";
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, []);

  // reload or tab close counts as "ended" (ADR-0003)
  useEffect(() => {
    const onHide = () => {
      const s = sessionRef.current;
      if (s && typeof navigator.sendBeacon === "function")
        navigator.sendBeacon(`/api/sessions/${s.sessionId}/end`);
    };
    window.addEventListener("pagehide", onHide);
    return () => window.removeEventListener("pagehide", onHide);
  }, []);

  // the teacher view reads only the coded artifact rows (no text); it is fetched while open and refreshed after each turn or answer
  useEffect(() => {
    const s = sessionRef.current;
    if (!teacherOpen || !s) return;
    let live = true;
    api
      .getTeacherRows(s.sessionId, lang)
      .then((rows) => {
        if (!live) return;
        setTeacherRows(rows);
        setTeacherFailed(false);
      })
      .catch(() => live && setTeacherFailed(true));
    return () => {
      live = false;
    };
  }, [api, teacherOpen, teacherTick, lang, session]);

  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, pending]);

  const runTurn = useCallback(
    async (text: string, turnLang: Lang) => {
      const s = sessionRef.current;
      if (!s) return;
      const created: number[] = []; // every bubble or divider this turn added, dropped together on failure
      let current: number | null = null; // the bubble tokens are streaming into, null until the next token
      setPending(true);
      setRetry(null);
      try {
        for await (const part of api.streamTurn(s.sessionId, text, turnLang)) {
          if (typeof part !== "string") {
            if (part.marker === "message") current = null;
            else if (part.marker === "artifact") {
              // the quiz replaces the text just streamed (no duplicate); on artifact_failed that text simply stays
              const dup = current;
              if (dup !== null) {
                created.splice(created.indexOf(dup), 1);
                setMessages((m) => m.filter((x) => x.id !== dup));
              }
              current = null;
              const qid = nextId.current++;
              created.push(qid);
              const quiz = part.payload;
              setMessages((m) => [...m, { id: qid, role: "artifact", text: "", lang: turnLang, quiz }]);
            } else if (part.marker === "artifact_failed") current = null;
            else {
              const did = nextId.current++;
              created.push(did);
              setMessages((m) => [...m, { id: did, role: "divider", text: "", lang: turnLang }]);
            }
            continue;
          }
          if (current === null) {
            const id = nextId.current++;
            current = id;
            created.push(id);
            setMessages((m) => [...m, { id, role: "tutor", text: part, lang: turnLang }]);
          } else {
            const id = current;
            setMessages((m) => m.map((x) => (x.id === id ? { ...x, text: x.text + part } : x)));
          }
        }
      } catch (e) {
        setMessages((m) => m.filter((x) => !created.includes(x.id))); // drop the partial reply; the student's message stays
        if (e instanceof SessionGoneError) setPhase("ended");
        else setRetry({ text, lang: turnLang });
      } finally {
        setPending(false);
        setTeacherTick((n) => n + 1);
      }
    },
    [api],
  );

  const answerQuiz = async (sub: QuizSubmission): Promise<QuizResult> => {
    const s = sessionRef.current;
    if (!s) throw new SessionGoneError("gone");
    try {
      const r = await api.answerArtifact(s.sessionId, sub);
      setTeacherTick((n) => n + 1);
      return r;
    } catch (e) {
      if (e instanceof SessionGoneError) setPhase("ended");
      throw e;
    }
  };

  const onSubmit = (ev: FormEvent) => {
    ev.preventDefault();
    const raw = input.trim();
    if (!raw || pending) return;
    const studentLang = detectStudentLang(raw, lang);
    const message = typedToMessage(raw);
    setMessages((m) => [...m, { id: nextId.current++, role: "student", text: message, lang: studentLang }]);
    setInput("");
    void runTurn(message, lang);
  };

  const endSession = async () => {
    const s = sessionRef.current;
    sessionRef.current = null;
    setSession(null);
    setMessages([]); // conversation data is dropped from memory (AC-16.6)
    setTeacherOpen(false);
    setTeacherRows(null);
    setInput("");
    setPhase("ended");
    if (s) await api.endSession(s.sessionId).catch(() => undefined);
  };

  const L = (k: StringKey, p?: Record<string, string>) => t(k, lang, p);
  const gradeTrack = session
    ? L("gradeTrack", {
        grade: L(`grade_${session.grade}` as StringKey),
        track: L(`track_${session.track}` as StringKey),
      })
    : "";

  return (
    <div className="chat" lang={lang} dir={dir}>
      <header className="topbar">
        <span className="indicator" data-testid="grade-track">
          {gradeTrack}
        </span>
        {session?.scripted && (
          <span className="badge" data-testid="scripted-badge">
            {L("scriptedBadge")}
          </span>
        )}
        <span className="spacer" />
        <div className="lang-switch" role="group" aria-label={L("langSwitchLabel")}>
          <button
            type="button"
            lang="en"
            dir="ltr"
            aria-pressed={lang === "en"}
            onClick={() => setLang("en")}
          >
            EN
          </button>
          <button
            type="button"
            lang="he"
            dir="rtl"
            aria-pressed={lang === "he"}
            onClick={() => setLang("he")}
          >
            עב
          </button>
        </div>
        <button
          type="button"
          aria-pressed={teacherOpen}
          onClick={() => setTeacherOpen((o) => !o)}
          disabled={phase !== "chat" && phase !== "confirm-end"}
          data-testid="teacher-toggle"
        >
          {L(teacherOpen ? "teacherViewClose" : "teacherViewOpen")}
        </button>
        <button type="button" onClick={() => setPhase("confirm-end")} disabled={phase !== "chat"}>
          {L("endSession")}
        </button>
      </header>

      {session && (
        <div className="disclosure" data-testid="ai-disclosure">
          <p>{L("aiDisclosure")}</p>
          {session.scripted && <p data-testid="ai-disclosure-scripted">{L("aiDisclosureScripted")}</p>}
        </div>
      )}

      <div className="status-slot">
        {teacherOpen && phase !== "ended" && (
          <>
            {teacherFailed && (
              <p role="alert" className="banner" data-testid="teacher-failed">
                {L("teacherRowsFailed")}
              </p>
            )}
            {teacherRows !== null && <TeacherArtifactRows rows={teacherRows} lang={lang} />}
          </>
        )}
        {retry ? (
          <div className="banner" role="alert" data-testid="error-banner">
            <span>{L("errorBanner")}</span>
            <button type="button" onClick={() => void runTurn(retry.text, retry.lang)}>
              {L("retry")}
            </button>
          </div>
        ) : (
          <></>
        )}
      </div>

      {phase === "ended" ? (
        <div className="ended" data-testid="ended">
          <p role="status">{L("endedNotice")}</p>
          <button type="button" className="primary" onClick={() => void start()}>
            {L("newSession")}
          </button>
          {onBack && (
            <button type="button" onClick={onBack} data-testid="to-picker">
              {L("toPicker")}
            </button>
          )}
        </div>
      ) : (
        <div className="messages" ref={listRef} role="log" aria-live="polite">
          <div className="messages-inner">
            {messages.map((m) =>
              m.role === "divider" ? (
                <div key={m.id} className="check-divider" role="separator" data-testid="check-divider">
                  {L("checkDividerLabel")}
                </div>
              ) : m.role === "artifact" && m.quiz ? (
                <QuickQuiz key={m.id} payload={m.quiz} lang={m.lang} once onSubmit={answerQuiz} />
              ) : (
                <MessageBubble
                  key={m.id}
                  message={m}
                  who={L(m.role === "tutor" ? "tutorLabel" : "studentLabel")}
                />
              ),
            )}
            {pending && (
              <div className="thinking" role="status" data-testid="thinking">
                {L("thinking")}
              </div>
            )}
          </div>
        </div>
      )}

      {phase !== "ended" && (
        <form className="composer" onSubmit={onSubmit}>
          <div className="composer-inner">
            <div className="composer-row">
              <input
                type="text"
                dir="auto"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={L("inputPlaceholder")}
                aria-label={L("inputLabel")}
                maxLength={2000}
                autoComplete="off"
                disabled={phase !== "chat"}
              />
              <button
                type="submit"
                className="primary"
                disabled={phase !== "chat" || pending || input.trim() === ""}
              >
                {L("send")}
              </button>
            </div>
            <FormulaPreview value={input} lang={lang} dir={dir} label={L("previewLabel")} />
          </div>
        </form>
      )}

      {phase === "confirm-end" && (
        <div className="dialog" role="dialog" aria-modal="true" aria-label={L("endSession")}>
          <div>
            <p>{L("endConfirmText")}</p>
            <div className="actions">
              <button type="button" className="primary" onClick={() => void endSession()}>
                {L("endConfirmYes")}
              </button>
              <button type="button" onClick={() => setPhase("chat")}>
                {L("endConfirmNo")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
