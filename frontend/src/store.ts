/**
 * Zustand store for UI-interaction state only.
 *
 * Server data (parcel, timeline, snapshots, demographics, events) lives in
 * React Query — see src/hooks/queries.ts. This store tracks what the user
 * has *selected* in the UI: the focused imagery snapshot, focused event,
 * year, and compare-mode state.
 */
import { create } from "zustand";
import type { AppState, ImagerySnapshot } from "./types";

export const useAppStore = create<AppState>((set) => ({
  selectedSnapshot: null,
  selectedEvent: null,
  selectedYear: null,
  compareMode: false,
  compareSnapshots: [null, null],

  setSelectedSnapshot: (selectedSnapshot: ImagerySnapshot | null) =>
    set({
      selectedSnapshot,
      selectedYear: selectedSnapshot
        ? parseInt(selectedSnapshot.capture_date.slice(0, 4), 10)
        : null,
    }),

  setSelectedEvent: (selectedEvent) => set({ selectedEvent }),

  setCompareMode: (compareMode: boolean) =>
    set((state) => ({
      compareMode,
      selectedSnapshot: compareMode ? null : state.selectedSnapshot,
      selectedEvent: compareMode ? null : state.selectedEvent,
      compareSnapshots: compareMode ? state.compareSnapshots : [null, null],
    })),

  setCompareSnapshot: (index: 0 | 1, snapshot: ImagerySnapshot | null) =>
    set((state) => {
      const updated: [ImagerySnapshot | null, ImagerySnapshot | null] = [
        ...state.compareSnapshots,
      ];
      updated[index] = snapshot;
      return { compareSnapshots: updated };
    }),

  // What is selected is a copy of a row, and the list it came from is
  // refetched under it. After a refetch each held snapshot becomes the fresh
  // row with the same id, so the map draws the scene the card names; a row
  // that is gone is let go (TM-1).
  syncSnapshots: (rows: ImagerySnapshot[]) =>
    set((state) => {
      const fresh = (held: ImagerySnapshot | null) =>
        held ? (rows.find((row) => row.id === held.id) ?? null) : null;
      const selectedSnapshot = fresh(state.selectedSnapshot);
      const left = fresh(state.compareSnapshots[0]);
      const right = fresh(state.compareSnapshots[1]);
      if (
        selectedSnapshot === state.selectedSnapshot &&
        left === state.compareSnapshots[0] &&
        right === state.compareSnapshots[1]
      ) {
        return state;
      }
      return {
        selectedSnapshot,
        selectedYear:
          selectedSnapshot === state.selectedSnapshot
            ? state.selectedYear
            : selectedSnapshot
              ? parseInt(selectedSnapshot.capture_date.slice(0, 4), 10)
              : null,
        compareSnapshots: [left, right],
      };
    }),

  reset: () =>
    set({
      selectedSnapshot: null,
      selectedEvent: null,
      selectedYear: null,
      compareMode: false,
      compareSnapshots: [null, null],
    }),
}));
