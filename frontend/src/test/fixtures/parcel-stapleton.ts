/**
 * REAL captured API payload — do not hand-edit.
 *
 * Source endpoint: GET /api/v1/parcels/{id}
 * Parcel:          70a496c7-3480-4752-b3ad-e0bdc59d8736 (8340 Northfield Blvd, Denver CO 80238)
 * Captured:        2026-12-26 from the local dev stack (docker compose)
 * Backend git SHA: 715a5d9e59082d07dc53dbaa75fe053a245733d6
 *
 * What the Explore page loads when it is opened from a link.
 */
export const parcelStapleton = {
  id: "70a496c7-3480-4752-b3ad-e0bdc59d8736",
  address: "8340 Northfield Blvd, Denver, CO 80238",
  normalized_address: "8340 NORTHFIELD BLVD, DENVER, CO, 80238",
  latitude: 39.78518536945,
  longitude: -104.891391524528,
  census_tract_id: "08031004111",
  county: "Denver",
  state_fips: "08",
  created_at: "2026-03-26T22:29:42.052805Z",
} as const;
