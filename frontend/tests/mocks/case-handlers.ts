import { http, HttpResponse } from "msw/http";
import type { components } from "@/lib/api-types";
import { lengthOf } from "@/lib/text";
import type { CaseEvent, CaseList, CaseStatus, CaseSummary, FieldError } from "@/lib/types";
import { caseDetail, db, holderOf, paymentDetail, refundOf } from "./db";
import { fail, invalid, refuseChange, refuseSignedOut } from "./replies";
import { refOf, type StoredCase } from "./seed";

type CaseBody = Partial<components["schemas"]["CaseCreate"]>;

// Sorting by status follows the order of the work, not the alphabet.
const stages: CaseStatus[] = [
  "NEW",
  "INVESTIGATING",
  "AWAITING_APPROVAL",
  "APPROVED",
  "REFUNDED",
  "REJECTED",
  "CLOSED",
];

const sortKeys: Record<string, (item: StoredCase) => string> = {
  // Every mock refund is due on the same day, so only having a payment matters.
  deadline: (item) => (item.paymentId ? "0" : "1"),
  created_at: (item) => item.created_at,
  reference: (item) => item.reference,
  customer_name: (item) => item.customer_name.toLowerCase(),
  status: (item) => String(stages.indexOf(item.status)),
};

const label = (status: CaseStatus) => status.replaceAll("_", " ").toLowerCase();

const isUuid = (text: string) => /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(text);

function findOr404(id: string) {
  if (!isUuid(id)) return invalid([{ field: "case_id", message: "This ID is not valid." }]);
  return (
    db.cases.find((item) => item.id === id) ?? fail("CASE_NOT_FOUND", "That case was not found.")
  );
}

function summary({ paymentId, ...item }: StoredCase): CaseSummary {
  const payment = paymentId ? paymentDetail(paymentId) : null;
  return {
    id: item.id,
    reference: item.reference,
    customer_name: item.customer_name,
    status: item.status,
    assignee: item.assignee,
    reported_payment_reference: item.reported_payment_reference,
    created_at: item.created_at,
    payment: payment
      ? {
          id: payment.id,
          reference: payment.reference,
          amount_paise: payment.amount_paise,
          payment_type: payment.payment_type,
        }
      : null,
    refund: payment && refundOf(payment),
  };
}

/** Changes a case and records it, as the server does in one transaction. */
function record(item: StoredCase, detail: Pick<CaseEvent, "kind" | "details">) {
  if (!db.user) throw new Error("A change needs a signed-in user.");
  const occurred_at = new Date().toISOString();
  item.updated_at = occurred_at;
  (db.events[item.id] ??= []).push({
    id: crypto.randomUUID(),
    actor: refOf(db.user),
    occurred_at,
    request_id: crypto.randomUUID(),
    ...detail,
  } as CaseEvent);
}

function alreadyLinked(reference: string) {
  return fail("PAYMENT_ALREADY_LINKED", `That payment is already linked to case ${reference}.`);
}

function checkBody(body: CaseBody): FieldError[] {
  const problems: FieldError[] = [];
  const check = (field: "customer_name" | "complaint", min: number, max: number) => {
    const length = lengthOf((body[field] ?? "").trim());
    if (length < min) problems.push({ field, message: `Enter at least ${min} characters.` });
    if (length > max) problems.push({ field, message: `Enter no more than ${max} characters.` });
  };
  check("customer_name", 2, 120);
  check("complaint", 10, 4000);
  const reference = body.payment_reference?.trim();
  if (reference && !/^[0-9]{12}$/.test(reference)) {
    problems.push({ field: "payment_reference", message: "Enter the 12-digit payment reference." });
  }
  return problems;
}

