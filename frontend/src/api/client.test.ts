import { describe, expect, it } from "vitest";
import {
  ApiRequestError,
  autoRetryDelay,
  handleResponse,
  shouldAutoRetry,
} from "./client";

async function errorFrom(
  status: number,
  headers: Record<string, string> = {},
): Promise<unknown> {
  const response = new Response(JSON.stringify({ detail: "refused" }), {
    status,
    headers,
  });
  return handleResponse<never>(response).catch((error: unknown) => error);
}

// Item 8 of batch 8: a failed request is tried again a fixed number of
// times, on the API's clock when it names one.
describe("automatic retries", () => {
  it("reads the wait the API names", async () => {
    const refused = await errorFrom(503, { "Retry-After": "120" });

    expect(refused).toBeInstanceOf(ApiRequestError);
    expect((refused as ApiRequestError).retryAfterMs).toBe(120_000);
    expect(autoRetryDelay(1, refused)).toBe(120_000);
  });

  it("backs off briefly when the API names no wait", async () => {
    const failed = await errorFrom(500);

    expect((failed as ApiRequestError).retryAfterMs).toBeNull();
    expect(autoRetryDelay(1, failed)).toBe(2000);
    expect(autoRetryDelay(2, failed)).toBe(4000);
  });

  it("tries a server failure twice and no more", async () => {
    const failed = await errorFrom(500);

    expect(shouldAutoRetry(0, failed)).toBe(true);
    expect(shouldAutoRetry(1, failed)).toBe(true);
    expect(shouldAutoRetry(2, failed)).toBe(false);
  });

  it("tries a timeout and a network failure", () => {
    expect(
      shouldAutoRetry(0, new ApiRequestError(0, "Request timed out")),
    ).toBe(true);
    expect(shouldAutoRetry(0, new TypeError("Failed to fetch"))).toBe(true);
  });

  it.each([400, 404, 422])("does not ask again after a %i", async (status) => {
    expect(shouldAutoRetry(0, await errorFrom(status))).toBe(false);
  });

  // A browser hides Retry-After from a page on another origin unless the
  // API exposes it, so "names no wait" is also what an unexposed header
  // looks like (STATUS.md ES-1).
  it.each([429, 503])(
    "tries a %i again only when it names a wait the page can read",
    async (status) => {
      expect(shouldAutoRetry(0, await errorFrom(status))).toBe(false);
      expect(
        shouldAutoRetry(0, await errorFrom(status, { "Retry-After": "60" })),
      ).toBe(true);
    },
  );
});
