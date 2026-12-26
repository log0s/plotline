import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  SUGGESTIONS_UNAVAILABLE,
  useAddressAutocomplete,
} from "./useAddressAutocomplete";
import { fetchAutocompleteSuggestions } from "../api/geocode";

vi.mock("../api/geocode", () => ({
  fetchAutocompleteSuggestions: vi.fn(),
}));

beforeEach(() => {
  vi.useFakeTimers();
  vi.mocked(fetchAutocompleteSuggestions).mockResolvedValue([]);
});

afterEach(() => {
  vi.useRealTimers();
});

type Hook = { current: ReturnType<typeof useAddressAutocomplete> };

/** Type a query and wait out the debounce and the request it sends. */
async function type(result: Hook, query: string) {
  // Two acts: the timer is set by an effect that runs after the first.
  act(() => {
    result.current.setQuery(query);
  });
  await act(async () => {
    await vi.advanceTimersByTimeAsync(300);
  });
}

// L8 — the debounce is 300ms. It was 150ms against a limit of 60 requests a
// minute per IP, which a fast typist's pauses could reach. This pins the
// debounce itself: a burst of keystrokes must collapse to one request, and a
// pause shorter than 300ms must not send one.
describe("useAddressAutocomplete", () => {
  it("issues one request for a burst of keystrokes inside the debounce window", async () => {
    const { result } = renderHook(() => useAddressAutocomplete());

    const keystrokes = ["834", "8340", "8340 ", "8340 N", "8340 No"];
    for (const value of keystrokes) {
      act(() => {
        result.current.setQuery(value);
        vi.advanceTimersByTime(20);
      });
    }

    expect(fetchAutocompleteSuggestions).not.toHaveBeenCalled();

    // async so the fetch's own state updates settle inside act()
    await act(async () => {
      await vi.advanceTimersByTimeAsync(299);
    });
    expect(fetchAutocompleteSuggestions).not.toHaveBeenCalled();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1);
    });

    expect(fetchAutocompleteSuggestions).toHaveBeenCalledTimes(1);
    expect(fetchAutocompleteSuggestions).toHaveBeenCalledWith("8340 No");
  });

  it("does not fire below the minimum query length", () => {
    const { result } = renderHook(() => useAddressAutocomplete());

    act(() => {
      result.current.setQuery("83");
      vi.advanceTimersByTime(500);
    });

    expect(fetchAutocompleteSuggestions).not.toHaveBeenCalled();
  });

  // N4 — a failed request is not "no matches".
  it("reports a failed request and drops the list it was showing", async () => {
    const suggestion = {
      display_name: "8340 Northfield Boulevard, Denver, Colorado 80238",
      lat: 39.78,
      lon: -104.89,
      place_type: "house",
      city: "Denver",
      state: "Colorado",
    };
    vi.mocked(fetchAutocompleteSuggestions).mockResolvedValueOnce([suggestion]);
    const { result } = renderHook(() => useAddressAutocomplete());

    await type(result, "8340 No");
    expect(result.current.suggestions).toEqual([suggestion]);
    expect(result.current.error).toBeNull();

    vi.mocked(fetchAutocompleteSuggestions).mockRejectedValueOnce(
      new Error("HTTP 502"),
    );
    await type(result, "8340 Nor");
    expect(result.current.error).toBe(SUGGESTIONS_UNAVAILABLE);
    expect(result.current.suggestions).toEqual([]);
    expect(result.current.isLoading).toBe(false);

    await type(result, "8340 Nort");
    expect(result.current.error).toBeNull();
  });
});
