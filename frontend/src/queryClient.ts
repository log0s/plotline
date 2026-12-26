import { QueryClient } from "@tanstack/react-query";

/** One place for the defaults, so the tests mount the page under the same
 * freshness and retry rules the app runs with. */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 5 * 60 * 1000, // 5 min
        retry: 1,
      },
    },
  });
}
