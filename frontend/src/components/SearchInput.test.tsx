import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { useLocation } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ParcelInfo } from "./ParcelInfo";
import { renderWithProviders } from "../test/utils";
import { handleResponse } from "../api/client";
import { geocodeStapleton } from "../test/fixtures/geocode-stapleton";
import { geocodeError422 } from "../test/fixtures/geocode-error-422";
import { geocodeError502 } from "../test/fixtures/geocode-error-502";
import { demographicsAdams } from "../test/fixtures/demographics-adams";
import { eventsAdamsZero } from "../test/fixtures/events-adams-zero";
import { geocodeAddress, fetchAutocompleteSuggestions } from "../api/geocode";
import { getDemographics } from "../api/demographics";
import { getPropertyEvents } from "../api/events";
import { SUGGESTIONS_UNAVAILABLE } from "../hooks/useAddressAutocomplete";
import type { GeocodeResponse } from "../types";

// Mocked at the module boundary, not inside the hooks: useGeocodeMutation
// (queries.ts) and useAddressAutocomplete both import from ../api/geocode, so
// the component under test is wired exactly as it is in production.
vi.mock("../api/geocode", () => ({
  geocodeAddress: vi.fn(),
  getParcel: vi.fn(),
  fetchAutocompleteSuggestions: vi.fn(),
}));
vi.mock("../api/demographics", () => ({ getDemographics: vi.fn() }));
vi.mock("../api/events", () => ({ getPropertyEvents: vi.fn() }));

const ADDRESS = "8340 Northfield Blvd, Denver, CO 80238";
const AUTOCOMPLETE_DEBOUNCE_MS = 300;

/**
 * fireEvent inside act(), plus a microtask flush so React commits before the
 * next assertion. A bare `act(async () => {...})` with a synchronous body
 * trips @typescript-eslint/require-await.
 */
async function actAsync(fn: () => void = () => {}) {
  await act(async () => {
    fn();
    await Promise.resolve();
  });
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

/**
 * The error the real api/client.ts builds from a captured error body — the
 * fixtures hold the bodies the API actually returned, and handleResponse turns
 * them into the ApiRequestError React Query stores. Nothing here is hand-built.
 */
async function capturedApiError(fixture: {
  status: number;
  body: { detail: string };
}): Promise<unknown> {
  const response = new Response(JSON.stringify(fixture.body), {
    status: fixture.status,
    headers: { "Content-Type": "application/json" },
  });
  try {
    await handleResponse<never>(response);
  } catch (error) {
    return error;
  }
  throw new Error("fixture did not produce an error response");
}

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="pathname">{location.pathname}</div>;
}

beforeEach(() => {
  vi.mocked(getDemographics).mockResolvedValue(demographicsAdams as never);
  vi.mocked(getPropertyEvents).mockResolvedValue(eventsAdamsZero as never);
  vi.mocked(fetchAutocompleteSuggestions).mockResolvedValue([]);
});

async function renderPanel() {
  const view = renderWithProviders(
    <>
      <ParcelInfo
        parcel={geocodeStapleton}
        timelineRequestId={null}
        timelineStatus={null}
        snapshots={[]}
        imageryLoading={false}
        imageryLoaded
        recordsEnabled={false}
      />
      <LocationProbe />
    </>,
  );
  // ParcelInfo mounts DemographicsPanel, whose two queries resolve on a later
  // tick. Flush them before asserting so the panel is in its settled state.
  await actAsync();
  const input: HTMLInputElement = screen.getByPlaceholderText(
    "Search another address...",
  );
  return { ...view, input, form: input.closest("form") as HTMLFormElement };
}

async function typeAddress(input: HTMLInputElement) {
  await actAsync(() => {
    fireEvent.change(input, { target: { value: ADDRESS } });
  });
}

/** Let the autocomplete debounce elapse and its fetch settle. */
async function flushDebounce() {
  await act(async () => {
    await new Promise((resolve) =>
      setTimeout(resolve, AUTOCOMPLETE_DEBOUNCE_MS + 50),
    );
  });
}

