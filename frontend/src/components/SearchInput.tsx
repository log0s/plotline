import { AnimatePresence, motion } from "framer-motion";
import { useRef, useState } from "react";
import { useAddressAutocomplete } from "../hooks/useAddressAutocomplete";

interface SearchInputProps {
  onSearch: (
    address: string,
    coords?: { lat: number; lon: number },
  ) => void | Promise<unknown>;
  isLoading: boolean;
  error: string | null;
  onClearError: () => void;
}

export function SearchInput({
  onSearch,
  isLoading,
  error,
  onClearError,
}: SearchInputProps) {
  const {
    setQuery,
    suggestions,
    error: suggestionsError,
    clear,
  } = useAddressAutocomplete();
  const [value, setValue] = useState("");
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [highlightIndex, setHighlightIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);

  const typedTrimmed = value.trim();
  const showExactSearch =
    /^\d+\s/.test(typedTrimmed) &&
    typedTrimmed.length >= 5 &&
    suggestions.length > 0;
  const exactOffset = showExactSearch ? 1 : 0;
  const totalItems = exactOffset + suggestions.length;

  /**
   * Clear the box only once the geocode has settled. Clearing first wipes the
   * typed address out from under a rejection, leaving "check the spelling"
   * pointing at an empty input (L8).
   *
   * The rejection handler is empty on purpose. The error is already surfaced
   * to the user through the `error` prop (ParcelInfo passes the mutation's
   * error), and this catch is the ONLY thing between mutateAsync's rejection
   * and an unhandled promise rejection: useGeocodeMutation defines no onError,
   * and `throwOnError` is set nowhere in the app or the test QueryClient.
   */
  const clearOnSettle = (result: void | Promise<unknown>) => {
    void Promise.resolve(result).then(
      () => setValue(""),
      () => {},
    );
  };

  const handleSelect = (displayName: string, lat: number, lon: number) => {
    setShowSuggestions(false);
    clear();
    // The suggestion's own address, never the typed text: a typed fragment
    // that begins with a number was geocoded as written, to another place
    // (NV-23, SP-1). SearchBar does the same.
    clearOnSettle(onSearch(displayName, { lat, lon }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (showExactSearch && highlightIndex === 0) {
      clear();
      setShowSuggestions(false);
      clearOnSettle(onSearch(typedTrimmed));
      return;
    }
    const si = highlightIndex - exactOffset;
    if (si >= 0 && si < suggestions.length) {
      const s = suggestions[si];
      handleSelect(s.display_name, s.lat, s.lon);
      return;
    }
    if (typedTrimmed.length >= 5) {
      clear();
      setShowSuggestions(false);
      clearOnSettle(onSearch(typedTrimmed));
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!showSuggestions || totalItems === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setHighlightIndex((i) => Math.min(i + 1, totalItems - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setHighlightIndex((i) => Math.max(i - 1, 0));
    } else if (e.key === "Escape") {
      setShowSuggestions(false);
    }
  };

  return (
    <div>
      <form onSubmit={handleSubmit} className="relative flex gap-2">
        <div className="relative flex-1">
          <input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(e) => {
              setValue(e.target.value);
              setQuery(e.target.value);
              setShowSuggestions(true);
              setHighlightIndex(-1);
              if (error) onClearError();
            }}
            onFocus={() => suggestions.length > 0 && setShowSuggestions(true)}
            onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
            onKeyDown={handleKeyDown}
            placeholder="Search another address..."
            disabled={isLoading}
            className={`
            w-full px-3 py-2 rounded-xl bg-navy-800 border
            text-sm text-white placeholder-slate-500
            focus:outline-none focus:border-amber-500/60
            disabled:opacity-50
            ${error ? "border-red-500/60" : "border-navy-600"}
          `}
          />
          {showSuggestions && suggestions.length > 0 && (
            <div className="absolute left-0 right-0 bottom-full mb-1 z-50 bg-navy-800 border border-navy-600 rounded-xl shadow-2xl shadow-black/40 overflow-hidden">
              {showExactSearch && (
                <button
                  type="button"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    clear();
                    setShowSuggestions(false);
                    clearOnSettle(onSearch(typedTrimmed));
                  }}
                  onMouseEnter={() => setHighlightIndex(0)}
                  className={`
                    w-full text-left px-3 py-2 flex items-center gap-2
                    transition-colors duration-75
                    ${highlightIndex === 0 ? "bg-navy-700" : "hover:bg-navy-700/50"}
                  `}
                >
                  <svg
                    className="w-3.5 h-3.5 text-amber-400 mt-0.5 shrink-0"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                    strokeWidth={2}
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z"
                    />
                  </svg>
                  <span className="text-xs text-amber-400 truncate">
                    Search for &ldquo;{typedTrimmed}&rdquo;
                  </span>
                </button>
              )}
              {suggestions.map((s, i) => {
                const parts = s.display_name.split(", ");
                const primary = parts[0];
                const secondary = parts.slice(1).join(", ");
                const itemIndex = i + exactOffset;
                return (
                  <button
                    key={`${s.lat}-${s.lon}-${i}`}
                    type="button"
                    onMouseDown={(e) => {
                      e.preventDefault();
                      handleSelect(s.display_name, s.lat, s.lon);
                    }}
                    onMouseEnter={() => setHighlightIndex(itemIndex)}
                    className={`
                    w-full text-left px-3 py-2 flex items-start gap-2
                    transition-colors duration-75
                    ${itemIndex === highlightIndex ? "bg-navy-700" : "hover:bg-navy-700/50"}
                    ${i > 0 || exactOffset ? "border-t border-navy-700/40" : ""}
                  `}
                  >
                    <svg
                      className="w-3.5 h-3.5 text-slate-500 mt-0.5 shrink-0"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                      strokeWidth={2}
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        d="M17.657 16.657L13.414 20.9a2 2 0 01-2.828 0l-4.243-4.243a8 8 0 1111.314 0z"
                      />
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
                      />
                    </svg>
                    <div className="min-w-0">
                      <span className="text-xs text-white block truncate">
                        {primary}
                      </span>
                      {secondary && (
                        <span className="text-[11px] text-slate-400 block truncate">
                          {secondary}
                        </span>
                      )}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
        <button
          type="submit"
          disabled={isLoading}
          className="px-3 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-navy-950 text-sm font-medium disabled:opacity-50 transition-colors shrink-0"
        >
          {isLoading ? "..." : "Go"}
        </button>
      </form>
      {/* Autocomplete is down. Search still works, so this is a note and not
          an error (SP-1). It never sits beside a geocode error: a search
          clears it, and typing clears the geocode error. */}
      {suggestionsError && (
        <p role="status" className="mt-2 text-xs text-slate-400">
          {suggestionsError}
        </p>
      )}
      <AnimatePresence>
        {error && (
          <motion.p
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            className="mt-2 text-xs text-red-400"
          >
            {error}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}
