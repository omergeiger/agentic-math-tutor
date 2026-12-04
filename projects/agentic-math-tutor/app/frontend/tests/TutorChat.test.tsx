import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { TutorChat } from "../src/screens/TutorChat";
import { ProviderError, SessionGoneError } from "../src/api";
import { fakeApi } from "./fakeApi";

const input = () => screen.getByRole("textbox") as HTMLInputElement;
const bubbles = (c: HTMLElement) => Array.from(c.querySelectorAll<HTMLElement>(".bubble"));

async function ready(api = fakeApi(), lang: "he" | "en" = "he") {
  const utils = render(<TutorChat api={api} initialLang={lang} />);
  await screen.findByRole("log");
  await waitFor(() => expect(utils.container.querySelectorAll(".bubble").length).toBe(1));
  return { api, ...utils };
}

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});
afterEach(() => vi.restoreAllMocks());

describe("start and layout", () => {
  it("opens in Hebrew RTL with the opening tutor bubble, math isolated", async () => {
    const { container } = await ready();
    expect(document.documentElement.lang).toBe("he");
    expect(document.documentElement.dir).toBe("rtl");
    const [b] = bubbles(container);
    expect(b!.getAttribute("dir")).toBe("rtl");
    expect(b!.className).toContain("tutor");
    const math = b!.querySelector(".math")!;
    expect(math.getAttribute("dir")).toBe("ltr");
    expect(math.querySelector(".katex")).not.toBeNull();
  });

  it("shows the scripted badge, grade and track from the string table, no internal ids", async () => {
    const { container } = await ready();
    expect(screen.getByTestId("scripted-badge").textContent).toBe("מדומה: מצב הדגמה");
    expect(screen.getByTestId("grade-track").textContent).toBe("כיתה ח · רמה רגילה");
    const text = container.textContent ?? "";
    expect(text).not.toMatch(/MC-|rung|alg-8|signal/i);
  });

  it("English variant mirrors chrome strings and direction", async () => {
    const { container } = await ready(fakeApi(), "en");
    expect(document.documentElement.dir).toBe("ltr");
    expect(screen.getByTestId("grade-track").textContent).toBe("Grade 8 · Standard");
    expect(screen.getByRole("button", { name: "Send" })).toBeTruthy();
    expect(bubbles(container)[0]!.getAttribute("dir")).toBe("ltr");
  });

  it("the document is a single logical-order layout: language switch is keyboard reachable with pressed state", async () => {
    await ready();
    const he = screen.getByRole("button", { name: "עב" });
    const en = screen.getByRole("button", { name: "EN" });
    expect(he.getAttribute("aria-pressed")).toBe("true");
    expect(en.getAttribute("aria-pressed")).toBe("false");
  });

  it("shows nothing but a disabled composer if the session cannot be created", async () => {
    const api = fakeApi();
    api.createSession = () => Promise.reject(new ProviderError("x"));
    render(<TutorChat api={api} />);
    await waitFor(() => expect(input().disabled).toBe(true));
  });
});

