import { MathText } from "./MathText";
import { dirOf } from "../rendering/language";
import type { Lang } from "../rendering/language";
import type { ArtifactPayload, OfferRow } from "../api";

export interface ChatMessage {
  id: number;
  // divider: the C-9 "another question on this topic" separator, text is empty; artifact: an inline quick-quiz (`quiz`), text is empty
  role: "tutor" | "student" | "divider" | "artifact";
  quiz?: ArtifactPayload; // the artifact payload (quick-quiz or number-line); the field name predates the number line
  text: string;
  lang: Lang; // stamped once; a later language switch never changes it (AC-17.2)
  offer?: OfferRow[]; // free try: the problems the student can pick (click, or type the ordinal)
}

interface Props {
  message: ChatMessage;
  who: string;
  /** Present only on the latest offer: picking a row sends its ordinal as the next turn. */
  onPick?: (n: number) => void;
  pickDisabled?: boolean;
}

export function MessageBubble({ message, who, onPick, pickDisabled }: Props) {
  const dir = dirOf(message.lang);
  return (
    <div className={`bubble ${message.role}`} lang={message.lang} dir={dir} data-role={message.role}>
      <span className="who visually-hidden">{who}</span>
      {message.text && <MathText text={message.text} dir={dir} className="math-text" />}
      {message.offer && message.offer.length > 0 && (
        <ol className="offer" data-testid="offer">
          {message.offer.map((o) => (
            <li key={o.n}>
              <button
                type="button"
                className="offer-item"
                data-testid={`offer-${o.n}`}
                disabled={!onPick || pickDisabled}
                onClick={() => onPick?.(o.n)}
              >
                <span className="offer-skill">{`${o.n}. ${o.skill}`}</span>
                <MathText text={o.problem} dir={dir} className="math-text" />
              </button>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
