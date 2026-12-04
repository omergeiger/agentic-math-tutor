import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../src/App";
import { PersonaPicker } from "../src/screens/PersonaPicker";
import { fakeApi } from "./fakeApi";

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

async function picker(api = fakeApi(), lang: "he" | "en" = "he") {
  const onStart = vi.fn();
  const onLang = vi.fn();
  const utils = render(<PersonaPicker api={api} lang={lang} onLang={onLang} onStart={onStart} />);
  await screen.findByTestId("persona-cards");
  return { api, onStart, onLang, ...utils };
}

describe("persona cards (W1)", () => {
  it("builds one card per persona from the data: label, grade, track, language, synthetic mark", async () => {
    await picker();
    const cards = screen.getAllByTestId("persona-card");
    expect(cards.map((c) => within(c).getByText(/Omar|Lior|Maya/).textContent)).toEqual([
      "Omar",
      "Lior",
      "Maya",
    ]);
    const omar = cards[0]!;
    expect(within(omar).getByText("מדומה")).toBeTruthy();
    expect(omar.textContent).toContain("כיתה ח · רמה רגילה");
    expect(omar.textContent).toContain("English");
    expect(cards[2]!.textContent).toContain("רמה בסיסית");
  });

  it("renders Hebrew RTL and the English variant LTR with English strings", async () => {
    const { container, unmount } = await picker();
    expect(container.querySelector(".picker")!.getAttribute("dir")).toBe("rtl");
    expect(document.documentElement.dir).toBe("rtl");
    unmount();
    const en = await picker(fakeApi(), "en");
    expect(en.container.querySelector(".picker")!.getAttribute("dir")).toBe("ltr");
    expect(document.documentElement.lang).toBe("en");
    expect(screen.getAllByText("Simulated").length).toBe(3);
    expect(screen.getByText("Grade 8 · Standard · English")).toBeTruthy();
  });

  it("is reachable by Tab in order: language switch, cards in data order, then the free-try controls", async () => {
    await picker();
    const user = userEvent.setup();
    const seen: string[] = [];
    for (let i = 0; i < 5; i++) {
      await user.tab();
      const el = document.activeElement!;
      seen.push(el.getAttribute("aria-label") ?? el.textContent ?? "");
    }
    expect(seen).toEqual(["EN", "עב", "התחל: Omar", "התחל: Lior", "התחל: Maya"]);
    await user.tab(); // first free-try radio group
    expect(document.activeElement!.getAttribute("name")).toBe("free-grade");
  });

  it("starting a card passes the persona and its own grade, track and language", async () => {
    const { onStart } = await picker();
    await userEvent.click(screen.getByRole("button", { name: "התחל: Omar" }));
    expect(onStart).toHaveBeenCalledWith({ grade: 8, track: "standard", lang: "en", personaId: "P05" });
  });

  it("language switch calls back for both languages and marks the active one", async () => {
    const { onLang } = await picker();
    expect(screen.getByRole("button", { name: "עב" }).getAttribute("aria-pressed")).toBe("true");
    await userEvent.click(screen.getByRole("button", { name: "EN" }));
    expect(onLang).toHaveBeenCalledWith("en");
  });

  it("shows a retryable error when the persona list cannot be loaded", async () => {
    const api = fakeApi();
    let n = 0;
    const ok = api.getPicker;
    api.getPicker = async () => {
      if (n++ === 0) throw new Error("x");
      return ok();
    };
    render(<PersonaPicker api={api} lang="he" onLang={() => undefined} onStart={() => undefined} />);
    await userEvent.click(await screen.findByRole("button", { name: "נסו שוב" }));
    await screen.findByTestId("persona-cards");
  });
});

