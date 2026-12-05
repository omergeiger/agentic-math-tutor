// String tables. Hebrew and English chrome strings live in he.json / en.json (placeholders from wireframes
// W2, W9, W10, awaiting the confirmed string table). Math terms are NEVER typed into those files: they are
// referenced as {term:<glossary id>} and resolved from the glossary-generated table (ADR-0005 rule 6).
import he from "./he.json";
import en from "./en.json";
import { TERMS } from "./terms.generated";
import type { Lang } from "../rendering/language";

export type StringKey = Exclude<keyof typeof he, "_status">;
const tables: Record<Lang, Record<string, string>> = { he, en };

export function term(id: string, lang: Lang, plural = false): string {
  const t = TERMS[id];
  if (!t) throw new Error(`unknown glossary term id: ${id}`);
  return lang === "he" ? (plural && t.hePlural ? t.hePlural : t.he) : t.en;
}

/** The string with its glossary terms resolved and its `{param}` placeholders left in place (for rich rendering). */
export function template(key: string, lang: Lang): string {
  const raw = tables[lang][key];
  if (raw === undefined) throw new Error(`missing string key: ${key}`);
  return raw.replace(/\{term:([a-z0-9-]+)\}/g, (_m, id: string) => term(id, lang));
}

export function t(key: StringKey, lang: Lang, params: Record<string, string> = {}): string {
  return template(key, lang).replace(/\{(\w+)\}/g, (m, name: string) => params[name] ?? m);
}

export function stringKeys(lang: Lang): string[] {
  return Object.keys(tables[lang]).filter((k) => k !== "_status");
}

/** True when the string table has this key in both languages (data-driven screens use it to skip unlabelled options). */
export function hasString(key: string): boolean {
  return key in he && key in en && key !== "_status";
}
