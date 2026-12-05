import { describe, expect, it, vi } from "vitest";
import { parseSseBlocks, readSse } from "../src/sse";
import { httpApi, parseFreeTry, ProviderError, SessionGoneError } from "../src/api";

const enc = new TextEncoder();
function streamOf(chunks: string[]): ReadableStream<Uint8Array> {
  return new ReadableStream({
    start(c) {
      for (const ch of chunks) c.enqueue(enc.encode(ch));
      c.close();
    },
  });
}
async function collect<T>(g: AsyncGenerator<T>): Promise<T[]> {
  const out: T[] = [];
  for await (const x of g) out.push(x);
  return out;
}

describe("parseSseBlocks", () => {
  it("parses complete blocks and keeps the partial rest", () => {
    const r = parseSseBlocks('event: token\ndata: {"t":"a"}\n\nevent: done\ndata: {}\n\nevent: tok');
    expect(r.events).toEqual([
      { event: "token", data: '{"t":"a"}' },
      { event: "done", data: "{}" },
    ]);
    expect(r.rest).toBe("event: tok");
  });
  it("joins multi-line data and ignores empty blocks", () => {
    expect(parseSseBlocks("data: a\ndata: b\n\n\n\n").events).toEqual([{ event: "message", data: "a\nb" }]);
  });
});

describe("readSse", () => {
  it("handles events split across chunks and multi-byte Hebrew split mid-character", async () => {
    const bytes = enc.encode('event: token\ndata: {"t":"שלום"}\n\n');
    const a = bytes.slice(0, 22);
    const b = bytes.slice(22);
    const body = new ReadableStream<Uint8Array>({
      start(c) {
        c.enqueue(a);
        c.enqueue(b);
        c.close();
      },
    });
    expect(await collect(readSse(body))).toEqual([{ event: "token", data: '{"t":"שלום"}' }]);
  });
});

describe("httpApi", () => {
  it("creates a session without credentials or caching", async () => {
    const f = vi.fn(async () =>
      Response.json({
        session_id: "abc",
        grade: 8,
        track: "standard",
        lang: "he",
        scripted: true,
        opening: "o",
      }),
    );
    const s = await httpApi(f as unknown as typeof fetch).createSession({
      grade: 8,
      track: "standard",
      lang: "he",
    });
    expect(s).toEqual({
      sessionId: "abc",
      grade: 8,
      track: "standard",
      lang: "he",
      scripted: true,
      opening: "o",
    });
    const init = (f.mock.calls[0] as unknown as [string, RequestInit])[1];
    expect(init.credentials).toBe("omit");
    expect(init.cache).toBe("no-store");
  });
  it("streams tokens until done", async () => {
    const f = vi.fn(
      async () =>
        new Response(
          streamOf([
            'event: token\ndata: {"t":"a"}\n\n',
            'event: token\ndata: {"t":"b"}\n\nevent: done\ndata: {}\n\n',
          ]),
        ),
    );
    const toks = await collect(httpApi(f as unknown as typeof fetch).streamTurn("s", "x", "he"));
    expect(toks).toEqual(["a", "b"]);
    expect((f.mock.calls[0] as unknown as [string])[0]).toBe("/api/sessions/s/turns");
  });
  it("yields structure markers for multi-message turns and sends the persona id", async () => {
    const f = vi.fn(async (_u: string, init?: RequestInit) =>
      init?.body && String(init.body).includes("persona_id")
        ? Response.json({
            session_id: "p",
            grade: 8,
            track: "standard",
            lang: "en",
            scripted: true,
            opening: "o",
          })
        : new Response(
            streamOf([
              'event: message_start\ndata: {"kind":"tutor"}\n\nevent: token\ndata: {"t":"a"}\n\n',
              'event: divider\ndata: {"key":"checkDividerLabel"}\n\nevent: message_start\ndata: {"kind":"check_question"}\n\n',
              'event: token\ndata: {"t":"b"}\n\nevent: done\ndata: {}\n\n',
            ]),
          ),
    );
    const api = httpApi(f as unknown as typeof fetch);
    await api.createSession({ grade: 8, track: "standard", lang: "en", personaId: "P05" });
    expect(JSON.parse(String((f.mock.calls[0] as unknown as [string, RequestInit])[1].body))).toMatchObject({
      persona_id: "P05",
    });
    expect(await collect(api.streamTurn("s", "x", "en"))).toEqual([
      { marker: "message" },
      "a",
      { marker: "divider" },
      { marker: "message" },
      "b",
    ]);
  });
  it("maps an error event, 410, HTTP failure and network failure to typed errors without content", async () => {
    const api = (f: unknown) => httpApi(f as typeof fetch);
    await expect(
      collect(
        api(
          async () => new Response(streamOf(['event: error\ndata: {"key":"provider_error"}\n\n'])),
        ).streamTurn("s", "x", "he"),
      ),
    ).rejects.toBeInstanceOf(ProviderError);
    await expect(
      collect(api(async () => new Response("", { status: 410 })).streamTurn("s", "x", "he")),
    ).rejects.toBeInstanceOf(SessionGoneError);
    await expect(
      collect(api(async () => new Response("", { status: 500 })).streamTurn("s", "x", "he")),
    ).rejects.toBeInstanceOf(ProviderError);
    await expect(
      collect(
        api(async () => {
          throw new TypeError("boom");
        }).streamTurn("s", "x", "he"),
      ),
    ).rejects.toBeInstanceOf(ProviderError);
  });
  it("fails createSession on a non-OK response and posts end", async () => {
    const bad = httpApi((async () => new Response("", { status: 500 })) as unknown as typeof fetch);
    await expect(bad.createSession({ grade: 8, track: "standard", lang: "he" })).rejects.toBeInstanceOf(
      ProviderError,
    );
    const f = vi.fn(async () => new Response(null, { status: 204 }));
    await httpApi(f as unknown as typeof fetch).endSession("zz");
    expect((f.mock.calls[0] as unknown as [string])[0]).toBe("/api/sessions/zz/end");
  });
});

