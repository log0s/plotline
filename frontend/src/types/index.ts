/**
 * Shared TypeScript types for the Plotline frontend.
 * These mirror the Pydantic schemas on the backend.
 */

// ── API Request / Response types ──────────────────────────────────────────────

export interface GeocodeRequest {
  address: string;
  lat?: number;
  lon?: number;
}

export interface AutocompleteSuggestion {
  display_name: string;
  lat: number;
  lon: number;
  place_type: string;
  city: string;
  state: string;
}

export interface GeocodeResponse {
  parcel_id: string;
  address: string;
  normalized_address: string | null;
  latitude: number;
  longitude: number;
  census_tract: string | null;
  is_new: boolean;
  timeline_request_id: string | null;
  refresh_request_id?: RefreshRequestId;
}

/**
 * The run in flight above the finished run the page follows: a backfill or a
 * requeue. The page polls it and loads its data again when it ends.
 *
 * Optional, not just nullable: the page and the API deploy at different
 * times, and an API from before the field sends no such key at all.
 */
export type RefreshRequestId = string | null;

export interface TriggerTimelineResponse {
  timeline_request_id: string;
  refresh_request_id?: RefreshRequestId;
}

export interface ParcelResponse {
  id: string;
  address: string;
  normalized_address: string | null;
  latitude: number;
  longitude: number;
  census_tract_id: string | null;
  county: string | null;
  state_fips: string | null;
  created_at: string;
}

// ── Imagery / Timeline types ───────────────────────────────────────────────────

export type ImagerySource = "naip" | "landsat" | "sentinel2" | "usgs_topo";

export interface ImagerySnapshot {
  id: string;
  source: ImagerySource;
  capture_date: string; // ISO date string "YYYY-MM-DD"
  cog_url: string;
  // One entry per stored mosaic tile, in stored order: entry N-1 is the tile
  // `?cog=N` renders. Null where a tile could not be signed. Never filter the
  // list before numbering it.
  additional_cog_urls: (string | null)[] | null;
  bbox: [number, number, number, number] | null; // [w, s, e, n]
  thumbnail_url: string | null;
  resolution_m: number | null;
  cloud_cover_pct: number | null;
  stac_item_id: string;
  stac_collection: string;
  // Names the picture behind `id`. A re-run can replace a row's scene and
  // keep its id, so this is what says the row changed.
  scene_key: string | null;
}

/** Whether the source's provider was the authority for this address at all.
 *
 * Property-only; null on every other source and on any task recorded before
 * migration 0014. "not_covered" (the address is inside a municipality the
 * county adapter doesn't serve) and "no_adapter" (the county has no adapter)
 * are both "we did not ask" — never zero records, never an error. */
export type TaskCoverage = "covered" | "not_covered" | "no_adapter";

export interface TimelineRequestTask {
  source: string;
  // "partial" is terminal and serving at this level too: some of the source's
  // queries failed and some did not, so the data shown is real but thin.
  status:
    | "queued"
    | "processing"
    | "complete"
    | "partial"
    | "failed"
    | "skipped";
  // null when the task ran no queries — there is no count to report, and 0
  // would read as an answer.
  items_found: number | null;
  // Optional, not just nullable: payloads captured before migration 0014
  // (types.contract.test.ts pins real ones) have no such key at all.
  coverage?: TaskCoverage | null;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
}

export interface TimelineRequest {
  id: string;
  parcel_id: string | null;
  // "partial" is terminal and serving: every source finished, at least one
  // failed and at least one did not. Not an error state — the timeline
  // renders, with a gap where the failed source would have been. Treat it
  // wherever "complete" is treated, never wherever "failed" is.
  status: "queued" | "processing" | "complete" | "partial" | "failed";
  tasks: TimelineRequestTask[];
  created_at: string;
  completed_at: string | null;
  error_message: string | null;
  // For a failed run, what a new visit will do (STATUS.md RT-3). Optional:
  // an API older than the fields does not send them, and that API starts a
  // new run at every visit.
  retry_at?: string | null;
  retries_exhausted?: boolean | null;
}

export interface ImageryListResponse {
  parcel_id: string;
  snapshots: ImagerySnapshot[];
  // Rows the parcel serves that are missing from `snapshots` because they
  // could not be prepared for this answer. 0 when nothing was left out.
  withheld: number;
}

// ── Demographics / Census types ───────────────────────────────────────────────

export interface CensusSnapshot {
  year: number;
  dataset: "decennial" | "acs5";
  tract_fips: string;
  // The area this row describes. Two rows describe the same area exactly
  // when this matches; `tract_fips` can differ where the area did not.
  geography: string;
  total_population: number | null;
  median_household_income: number | null;
  median_home_value: number | null;
  median_year_built: number | null;
  total_housing_units: number | null;
  occupied_housing_units: number | null;
  owner_occupied_units: number | null;
  renter_occupied_units: number | null;
  vacancy_rate: number | null;
  median_age: number | null;
  median_gross_rent: number | null;
}

export interface DemographicsResponse {
  parcel_id: string;
  tract_fips: string | null;
  snapshots: CensusSnapshot[];
  subtitles: string[];
  notes: string;
}

// ── Property Events types ─────────────────────────────────────────────────

export type PropertyEventType =
  | "sale"
  | "permit_building"
  | "permit_demolition"
  | "permit_electrical"
  | "permit_mechanical"
  | "permit_plumbing"
  | "permit_other"
  | "zoning_change"
  | "assessment";

export interface PropertyEvent {
  id: string;
  event_type: PropertyEventType;
  event_date: string | null; // ISO date string "YYYY-MM-DD"
  description: string | null;
  sale_price: number | null;
  permit_type: string | null;
  permit_description: string | null;
  permit_valuation: number | null;
  source: string;
}

export interface PricePoint {
  date: string;
  price: number;
  /** What was sold. Two points are one unit's history only when these are
   * equal and not null. */
  unit: string | null;
}

export interface EventsSummary {
  total_events: number;
  total_sales: number;
  total_permits: number;
  price_history: PricePoint[];
  appreciation: string | null;
}

export interface PropertyEventsResponse {
  parcel_id: string;
  county: string | null;
  supported: boolean;
  supported_counties: string[];
  events: PropertyEvent[];
  summary: EventsSummary;
}

// ── Featured Locations ────────────────────────────────────────────────────────

export interface FeaturedLocation {
  id: string;
  parcel_id: string;
  name: string;
  subtitle: string;
  slug: string;
  key_stat: string | null;
  description: string | null;
  latitude: number;
  longitude: number;
  earliest_snapshot_id: string | null;
  latest_snapshot_id: string | null;
  preview_image_url: string | null;
}

// ── Application state (UI only — server data lives in React Query) ───────────

export interface AppState {
  selectedSnapshot: ImagerySnapshot | null;
  selectedEvent: PropertyEvent | null;
  selectedYear: number | null;
  compareMode: boolean;
  compareSnapshots: [ImagerySnapshot | null, ImagerySnapshot | null];

  setSelectedSnapshot: (snapshot: ImagerySnapshot | null) => void;
  setSelectedEvent: (event: PropertyEvent | null) => void;
  setCompareMode: (mode: boolean) => void;
  setCompareSnapshot: (index: 0 | 1, snapshot: ImagerySnapshot | null) => void;
  syncSnapshots: (rows: ImagerySnapshot[]) => void;
  reset: () => void;
}
