// Teacher view (wireframes W7, W8, W13, W15; ADR-0011; docs/pedagogy/teacher-view-spec.md). Shown as a side panel beside the chat.
// It renders only what the server's view model sends: counts, string-table keys, catalog names and IDs. No message content,
// no session id, no clock. IDs and numbers sit in LTR isolates; the panel's direction follows the UI language.
import { Fragment, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { hasString, t, template } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";
import { ProviderError, SessionGoneError } from "../api";
import type { Msg, TeacherView as View, TutorApi } from "../api";

/** Render a view-model message from the string table. An unknown key renders nothing (the view never prints raw ids). */
export function renderMsg(m: Msg, lang: Lang): ReactNode {
  if (typeof m === "string") return m;
  if ("ltr" in m) return <bdi dir="ltr">{m.ltr}</bdi>;
  if ("join" in m) {
    return m.join.map((part, i) => (
      <Fragment key={i}>
        {i > 0 && m.sep}
        {renderMsg(part, lang)}
      </Fragment>
    ));
  }
  if (!hasString(m.s)) return null;
  return template(m.s, lang)
    .split(/(\{\w+\})/)
    .map((piece, i) => {
      const name = /^\{(\w+)\}$/.exec(piece)?.[1];
      const param = name === undefined ? undefined : m.p?.[name];
      return <Fragment key={i}>{param === undefined ? piece : renderMsg(param, lang)}</Fragment>;
    });
}

interface Props {
  api: TutorApi;
  sessionId: string;
  lang: Lang;
  /** Bumped by the chat after each turn or answer so an open view refreshes. */
  refreshKey: number;
  onClose: () => void;
  /** The server says the session is gone (ended or idle): nothing of it is shown. */
  onGone?: () => void;
}
type Load = { state: "loading" } | { state: "failed" } | { state: "gone" } | { state: "ok"; view: View };

export function TeacherView({ api, sessionId, lang, refreshKey, onClose, onGone }: Props) {
  const [load, setLoad] = useState<Load>({ state: "loading" });
  const dir = dirOf(lang);
  const L = (k: StringKey, p?: Record<string, string>) => t(k, lang, p);

  useEffect(() => {
    let live = true;
    api
      .getTeacherView(sessionId, lang)
      .then((view) => live && setLoad({ state: "ok", view }))
      .catch((e: unknown) => {
        if (!live) return;
        if (e instanceof SessionGoneError) {
          setLoad({ state: "gone" });
          onGone?.();
        } else if (e instanceof ProviderError || e instanceof Error) setLoad({ state: "failed" });
      });
    return () => {
      live = false;
    };
  }, [api, sessionId, lang, refreshKey, onGone]);

  const body = () => {
    if (load.state === "gone")
      return (
        <p role="status" data-testid="teacher-ended">
          {L("endedTeacherNotice")}
        </p>
      );
    if (load.state === "failed")
      return (
        <p role="alert" className="banner" data-testid="teacher-failed">
          {L("teacherRowsFailed")}
        </p>
      );
    if (load.state === "loading") return null;
    return <ViewBody view={load.view} lang={lang} />;
  };

  return (
    <aside
      className="teacher-panel"
      lang={lang}
      dir={dir}
      data-testid="teacher-view"
      aria-label={L("teacherViewOpen")}
    >
      {load.state === "ok" && <Header view={load.view} lang={lang} onClose={onClose} />}
      {load.state !== "ok" && (
        <div className="tv-head">
          <button type="button" onClick={onClose} data-testid="teacher-back">
            {L("backToChat")}
          </button>
        </div>
      )}
      <div className="tv-body">{body()}</div>
    </aside>
  );
}

function Header({ view, lang, onClose }: { view: View; lang: Lang; onClose: () => void }) {
  const L = (k: StringKey, p?: Record<string, string>) => t(k, lang, p);
  const h = view.header;
  const done = h.status === "completed";
  return (
    <header className="tv-head">
      <div className="tv-head-row">
        <button type="button" onClick={onClose} data-testid="teacher-back">
          {L("backToChat")}
        </button>
        <h2>{h.persona ? L("teacherViewTitle") : L("teacherViewOpen")}</h2>
      </div>
      {!h.persona && <p data-testid="trial-notice">{L("trialNotice")}</p>}
      <p className="tv-meta">
        <span data-testid="tv-status">
          {L("statusLabel")}: {L(done ? "statusCompleted" : "statusInProgress")}
        </span>
        {h.persona && <bdi dir="ltr">{h.persona}</bdi>}
        <span>
          {L("gradeTrack", {
            grade: L(`grade_${h.grade}` as StringKey),
            track: L(`track_${h.track}` as StringKey),
          })}
        </span>
        <span>{L(h.lang === "he" ? "languageHebrew" : "languageEnglish")}</span>
        {h.worked_example_badge && (
          <span className="badge" data-testid="worked-example-badge">
            {L("workedExampleBadge")}
          </span>
        )}
        <span>
          {L("curriculumVersionLabel")}: <bdi dir="ltr">{h.curriculum_version}</bdi>
        </span>
        <span>
          {L("ladderVersionLabel")}: <bdi dir="ltr">{h.ladder_version}</bdi>
        </span>
      </p>
      {!done && view.notice === null && <p data-testid="in-progress-header">{L("inProgressHeader")}</p>}
    </header>
  );
}

function ViewBody({ view, lang }: { view: View; lang: Lang }) {
  const L = (k: StringKey, p?: Record<string, string>) => t(k, lang, p);
  if (view.notice !== null)
    return (
      <p role="status" data-testid="teacher-notice">
        {hasString(view.notice) ? L(view.notice as StringKey) : ""}
      </p>
    );
  const summary = view.summary ?? [];
  const mcs = view.misconceptions ?? [];
  const path = view.path ?? [];
  const sources = [...new Set(summary.map((r) => JSON.stringify(r.source)))].map((x) => JSON.parse(x) as Msg);
  return (
    <>
      {summary.length > 0 && (
        <section className="tv-region" data-testid="region-s" aria-labelledby="tv-s">
          <h3 id="tv-s">{L("summaryHeading")}</h3>
          <table>
            <thead>
              <tr>
                <th scope="col">{L("colSkill")}</th>
                <th scope="col">{L("colSolvedAlone")}</th>
                <th scope="col">{L("colSolvedGuided")}</th>
                <th scope="col">{L("colSolutionShown")}</th>
                <th scope="col">{L("colNotSecured")}</th>
                <th scope="col">
                  {L("colMastery")}
                  <small className="tv-note">{L("masteryIndicatorNote")}</small>
                </th>
              </tr>
            </thead>
            <tbody>
              {summary.map((r, i) => (
                <tr key={i} data-testid="summary-row">
                  <th scope="row">
                    {r.skill} ({L(`grade_${r.grade}` as StringKey)})
                    <small className="tv-note" data-testid="source-badge">
                      {renderMsg(r.source, lang)}
                    </small>
                  </th>
                  <td>{r.solved_alone}</td>
                  <td>{r.solved_guided}</td>
                  <td>{r.solution_shown}</td>
                  <td>{L(r.not_secured ? "yes" : "no")}</td>
                  <td>{renderMsg(r.mastery, lang)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="tv-note" data-testid="source-footnote">
            {L("summaryFootnoteHeading")}:{" "}
            {sources.map((m, i) => (
              <Fragment key={i}>
                {i > 0 && "; "}
                {renderMsg(m, lang)}
              </Fragment>
            ))}
          </p>
        </section>
      )}
      <section className="tv-region" data-testid="region-m" aria-labelledby="tv-m">
        <h3 id="tv-m">{L("misconceptionsHeading")}</h3>
        {mcs.length === 0 ? (
          <p>{L("misconceptionsEmpty")}</p>
        ) : (
          <ul>
            {mcs.map((m) => (
              <li key={m.id} data-testid="mc-entry">
                {m.name} <bdi dir="ltr">{m.id}</bdi> ({L("skillPrefix", { skill: m.skill })},{" "}
                {L("detectionCount", { n: String(m.count) })})
              </li>
            ))}
          </ul>
        )}
      </section>
      <section className="tv-region tv-path" data-testid="region-p" aria-labelledby="tv-p">
        <h3 id="tv-p">{L("pathHeading")}</h3>
        <div className="tv-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">{L("colRowNumber")}</th>
                <th scope="col">{L("colRowType")}</th>
                <th scope="col">{L("colRowDetail")}</th>
              </tr>
            </thead>
            <tbody>
              {path.map((r) => (
                <tr key={r.n} data-testid="path-row" data-row-type={r.type}>
                  <td>{r.n}</td>
                  <td>
                    <span className="tv-label">{renderMsg(r.label, lang)}</span>
                  </td>
                  <td>{renderMsg(r.detail, lang)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
