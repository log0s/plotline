/**
 * REAL captured API payload — do not hand-edit.
 *
 * Source endpoint: POST /api/v1/parcels/{id}/timeline
 * Status:          202
 * Parcel:          70a496c7-3480-4752-b3ad-e0bdc59d8736 (8340 Northfield Blvd, Denver CO 80238)
 * Captured:        2026-12-26 from the local dev stack (docker compose)
 * Backend git SHA: 715a5d9e59082d07dc53dbaa75fe053a245733d6
 *
 * What a page opened from a link is told to follow. The id is the parcel's
 * finished full run, the same one geocode-stapleton names, captured in the
 * same minute. `refresh_request_id` is null: nothing was in flight above it.
 */
export const triggerStapleton = {
  timeline_request_id: "03c5240d-6ac8-40bb-bc6e-07b377205ca0",
  refresh_request_id: null,
} as const;
