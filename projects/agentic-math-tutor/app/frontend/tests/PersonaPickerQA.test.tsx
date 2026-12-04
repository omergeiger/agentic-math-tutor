// Slice 9 QA (adversarial): privacy, focus under language switch, data-driven lists, resilience, logical layout.
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { t } from "../src/i18n";
import { PersonaPicker } from "../src/screens/PersonaPicker";
import { httpApi } from "../src/api";
import type { Lang } from "../src/rendering/language";
import { fakeApi } from "./fakeApi";
import he from "../src/i18n/he.json";
import en from "../src/i18n/en.json";
import meta from "../src/i18n/strings.meta.json";

afterEach(() => vi.restoreAllMocks());

function Harness({ api }: { api: ReturnType<typeof fakeApi> }) {
  const [lang, setLang] = useState<Lang>("he");
  return <PersonaPicker api={api} lang={lang} onLang={setLang} onStart={() => undefined} />;
}

describe("slice 9 QA: privacy (AC-18.3, AC-01.3)", () => {
  it("never touches localStorage, sessionStorage or cookies while browsing and starting", async () => {
    const set = vi.spyOn(Storage.prototype, "setItem");
    const onStart = vi.fn();
    render(<PersonaPicker api={fakeApi()} lang="he" onLang={() => undefined} onStart={onStart} />);
    await screen.findByTestId("persona-cards");
    await userEvent.click(screen.getByRole("radio", { name: "ט" }));
    await userEvent.click(screen.getByTestId("free-start"));
    await userEvent.click(screen.getByRole("button", { name: "התחל: Omar" }));
    expect(set).not.toHaveBeenCalled();
    expect(localStorage.length + sessionStorage.length).toBe(0);
    expect(document.cookie).toBe("");
  });

  it("has no field that could take a name or id: no input except radios, no autocomplete/name hints", async () => {
    const { container } = render(<Harness api={fakeApi()} />);
    await screen.findByTestId("persona-cards");
    const inputs = [...container.querySelectorAll("input")];
    expect(inputs.every((i) => i.type === "radio")).toBe(true);
    expect(inputs.map((i) => i.name).every((n) => /^free-(grade|track|lang)$/.test(n))).toBe(true);
    expect(container.querySelector("form")).toBeNull();
    expect(container.querySelectorAll("[contenteditable],textarea,select")).toHaveLength(0);
  });

  it("the HTTP client fetches only /api/personas, uncredentialed and uncached, with no query or body", async () => {
    const fetchFn = vi.fn(
      async () =>
        new Response(JSON.stringify(fakeApi().picker), {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
    );
    await httpApi(fetchFn as unknown as typeof fetch).getPicker();
    expect(fetchFn).toHaveBeenCalledTimes(1);
    const [url, init] = fetchFn.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/personas");
    expect(init).toMatchObject({ cache: "no-store", credentials: "omit" });
    expect(init.body).toBeUndefined();
  });

  it("a card start sends only persona id, grade, track and language", async () => {
    const onStart = vi.fn();
    render(<PersonaPicker api={fakeApi()} lang="he" onLang={() => undefined} onStart={onStart} />);
    await userEvent.click(await screen.findByRole("button", { name: "התחל: Lior" }));
    expect(Object.keys(onStart.mock.calls[0]![0] as object).sort()).toEqual([
      "grade",
      "lang",
      "personaId",
      "track",
    ]);
  });
});

describe("slice 9 QA: data-driven lists (AC-18.1)", () => {
  it("renders exactly the personas it is given, in order, including a 9-persona list", async () => {
    const api = fakeApi();
    api.picker = {
      ...api.picker,
      personas: Array.from({ length: 9 }, (_, i) => ({
        id: `P0${i + 1}`,
        label: `Syn${i + 1}`,
        grade: 7 + (i % 3),
        track: (["basic", "standard", "advanced"] as const)[i % 3]!,
        lang: i % 2 ? ("en" as const) : ("he" as const),
      })),
    };
    render(<PersonaPicker api={api} lang="en" onLang={() => undefined} onStart={() => undefined} />);
    await screen.findByTestId("persona-cards");
    const cards = screen.getAllByTestId("persona-card");
    expect(cards).toHaveLength(9);
    expect(cards.map((c) => c.querySelector(".persona-id")!.textContent)).toEqual(
      Array.from({ length: 9 }, (_, i) => `P0${i + 1}`),
    );
    expect(cards.every((c) => c.textContent!.includes("Simulated"))).toBe(true);
  });

  it("an empty persona list still offers free try", async () => {
    const api = fakeApi();
    api.picker = { ...api.picker, personas: [] };
    render(<PersonaPicker api={api} lang="he" onLang={() => undefined} onStart={() => undefined} />);
    await screen.findByTestId("free-try");
    expect(screen.queryAllByTestId("persona-card")).toHaveLength(0);
  });

  it("a persona label is rendered as text, never as markup", async () => {
    const api = fakeApi();
    api.picker = {
      ...api.picker,
      personas: [
        { id: "P99", label: "<img src=x onerror=alert(1)>", grade: 8, track: "standard", lang: "en" },
      ],
    };
    const { container } = render(
      <PersonaPicker api={api} lang="he" onLang={() => undefined} onStart={() => undefined} />,
    );
    await screen.findByTestId("persona-cards");
    expect(container.querySelector("img")).toBeNull();
  });

  it("every grade/track key the curriculum can send has a string in both languages", () => {
    for (const k of [
      "grade_7",
      "grade_8",
      "grade_9",
      "track_basic",
      "track_standard",
      "track_advanced",
    ] as const) {
      expect(he[k].length).toBeGreaterThan(0);
      expect(en[k].length).toBeGreaterThan(0);
    }
  });

  // Characterises D-S9-01: PersonaPicker builds `grade_${g}` / `track_${k}` keys from server data and t() throws on a
  // missing key, so a new grade or track in the curriculum blanks the whole picker (uncaught render error). Rendering
  // it is not tested here because the uncaught error aborts the vitest run. Flip to a render test once fixed.
  it("DEFECT D-S9-01 (characterisation): t() throws for a grade the string table lacks", () => {
    expect(() => t("grade_10" as never, "he")).toThrow(/missing string key/);
    expect(() => t("track_expert" as never, "en")).toThrow(/missing string key/);
  });
});

describe("slice 9 QA: language switch (AC-17.1, AC-18.5)", () => {
  it("keeps focus on the switch button, keeps tab order and flips dir without remounting the cards", async () => {
    const { container } = render(<Harness api={fakeApi()} />);
    await screen.findByTestId("persona-cards");
    const user = userEvent.setup();
    const cardBefore = screen.getAllByTestId("persona-card")[0]!;
    await user.tab();
    expect(document.activeElement!.textContent).toBe("EN");
    await user.keyboard("{Enter}");
    expect(document.activeElement!.textContent).toBe("EN"); // focus not lost to <body>
    expect(container.querySelector(".picker")!.getAttribute("dir")).toBe("ltr");
    expect(document.documentElement.dir).toBe("ltr");
    expect(screen.getAllByTestId("persona-card")[0]).toBe(cardBefore); // same node: no remount
    await user.tab();
    expect(document.activeElement!.textContent).toBe("עב");
    await user.tab();
    expect(document.activeElement!.getAttribute("aria-label")).toBe("Start: Omar");
    await user.keyboard("{Shift>}{Tab}{Tab}{/Shift}");
    expect(document.activeElement!.textContent).toBe("EN");
  });

  it("switching keeps a chosen free-try grade and track", async () => {
    render(<Harness api={fakeApi()} />);
    await screen.findByTestId("free-try");
    await userEvent.click(screen.getByRole("radio", { name: "ט" }));
    await userEvent.click(screen.getByRole("radio", { name: "מתקדמת" }));
    await userEvent.click(screen.getByRole("button", { name: "EN" }));
    expect((screen.getByRole("radio", { name: "9" }) as HTMLInputElement).checked).toBe(true);
    expect((screen.getByRole("radio", { name: "Advanced" }) as HTMLInputElement).checked).toBe(true);
  });

  it("the persona's own language marks its label dir independently of the UI direction", async () => {
    const { container } = render(<Harness api={fakeApi()} />);
    await screen.findByTestId("persona-cards");
    const labels = [...container.querySelectorAll(".persona-label")];
    expect(labels.map((l) => l.getAttribute("dir"))).toEqual(["ltr", "rtl", "rtl"]); // Omar en, Lior he, Maya he
    expect(container.querySelector(".persona-id")!.getAttribute("dir")).toBe("ltr");
  });
});

describe("slice 9 QA: string table state", () => {
  it("AI disclosure strings are human-confirmed in strings.meta.json, in both languages", () => {
    const m = meta.keys as Record<string, { he: unknown; en: unknown }>;
    for (const k of ["aiDisclosure", "aiDisclosureScripted"]) {
      expect(m[k]!.he).toBe("human");
      expect(m[k]!.en).toBe("human");
    }
  });
  it("every picker string has a meta entry and a W1/W14 reference or a proposal note", () => {
    const m = meta.keys as Record<string, { ref: string }>;
    for (const k of [
      "pickerLoadError",
      "pickerTitle",
      "freeTry",
      "freeTryMockNotice",
      "freeTryLiveNotice",
      "syntheticMark",
    ]) {
      expect(m[k], k).toBeTruthy();
      expect(m[k]!.ref.length).toBeGreaterThan(0);
    }
  });
});
