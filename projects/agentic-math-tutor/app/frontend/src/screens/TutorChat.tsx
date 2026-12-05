// Student chat screen (wireframes W2, W3, W4, W9, W10). Mock provider only, nothing persisted, no content in logs.
import { useCallback, useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { MessageBubble } from "../components/MessageBubble";
import type { ChatMessage } from "../components/MessageBubble";
import { FormulaPreview } from "../components/FormulaPreview";
import { TeacherView } from "../components/TeacherView";
import { QuickQuiz } from "../artifacts/QuickQuiz";
import { presetFor } from "../artifacts/QuickQuiz";
import type { QuizResult, QuizSubmission } from "../artifacts/QuickQuiz";
import { NumberLine } from "../artifacts/NumberLine";
import type { NumberLineResult, NumberLineSubmission } from "../artifacts/NumberLine";
import { FunctionGrapher } from "../artifacts/FunctionGrapher";
import type { GrapherResult, GrapherSubmission } from "../artifacts/FunctionGrapher";
import { EquationBalancer } from "../artifacts/EquationBalancer";
import type { BalancerOutcome, BalancerSubmission } from "../artifacts/EquationBalancer";
import { GeometryConstruction } from "../artifacts/GeometryConstruction";
import type { GeometryResult, GeometrySubmission } from "../artifacts/GeometryConstruction";
import { ArtifactBoundary } from "../artifacts/ArtifactBoundary";
import type { AnswerResult, ArtifactSubmission } from "../api";
import { hasString, t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf, detectStudentLang } from "../rendering/language";
import type { Lang } from "../rendering/language";
import { typedToMessage } from "../rendering/typedInput";
import type { FreeTryMsg, NextReply, SessionInfo, StartParams, TutorApi } from "../api";
import { SessionGoneError } from "../api";

interface Props {
  api: TutorApi;
  initialLang?: Lang;
  /** What the picker chose; defaults keep the chat usable on its own (tests, dev). The language follows the live switch. */
  params?: Omit<StartParams, "lang">;
  /** Back to the start screen, offered once the conversation has ended (its data is already dropped). */
  onBack?: () => void;
}
/** The text of a free-try bubble: its string-table entry (if any) and then the bank statement. No composed text comes from the server. */
function freeTryText(m: FreeTryMsg, lang: Lang): string {
  const head = m.key !== null && hasString(m.key) ? t(m.key as StringKey, lang, m.params) : "";
  return [head, m.problem ?? ""].filter((x) => x !== "").join("\n\n");
}

type Phase = "starting" | "chat" | "confirm-end" | "ended" | "failed";

export function TutorChat({ api, initialLang = "he", params, onBack }: Props) {
  const [lang, setLang] = useState<Lang>(initialLang);
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [phase, setPhase] = useState<Phase>("starting");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [fill, setFill] = useState<NextReply | null>(null); // O13: the scripted next reply (autofill sessions only)
  const [quizDone, setQuizDone] = useState<number[]>([]); // message ids of quizzes the presenter already submitted
  const [retry, setRetry] = useState<{ text: string; lang: Lang } | null>(null);
  const [teacherOpen, setTeacherOpen] = useState(false);
  const [teacherTick, setTeacherTick] = useState(0); // bumped after each turn and answer so an open view refreshes
  const onTeacherGone = useCallback(() => setPhase("ended"), []);
  const nextId = useRef(1);
  const listRef = useRef<HTMLDivElement>(null);
  const sessionRef = useRef<SessionInfo | null>(null);
  const langRef = useRef(lang);
  langRef.current = lang;
  const dir = dirOf(lang);
  const autofill = session?.autofill === true;
  const paramsRef = useRef(params);
  paramsRef.current = params;

  // document root follows the session language (AC-17.1); the choice is in memory only
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = dir;
  }, [lang, dir]);

  useEffect(() => setFill(null), [lang]); // a language switch drops the old-language reply until the new one arrives

  // O13: after every tutor reply (and on a language switch) ask for the scripted next reply; it is shown, never stored or logged
  useEffect(() => {
    if (!autofill || !api.getNextReply || phase !== "chat" || pending || !session) return;
    let live = true;
    api
      .getNextReply(session.sessionId, lang)
      .then((r) => live && setFill(r))
      .catch((e: unknown) => {
        if (!live) return;
        setFill(null);
        if (e instanceof SessionGoneError) setPhase("ended");
      });
    return () => {
      live = false;
    };
  }, [autofill, api, phase, pending, session, lang, messages.length]);

  const freeTryBubbles = (m: FreeTryMsg, msgLang: Lang): ChatMessage[] => [
    ...(m.divider ? [{ id: nextId.current++, role: "divider" as const, text: "", lang: msgLang }] : []),
    {
      id: nextId.current++,
      role: "tutor" as const,
      text: freeTryText(m, msgLang),
      lang: msgLang,
      ...(m.offer.length > 0 ? { offer: m.offer } : {}),
    },
  ];

  const start = useCallback(async () => {
    setPhase("starting");
    setMessages([]);
    setRetry(null);
    setInput("");
    setFill(null);
    setQuizDone([]);
    setTeacherOpen(false);
    try {
      const s = await api.createSession({
        grade: paramsRef.current?.grade ?? 8,
        track: paramsRef.current?.track ?? "standard",
        personaId: paramsRef.current?.personaId,
        lang: langRef.current,
      });
      sessionRef.current = s;
      setSession(s);
      const lobby: ChatMessage[] = (s.freeTry ?? []).flatMap((m) => freeTryBubbles(m, s.lang));
      setMessages(
        s.freeTry ? lobby : [{ id: nextId.current++, role: "tutor", text: s.opening, lang: s.lang }],
      );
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
            else if (part.marker === "free_try") {
              // the server's divider event (if any) already added the separator, so only the bubble is added here
              const id = nextId.current++;
              created.push(id);
              current = null;
              const msg = part.msg;
              setMessages((m) => [
                ...m,
                {
                  id,
                  role: "tutor",
                  text: freeTryText(msg, turnLang),
                  lang: turnLang,
                  ...(msg.offer.length > 0 ? { offer: msg.offer } : {}),
                },
              ]);
            } else if (part.marker === "artifact") {
              // a quiz replaces the text just streamed (no duplicate); a number line keeps it (the inequality to solve is in
              // that text). On artifact_failed the text simply stays.
              const dup = part.payload.template_id === "quick-quiz" ? current : null;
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

  // best effort: the fallback text is already on screen, so a failed report changes nothing
  const reportFailed = (artifactId: string) => {
    const s = sessionRef.current;
    if (!s || !api.reportArtifactFailed) return;
    api
      .reportArtifactFailed(s.sessionId, artifactId)
      .then(() => setTeacherTick((n) => n + 1))
      .catch(() => undefined);
  };

  const answerArtifact = async (sub: ArtifactSubmission): Promise<AnswerResult> => {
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
  const answerQuiz = async (sub: QuizSubmission): Promise<QuizResult> =>
    (await answerArtifact(sub)) === "correct" ? "correct" : "incorrect";
  const answerLine = async (sub: NumberLineSubmission): Promise<NumberLineResult> => {
    const r = await answerArtifact(sub);
    return r === "correct" || r === "partial" ? r : "incorrect"; // a reset acknowledgement carries no verdict
  };

  const answerBalancer = async (sub: BalancerSubmission): Promise<BalancerOutcome> => {
    const s = sessionRef.current;
    if (!s) throw new SessionGoneError("gone");
    try {
      const r = await api.answerBalancer(s.sessionId, sub);
      setTeacherTick((n) => n + 1);
      return r;
    } catch (e) {
      if (e instanceof SessionGoneError) setPhase("ended");
      throw e;
    }
  };

  const answerGeometry = async (sub: GeometrySubmission): Promise<GeometryResult> =>
    await answerArtifact(sub);
  const answerGrapher = async (sub: GrapherSubmission): Promise<GrapherResult> => await answerArtifact(sub);

  const send = (raw: string) => {
    if (!raw || pending) return;
    const studentLang = detectStudentLang(raw, lang);
    const message = typedToMessage(raw);
    setMessages((m) => [...m, { id: nextId.current++, role: "student", text: message, lang: studentLang }]);
    setInput("");
    setFill(null);
    void runTurn(message, lang);
  };
  const onSubmit = (ev: FormEvent) => {
    ev.preventDefault();
    if (autofill) {
      if (fill && !gated) send(fill.text.trim()); // the presenter only presses send: the text box is read-only
      return;
    }
    send(input.trim());
  };

  const endSession = async () => {
    const s = sessionRef.current;
    sessionRef.current = null;
    setSession(null);
    setMessages([]); // conversation data is dropped from memory (AC-16.6)
    setTeacherOpen(false);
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

  // O13: the newest artifact is the one the scripted reply answers; a quiz gets that reply pre-selected and must be submitted first
  const lastArtifact = [...messages].reverse().find((m) => m.role === "artifact");
  const quizPreset =
    autofill &&
    fill &&
    lastArtifact?.quiz?.template_id === "quick-quiz" &&
    !quizDone.includes(lastArtifact.id)
      ? presetFor(lastArtifact.quiz, fill.text)
      : null;
  const gated = quizPreset !== null;
  const shownInput = autofill ? (fill?.text ?? "") : input;

  const lastOfferId = [...messages].reverse().find((m) => m.offer && m.offer.length > 0)?.id;
  const showTeacher = teacherOpen && session !== null && phase !== "ended";
  return (
    <div className={`shell${showTeacher ? " with-panel" : ""}`} lang={lang} dir={dir}>
      <div className="chat">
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
                  <div
                    key={m.id}
                    className={
                      autofill && m.quiz.template_id !== "quick-quiz" ? "artifact-locked" : undefined
                    }
                    inert={autofill && m.quiz.template_id !== "quick-quiz"}
                    data-testid={
                      autofill && m.quiz.template_id !== "quick-quiz" ? "artifact-locked" : undefined
                    }
                  >
                    <ArtifactBoundary payload={m.quiz} lang={m.lang} onFailed={reportFailed}>
                      {m.quiz.template_id === "number-line" ? (
                        <NumberLine key={m.id} payload={m.quiz} lang={m.lang} onSubmit={answerLine} />
                      ) : m.quiz.template_id === "function-grapher" ? (
                        <FunctionGrapher key={m.id} payload={m.quiz} lang={m.lang} onSubmit={answerGrapher} />
                      ) : m.quiz.template_id === "equation-balancer" ? (
                        <EquationBalancer
                          key={m.id}
                          payload={m.quiz}
                          lang={m.lang}
                          onSubmit={answerBalancer}
                        />
                      ) : m.quiz.template_id === "geometry-construction" ? (
                        <GeometryConstruction
                          key={m.id}
                          payload={m.quiz}
                          lang={m.lang}
                          onSubmit={answerGeometry}
                        />
                      ) : (
                        <QuickQuiz
                          key={m.id}
                          payload={m.quiz}
                          lang={m.lang}
                          once
                          onSubmit={answerQuiz}
                          lockInputs={autofill}
                          preset={m.id === lastArtifact?.id ? quizPreset : null}
                          onDone={() => setQuizDone((d) => [...d, m.id])}
                        />
                      )}
                    </ArtifactBoundary>
                  </div>
                ) : (
                  <MessageBubble
                    key={m.id}
                    message={m}
                    who={L(m.role === "tutor" ? "tutorLabel" : "studentLabel")}
                    onPick={m.id === lastOfferId && phase === "chat" ? (n) => send(String(n)) : undefined}
                    pickDisabled={pending}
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
                  value={shownInput}
                  readOnly={autofill}
                  data-testid={autofill ? "scripted-input" : undefined}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder={L("inputPlaceholder")}
                  aria-label={L("inputLabel")}
                  maxLength={2000}
                  autoComplete="off"
                  disabled={phase !== "chat" || (autofill && fill === null)}
                />
                <button
                  type="submit"
                  className="primary"
                  disabled={phase !== "chat" || pending || shownInput.trim() === "" || gated}
                >
                  {L("send")}
                </button>
              </div>
              {autofill && fill?.mistake && (
                <p
                  className="mistake-cue"
                  data-testid="mistake-cue"
                  title={fill.mistake.name}
                  aria-label={`${L("deliberateMistake")}: ${fill.mistake.name}`}
                >
                  <span aria-hidden="true">⚠</span> {L("deliberateMistake")}
                </p>
              )}
              <FormulaPreview value={shownInput} lang={lang} dir={dir} label={L("previewLabel")} />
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
      {showTeacher && (
        <TeacherView
          api={api}
          sessionId={session.sessionId}
          lang={lang}
          refreshKey={teacherTick}
          onClose={() => setTeacherOpen(false)}
          onGone={onTeacherGone}
        />
      )}
    </div>
  );
}