describe("free-try messages", () => {
  const row = { n: 1, skill: "s", problem: "$x$" };
  it("parses a message and drops a malformed one", () => {
    expect(
      parseFreeTry({
        key: "freeTryWelcome",
        params: { a: "b", c: 1 },
        problem: null,
        offer: [row],
        divider: true,
      }),
    ).toEqual({
      key: "freeTryWelcome",
      params: { a: "b" },
      problem: null,
      offer: [row],
      divider: true,
    });
    expect(parseFreeTry({ key: null, problem: "p", offer: [] })?.key).toBeNull();
    expect(parseFreeTry({ key: 3, offer: [] })).toBeNull();
    expect(parseFreeTry({ key: "k", offer: [{ n: "1" }] })).toBeNull();
    expect(parseFreeTry("text")).toBeNull();
  });
  it("turns free_try events into markers, in order, next to a divider", async () => {
    const msg = JSON.stringify({
      key: "freeTryCorrect",
      params: {},
      problem: null,
      offer: [],
      divider: false,
    });
    const f = vi.fn(
      async () =>
        new Response(
          streamOf([
            `event: divider\ndata: {}\n\nevent: free_try\ndata: ${msg}\n\nevent: free_try\ndata: {bad\n\nevent: done\ndata: {}\n\n`,
          ]),
          { status: 200 },
        ),
    );
    const parts = await collect(httpApi(f as unknown as typeof fetch).streamTurn("s", "x", "en"));
    expect(parts).toEqual([
      { marker: "divider" },
      {
        marker: "free_try",
        msg: { key: "freeTryCorrect", params: {}, problem: null, offer: [], divider: false },
      },
    ]);
  });
  it("createSession returns the lobby messages", async () => {
    const lobby = { key: "freeTryWelcome", params: {}, problem: null, offer: [], divider: false };
    const f = vi.fn(async () =>
      Response.json({
        session_id: "a",
        grade: 8,
        track: "standard",
        lang: "en",
        scripted: true,
        opening: "",
        free_try: [lobby],
      }),
    );
    const s = await httpApi(f as unknown as typeof fetch).createSession({
      grade: 8,
      track: "standard",
      lang: "en",
    });
    expect(s.freeTry).toEqual([lobby]);
    expect(s.opening).toBe("");
  });
});
