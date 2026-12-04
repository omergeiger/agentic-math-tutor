// Student chat screen (wireframes W2, W3, W4, W9, W10). Mock provider only, nothing persisted, no content in logs.
import { useCallback, useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { MessageBubble } from "../components/MessageBubble";
import type { ChatMessage } from "../components/MessageBubble";
import { FormulaPreview } from "../components/FormulaPreview";
import { t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf, detectStudentLang } from "../rendering/language";
import type { Lang } from "../rendering/language";
import { typedToMessage } from "../rendering/typedInput";
import type { SessionInfo, TutorApi } from "../api";
import { SessionGoneError } from "../api";

interface Props {
  api: TutorApi;
  initialLang?: Lang;
}
type Phase = "starting" | "chat" | "confirm-end" | "ended" | "failed";

export function TutorChat({ api, initialLang = "he" }: Props) {
  const [lang, setLang] = useState<Lang>(initialLang);
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [phase, setPhase] = useState<Phase>("starting");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [retry, setRetry] = useState<{ text: string; lang: Lang } | null>(null);
  const nextId = useRef(1);
  const listRef = useRef<HTMLDivElement>(null);
  const sessionRef = useRef<SessionInfo | null>(null);
  const langRef = useRef(lang);
  langRef.current = lang;
  const dir = dirOf(lang);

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
    try {
      const s = await api.createSession({ grade: 8, track: "standard", lang: langRef.current });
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

  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, pending]);

  const runTurn = useCallback(
    async (text: string, turnLang: Lang) => {
      const s = sessionRef.current;
      if (!s) return;
      const id = nextId.current++;
      setPending(true);
      setRetry(null);
      let started = false;
      try {
        for await (const tok of api.streamTurn(s.sessionId, text, turnLang)) {
          if (!started) {
            started = true;
            setMessages((m) => [...m, { id, role: "tutor", text: tok, lang: turnLang }]);
          } else {
            setMessages((m) => m.map((x) => (x.id === id ? { ...x, text: x.text + tok } : x)));
          }
        }
      } catch (e) {
        setMessages((m) => m.filter((x) => x.id !== id)); // drop the partial reply; the student's message stays
        if (e instanceof SessionGoneError) setPhase("ended");
        else setRetry({ text, lang: turnLang });
      } finally {
        setPending(false);
      }
    },
    [api],
  );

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
        <button type="button" onClick={() => setPhase("confirm-end")} disabled={phase !== "chat"}>
          {L("endSession")}
        </button>
      </header>

      {retry ? (
        <div className="banner" role="alert" data-testid="error-banner">
          <span>{L("errorBanner")}</span>
          <button type="button" onClick={() => void runTurn(retry.text, retry.lang)}>
            {L("retry")}
          </button>
        </div>
      ) : (
        <div />
      )}

      {phase === "ended" ? (
        <div className="ended" data-testid="ended">
          <p role="status">{L("endedNotice")}</p>
          <button type="button" className="primary" onClick={() => void start()}>
            {L("newSession")}
          </button>
        </div>
      ) : (
        <div className="messages" ref={listRef} role="log" aria-live="polite">
          <div className="messages-inner">
            {messages.map((m) => (
              <MessageBubble
                key={m.id}
                message={m}
                who={L(m.role === "tutor" ? "tutorLabel" : "studentLabel")}
              />
            ))}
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