export const caseHandlers = [
  http.get("/api/v1/cases", ({ request }) => {
    const refusal = refuseSignedOut();
    if (refusal) return refusal;
    const query = new URL(request.url).searchParams;
    const page = Number(query.get("page") ?? 1);
    const page_size = Number(query.get("page_size") ?? 25);
    const q = (query.get("q") ?? "").trim().toLowerCase();
    const wanted = query.getAll("status");
    const key = sortKeys[query.get("sort") ?? "created_at"];
    if (!key) return invalid([{ field: "sort", message: "This value is not valid." }]);
    const direction = query.get("order") === "asc" ? 1 : -1;

    const group = query.get("group");
    const groupOf = (item: StoredCase) => (item.paymentId ? "ON_TIME" : "NO_PAYMENT");

    const found = db.cases
      .filter(
        (item) =>
          (wanted.length === 0 || wanted.includes(item.status)) &&
          [item.reference, item.customer_name, item.reported_payment_reference ?? ""].some((text) =>
            text.toLowerCase().includes(q),
          ),
      )
      .sort((a, b) => direction * (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0));
    const matches = found.filter((item) => !group || groupOf(item) === group);
    const count = (name: string) => found.filter((item) => groupOf(item) === name).length;
    const body: CaseList = {
      items: matches.slice((page - 1) * page_size, page * page_size).map(summary),
      page,
      page_size,
      total: matches.length,
      groups: {
        all: found.length,
        late: count("LATE"),
        on_time: count("ON_TIME"),
        no_payment: count("NO_PAYMENT"),
        returned: count("RETURNED"),
      },
    };
    return HttpResponse.json(body);
  }),

  http.post<never, CaseBody>("/api/v1/cases", async ({ request }) => {
    const refusal = refuseChange(request);
    if (refusal ?? !db.user) return refusal ?? undefined;
    const body = await request.json();
    const problems = checkBody(body);
    if (problems.length > 0) return invalid(problems);

    const reported = body.payment_reference?.trim() || null;
    const payment = db.payments.find(({ reference }) => reference === reported);
    const holder = payment && holderOf(payment.id);
    if (holder) return alreadyLinked(holder.reference);

    const now = new Date().toISOString();
    const item: StoredCase = {
      id: crypto.randomUUID(),
      reference: `RF-${String(101 + db.cases.length).padStart(6, "0")}`,
      customer_name: (body.customer_name ?? "").trim(),
      complaint: (body.complaint ?? "").trim(),
      status: "NEW",
      assignee: null,
      reported_payment_reference: reported,
      created_at: now,
      updated_at: now,
      created_by: refOf(db.user),
      paymentId: payment?.id ?? null,
    };
    db.cases.push(item);
    record(item, { kind: "CASE_CREATED", details: { reported_payment_reference: reported } });
    if (payment) {
      record(item, {
        kind: "PAYMENT_LINKED",
        details: { payment_reference: payment.reference, previous_payment_reference: null },
      });
    }
    return HttpResponse.json(caseDetail(item), { status: 201 });
  }),

  http.get<{ id: string }>("/api/v1/cases/:id", ({ params }) => {
    const refusal = refuseSignedOut();
    if (refusal) return refusal;
    const item = findOr404(params.id);
    return item instanceof Response ? item : HttpResponse.json(caseDetail(item));
  }),

  http.get<{ id: string }>("/api/v1/cases/:id/events", ({ params }) => {
    const refusal = refuseSignedOut();
    if (refusal) return refusal;
    const item = findOr404(params.id);
    if (item instanceof Response) return item;
    return HttpResponse.json({ items: db.events[item.id] ?? [] });
  }),

  http.post<{ id: string }>("/api/v1/cases/:id/start", ({ request, params }) => {
    const refusal = refuseChange(request);
    if (refusal ?? !db.user) return refusal ?? undefined;
    const item = findOr404(params.id);
    if (item instanceof Response) return item;
    if (item.status !== "NEW") {
      return fail("INVALID_TRANSITION", `This case is already marked ${label(item.status)}.`);
    }
    item.status = "INVESTIGATING";
    item.assignee = refOf(db.user);
    record(item, { kind: "INVESTIGATION_STARTED", details: {} });
    return HttpResponse.json(caseDetail(item));
  }),

  http.post<{ id: string }, components["schemas"]["LinkPayment"]>(
    "/api/v1/cases/:id/payment",
    async ({ request, params }) => {
      const refusal = refuseChange(request);
      if (refusal) return refusal;
      const { payment_id } = await request.json();
      const item = findOr404(params.id);
      if (item instanceof Response) return item;
      if (item.status !== "NEW" && item.status !== "INVESTIGATING") {
        const reason = `This case is marked ${label(item.status)}, so its payment cannot be changed.`;
        return fail("INVALID_TRANSITION", reason);
      }
      const payment = db.payments.find(({ id }) => id === payment_id);
      if (!payment) return fail("PAYMENT_NOT_FOUND", "That payment was not found.");
      if (item.paymentId === payment.id) return HttpResponse.json(caseDetail(item));
      const holder = holderOf(payment.id);
      if (holder) return alreadyLinked(holder.reference);
      const previous = db.payments.find(({ id }) => id === item.paymentId);
      item.paymentId = payment.id;
      record(item, {
        kind: "PAYMENT_LINKED",
        details: {
          payment_reference: payment.reference,
          previous_payment_reference: previous?.reference ?? null,
        },
      });
      return HttpResponse.json(caseDetail(item));
    },
  ),
];