describe("sending and streaming", () => {
  it("send is disabled for empty input and enabled with text", async () => {
    await ready();
    const send = screen.getByRole("button", { name: "שליחה" }) as HTMLButtonElement;
    expect(send.disabled).toBe(true);
    await userEvent.type(input(), "x");
    expect(send.disabled).toBe(false);
  });

  it("converts typed math, shows the student bubble, thinks, then streams the tutor reply", async () => {
    const api = fakeApi([["תשובה ", "טובה"]]);
    let release!: () => void;
    api.gate = new Promise<void>((r) => (release = r));
    const { container } = await ready(api);
    await userEvent.type(input(), "חילקתי ב-2 וקיבלתי x > -3{Enter}");
    expect(api.calls).toEqual([{ text: "חילקתי ב-$2$ וקיבלתי $x > -3$", lang: "he" }]);
    expect(input().value).toBe("");
    const student = bubbles(container).find((b) => b.className.includes("student"))!;
    expect(student.querySelectorAll(".math").length).toBe(2);
    expect(student.getAttribute("dir")).toBe("rtl");
    await waitFor(() =>
      expect(bubbles(container).filter((b) => b.className.includes("tutor")).length).toBe(2),
    );
    expect(screen.getByTestId("thinking")).toBeTruthy(); // still streaming
    await act(async () => release());
    await waitFor(() => expect(screen.queryByTestId("thinking")).toBeNull());
    expect(bubbles(container).at(-1)!.textContent).toContain("תשובה טובה");
  });

  it("shows the thinking indicator immediately, before the first token", async () => {
    const api = fakeApi();
    api.streamTurn = async function* () {
      await new Promise((r) => setTimeout(r, 30));
      yield "ok";
    };
    await ready(api);
    await userEvent.type(input(), "x=1{Enter}");
    expect(screen.getByTestId("thinking")).toBeTruthy();
    await waitFor(() => expect(screen.queryByTestId("thinking")).toBeNull());
  });

  it("renders an unterminated math tail as code until the closing dollar arrives", async () => {
    const api = fakeApi([["הפתרון $x", "=3$"]]);
    let release!: () => void;
    api.gate = new Promise<void>((r) => (release = r));
    const { container } = await ready(api);
    await userEvent.type(input(), "a1{Enter}");
    await waitFor(() => expect(container.querySelector("code.math-open")).not.toBeNull());
    await act(async () => release());
    await waitFor(() => expect(container.querySelector("code.math-open")).toBeNull());
    expect(bubbles(container).at(-1)!.querySelector(".katex")).not.toBeNull();
  });

  it("student text in the other language keeps the session language for the tutor but its own dir for the bubble", async () => {
    const api = fakeApi();
    const { container } = await ready(api);
    await userEvent.type(input(), "I divided by -2{Enter}");
    const student = bubbles(container).find((b) => b.className.includes("student"))!;
    expect(student.getAttribute("lang")).toBe("en");
    expect(student.getAttribute("dir")).toBe("ltr");
    expect(api.calls[0]!.lang).toBe("he");
  });

  it("student and tutor bubbles sit on opposite sides in both languages (classes, not physical sides)", async () => {
    const { container } = await ready();
    await userEvent.type(input(), "x=1{Enter}");
    await waitFor(() => expect(bubbles(container).length).toBe(3));
    expect(bubbles(container).map((b) => b.dataset.role)).toEqual(["tutor", "student", "tutor"]);
  });
});

describe("formula preview", () => {
  it("renders typed math with KaTeX in an isolate", async () => {
    await ready();
    await userEvent.type(input(), "x > -3");
    const p = screen.getByTestId("preview");
    expect(p.querySelector(".math")!.getAttribute("dir")).toBe("ltr");
    expect(p.querySelector(".katex")).not.toBeNull();
  });
  it("shows unparseable math as raw code and does not block sending", async () => {
    const api = fakeApi();
    await ready(api);
    await userEvent.type(input(), "2+");
    const p = screen.getByTestId("preview");
    expect(p.querySelector("code")!.getAttribute("dir")).toBe("ltr");
    expect(p.querySelector("code")!.textContent).toBe("2+");
    await userEvent.type(input(), "{Enter}");
    expect(api.calls.length).toBe(1);
  });
  it("is empty for plain words", async () => {
    await ready();
    await userEvent.type(input(), "שלום");
    expect(screen.getByTestId("preview").children.length).toBe(0);
  });
});

describe("AI disclosure strip (W2, W3)", () => {
  it("shows the confirmed Hebrew disclosure and the scripted line from the string table", async () => {
    await ready();
    expect(screen.getByTestId("ai-disclosure").textContent).toContain(
      "זהו מורה וירטואלי המופעל על ידי בינה מלאכותית, לא אדם.",
    );
    expect(screen.getByTestId("ai-disclosure-scripted").textContent).toBe(
      "בגרסת ההדגמה הזאת התשובות כתובות מראש ואינן נוצרות בזמן אמת.",
    );
  });
  it("follows the UI language and is not a chat bubble", async () => {
    const { container } = await ready(fakeApi(), "en");
    expect(screen.getByTestId("ai-disclosure").textContent).toContain(
      "This is a virtual tutor powered by artificial intelligence",
    );
    expect(screen.getByTestId("ai-disclosure-scripted").textContent).toContain("written in advance");
    expect(bubbles(container).length).toBe(1);
  });
});

