import { http, HttpResponse } from "msw/http";
import type { components } from "@/lib/api-types";
import { db, holderOf, paymentDetail } from "./db";
import { fail, invalid, refuseSignedOut } from "./replies";
import { indiaDate } from "./seed";

export const paymentHandlers = [
  http.get("/api/v1/payments", ({ request }) => {
    const refusal = refuseSignedOut();
    if (refusal) return refusal;
    const query = new URL(request.url).searchParams;
    const reference = query.get("reference");
    const amount = query.get("amount_paise");
    const date = query.get("date");
    if (!reference && !amount && !date) {
      return invalid([], "Enter a payment reference, an amount or a date.");
    }
    const page = Number(query.get("page") ?? 1);
    const page_size = Number(query.get("page_size") ?? 25);
    const matches = db.payments.filter(
      (payment) =>
        (!reference || payment.reference === reference) &&
        (!amount || payment.amount_paise === Number(amount)) &&
        (!date || indiaDate(Date.parse(payment.paid_at)) === date),
    );
    const body: components["schemas"]["PaymentList"] = {
      items: matches.slice((page - 1) * page_size, page * page_size).map((payment) => ({
        id: payment.id,
        reference: payment.reference,
        amount_paise: payment.amount_paise,
        payment_type: payment.payment_type,
        payer_name: payment.payer_name,
        payer_upi_id_masked: payment.payer_upi_id_masked,
        payee_name: payment.payee_name,
        payee_upi_id_masked: payment.payee_upi_id_masked,
        paid_at: payment.paid_at,
        linked_case: holderOf(payment.id),
      })),
      page,
      page_size,
      total: matches.length,
    };
    return HttpResponse.json(body);
  }),

  http.get<{ id: string }>("/api/v1/payments/:id", ({ params }) => {
    const refusal = refuseSignedOut();
    if (refusal) return refusal;
    const payment = paymentDetail(params.id);
    return payment
      ? HttpResponse.json(payment)
      : fail("PAYMENT_NOT_FOUND", "That payment was not found.");
  }),
];