// L8 (Resolved), clear-before-resolve half — SearchInput used to call
// setValue("") synchronously before onSearch, so the typed address was gone
// before the geocode settled. The clear now runs in clearOnSettle, behind the
// promise ParcelInfo returns from mutateAsync. (a)-(c) assert the fixed
// behaviour; (d) and (e) guard it against over-correcting.
describe("SearchInput geocode race (L8)", () => {
  it("keeps the typed address while the geocode is pending", async () => {
    const pending = deferred<GeocodeResponse>();
    vi.mocked(geocodeAddress).mockReturnValue(pending.promise);

    const { input, form } = await renderPanel();
    await typeAddress(input);
    await actAsync(() => {
      fireEvent.submit(form);
    });

    expect(geocodeAddress).toHaveBeenCalledTimes(1);
    expect(input.value).toBe(ADDRESS);

    await actAsync(() => {
      pending.resolve(geocodeStapleton);
    });
  });

  it("keeps the typed address and shows the error when the geocode rejects", async () => {
    const pending = deferred<GeocodeResponse>();
    vi.mocked(geocodeAddress).mockReturnValue(pending.promise);

    const { input, form } = await renderPanel();
    await typeAddress(input);
    await actAsync(() => {
      fireEvent.submit(form);
    });

    // Built before entering act(): Response.json() settles over several
    // microtasks, and awaiting it inside act() lets act() exit before React
    // has processed the rejection.
    const apiError = await capturedApiError(geocodeError502);
    await actAsync(() => {
      pending.reject(apiError);
    });

    // findByText polls: React Query commits the mutation error over an
    // indeterminate number of ticks, and a single act() flush is not
    // enough to catch it reliably.
    await screen.findByText(geocodeError502.message);
    expect(input.value).toBe(ADDRESS);
    // The box must be usable again, not just populated: `disabled` is driven
    // solely by the mutation's isPending (SearchInput takes no isLoading from
    // the autocomplete hook), so a rejection re-enables it for a retry.
    expect(input.disabled).toBe(false);
  });

  // Same assertion against the other error the API really returns. 422 is the
  // worse case for L8: "check the spelling" against an empty box.
  it("keeps the typed address when the geocode rejects with a 422 no-match", async () => {
    const pending = deferred<GeocodeResponse>();
    vi.mocked(geocodeAddress).mockReturnValue(pending.promise);

    const { input, form } = await renderPanel();
    await typeAddress(input);
    await actAsync(() => {
      fireEvent.submit(form);
    });

    // Built before entering act(): Response.json() settles over several
    // microtasks, and awaiting it inside act() lets act() exit before React
    // has processed the rejection.
    const apiError = await capturedApiError(geocodeError422);
    await actAsync(() => {
      pending.reject(apiError);
    });

    // findByText polls: React Query commits the mutation error over an
    // indeterminate number of ticks, and a single act() flush is not
    // enough to catch it reliably.
    await screen.findByText(geocodeError422.message);
    expect(input.value).toBe(ADDRESS);
    // The box must be usable again, not just populated: `disabled` is driven
    // solely by the mutation's isPending (SearchInput takes no isLoading from
    // the autocomplete hook), so a rejection re-enables it for a retry.
    expect(input.disabled).toBe(false);
  });

  // Guard, passes today: whatever L8's fix does, success must still clear the
  // box and navigate to the new parcel.
  it("clears the input and navigates once the geocode resolves", async () => {
    const pending = deferred<GeocodeResponse>();
    vi.mocked(geocodeAddress).mockReturnValue(pending.promise);

    const { input, form } = await renderPanel();
    await typeAddress(input);
    await actAsync(() => {
      fireEvent.submit(form);
    });

    await actAsync(() => {
      pending.resolve(geocodeStapleton);
    });

    await waitFor(() =>
      expect(screen.getByTestId("pathname")).toHaveTextContent(
        `/explore/${geocodeStapleton.parcel_id}`,
      ),
    );
    expect(input.value).toBe("");
    expect(screen.queryByText(geocodeError502.message)).not.toBeInTheDocument();
  });

  // Guard, passes today: setValue("") does not call setQuery, so clearing the
  // box cannot re-enter the autocomplete effect with an empty query. This is
  // the half of L8 that is *not* broken, pinned so a fix that also resets the
  // hook's query cannot silently introduce a fetch for "".
  it("does not fire an autocomplete request for the empty string on submit", async () => {
    const pending = deferred<GeocodeResponse>();
    vi.mocked(geocodeAddress).mockReturnValue(pending.promise);

    const { input, form } = await renderPanel();
    await typeAddress(input);
    await flushDebounce();

    expect(fetchAutocompleteSuggestions).toHaveBeenCalledTimes(1);
    expect(fetchAutocompleteSuggestions).toHaveBeenCalledWith(ADDRESS);

    await actAsync(() => {
      fireEvent.submit(form);
    });
    await flushDebounce();

    expect(fetchAutocompleteSuggestions).toHaveBeenCalledTimes(1);
    expect(fetchAutocompleteSuggestions).not.toHaveBeenCalledWith("");

    await actAsync(() => {
      pending.resolve(geocodeStapleton);
    });
  });
});

