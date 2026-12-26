/**
 * REAL captured API payload — do not hand-edit.
 *
 * Source endpoint: POST /api/v1/geocode
 * Parcel:          70a496c7-3480-4752-b3ad-e0bdc59d8736 (8340 Northfield Blvd, Denver CO 80238)
 * Captured:        2026-12-26 from the local dev stack (docker compose)
 * Backend git SHA: 715a5d9e59082d07dc53dbaa75fe053a245733d6
 *
 * The parcel prop ParcelInfo receives on the Explore page.
 *
 * Captured again for `refresh_request_id` (STATUS.md RT-1). It is null: the
 * parcel's full run was complete and nothing was in flight above it.
 */
export const geocodeStapleton = {
  parcel_id: "70a496c7-3480-4752-b3ad-e0bdc59d8736",
  address: "8340 Northfield Blvd, Denver, CO 80238",
  normalized_address: "8340 NORTHFIELD BLVD, DENVER, CO, 80238",
  latitude: 39.78518536945,
  longitude: -104.891391524528,
  census_tract: "08031004111",
  is_new: false,
  timeline_request_id: "03c5240d-6ac8-40bb-bc6e-07b377205ca0",
  refresh_request_id: null,
} as const;
