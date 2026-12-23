import type { CaseSort, CaseStatus, SortOrder } from "@/lib/types";
import { statusNames } from "./status";

export interface ListParams {
  q: string;
  status: CaseStatus[];
  sort: CaseSort;
  order: SortOrder;
  page: number;
}

export const defaultListParams: ListParams = {
  q: "",
  status: [],
  sort: "created_at",
  order: "desc",
  page: 1,
};

const sorts: Record<CaseSort, true> = {
  created_at: true,
  reference: true,
  customer_name: true,
  status: true,
};

function isStatus(value: string): value is CaseStatus {
  return Object.hasOwn(statusNames, value);
}

function isSort(value: string | null): value is CaseSort {
  return value !== null && Object.hasOwn(sorts, value);
}

/** Reads the address bar. Anything the API would refuse falls back to the default. */
export function readListParams(search: URLSearchParams): ListParams {
  const sort = search.get("sort");
  const order = search.get("order");
  const page = search.get("page") ?? "";
  return {
    q: (search.get("q") ?? "").trim().slice(0, 120),
    status: [...new Set(search.getAll("status").filter(isStatus))],
    sort: isSort(sort) ? sort : defaultListParams.sort,
    order: order === "asc" || order === "desc" ? order : defaultListParams.order,
    page: /^[1-9]\d{0,5}$/.test(page) ? Number(page) : 1,
  };
}

/** Writes the address bar. Defaults are left out to keep links short. */
export function writeListParams(params: ListParams): URLSearchParams {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  for (const status of params.status) search.append("status", status);
  if (params.sort !== defaultListParams.sort || params.order !== defaultListParams.order) {
    search.set("sort", params.sort);
    search.set("order", params.order);
  }
  if (params.page > 1) search.set("page", String(params.page));
  return search;
}

/** Any change other than turning the page goes back to page 1. */
export function changeListParams(params: ListParams, change: Partial<ListParams>): ListParams {
  return { ...params, page: 1, ...change };
}
