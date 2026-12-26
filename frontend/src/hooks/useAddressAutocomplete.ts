/**
 * Hook for debounced address autocomplete suggestions.
 *
 * Returns suggestions after the user pauses typing for 300ms.
 * Cancels in-flight requests when the query changes.
 * Keeps stale results visible while loading new ones for snappier UX.
 * A failed request sets `error` and empties the list: an outage must not look
 * like an address with no matches (N4).
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAutocompleteSuggestions } from "../api/geocode";
import type { AutocompleteSuggestion } from "../types";

// One request per pause, not per keystroke: the endpoint allows 60 a minute
// per IP, and Photon bans heavy users (L8).
const DEBOUNCE_MS = 300;
const MIN_QUERY_LENGTH = 3;

export const SUGGESTIONS_UNAVAILABLE =
  "Suggestions are unavailable. You can still type the full address.";

export function useAddressAutocomplete() {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<AutocompleteSuggestion[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const requestIdRef = useRef(0);

  const clear = useCallback(() => {
    setSuggestions([]);
    setIsLoading(false);
    setError(null);
    if (timerRef.current) clearTimeout(timerRef.current);
    requestIdRef.current++;
  }, []);

  useEffect(() => {
    if (query.length < MIN_QUERY_LENGTH) {
      clear();
      return;
    }

    if (timerRef.current) clearTimeout(timerRef.current);

    // Show loading immediately while keeping previous results visible
    setIsLoading(true);

    timerRef.current = setTimeout(async () => {
      const thisRequestId = ++requestIdRef.current;

      try {
        const results = await fetchAutocompleteSuggestions(query);
        // Only update if this is still the latest request
        if (thisRequestId === requestIdRef.current) {
          setSuggestions(results);
          setError(null);
          setIsLoading(false);
        }
      } catch {
        if (thisRequestId === requestIdRef.current) {
          setSuggestions([]);
          setError(SUGGESTIONS_UNAVAILABLE);
          setIsLoading(false);
        }
      }
    }, DEBOUNCE_MS);

    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [query, clear]);

  return { query, setQuery, suggestions, isLoading, error, clear };
}
