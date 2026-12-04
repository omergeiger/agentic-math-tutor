// Per-bubble language (ADR-0005 rule 1). Tutor messages carry the session language.
// Student text: session language, unless the letters outside math are mostly Latin (en) or mostly Hebrew (he).
import { textOutsideMath } from "./segmenter";

export type Lang = "he" | "en";
export type Dir = "rtl" | "ltr";

export const dirOf = (lang: Lang): Dir => (lang === "he" ? "rtl" : "ltr");

export function detectStudentLang(text: string, sessionLang: Lang): Lang {
  const t = textOutsideMath(text);
  const latin = (t.match(/[A-Za-z]/g) ?? []).length;
  const hebrew = (t.match(/[א-ת]/g) ?? []).length;
  const letters = latin + hebrew;
  if (letters === 0) return sessionLang;
  if (latin * 2 > letters) return "en";
  if (hebrew * 2 > letters) return "he";
  return sessionLang;
}
