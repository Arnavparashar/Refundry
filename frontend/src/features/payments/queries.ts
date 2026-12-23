import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, send } from "@/lib/api";
import type { PaymentCriteria } from "./search-form";

export function usePaymentSearch(criteria: PaymentCriteria | null, page: number) {
  return useQuery({
    queryKey: ["payments", "search", criteria, page],
    enabled: criteria !== null,
    placeholderData: keepPreviousData,
    queryFn: ({ signal }) =>
      send(api.GET("/api/v1/payments", { params: { query: { ...criteria, page } }, signal })),
  });
}
