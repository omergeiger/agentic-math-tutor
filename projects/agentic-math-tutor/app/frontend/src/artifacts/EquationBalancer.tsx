// equation-balancer (docs/artifacts/equation-balancer.md, slice 14): the student solves a linear equation or a system of two,
// one balanced operation per step. The server computes every result and returns the new line; this component only shows the
// lines the server has accepted, the operation palette and neutral feedback. The payload carries the given equations and
// the palette, never the solution values; `show_solution` (rung 4 or worked-example mode) shows the server's worked sequence.
// Each equation line is an isolated LTR math unit in both languages (never reordered, never mirrored); labels and chips are
// HTML from the string table. Operands and typed values live in component state only (no storage, no logging).
import { useId, useRef, useState } from "react";
import { MathText } from "../components/MathText";
import { t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";

export type BalancerOp =
  | "add"
  | "subtract"
  | "multiply"
  | "divide"
  | "add_equations"
  | "subtract_equations"
  | "substitute"
  | "simplify";
export type BalancerTarget = "both" | "left" | "right";
export interface BalancerLine {
  n: number;
  text: string;
}
export interface BalancerStepView {
  i: number;
  op: BalancerOp;
  operand: string | null;
  target: BalancerTarget | null;
  eq: number;
  eq2: number | null;
  line: BalancerLine;
}
export interface EquationBalancerPayload {
  artifact_id: string;
  template_id: "equation-balancer";
  schema_version: string;
  mode: "apply_steps" | "show_solution";
  method?: "one_variable" | "elimination" | "substitution";
  variables?: string[];
  max_steps?: number;
  allow_one_sided?: boolean;
  ops?: BalancerOp[];
  lines?: BalancerLine[];
  solution?: { variables: string[]; method: string; lines: BalancerLine[]; steps: BalancerStepView[] };
}
export interface BalancerStep {
  op: BalancerOp;
  operand: string | null;
  target: BalancerTarget | null;
  eq: number;
  eq2: number | null;
}
export type BalancerSubmission =
  | { artifact_id: string; kind: "step_completed"; step: BalancerStep }
  | { artifact_id: string; kind: "answer_submitted"; values: Record<string, string> }
  | { artifact_id: string; kind: "reset" };
export type BalancerResult = "correct" | "partial" | "incorrect" | "none" | "reset";
export interface BalancerOutcome {
  result: BalancerResult;
  applied?: boolean;
  line?: BalancerLine | null;
  locked?: boolean;
}

const OPS: BalancerOp[] = [
  "add",
  "subtract",
  "multiply",
  "divide",
  "add_equations",
  "subtract_equations",
  "substitute",
  "simplify",
];
const METHODS = ["one_variable", "elimination", "substitution"];
const SINGLE: BalancerOp[] = ["add", "subtract", "multiply", "divide"];
const TWO_LINE: BalancerOp[] = ["add_equations", "subtract_equations", "substitute"];
const OP_KEY: Record<BalancerOp, StringKey> = {
  add: "eb.op.add",
  subtract: "eb.op.subtract",
  multiply: "eb.op.multiply",
  divide: "eb.op.divide",
  add_equations: "eb.op.addEq",
  subtract_equations: "eb.op.subEq",
  substitute: "eb.op.substitute",
  simplify: "eb.op.simplify",
};
const TARGET_KEY: Record<BalancerTarget, StringKey> = {
  both: "eb.target.both",
  left: "eb.target.left",
  right: "eb.target.right",
};
// The same shapes the server accepts (StepIn.operand and the answer row values).
const NUMBER = /^-?\d{1,2}(\/\d{1,2})?$/;
const VAR_TERM = /^(\d{1,2}(\/\d{1,2})?)?[a-z]$/;
const VALUE = /^-?\d{1,4}(\/\d{1,4})?$/;

const isLine = (l: unknown): l is BalancerLine => {
  const q = l as Record<string, unknown> | null;
  return (
    !!q &&
    Number.isInteger(q.n) &&
    (q.n as number) >= 1 &&
    typeof q.text === "string" &&
    q.text.length > 0 &&
    q.text.length <= 120 &&
    /^[-+0-9a-z*/(). =]+$/.test(q.text)
  );
};

/** Defense in depth (ADR-0007): the same bounds as equation-balancer.schema.json for the fields the client reads. */
export function isEquationBalancerPayload(p: unknown): p is EquationBalancerPayload {
  if (typeof p !== "object" || p === null) return false;
  const q = p as Record<string, unknown>;
  if (q.template_id !== "equation-balancer" || q.schema_version !== "0.1") return false;
  if (typeof q.artifact_id !== "string") return false;
  if (q.mode === "show_solution") {
    const s = q.solution as Record<string, unknown> | undefined;
    return (
      !!s &&
      Array.isArray(s.lines) &&
      s.lines.every(isLine) &&
      Array.isArray(s.steps) &&
      s.steps.length <= 12 &&
      s.steps.every(
        (x) =>
          typeof x === "object" &&
          x !== null &&
          OPS.includes((x as BalancerStepView).op) &&
          isLine((x as BalancerStepView).line),
      )
    );
  }
  if (q.mode !== "apply_steps" || "solution" in q || "values" in q || "answer" in q) return false;
  const vars = q.variables;
  if (
    !Array.isArray(vars) ||
    vars.length < 1 ||
    vars.length > 2 ||
    !vars.every((v) => /^[a-z]$/.test(String(v)))
  )
    return false;
  const ops = q.ops;
  if (!Array.isArray(ops) || ops.length < 1 || !ops.every((o) => OPS.includes(o as BalancerOp))) return false;
  if (!METHODS.includes(String(q.method)) || typeof q.allow_one_sided !== "boolean") return false;
  if (!Number.isInteger(q.max_steps) || (q.max_steps as number) < 2 || (q.max_steps as number) > 12)
    return false;
  const lines = q.lines;
  return Array.isArray(lines) && lines.length >= 1 && lines.length <= 2 && lines.every(isLine);
}

/** The operand shapes the server accepts: add and subtract take a non-negative number or a variable term; multiply and
 * divide a non-zero number (negative allowed). */
function validOperand(op: BalancerOp, s: string): boolean {
  if ((op === "add" || op === "subtract") && /^\d{1,2}(\/\d{1,2})?$/.test(s)) return !/\/0+$/.test(s);
  if (op === "add" || op === "subtract") return VAR_TERM.test(s) && !/^0/.test(s);
  const m = NUMBER.exec(s);
  return m !== null && Number(s.replace("-", "").split("/")[0]) !== 0 && !/\/0+$/.test(s);
}

const iso = (s: string) => `$${s}$`;
/** A step as a sentence (the live-region announcement and the worked example), from the string table. */
function sentence(
  L: (k: StringKey, p?: Record<string, string>) => string,
  i: number,
  op: BalancerOp,
  operand: string | null,
  target: BalancerTarget | null,
  line: BalancerLine,
): string {
  const common = { i: String(i), op: L(OP_KEY[op]), k: iso(`(${line.n})`), line: iso(line.text) };
  return SINGLE.includes(op) && operand && target
    ? L("eb.announce.balanced", { ...common, n: iso(operand), target: L(TARGET_KEY[target]) })
    : L("eb.announce.eqop", common);
}

interface Props {
  payload: EquationBalancerPayload;
  lang: Lang;
  /** Sends one committed step, answer or reset to the server; resolves with the verdict and, for a step, the new line. */
  onSubmit: (s: BalancerSubmission) => Promise<BalancerOutcome>;
}

export function EquationBalancer({ payload, lang, onSubmit }: Props) {
  const dir = dirOf(lang);
  const L = (k: StringKey, p: Record<string, string> = {}) => t(k, lang, p);
  const uid = useId();
  const solving = payload.mode === "show_solution";
  const given = solving ? (payload.solution?.lines ?? []) : (payload.lines ?? []);
  const variables = solving ? (payload.solution?.variables ?? []) : (payload.variables ?? []);
  const ops = (payload.ops ?? []).filter((o) => OPS.includes(o));
  const sided = payload.allow_one_sided !== false;

  const [lines, setLines] = useState<BalancerLine[]>(given);
  const [stepNo, setStepNo] = useState(0); // applied steps
  const [op, setOp] = useState<BalancerOp>(ops[0] ?? "add");
  const [operand, setOperand] = useState("");
  const [target, setTarget] = useState<BalancerTarget>("both");
  const [eq, setEq] = useState(1);
  const [eq2, setEq2] = useState(2);
  const [tilted, setTilted] = useState(false);
  const [balancedShown, setBalancedShown] = useState(false);
  const [verdict, setVerdict] = useState<BalancerResult | null>(null);
  const [announce, setAnnounce] = useState("");
  const [locked, setLocked] = useState(false);
  const [solved, setSolved] = useState(false);
  const [answerOpen, setAnswerOpen] = useState(false);
  const [values, setValues] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const listRef = useRef<HTMLOListElement>(null);

  // After the step cap (`locked`) the operation form and Reset are off but the answer row stays open (spec section 11).
  const frozen = locked || solved || busy;
  const answerFrozen = solved || busy;
  const single = SINGLE.includes(op);
  const twoLine = TWO_LINE.includes(op);
  const operandOk = !single || validOperand(op, operand);
  const lineOk =
    eq >= 1 && eq <= lines.length && (!twoLine || (eq2 >= 1 && eq2 <= lines.length && eq2 !== eq));
  const canApply = !frozen && operandOk && lineOk && ops.includes(op);
  const unknowns = variables.filter((v) => VALUE.test(values[v] ?? ""));
  const badValue = variables.some((v) => (values[v] ?? "") !== "" && !VALUE.test(values[v]!));
  const canSubmitAnswer = !answerFrozen && unknowns.length > 0 && !badValue;

  const feedback =
    verdict === "correct"
      ? L("eb.feedbackCorrect")
      : verdict === "partial"
        ? L("eb.feedbackPartial")
        : verdict === "incorrect"
          ? L("eb.feedbackIncorrect")
          : "";

  const scrollEnd = () => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  };

  const apply = async () => {
    if (!canApply) return;
    const s: BalancerStep = {
      op,
      operand: single ? operand : null,
      target: single ? target : null,
      eq,
      eq2: twoLine ? eq2 : null,
    };
    setBusy(true);
    setFailed(false);
    try {
      const out = await onSubmit({ artifact_id: payload.artifact_id, kind: "step_completed", step: s });
      if (out.result === "none") return; // the server ignored the event (event cap): no change, no feedback
      setVerdict(out.result);
      if (out.applied && out.line) {
        const n = stepNo + 1;
        setLines((ls) => [...ls, out.line!]);
        setStepNo(n);
        setTilted(false);
        setBalancedShown(true);
        setAnnounce(sentence(L, n, op, s.operand, s.target, out.line));
        setOperand("");
        window.setTimeout(scrollEnd, 0);
      } else {
        setTilted(true); // a one-sided step: the balance tips and the step is not applied
        setBalancedShown(false);
      }
      if (out.locked) {
        setLocked(true);
        setAnswerOpen(true); // the cap ends the working, not the answer
      }
    } catch {
      setFailed(true); // nothing is lost: the form stays
    } finally {
      setBusy(false);
    }
  };

  const submitAnswer = async () => {
    if (!canSubmitAnswer) return;
    const sent: Record<string, string> = {};
    for (const v of variables) if (VALUE.test(values[v] ?? "")) sent[v] = values[v]!;
    setBusy(true);
    setFailed(false);
    try {
      const out = await onSubmit({
        artifact_id: payload.artifact_id,
        kind: "answer_submitted",
        values: sent,
      });
      if (out.result === "none") return;
      setVerdict(out.result);
      if (out.result === "correct") setSolved(true);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  const reset = () => {
    if (frozen) return; // a solved or capped artifact cannot be reset
    const had = stepNo > 0 || verdict !== null || tilted || answerOpen;
    setLines(given);
    setStepNo(0);
    setTilted(false);
    setBalancedShown(false);
    setVerdict(null);
    setAnnounce("");
    setOperand("");
    setValues({});
    setAnswerOpen(false);
    setEq(1);
    setEq2(2);
    setFailed(false);
    if (had) void onSubmit({ artifact_id: payload.artifact_id, kind: "reset" }).catch(() => undefined);
  };

  const title = L(variables.length > 1 ? "eb.title.system" : "eb.title.one");

  // Each line is a row of a shared grid: label, left side (end-aligned), "=", right side (start-aligned), so the equal signs of
  // all lines sit in one column. The grid is LTR in both languages (the equation is never mirrored).
  const lineItem = (ln: BalancerLine, key: string) => {
    const at = ln.text.indexOf("=");
    const [lhs, rhs] = [ln.text.slice(0, at).trim(), ln.text.slice(at + 1).trim()];
    return (
      <li key={key} className="eb-line" data-testid={`eb-line-${ln.n}`}>
        <span className="eb-label">
          <MathText text={L("eb.lineLabel", { k: iso(`(${ln.n})`) })} dir={dir} />
        </span>
        <span className="eb-eq math" dir="ltr">
          <span className="eb-lhs">
            <MathText text={iso(lhs)} dir="ltr" />
          </span>
          <span className="eb-sign">
            <MathText text={iso("=")} dir="ltr" />
          </span>
          <span className="eb-rhs">
            <MathText text={iso(rhs)} dir="ltr" />
          </span>
        </span>
      </li>
    );
  };

  if (solving) {
    const steps = payload.solution?.steps ?? [];
    return (
      <figure className="artifact equation-balancer" data-template="equation-balancer" lang={lang} dir={dir}>
        <figcaption className="eb-title">{title}</figcaption>
        <ol className="eb-lines" role="list" data-testid="eb-lines">
          {given.map((ln) => lineItem(ln, `g${ln.n}`))}
        </ol>
        <ol className="eb-steps" role="list" data-testid="eb-worked">
          {steps.map((s) => (
            <li key={s.i} className="eb-step" data-testid={`eb-worked-${s.i}`}>
              <MathText text={sentence(L, s.i, s.op, s.operand, s.target, s.line)} dir={dir} />
            </li>
          ))}
        </ol>
      </figure>
    );
  }

  const opLabel = L(OP_KEY[op]);
  return (
    <figure className="artifact equation-balancer" data-template="equation-balancer" lang={lang} dir={dir}>
      <figcaption className="eb-title">{title}</figcaption>
      <div className="eb-balance" dir="ltr" data-testid="eb-balance" data-tilted={tilted ? "true" : "false"}>
        <svg viewBox="0 0 120 56" role="img" aria-label={tilted ? L("eb.unbalanced") : L("eb.balanced")}>
          <g transform={tilted ? "rotate(-8 60 18)" : undefined}>
            <line x1="14" y1="18" x2="106" y2="18" stroke="currentColor" strokeWidth="3" />
            <path d="M6 28 h28 l-4 -8 h-20 z" fill="none" stroke="currentColor" strokeWidth="2" />
            <path d="M86 28 h28 l-4 -8 h-20 z" fill="none" stroke="currentColor" strokeWidth="2" />
          </g>
          <line x1="60" y1="18" x2="60" y2="48" stroke="currentColor" strokeWidth="3" />
          <line x1="40" y1="50" x2="80" y2="50" stroke="currentColor" strokeWidth="3" />
        </svg>
      </div>
      <p className="eb-balance-text" data-testid="eb-balance-text">
        {tilted ? (
          <span className="eb-warn">
            <span aria-hidden="true">⚠ </span>
            <MathText text={L("eb.unbalanced")} dir={dir} />
          </span>
        ) : balancedShown ? (
          <span>
            <span aria-hidden="true">✓ </span>
            <MathText text={L("eb.balanced")} dir={dir} />
          </span>
        ) : null}
      </p>
      <ol className="eb-lines" role="list" ref={listRef} data-testid="eb-lines">
        {lines.map((ln) => lineItem(ln, `l${ln.n}`))}
      </ol>
      <p role="status" aria-live="polite" className="eb-announce" data-testid="eb-announce">
        <MathText text={announce} dir={dir} />
      </p>
      <form
        className="eb-form"
        onSubmit={(e) => {
          e.preventDefault();
          void apply();
        }}
      >
        <fieldset className="eb-group" disabled={frozen} data-testid="eb-op-group">
          <legend>{L("eb.group.op")}</legend>
          {ops.map((o) => (
            <label key={o} className="eb-chip">
              <input
                type="radio"
                name={`${uid}-op`}
                checked={op === o}
                onChange={() => setOp(o)}
                data-testid={`eb-op-${o}`}
              />
              <MathText text={L(OP_KEY[o])} dir={dir} />
            </label>
          ))}
        </fieldset>
        {single && (
          <div className="eb-group">
            <label htmlFor={`${uid}-operand`}>
              {L("eb.group.value")} <span className="eb-op-name">{opLabel}</span>
            </label>
            <input
              id={`${uid}-operand`}
              type="text"
              dir="ltr"
              inputMode="decimal"
              autoComplete="off"
              maxLength={6}
              value={operand}
              disabled={frozen}
              aria-invalid={operand !== "" && !operandOk}
              onChange={(e) => setOperand(e.target.value.trim().replace("−", "-"))}
              data-testid="eb-operand"
            />
            {(op === "add" || op === "subtract") && (
              <span className="eb-vars" dir="ltr">
                {variables.map((v) => (
                  <button
                    key={v}
                    type="button"
                    disabled={frozen}
                    aria-label={v}
                    onClick={() => setOperand((o) => (/^\d{0,2}(\/\d{1,2})?$/.test(o) ? o + v : v))}
                    data-testid={`eb-var-${v}`}
                  >
                    {v}
                  </button>
                ))}
              </span>
            )}
          </div>
        )}
        {single && (
          <fieldset className="eb-group" disabled={frozen} data-testid="eb-target-group">
            <legend>{L("eb.group.target")}</legend>
            {(["both", ...(sided ? (["left", "right"] as const) : [])] as BalancerTarget[]).map((tg) => (
              <label key={tg} className="eb-chip">
                <input
                  type="radio"
                  name={`${uid}-target`}
                  checked={target === tg}
                  onChange={() => setTarget(tg)}
                  data-testid={`eb-target-${tg}`}
                />
                <MathText text={L(TARGET_KEY[tg])} dir={dir} />
              </label>
            ))}
          </fieldset>
        )}
        <div className="eb-group">
          <label htmlFor={`${uid}-eq`}>{L(twoLine ? "eb.group.lineFirst" : "eb.group.line")}</label>
          <select
            id={`${uid}-eq`}
            value={eq}
            disabled={frozen}
            onChange={(e) => setEq(Number(e.target.value))}
            data-testid="eb-eq"
          >
            {lines.map((ln) => (
              <option key={ln.n} value={ln.n}>
                {`(${ln.n})`}
              </option>
            ))}
          </select>
          {twoLine && (
            <select
              aria-label={L("eb.group.lineSecond")}
              value={eq2}
              disabled={frozen}
              onChange={(e) => setEq2(Number(e.target.value))}
              data-testid="eb-eq2"
            >
              {lines.map((ln) => (
                <option key={ln.n} value={ln.n}>
                  {`(${ln.n})`}
                </option>
              ))}
            </select>
          )}
        </div>
        <div className="eb-row">
          <button type="submit" className="primary" disabled={!canApply} data-testid="eb-apply">
            {L("eb.apply")}
          </button>
          <button type="button" onClick={reset} disabled={frozen} data-testid="eb-reset">
            {L("eb.reset")}
          </button>
          <button
            type="button"
            aria-expanded={answerOpen}
            disabled={answerFrozen}
            onClick={() => (answerOpen && canSubmitAnswer ? void submitAnswer() : setAnswerOpen(true))}
            data-testid="eb-done"
          >
            {L("eb.done")}
          </button>
        </div>
      </form>
      {answerOpen && (
        <form
          className="eb-answer"
          dir="ltr"
          onSubmit={(e) => {
            e.preventDefault();
            void submitAnswer();
          }}
          data-testid="eb-answer"
        >
          {variables.map((v) => (
            <label key={v} className="eb-value">
              <span aria-hidden="false">{v} =</span>
              <input
                type="text"
                dir="ltr"
                inputMode="decimal"
                autoComplete="off"
                maxLength={10}
                value={values[v] ?? ""}
                disabled={answerFrozen}
                aria-invalid={(values[v] ?? "") !== "" && !VALUE.test(values[v]!)}
                onChange={(e) => setValues((x) => ({ ...x, [v]: e.target.value.trim().replace("−", "-") }))}
                data-testid={`eb-value-${v}`}
              />
            </label>
          ))}
          <button type="submit" disabled={!canSubmitAnswer} data-testid="eb-answer-send">
            {L("eb.done")}
          </button>
        </form>
      )}
      <p
        role="status"
        aria-live="polite"
        className={`eb-feedback ${verdict ?? ""}`}
        data-testid="eb-feedback"
      >
        {verdict === "correct" ? "✓ " : verdict === "partial" || verdict === "incorrect" ? "✗ " : ""}
        {feedback}
      </p>
      {locked && !solved && (
        <p role="status" className="eb-cap" data-testid="eb-cap">
          {L("eb.cap")}
        </p>
      )}
      {failed && (
        <p role="alert" className="banner">
          {L("retry")}
        </p>
      )}
    </figure>
  );
}
