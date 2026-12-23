import { formatPaise } from "@/lib/money";
import { complaint, days, payment } from "./sample";

const late = days[2].refund.calculation;

interface Step {
  title: string;
  text: string;
  /** Where the money starts and ends, as a share of the way from the payer to the shop. */
  money: [from: number, to: number];
  seconds: number;
  isPlanned?: boolean;
}

/** One invented payment, from the shop counter to the refund. */
export const steps: Step[] = [
  {
    title: "Rohan pays the shop",
    text: `${formatPaise(payment.amount_paise)} leaves Rohan’s account on 21 December.`,
    money: [0, 1],
    seconds: 3.2,
  },
  {
    title: "The shop’s bank refuses it",
    text: "The credit fails. The money should turn back, but it stops halfway.",
    money: [1, 0.5],
    seconds: 3.6,
  },
  {
    title: "The deadline passes",
    text: "It must be back by 26 December. Every day after that adds ₹100.",
    money: [0.5, 0.5],
    seconds: 4.6,
  },
  {
    title: "Staff open a case",
    text: `Rohan complains: “${complaint}”`,
    money: [0.5, 0.5],
    seconds: 4.2,
  },
  {
    title: "They find the payment",
    text: "The record shows a debit, a failed credit and no reversal.",
    money: [0.5, 0.5],
    seconds: 3.4,
  },
  {
    title: "The rules work out what is owed",
    text: `${formatPaise(late.refund_paise)} back, plus ${formatPaise(late.compensation_paise)} for ${String(late.days_late)} late days.`,
    money: [0.5, 0.5],
    seconds: 4.2,
  },
  {
    title: "A second person approves it",
    text: "Then the money goes back to Rohan. This step is not built yet.",
    money: [0.5, 0],
    seconds: 4,
    isPlanned: true,
  },
];

export const lastStep = steps.length - 1;
/** The step that shows each part of the case for the first time. */
export const shownFrom = { days: 2, case: 3, payment: 4, amount: 5 };