describe("leave-page warning (D-S1-02, OQ-24)", () => {
  const fire = () => {
    const ev = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(ev);
    return ev.defaultPrevented;
  };
  it("does not warn before the student has done anything", async () => {
    await ready();
    expect(fire()).toBe(false);
  });
  it("warns once the student has typed or sent something", async () => {
    await ready();
    await userEvent.type(input(), "x");
    expect(fire()).toBe(true);
    await userEvent.type(input(), "{Enter}");
    await waitFor(() => expect(input().value).toBe(""));
    expect(fire()).toBe(true);
  });
  it("does not warn after the session ended", async () => {
    await ready();
    await userEvent.type(input(), "x=1{Enter}");
    await userEvent.click(screen.getByRole("button", { name: "סיום שיחה" }));
    await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "סיום" }));
    await screen.findByTestId("ended");
    expect(fire()).toBe(false);
  });
});

describe("multi-message turns and the check divider (C-9)", () => {
  it("renders each message as its own bubble with the divider only before the check question", async () => {
    const api = fakeApi([
      [{ marker: "message" }, "נכון. ", "כל הכבוד", { marker: "divider" }, { marker: "message" }, "שאלה $x$"],
    ]);
    const { container } = await ready(api);
    await userEvent.type(input(), "x=1{Enter}");
    await waitFor(() => expect(bubbles(container).length).toBe(4));
    const kids = Array.from(container.querySelector(".messages-inner")!.children).map((c) =>
      c.matches('[data-testid="check-divider"]')
        ? "divider"
        : c.className.includes("tutor")
          ? "tutor"
          : c.className.includes("student")
            ? "student"
            : "other",
    );
    expect(kids.slice(0, 5)).toEqual(["tutor", "student", "tutor", "divider", "tutor"]);
    expect(screen.getByTestId("check-divider").textContent).toBe("עוד שאלה בנושא");
    expect(bubbles(container)[2]!.textContent).toContain("נכון. כל הכבוד");
    expect(bubbles(container)[2]!.textContent).not.toContain("שאלה");
  });
  it("a failed turn drops every bubble and divider it added but keeps the student message", async () => {
    const api = fakeApi([[{ marker: "message" }, "א", { marker: "divider" }, { marker: "message" }, "ב"]]);
    api.script.push(new ProviderError("x"));
    const { container } = await ready(api);
    await userEvent.type(input(), "x=1{Enter}");
    await waitFor(() => expect(bubbles(container).length).toBe(4));
    await userEvent.type(input(), "y=2{Enter}");
    await screen.findByTestId("error-banner");
    expect(screen.getAllByTestId("check-divider").length).toBe(1);
    expect(bubbles(container).filter((b) => b.className.includes("student")).length).toBe(2);
  });
});

describe("language switch (AC-17.1, AC-17.2)", () => {
  it("updates root lang and dir, keeps existing bubbles, and new tutor turns follow the new language", async () => {
    const api = fakeApi();
    const { container } = await ready(api);
    await userEvent.click(screen.getByRole("button", { name: "EN" }));
    expect(document.documentElement.lang).toBe("en");
    expect(document.documentElement.dir).toBe("ltr");
    expect(bubbles(container)[0]!.getAttribute("dir")).toBe("rtl"); // existing bubble unchanged
    expect(screen.getByRole("button", { name: "Send" })).toBeTruthy();
    await userEvent.type(input(), "x=2{Enter}");
    expect(api.calls[0]!.lang).toBe("en");
    await waitFor(() => expect(bubbles(container).length).toBe(3));
    const last = bubbles(container).at(-1)!;
    expect(last.getAttribute("lang")).toBe("en");
    expect(last.getAttribute("dir")).toBe("ltr");
    expect(bubbles(container)[0]!.getAttribute("lang")).toBe("he");
  });
  it("switching back restores Hebrew chrome", async () => {
    await ready();
    await userEvent.click(screen.getByRole("button", { name: "EN" }));
    await userEvent.click(screen.getByRole("button", { name: "עב" }));
    expect(document.documentElement.dir).toBe("rtl");
    expect(screen.getByRole("button", { name: "שליחה" })).toBeTruthy();
  });
});

