import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from "@tanstack/react-query";
import { api, send } from "@/lib/api";
import { hasCode } from "@/lib/errors";
import type { CaseDetail } from "@/lib/types";
import type { ListParams } from "./list-params";

export const PAGE_SIZE = 25;

export function useCases(params: ListParams) {
  return useQuery({
    queryKey: ["cases", "list", params],
    placeholderData: keepPreviousData,
    queryFn: ({ signal }) => {
      const { q, group, ...rest } = params;
      const query = { ...rest, page_size: PAGE_SIZE, ...(q && { q }), ...(group && { group }) };
      return send(api.GET("/api/v1/cases", { params: { query }, signal }));
    },
  });
}

const detailKey = (id: string) => ["cases", "detail", id];
const eventsKey = (id: string) => ["cases", "events", id];

export function useCase(id: string) {
  return useQuery({
    queryKey: detailKey(id),
    queryFn: ({ signal }) =>
      send(api.GET("/api/v1/cases/{case_id}", { params: { path: { case_id: id } }, signal })),
  });
}

export function useCaseEvents(id: string) {
  return useQuery({
    queryKey: eventsKey(id),
    queryFn: ({ signal }) =>
      send(
        api.GET("/api/v1/cases/{case_id}/events", { params: { path: { case_id: id } }, signal }),
      ),
  });
}

/** Shows the returned case at once, then refreshes whatever else the change touched. */
function storeCase(client: QueryClient, changed: CaseDetail) {
  client.setQueryData(detailKey(changed.id), changed);
  void client.invalidateQueries({ queryKey: eventsKey(changed.id) });
  void client.invalidateQueries({ queryKey: ["cases", "list"] });
  void client.invalidateQueries({ queryKey: ["payments"] });
}

export function useCreateCase() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      customer_name: string;
      complaint: string;
      payment_reference: string | null;
    }) => send(api.POST("/api/v1/cases", { body })),
    onSuccess: (created) => {
      storeCase(client, created);
    },
  });
}

export function useStartCase(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      send(api.POST("/api/v1/cases/{case_id}/start", { params: { path: { case_id: id } } })),
    onSuccess: (changed) => {
      storeCase(client, changed);
    },
    onError: (error) => {
      // Someone else got there first, so show what the case looks like now.
      if (hasCode(error, "INVALID_TRANSITION")) {
        void client.invalidateQueries({ queryKey: ["cases"] });
      }
    },
  });
}

export function useLinkPayment(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (paymentId: string) =>
      send(
        api.POST("/api/v1/cases/{case_id}/payment", {
          params: { path: { case_id: id } },
          body: { payment_id: paymentId },
        }),
      ),
    onSuccess: (changed) => {
      storeCase(client, changed);
    },
    onError: (error) => {
      if (hasCode(error, "PAYMENT_ALREADY_LINKED", "INVALID_TRANSITION", "PAYMENT_NOT_FOUND")) {
        void client.invalidateQueries({ queryKey: ["cases"] });
        void client.invalidateQueries({ queryKey: ["payments"] });
      }
    },
  });
}
