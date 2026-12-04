// Persona picker and session start (wireframes W1, W14). Cards come from the persona data file via the backend; the
// free-try block is radio groups only: no name, id, e-mail or any text input (AC-18.3, AC-01.3). Nothing is stored.
import { useEffect, useState } from "react";
import { hasString, t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";
import type { PickerData, StartParams, Track, TutorApi } from "../api";

interface Props {
  api: TutorApi;
  lang: Lang;
  onLang: (l: Lang) => void;
  onStart: (p: StartParams) => void;
}

// D-S9-01: options are data driven, but a grade or track the string table has no label for is left out (never a render error).
const gradeKnown = (g: number) => hasString(`grade_${g}`);
const trackKnown = (k: string) => hasString(`track_${k}`);
const isGrade = (g: number): g is 7 | 8 | 9 => g === 7 || g === 8 || g === 9;

export function PersonaPicker({ api, lang, onLang, onStart }: Props) {
  const [data, setData] = useState<PickerData | null>(null);
  const [failed, setFailed] = useState(false);
  const [grade, setGrade] = useState<number | null>(null);
  const [track, setTrack] = useState<Track | null>(null);
  const [freeLang, setFreeLang] = useState<Lang | null>(null);
  const dir = dirOf(lang);
  const L = (k: StringKey, p?: Record<string, string>) => t(k, lang, p);

  const load = () => {
    setFailed(false);
    api.getPicker().then(setData, () => setFailed(true));
  };
  useEffect(load, [api]);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = dir;
  }, [lang, dir]);

  const opts = data && {
    ...data.options,
    grades: data.options.grades.filter(gradeKnown),
    tracks: data.options.tracks.filter(trackKnown),
  };
  const personas = data?.personas.filter((p) => gradeKnown(p.grade) && trackKnown(p.track)) ?? [];
  const gradeSel = grade ?? (opts?.grades.includes(8) ? 8 : opts?.grades[0]) ?? null;
  const trackSel = track ?? (opts?.tracks.includes("standard") ? "standard" : opts?.tracks[0]) ?? null;
  const langSel = freeLang ?? lang; // the free-try language follows the switch until chosen

  const startFree = () => {
    if (gradeSel === null || trackSel === null || !isGrade(gradeSel)) return;
    onStart({ grade: gradeSel, track: trackSel, lang: langSel });
  };

  return (
    <div className="picker" lang={lang} dir={dir}>
      <header className="topbar">
        <h1 className="picker-title">{L("title")}</h1>
        <span className="spacer" />
        <div className="lang-switch" role="group" aria-label={L("langSwitchLabel")}>
          <button type="button" lang="en" dir="ltr" aria-pressed={lang === "en"} onClick={() => onLang("en")}>
            EN
          </button>
          <button type="button" lang="he" dir="rtl" aria-pressed={lang === "he"} onClick={() => onLang("he")}>
            עב
          </button>
        </div>
      </header>

      <main className="picker-body">
        {failed && (
          <div className="banner" role="alert" data-testid="picker-error">
            <span>{L("pickerLoadError")}</span>
            <button type="button" onClick={load}>
              {L("retry")}
            </button>
          </div>
        )}
        {data && opts && (
          <>
            <h2 className="picker-heading">{L("pickerTitle")}</h2>
            <ul className="persona-cards" data-testid="persona-cards">
              {personas.map((p) => (
                <li key={p.id} className="persona-card" data-testid="persona-card">
                  <div className="persona-head">
                    <span className="persona-id" dir="ltr">
                      {p.id}
                    </span>
                    <span className="persona-label" lang={p.lang} dir={dirOf(p.lang)}>
                      {p.label}
                    </span>
                    <span className="synthetic-mark">{L("syntheticMark")}</span>
                  </div>
                  <p className="persona-meta">
                    {L("gradeTrack", {
                      grade: L(`grade_${p.grade}` as StringKey),
                      track: L(`track_${p.track}` as StringKey),
                    })}
                    {" · "}
                    {L(p.lang === "he" ? "languageHebrew" : "languageEnglish")}
                  </p>
                  <button
                    type="button"
                    className="primary"
                    aria-label={`${L("startButton")}: ${p.label}`}
                    onClick={() =>
                      isGrade(p.grade) &&
                      onStart({ grade: p.grade, track: p.track, lang: p.lang, personaId: p.id })
                    }
                  >
                    {L("startButton")}
                  </button>
                </li>
              ))}
            </ul>

            <section className="free-try" data-testid="free-try" aria-labelledby="free-try-h">
              <h2 id="free-try-h" className="picker-heading">
                {L("freeTry")}
              </h2>
              <fieldset>
                <legend>{L("gradeLabel")}</legend>
                {opts.grades.map((g) => (
                  <label key={g} className="choice">
                    <input
                      type="radio"
                      name="free-grade"
                      checked={gradeSel === g}
                      onChange={() => setGrade(g)}
                    />
                    {L(`grade_${g}` as StringKey)}
                  </label>
                ))}
              </fieldset>
              <fieldset>
                <legend>{L("trackLabel")}</legend>
                {opts.tracks.map((k) => (
                  <label key={k} className="choice">
                    <input
                      type="radio"
                      name="free-track"
                      checked={trackSel === k}
                      onChange={() => setTrack(k)}
                    />
                    {L(`track_${k}` as StringKey)}
                  </label>
                ))}
              </fieldset>
              <fieldset>
                <legend>{L("langSwitchLabel")}</legend>
                {opts.languages.map((l) => (
                  <label key={l} className="choice">
                    <input
                      type="radio"
                      name="free-lang"
                      checked={langSel === l}
                      onChange={() => setFreeLang(l)}
                    />
                    {L(l === "he" ? "languageHebrew" : "languageEnglish")}
                  </label>
                ))}
              </fieldset>
              <p className="notice" data-testid="free-try-notice">
                {L(data.scripted ? "freeTryMockNotice" : "freeTryLiveNotice")}
              </p>
              <button type="button" className="primary" onClick={startFree} data-testid="free-start">
                {L("startButton")}
              </button>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