// STATUS.md SP-1. The landing page's search took these two fixes in 1c65be3
// and a2f1609. This box, on the Explore page, had the same two faults.

// NV-23(b). Picking a suggestion sent the typed text whenever it began with
// a number, so the Census geocoder was asked about a fragment.
describe("SearchInput suggestion pick (SP-1)", () => {
  it("sends the suggestion's address, not the typed text", async () => {
    const suggestion = {
      display_name:
        "1600 Pennsylvania Avenue Northwest, Washington, District of Columbia 20500",
      lat: 38.8977,
      lon: -77.0365,
      place_type: "house",
      city: "Washington",
      state: "District of Columbia",
    };
    vi.mocked(fetchAutocompleteSuggestions).mockResolvedValue([suggestion]);
    vi.mocked(geocodeAddress).mockReturnValue(
      deferred<GeocodeResponse>().promise,
    );

    const { input } = await renderPanel();
    await actAsync(() => {
      fireEvent.change(input, { target: { value: "1600 Penn" } });
    });
    const option = await screen.findByText(
      "1600 Pennsylvania Avenue Northwest",
    );
    await actAsync(() => {
      fireEvent.mouseDown(option);
    });

    expect(geocodeAddress).toHaveBeenCalledTimes(1);
    expect(vi.mocked(geocodeAddress).mock.calls[0][0]).toMatchObject({
      address: suggestion.display_name,
      lat: suggestion.lat,
      lon: suggestion.lon,
    });
  });
});

// N4. The dropdown was simply empty when autocomplete failed, which is also
// what an address with no matches looks like.
describe("SearchInput autocomplete failure (SP-1)", () => {
  it("says suggestions are unavailable and leaves search usable", async () => {
    vi.mocked(fetchAutocompleteSuggestions).mockRejectedValue(
      new Error("HTTP 502"),
    );

    const { input } = await renderPanel();
    await typeAddress(input);

    expect(await screen.findByText(SUGGESTIONS_UNAVAILABLE)).toHaveAttribute(
      "role",
      "status",
    );
    expect(input.disabled).toBe(false);
  });

  it("says nothing when there are simply no matches", async () => {
    const { input } = await renderPanel();
    await typeAddress(input);
    await flushDebounce();

    expect(fetchAutocompleteSuggestions).toHaveBeenCalled();
    expect(screen.queryByText(SUGGESTIONS_UNAVAILABLE)).not.toBeInTheDocument();
  });

  // A guard, not a regression test: submitting clears the hook, so the note
  // is gone before the geocode can fail.
  it("does not sit beside a geocode error", async () => {
    vi.mocked(fetchAutocompleteSuggestions).mockRejectedValue(
      new Error("HTTP 502"),
    );
    vi.mocked(geocodeAddress).mockRejectedValue(
      await capturedApiError(geocodeError422),
    );

    const { input, form } = await renderPanel();
    await typeAddress(input);
    await screen.findByText(SUGGESTIONS_UNAVAILABLE);
    await actAsync(() => {
      fireEvent.submit(form);
    });

    await screen.findByText(geocodeError422.message);
    expect(screen.queryByText(SUGGESTIONS_UNAVAILABLE)).not.toBeInTheDocument();
  });
});
