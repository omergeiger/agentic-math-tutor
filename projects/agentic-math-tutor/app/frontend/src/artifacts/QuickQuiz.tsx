// quick-quiz (docs/artifacts/quick-quiz.md, ADR-0007). Inline <figure>, no canvas, no storage: the selection and the typed
// answer live only in component state and go to the parent once, on "Check". The payload carries no key (server side check).
import { useEffect, useId, useState } from "react";
import { MathText } from "../components/MathText";
import { t } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";

export interface QuizPayload {
  artifact_id: string;
  template_id: "quick-quiz";
  schema_version: string;
  mode: "multiple_choice" | "short_answer" | "reveal_answer";
  stem: string;
  options?: { option_id: string; label: string }[];
  reveal?: string;
}
export type QuizResult = "correct" | "incorrect";
export interface QuizSubmission {
  artifact_id: string;
  kind: "answer_submitted";
  option_id?: string;
  answer?: string;
}

/** Defense in depth (ADR-0007): the same bounds as quick-quiz.schema.json for the fields the client reads. */
export function isQuizPayload(p: unknown): p is QuizPayload {
  if (typeof p !== "object" || p === null) return false;
  const q = p as Record<string, unknown>;
  if (q.template_id !== "quick-quiz" || q.schema_version !== "0.1" || typeof q.stem !== "string")
    return false;
  if (
    typeof q.artifact_id !== "string" ||
    !["multiple_choice", "short_answer", "reveal_answer"].includes(String(q.mode))
  )
    return false;
  if (q.mode === "multiple_choice") {
    const o = q.options;
    return (
      Array.isArray(o) &&
      o.length >= 2 &&
      o.length <= 4 &&
      o.every((x) => typeof x?.option_id === "string" && typeof x?.label === "string")
    );
  }
  return q.mode !== "reveal_answer" || typeof q.reveal === "string";
}

/** O13: the scripted answer for a quiz, matched on the option label (math delimiters and spaces ignored) or typed as is. */
export interface QuizPreset {
  choice?: string;
  text?: string;
}
const norm = (x: string) => x.replace(/\$|\\,|\s/g, "");
export function presetFor(payload: QuizPayload, reply: string): QuizPreset | null {
  if (payload.mode === "short_answer") return { text: reply };
  if (payload.mode !== "multiple_choice") return null;
  const o = payload.options?.find((x) => norm(x.label) === norm(reply));
  return o ? { choice: o.option_id } : null;
}

interface Props {
  payload: QuizPayload;
  lang: Lang;
  /** Sends the one committed answer to the server and resolves with its result. */
  onSubmit: (s: QuizSubmission) => Promise<QuizResult>;
  /** Chat mode: the first verdict, right or wrong, ends the quiz (inputs and Check stay disabled). Default allows a retry. */
  once?: boolean;
  /** O13 demo autofill: inputs are locked; a preset fills the scripted answer so only "Check" is pressed. */
  lockInputs?: boolean;
  preset?: QuizPreset | null;
  /** Called after the verdict arrives (the chat then lets the presenter send the turn). */
  onDone?: () => void;
}

export function QuickQuiz({
  payload,
  lang,
  onSubmit,
  once = false,
  lockInputs = false,
  preset,
  onDone,
}: Props) {
  const dir = dirOf(lang);
  const L = (k: Parameters<typeof t>[0]) => t(k, lang);
  const uid = useId();
  const [choice, setChoice] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [result, setResult] = useState<QuizResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const locked = result === "correct" || busy || (once && result !== null);
  const inputsLocked = locked || lockInputs;
  useEffect(() => {
    if (!preset || result !== null) return;
    if (preset.choice !== undefined) setChoice(preset.choice);
    if (preset.text !== undefined) setText(preset.text);
  }, [preset, result]);
  const ready = payload.mode === "multiple_choice" ? choice !== null : text.trim() !== "";

  const check = async () => {
    if (!ready || locked) return;
    setBusy(true);
    setFailed(false);
    try {
      const s: QuizSubmission = { artifact_id: payload.artifact_id, kind: "answer_submitted" };
      if (payload.mode === "multiple_choice") s.option_id = choice!;
      else s.answer = text;
      setResult(await onSubmit(s));
      onDone?.();
    } catch {
      setFailed(true); // nothing is lost: the selection stays
    } finally {
      setBusy(false);
    }
  };

  const feedback = result === "correct" ? L("quizCorrect") : result === "incorrect" ? L("quizNotQuite") : "";

  return (
    <figure className="artifact quick-quiz" data-template="quick-quiz" lang={lang} dir={dir}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void check();
        }}
      >
        <fieldset disabled={payload.mode === "reveal_answer"}>
          <legend>
            <MathText text={payload.stem} dir={dir} />
          </legend>
          {payload.mode === "multiple_choice" &&
            payload.options!.map((o) => (
              <label key={o.option_id} className="quiz-option">
                <input
                  type="radio"
                  name={`quiz-${uid}`}
                  value={o.option_id}
                  checked={choice === o.option_id}
                  disabled={inputsLocked}
                  onChange={() => {
                    setChoice(o.option_id);
                    setResult(null); // a new pick after a wrong answer clears the old verdict
                  }}
                />
                <MathText text={o.label} dir={dir} />
              </label>
            ))}
          {payload.mode === "short_answer" && (
            <>
              <label htmlFor={`${uid}-in`}>{L("quizAnswerLabel")}</label>
              <input
                id={`${uid}-in`}
                type="text"
                dir="ltr"
                autoComplete="off"
                maxLength={200}
                value={text}
                readOnly={lockInputs}
                disabled={locked}
                aria-describedby={`${uid}-hint`}
                onChange={(e) => {
                  setText(e.target.value);
                  setResult(null);
                }}
              />
              <p id={`${uid}-hint`} className="quiz-hint">
                {L("quizAnswerHint")}
              </p>
            </>
          )}
          {payload.mode === "reveal_answer" && (
            <p className="quiz-reveal">
              <strong>{L("quizWorkedAnswer")}: </strong>
              <MathText text={payload.reveal ?? ""} dir={dir} />
            </p>
          )}
        </fieldset>
        {payload.mode !== "reveal_answer" && (
          <button type="submit" className="primary" disabled={!ready || locked}>
            {L("quizCheck")}
          </button>
        )}
        <p
          role="status"
          aria-live="polite"
          className={`quiz-feedback ${result ?? ""}`}
          data-testid="quiz-feedback"
        >
          {result === "correct" ? "✓ " : result === "incorrect" ? "✗ " : ""}
          {feedback}
        </p>
        {failed && (
          <p role="alert" className="banner">
            {L("retry")}
          </p>
        )}
      </form>
    </figure>
  );
}