describe("free try (W14, AC-18.3, AC-01.3)", () => {
  it("offers only radio groups from the loaded options and buttons: no text input anywhere", async () => {
    const { container } = await picker();
    expect(container.querySelectorAll("input:not([type=radio])").length).toBe(0);
    expect(container.querySelectorAll("textarea, select, [contenteditable]").length).toBe(0);
    expect(screen.queryByRole("textbox")).toBeNull();
    const radios = (name: string) => container.querySelectorAll(`input[name=${name}]`).length;
    expect([radios("free-grade"), radios("free-track"), radios("free-lang")]).toEqual([3, 3, 2]);
  });

  it("grade and track options follow the data, not a hardcoded list", async () => {
    const api = fakeApi();
    api.picker = {
      ...api.picker,
      options: { grades: [8, 9], tracks: ["basic", "advanced"], languages: ["he", "en"] },
    };
    const { container, onStart } = await picker(api);
    expect(container.querySelectorAll("input[name=free-grade]").length).toBe(2);
    expect(container.querySelectorAll("input[name=free-track]").length).toBe(2);
    await userEvent.click(screen.getByTestId("free-start"));
    // 8 is available so it is the default grade; "standard" is absent so the first track is used
    expect(onStart).toHaveBeenCalledWith({ grade: 8, track: "basic", lang: "he" });
  });

  it("starts with the chosen grade, track and language and no persona", async () => {
    const { onStart } = await picker();
    await userEvent.click(screen.getByRole("radio", { name: "ט" }));
    await userEvent.click(screen.getByRole("radio", { name: "מתקדמת" }));
    await userEvent.click(screen.getByRole("radio", { name: "English" }));
    await userEvent.click(screen.getByTestId("free-start"));
    expect(onStart).toHaveBeenCalledWith({ grade: 9, track: "advanced", lang: "en" });
  });

  it("defaults to grade 8, standard track and the current language", async () => {
    const { onStart } = await picker();
    await userEvent.click(screen.getByTestId("free-start"));
    expect(onStart).toHaveBeenCalledWith({ grade: 8, track: "standard", lang: "he" });
  });

  it("shows the mock notice on the scripted provider and the live notice otherwise, never both", async () => {
    const { unmount } = await picker();
    expect(screen.getByTestId("free-try-notice").textContent).toContain("אין מודל חי");
    unmount();
    const live = fakeApi();
    live.picker = { ...live.picker, scripted: false };
    await picker(live);
    expect(screen.getByTestId("free-try-notice").textContent).toContain("שירות מודל חיצוני");
    expect(screen.getAllByTestId("free-try-notice").length).toBe(1);
  });
});

describe("App routing: picker -> chat", () => {
  it("starts a persona session with the existing session-start API and shows the AI disclosure", async () => {
    const api = fakeApi();
    render(<App client={api} />);
    await userEvent.click(await screen.findByRole("button", { name: "התחל: Omar" }));
    await screen.findByTestId("ai-disclosure");
    expect(api.created_params).toEqual([{ grade: 8, track: "standard", personaId: "P05", lang: "en" }]);
    expect(document.documentElement.lang).toBe("en");
    expect(screen.getByTestId("ai-disclosure").textContent).toContain("virtual tutor");
  });

  it("free try starts a plain session in the chosen language", async () => {
    const api = fakeApi();
    render(<App client={api} />);
    await userEvent.click(await screen.findByRole("radio", { name: "ז" }));
    await userEvent.click(screen.getByTestId("free-start"));
    await screen.findByTestId("ai-disclosure");
    expect(api.created_params[0]).toMatchObject({ grade: 7, track: "standard", lang: "he" });
    expect(api.created_params[0]!.personaId).toBeUndefined();
  });

  it("after ending the conversation, back to the picker; nothing is stored", async () => {
    const api = fakeApi();
    render(<App client={api} />);
    await userEvent.click(await screen.findByRole("button", { name: "התחל: Lior" }));
    await screen.findByRole("log");
    await userEvent.click(screen.getByRole("button", { name: "סיום שיחה" }));
    await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "סיום" }));
    await userEvent.click(await screen.findByTestId("to-picker"));
    await screen.findByTestId("persona-cards");
    await waitFor(() => expect(api.ended.length).toBe(1));
    expect(localStorage.length + sessionStorage.length).toBe(0);
  });
});
