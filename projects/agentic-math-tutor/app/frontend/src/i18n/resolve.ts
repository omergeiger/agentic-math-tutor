// Resolve {term:<glossary id>} placeholders in free text (fixtures, scripted text, string tables).
import { term } from "./index";
import type { Lang } from "../rendering/language";

export function resolveTerms(text: string, lang: Lang): string {
  return text.replace(/\{term:([a-z0-9-]+)\}/g, (_m, id: string) => term(id, lang));
}
