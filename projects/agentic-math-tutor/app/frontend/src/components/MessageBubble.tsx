import { MathText } from "./MathText";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";
import type { ArtifactPayload } from "../api";

export interface ChatMessage {
  id: number;
  // divider: the C-9 "another question on this topic" separator, text is empty; artifact: an inline quick-quiz (`quiz`), text is empty
  role: "tutor" | "student" | "divider" | "artifact";
  quiz?: ArtifactPayload; // the artifact payload (quick-quiz or number-line); the field name predates the number line
  text: string;
  lang: Lang; // stamped once; a later language switch never changes it (AC-17.2)
}

export function MessageBubble({ message, who }: { message: ChatMessage; who: string }) {
  const dir = dirOf(message.lang);
  return (
    <div className={`bubble ${message.role}`} lang={message.lang} dir={dir} data-role={message.role}>
      <span className="who visually-hidden">{who}</span>
      <MathText text={message.text} dir={dir} className="math-text" />
    </div>
  );
}
