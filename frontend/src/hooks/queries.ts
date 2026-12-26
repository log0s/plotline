/**
 * React Query hooks for all server data.
 *
 * Keys:
 *   ["parcel", parcelId]          → GeocodeResponse-shaped parcel metadata
 *   ["timelineRequest", requestId] → TimelineRequest (polled while in progress)
 *   ["imagery", parcelId]         → ImageryListResponse (rows, and how many
 *                                   were left out)
 *   ["demographics", parcelId]    → DemographicsResponse
 *   ["propertyEvents", parcelId]  → PropertyEventsResponse
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { NavigateFunction } from "react-router-dom";
import { autoRetryDelay, shouldAutoRetry } from "../api/client";
import { getDemographics } from "../api/demographics";
import { getPropertyEvents } from "../api/events";
import { geocodeAddress, getParcel } from "../api/geocode";
import {
  getImagery,
  getTimelineRequest,
  triggerTimeline,
} from "../api/imagery";
import type {
  DemographicsResponse,
  GeocodeResponse,
  ImageryListResponse,
  PropertyEventsResponse,
  TimelineRequest,
  TriggerTimelineResponse,
} from "../types";
import { isTimelineTerminal } from "../utils/timelineStatus";

const POLL_INTERVAL_MS = 2000;
// Slower cadence while the status endpoint itself is erroring — a transient
// network blip shouldn't permanently stop polling, but hammering a failing
// endpoint at 2s helps nobody.
const POLL_ERROR_INTERVAL_MS = 10_000;
// Stop polling entirely once the request is far past the backend's 35-minute
// hard time limit — at that point it will never reach a terminal status.
const POLL_GIVE_UP_MS = 45 * 60 * 1000;
// The run above the one a page follows is watched for its end and nothing
// else, so its poll may not outlive its use: this many failed reads, over
// the life of the poll, and it stops (RT-1).
const RUN_ABOVE_MAX_FAILED_READS = 5;

function pastGiveUp(run: TimelineRequest): boolean {
  return Date.now() - new Date(run.created_at).getTime() > POLL_GIVE_UP_MS;
}

function parcelResponseToGeocodeShape(data: {
  id: string;
  address: string;
  normalized_address: string | null;
  latitude: number;
  longitude: number;
  census_tract_id: string | null;
}): GeocodeResponse {
  return {
    parcel_id: data.id,
    address: data.address,
    normalized_address: data.normalized_address,
    latitude: data.latitude,
    longitude: data.longitude,
    census_tract: data.census_tract_id,
    is_new: false,
    timeline_request_id: null,
  };
}

export function useParcelQuery(parcelId: string | undefined) {
  return useQuery<GeocodeResponse>({
    queryKey: ["parcel", parcelId],
    enabled: !!parcelId,
    queryFn: async ({ signal }) => {
      const data = await getParcel(parcelId as string, signal);
      return parcelResponseToGeocodeShape(data);
    },
    retry: shouldAutoRetry,
    retryDelay: autoRetryDelay,
  });
}

export function useImageryQuery(
  parcelId: string | undefined,
  timelineActive = false,
) {
  return useQuery<ImageryListResponse>({
    queryKey: ["imagery", parcelId],
    enabled: !!parcelId,
    queryFn: ({ signal }) => getImagery(parcelId as string, { signal }),
    refetchInterval: (query) =>
      query.state.status === "error" ? false : timelineActive ? 3000 : false,
    retry: shouldAutoRetry,
    retryDelay: autoRetryDelay,
  });
}

export function useTimelineRequestQuery(requestId: string | null | undefined) {
  return useQuery<TimelineRequest>({
    queryKey: ["timelineRequest", requestId],
    enabled: !!requestId,
    queryFn: () => getTimelineRequest(requestId as string),
    refetchInterval: (query) => {
      const data = query.state.data;
      if (isTimelineTerminal(data?.status)) return false;
      if (data && pastGiveUp(data)) return false;
      if (query.state.status === "error") return POLL_ERROR_INTERVAL_MS;
      return POLL_INTERVAL_MS;
    },
    retry: 3,
    retryDelay: (n) => Math.min(6000, 2000 * 2 ** n),
  });
}

/**
 * The run in flight above the finished run a page follows (RT-1).
 *
 * Nothing on the page waits for it. It is polled so the page can ask for the
 * list and the records again when it ends, and the poll stops on every path:
 * the run ended, the run is older than any run can be, or its status could
 * not be read RUN_ABOVE_MAX_FAILED_READS times.
 */
export function useRunAboveQuery(requestId: string | null | undefined) {
  return useQuery<TimelineRequest>({
    queryKey: ["timelineRequest", requestId],
    enabled: !!requestId,
    queryFn: () => getTimelineRequest(requestId as string),
    refetchInterval: (query) => {
      const { data, errorUpdateCount, status } = query.state;
      if (isTimelineTerminal(data?.status)) return false;
      if (data && pastGiveUp(data)) return false;
      if (errorUpdateCount >= RUN_ABOVE_MAX_FAILED_READS) return false;
      return status === "error" ? POLL_ERROR_INTERVAL_MS : POLL_INTERVAL_MS;
    },
  });
}

export function useDemographicsQuery(
  parcelId: string | undefined,
  enabled: boolean,
) {
  return useQuery<DemographicsResponse>({
    queryKey: ["demographics", parcelId],
    enabled: enabled && !!parcelId,
    queryFn: () => getDemographics(parcelId as string),
  });
}

export function usePropertyEventsQuery(
  parcelId: string | undefined,
  enabled: boolean,
) {
  return useQuery<PropertyEventsResponse>({
    queryKey: ["propertyEvents", parcelId],
    enabled: enabled && !!parcelId,
    queryFn: () => getPropertyEvents(parcelId as string),
  });
}

interface GeocodeVars {
  address: string;
  lat?: number;
  lon?: number;
  navigate: NavigateFunction;
}

export function useGeocodeMutation() {
  const queryClient = useQueryClient();

  return useMutation<GeocodeResponse, Error, GeocodeVars>({
    mutationFn: ({ address, lat, lon }) =>
      geocodeAddress({ address, lat, lon }),
    onSuccess: (data, { navigate }) => {
      // Prime the parcel cache so ExplorePage doesn't refetch it immediately.
      queryClient.setQueryData<GeocodeResponse>(["parcel", data.parcel_id], {
        ...data,
        timeline_request_id: null,
      });
      void navigate(`/explore/${data.parcel_id}`, {
        state: {
          timelineRequestId: data.timeline_request_id,
          // Absent from an API older than the field.
          refreshRequestId: data.refresh_request_id ?? null,
        },
      });
    },
  });
}

export function useTriggerTimelineMutation() {
  return useMutation<TriggerTimelineResponse, Error, string>({
    mutationFn: (parcelId) => triggerTimeline(parcelId),
    retry: shouldAutoRetry,
    retryDelay: autoRetryDelay,
  });
}
