import type {
  AutocompleteSuggestion,
  GeocodeRequest,
  GeocodeResponse,
  ParcelResponse,
} from "../types";
import { BASE_URL, apiFetch, handleResponse } from "./client";

export async function geocodeAddress(
  request: GeocodeRequest,
): Promise<GeocodeResponse> {
  const response = await apiFetch(`${BASE_URL}/geocode`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  return handleResponse<GeocodeResponse>(response);
}

export async function getParcel(
  parcelId: string,
  signal?: AbortSignal,
): Promise<ParcelResponse> {
  const response = await apiFetch(`${BASE_URL}/parcels/${parcelId}`, {
    signal,
  });
  return handleResponse<ParcelResponse>(response);
}

/**
 * Rejects on any failure, including our own 429. Returning [] here made an
 * outage and "no address matches" the same empty dropdown (N4, L8).
 */
export async function fetchAutocompleteSuggestions(
  query: string,
): Promise<AutocompleteSuggestion[]> {
  const response = await apiFetch(
    `${BASE_URL}/geocode/autocomplete?q=${encodeURIComponent(query)}`,
  );
  return handleResponse<AutocompleteSuggestion[]>(response);
}