describe("errors (W9)", () => {
  it("shows a string-table banner without exception text and retries with the same message", async () => {
    const api = fakeApi([new ProviderError("SECRET-internal-detail"), ["בסדר"]]);
    const { container } = await ready(api);
    await userEvent.type(input(), "x=1{Enter}");
    const banner = await screen.findByTestId("error-banner");
    expect(banner.textContent).toContain("ההודעה שלכם לא אבדה - נסו שוב");
    expect(container.textContent).not.toContain("SECRET");
    expect(bubbles(container).filter((b) => b.className.includes("student")).length).toBe(1); // message kept
    expect(input().disabled).toBe(false);
    await userEvent.click(within(banner).getByRole("button", { name: "נסו שוב" }));
    await waitFor(() => expect(screen.queryByTestId("error-banner")).toBeNull());
    expect(api.calls.map((c) => c.text)).toEqual(["$x = 1$", "$x = 1$"]);
    expect(bubbles(container).filter((b) => b.className.includes("student")).length).toBe(1); // no duplicate
    expect(bubbles(container).at(-1)!.textContent).toContain("בסדר");
  });
  it("a send after recovery works without reload", async () => {
    const api = fakeApi([new ProviderError("x"), ["א"], ["ב"]]);
    await ready(api);
    await userEvent.type(input(), "a1{Enter}");
    await screen.findByTestId("error-banner");
    await userEvent.type(input(), "b2{Enter}");
    await waitFor(() => expect(screen.queryByTestId("error-banner")).toBeNull());
    expect(api.calls.length).toBe(2);
  });
  it("a vanished session ends the chat", async () => {
    await ready(fakeApi([new SessionGoneError("g")]));
    await userEvent.type(input(), "a1{Enter}");
    expect(await screen.findByTestId("ended")).toBeTruthy();
  });
});

describe("end session (W10)", () => {
  it("asks for confirmation and can be cancelled", async () => {
    const api = fakeApi();
    const { container } = await ready(api);
    await userEvent.click(screen.getByRole("button", { name: "סיום שיחה" }));
    const dlg = screen.getByRole("dialog");
    expect(dlg.textContent).toContain("לסיים את השיחה? נתוני השיחה יימחקו.");
    await userEvent.click(within(dlg).getByRole("button", { name: "ביטול" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.ended).toEqual([]);
    expect(bubbles(container).length).toBe(1);
  });
  it("ends: calls the API, drops the conversation from the DOM, shows the notice, and can start fresh", async () => {
    const api = fakeApi();
    const { container } = await ready(api);
    await userEvent.type(input(), "x=1{Enter}");
    await waitFor(() => expect(bubbles(container).length).toBe(3));
    await userEvent.click(screen.getByRole("button", { name: "סיום שיחה" }));
    await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "סיום" }));
    expect(await screen.findByTestId("ended")).toBeTruthy();
    expect(api.ended).toEqual(["s1"]);
    expect(screen.getByRole("status").textContent).toBe("השיחה הסתיימה ושום מידע לא נשמר.");
    expect(container.querySelectorAll(".bubble").length).toBe(0);
    expect(container.textContent).not.toContain("x");
    await userEvent.click(screen.getByRole("button", { name: "שיחה חדשה" }));
    await waitFor(() => expect(bubbles(container).length).toBe(1));
    expect(api.created).toBe(2); // a new random session
  });
  it("a pagehide beacon ends the session (reload or tab close counts as ended)", async () => {
    const beacon = vi.fn(() => true);
    Object.defineProperty(navigator, "sendBeacon", { value: beacon, configurable: true });
    await ready();
    fireEvent(window, new Event("pagehide"));
    expect(beacon).toHaveBeenCalledWith("/api/sessions/s1/end");
  });
});

describe("privacy (minors-privacy rules 1 and 6)", () => {
  it("writes nothing to browser storage and nothing to the console during a full conversation", async () => {
    const spies = (["log", "info", "warn", "error", "debug"] as const).map((m) =>
      vi.spyOn(console, m).mockImplementation(() => undefined),
    );
    const api = fakeApi([["תגובה"], new ProviderError("x"), ["שוב"]]);
    const { container } = await ready(api);
    await userEvent.type(input(), "הסוד שלי x=1{Enter}");
    await waitFor(() => expect(bubbles(container).length).toBe(3));
    await userEvent.type(input(), "עוד אחד 2+2{Enter}");
    await screen.findByTestId("error-banner");
    await userEvent.click(screen.getByRole("button", { name: "נסו שוב" }));
    await waitFor(() => expect(screen.queryByTestId("error-banner")).toBeNull());
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    expect(document.cookie).toBe("");
    for (const s of spies) expect(s).not.toHaveBeenCalled();
  });
});
