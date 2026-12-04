// Teacher view, artifact rows (ADR-0007 Amendments 3 and 4, ADR-0011). Shows the template name and one coded result label per
// row, nothing a student typed or picked. The server already caps rows per problem (8) and collapses the rest into one count row.
import { hasString, t } from "../i18n";
import type { StringKey } from "../i18n";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";
import type { TeacherRow } from "../api";

/** The server sends the display name for the requested language; the client shows its own string so the language switch applies at once. */
const KNOWN_NAMES = new Set([t("quickQuizName", "he"), t("quickQuizName", "en")]);

export function templateName(row: TeacherRow, lang: Lang): string {
  return KNOWN_NAMES.has(row.template) ? t("quickQuizName", lang) : row.template;
}

export function TeacherArtifactRows({ rows, lang }: { rows: TeacherRow[]; lang: Lang }) {
  const dir = dirOf(lang);
  const L = (k: StringKey, p?: Record<string, string>) => t(k, lang, p);
  const shown = rows.filter(
    (r) =>
      r.row === "artifact_interaction" &&
      (typeof r.count === "number" || (r.result_label && hasString(`artifactLabel_${r.result_label}`))),
  );
  return (
    <section className="teacher-rows" lang={lang} dir={dir} data-testid="teacher-rows">
      <h2>{L("teacherRowsHeading")}</h2>
      {shown.length === 0 ? (
        <p>{L("teacherRowsEmpty")}</p>
      ) : (
        <ul>
          {shown.map((r, i) => (
            <li key={i} data-testid="teacher-row">
              {typeof r.count === "number"
                ? L("artifactRowCollapsed", { tool: templateName(r, lang), n: String(r.count) })
                : `${templateName(r, lang)}: ${L(`artifactLabel_${r.result_label}` as StringKey)}`}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
