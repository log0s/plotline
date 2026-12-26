const BASE_URL = `${import.meta.env.VITE_API_BASE_URL ?? ""}/api/v1`;

const API_TIMEOUT_MS = 30_000;

class ApiRequestError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    /** The wait the API asked for in Retry-After, when it named one. */
    public readonly retryAfterMs: number | null = null,
  ) {
    super(message);
    this.name = "ApiRequestError";
  }
}

function retryAfterMs(response: Response): number | null {
  const header = response.headers.get("Retry-After");
  if (!header) return null;
  const seconds = Number(header);
  if (Number.isFinite(seconds)) return Math.max(0, seconds * 1000);
  const at = Date.parse(header);
  return Number.isNaN(at) ? null : Math.max(0, at - Date.now());
}

// How a request the visitor is waiting on is tried again by itself: this
// many times, then the page offers a control. Bounded on purpose: nothing
// here may keep asking for as long as the tab is open.
const AUTO_RETRIES = 2;

// The API saying "not now": the rate limiter, admission control, a list it
// cannot sign at the moment. Each comes with the API's own sentence.
const REFUSALS = [429, 503];

/**
 * Whether to try a failed request again without being asked.
 *
 * A 4xx is an answer and is not asked again. A refusal is tried again only
 * on a wait the API names and the page can read: any wait chosen here would
 * be a guess, sent to a server that has just said it is busy. Without one
 * the page shows the API's sentence and the control at once.
 *
 * "Can read" is not a given. Retry-After is not a header a browser shows a
 * page on another origin unless the API lists it in
 * Access-Control-Expose-Headers, and plotline.land and the API are two
 * origins (STATUS.md ES-1).
 */
function shouldAutoRetry(failureCount: number, error: unknown): boolean {
  if (failureCount >= AUTO_RETRIES) return false;
  if (!(error instanceof ApiRequestError)) return true;
  if (REFUSALS.includes(error.status)) return error.retryAfterMs != null;
  return error.status === 0 || error.status >= 500;
}

/** The API's Retry-After when it sent one, a short backoff when not. */
function autoRetryDelay(failureCount: number, error: unknown): number {
  if (error instanceof ApiRequestError && error.retryAfterMs != null) {
    return error.retryAfterMs;
  }
  return 1000 * 2 ** failureCount;
}

async function extractErrorDetail(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json();
    if (body && typeof body === "object" && "detail" in body) {
      const detail = body.detail;
      if (typeof detail === "string") return detail;
      if (Array.isArray(detail)) {
        return detail
          .map((d) =>
            d && typeof d === "object" && "msg" in d
              ? String((d as { msg: unknown }).msg)
              : JSON.stringify(d),
          )
          .join("; ");
      }
      return JSON.stringify(detail);
    }
  } catch {
    // response body not JSON — fall through
  }
  return `HTTP ${response.status}`;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new ApiRequestError(
      response.status,
      await extractErrorDetail(response),
      retryAfterMs(response),
    );
  }
  return response.json() as Promise<T>;
}

// AbortSignal.timeout (Safari 16+) and AbortSignal.any (Safari 17.4+) are
// too new to rely on — without these fallbacks every fetch that carries a
// signal throws a TypeError on older browsers.
function makeTimeoutSignal(ms: number): AbortSignal {
  if (typeof AbortSignal.timeout === "function") {
    return AbortSignal.timeout(ms);
  }
  const controller = new AbortController();
  setTimeout(
    () =>
      controller.abort(new DOMException("Request timed out", "TimeoutError")),
    ms,
  );
  return controller.signal;
}

function combineSignals(a: AbortSignal, b: AbortSignal): AbortSignal {
  if (typeof AbortSignal.any === "function") {
    return AbortSignal.any([a, b]);
  }
  const controller = new AbortController();
  for (const signal of [a, b]) {
    if (signal.aborted) {
      controller.abort(signal.reason);
      break;
    }
    signal.addEventListener("abort", () => controller.abort(signal.reason), {
      once: true,
      signal: controller.signal,
    });
  }
  return controller.signal;
}

async function apiFetch(url: string, options?: RequestInit): Promise<Response> {
  const timeoutSignal = makeTimeoutSignal(API_TIMEOUT_MS);
  const signal = options?.signal
    ? combineSignals(timeoutSignal, options.signal)
    : timeoutSignal;

  try {
    return await fetch(url, { ...options, signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new ApiRequestError(0, "Request timed out");
    }
    throw error;
  }
}

export {
  ApiRequestError,
  BASE_URL,
  apiFetch,
  autoRetryDelay,
  handleResponse,
  shouldAutoRetry,
};
