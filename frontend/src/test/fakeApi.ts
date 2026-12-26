/**
 * A stand-in for the API, installed over `fetch`.
 *
 * Page tests assert on what the page asks for, so every request is recorded.
 * A request with no stub is recorded in `unstubbed` and answered 500: the
 * page under test must never reach for something the test did not expect.
 */
import { vi } from "vitest";

const PREFIX = "/api/v1";

export interface SentRequest {
  method: string;
  path: string;
  search: string;
  body: unknown;
}

/** Builds a fresh Response each call: a Response body can be read once. */
export type Reply = (request: SentRequest) => Response | Promise<Response>;

export function json(
  body: unknown,
  init: { status?: number; headers?: Record<string, string> } = {},
): Reply {
  return () =>
    new Response(JSON.stringify(body), {
      status: init.status ?? 200,
      headers: { "Content-Type": "application/json", ...init.headers },
    });
}

/** An error answer shaped as FastAPI shapes one. */
export function refusal(
  status: number,
  detail: string,
  headers: Record<string, string> = {},
): Reply {
  return json({ detail }, { status, headers });
}

/** An answer the test releases by hand. */
export function held(): { reply: Reply; release: (answer: Reply) => void } {
  let release!: (answer: Reply) => void;
  const gate = new Promise<Reply>((resolve) => {
    release = resolve;
  });
  return {
    reply: async (request) => (await gate)(request),
    release,
  };
}

export interface FakeApi {
  /** Answer `method path`. With several replies, the nth request gets the
   * nth, and the last one repeats. Stubbing a route again replaces it. A
   * path given as a pattern answers every path it matches. */
  on: (method: string, path: string | RegExp, ...replies: Reply[]) => void;
  sent: (method: string, path: string) => SentRequest[];
  requests: SentRequest[];
  unstubbed: string[];
}

export function installFakeApi(): FakeApi {
  const routes = new Map<
    string,
    { method: string; path: string | RegExp; replies: Reply[]; served: number }
  >();
  const requests: SentRequest[] = [];
  const unstubbed: string[] = [];

  const fetchStub = async (
    input: RequestInfo | URL,
    init?: RequestInit,
  ): Promise<Response> => {
    const address =
      typeof input === "string"
        ? input
        : input instanceof URL
          ? input.href
          : input.url;
    const url = new URL(address, "http://plotline.test");
    const request: SentRequest = {
      method: (init?.method ?? "GET").toUpperCase(),
      path: url.pathname.startsWith(PREFIX)
        ? url.pathname.slice(PREFIX.length)
        : url.pathname,
      search: url.search,
      body: typeof init?.body === "string" ? JSON.parse(init.body) : null,
    };
    requests.push(request);

    const key = `${request.method} ${request.path}`;
    const route =
      routes.get(key) ??
      [...routes.values()].find(
        (r) =>
          r.method === request.method &&
          r.path instanceof RegExp &&
          r.path.test(request.path),
      );
    if (!route) {
      unstubbed.push(key);
      return new Response(JSON.stringify({ detail: `no stub for ${key}` }), {
        status: 500,
      });
    }
    const reply =
      route.replies[Math.min(route.served, route.replies.length - 1)];
    route.served += 1;
    return reply(request);
  };

  vi.stubGlobal("fetch", fetchStub);

  return {
    on: (method, path, ...replies) =>
      routes.set(`${method} ${String(path)}`, {
        method,
        path,
        replies,
        served: 0,
      }),
    sent: (method, path) =>
      requests.filter((r) => r.method === method && r.path === path),
    requests,
    unstubbed,
  };
}
