import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiRequestError } from "./client";
import { fetchAutocompleteSuggestions } from "./geocode";

function respondWith(status: number, body: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(JSON.stringify(body), {
        status,
        headers: { "Content-Type": "application/json" },
      }),
    ),
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

// N4 / L8. Any non-200 used to come back as [], so the hook's own catch never
// ran and a throttled or failed autocomplete looked like "no matches".
describe("fetchAutocompleteSuggestions", () => {
  it.each([
    [502, "Address suggestions are currently unavailable."],
    [429, "Rate limit exceeded"],
  ])("rejects on a %i with its status kept", async (status, detail) => {
    respondWith(status, { detail });

    const error: unknown = await fetchAutocompleteSuggestions("1437 ban").catch(
      (e: unknown) => e,
    );

    expect(error).toBeInstanceOf(ApiRequestError);
    expect((error as ApiRequestError).status).toBe(status);
    expect((error as ApiRequestError).message).toBe(detail);
  });

  it("rejects when the request itself fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));

    await expect(fetchAutocompleteSuggestions("1437 ban")).rejects.toThrow(
      "offline",
    );
  });

  it("resolves to an empty list when nothing matches", async () => {
    respondWith(200, []);

    await expect(fetchAutocompleteSuggestions("zzzz")).resolves.toEqual([]);
  });
});
