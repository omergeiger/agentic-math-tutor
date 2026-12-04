import { MathText } from "./MathText";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";

export interface ChatMessage {
  id: number;
  role: "tutor" | "student" | "divider"; // divider: the C-9 "another question on this topic" separator, text is empty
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
