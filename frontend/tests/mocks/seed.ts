import type { CaseDetail, CaseEvent, PaymentDetail, PaymentEvent, SessionUser } from "@/lib/types";

/** Every person, shop, payment and complaint here is invented. */

export type StoredPayment = Omit<PaymentDetail, "linked_case">;
export type StoredCase = Omit<CaseDetail, "payment" | "refund"> & { paymentId: string | null };

export interface Data {
  cases: StoredCase[];
  payments: StoredPayment[];
  events: Record<string, CaseEvent[]>;
}

/** [days ago, India time]. */
type When = [number, string];

interface PaymentSeed {
  ref: string;
  rupees: number;
  payer: [string, string];
  payee: [string, string];
  type?: "PERSON";
  paid: When;
  credit?: When | "failed";
  reversal?: When | "failed";
}

interface CaseSeed {
  customer: string;
  complaint: string;
  opened: When | { minutesAgo: number };
  /** Defaults to the payment's own reference. */
  reported?: string | null;
  payment?: PaymentSeed;
  started?: "asha" | "neha";
}

const DAY = 86_400_000;

export const users = {
  asha: user(1, "asha", "Asha Nair", "STAFF"),
  vikram: user(2, "vikram", "Vikram Rao", "APPROVER"),
  neha: user(3, "neha", "Neha Joshi", "STAFF"),
} satisfies Record<string, SessionUser>;

function uuid(group: number, n: number): string {
  return `00000000-0000-4000-800${group}-${n.toString(16).padStart(12, "0")}`;
}

function user(
  n: number,
  username: string,
  display_name: string,
  role: SessionUser["role"],
): SessionUser {
  return { id: uuid(1, n), username, display_name, role };
}

export function refOf({ id, display_name }: SessionUser) {
  return { id, display_name };
}

export function indiaDate(ms: number): string {
  return new Date(ms).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

/** Builds the data around `now`, so ages and "on Monday" stay true whenever it is opened. */
export function seed(now: number): Data {
  const at = ([days, time]: When) =>
    new Date(Date.parse(`${indiaDate(now)}T${time}:00+05:30`) - days * DAY).toISOString();
  const data: Data = { cases: [], payments: [], events: {} };

  function addPayment(plan: PaymentSeed): StoredPayment {
    const n = data.payments.length + 1;
    const amount_paise = plan.rupees * 100;
    const events: PaymentEvent[] = [];
    const add = (kind: PaymentEvent["kind"], when: When | "failed" | undefined) => {
      if (!when) return;
      const failed = when === "failed";
      events.push({
        id: uuid(4, n * 10 + events.length),
        kind,
        outcome: failed ? "FAILED" : "SUCCEEDED",
        amount_paise,
        occurred_at: failed ? new Date(Date.parse(at(plan.paid)) + 40_000).toISOString() : at(when),
      });
    };
    add("DEBIT", plan.paid);
    add("CREDIT", plan.credit);
    add("REVERSAL", plan.reversal);
    const payment: StoredPayment = {
      id: uuid(2, n),
      reference: plan.ref,
      amount_paise,
      payment_type: plan.type ?? "MERCHANT",
      payer_name: plan.payer[0],
      payer_upi_id_masked: `${plan.payer[1]}***@simbank`,
      payee_name: plan.payee[0],
      payee_upi_id_masked: `${plan.payee[1]}***@simbank`,
      paid_at: at(plan.paid),
      events,
    };
    data.payments.push(payment);
    return payment;
  }

  function addCase(plan: CaseSeed) {
    const n = data.cases.length + 1;
    const id = uuid(3, n);
    const created_at = Array.isArray(plan.opened)
      ? at(plan.opened)
      : new Date(now - plan.opened.minutesAgo * 60_000).toISOString();
    const creator = refOf(n % 3 === 0 ? users.neha : users.asha);
    const payment = plan.payment && addPayment(plan.payment);
    const reported = plan.reported === undefined ? (payment?.reference ?? null) : plan.reported;
    const events: CaseEvent[] = [];
    const stamp = (minutes: number) => ({
      id: uuid(5, n * 10 + events.length),
      occurred_at: new Date(Date.parse(created_at) + minutes * 60_000).toISOString(),
      request_id: uuid(6, n * 10 + events.length),
    });
    events.push({
      ...stamp(0),
      actor: creator,
      kind: "CASE_CREATED",
      details: { reported_payment_reference: reported },
    });
    const starter = plan.started && refOf(users[plan.started]);
    if (starter) {
      events.push({ ...stamp(3), actor: starter, kind: "INVESTIGATION_STARTED", details: {} });
    }
    if (payment) {
      const linkedLater = reported !== payment.reference;
      const link: CaseEvent = {
        ...stamp(linkedLater ? 9 : 0),
        actor: linkedLater && starter ? starter : creator,
        kind: "PAYMENT_LINKED",
        details: { payment_reference: payment.reference, previous_payment_reference: null },
      };
      if (linkedLater) events.push(link);
      else events.splice(1, 0, link);
    }
    data.events[id] = events;
    data.cases.push({
      id,
      reference: `RF-${String(100 + n).padStart(6, "0")}`,
      customer_name: plan.customer,
      status: starter ? "INVESTIGATING" : "NEW",
      assignee: starter ?? null,
      reported_payment_reference: reported,
      created_at,
      complaint: plan.complaint,
      created_by: creator,
      updated_at: events.at(-1)?.occurred_at ?? created_at,
      paymentId: payment?.id ?? null,
    });
  }

  for (const plan of caseSeeds(daysSinceMonday(now))) addCase(plan);
  for (const plan of freePayments) addPayment(plan);
  return data;
}

/** Days since the last Monday that has a full day after it. */
function daysSinceMonday(now: number): number {
  const weekday = new Date(`${indiaDate(now)}T00:00:00Z`).getUTCDay();
  const days = (weekday + 6) % 7;
  return days < 2 ? days + 7 : days;
}

const caseSeeds = (monday: number): CaseSeed[] => [
  {
    customer: "Harish Bhandari",
    complaint:
      "I sent ₹18,500 for my daughter's hostel fee. The warden has not got it and my balance is short.",
    opened: [24, "10:12"],
    started: "asha",
    payment: {
      ref: "600000000101",
      rupees: 18500,
      payer: ["Harish Bhandari", "ha"],
      payee: ["Tara Hostel Office", "ta"],
      paid: [26, "19:05"],
    },
  },
  {
    customer: "Sunita Meshram",
    complaint:
      "मैंने अपनी बहन को ₹5,000 भेजे थे। मेरे खाते से पैसे कट गए लेकिन बहन को अभी तक नहीं मिले। कृपया जल्दी देखें।",
    opened: [21, "11:40"],
    started: "neha",
    payment: {
      ref: "600000000102",
      rupees: 5000,
      type: "PERSON",
      payer: ["Sunita Meshram", "su"],
      payee: ["Kavita Meshram", "ka"],
      paid: [22, "20:31"],
      credit: "failed",
      reversal: [12, "09:15"],
    },
  },
  {
    customer: "Imran Qureshi",
    complaint: "Bhai ko 12,000 bheja tha, mere account se kat gaya, usko abhi tak nahi mila.",
    opened: [19, "15:22"],
    started: "asha",
    payment: {
      ref: "600000000103",
      rupees: 12000,
      type: "PERSON",
      payer: ["Imran Qureshi", "im"],
      payee: ["Salman Qureshi", "sa"],
      paid: [20, "13:48"],
      credit: "failed",
      reversal: "failed",
    },
  },
  {
    customer: "Leela Thomas",
    complaint: "Medicine bill of ₹1,340 was debited on my side but the shop shows nothing.",
    opened: [17, "09:55"],
    started: "neha",
    payment: {
      ref: "600000000104",
      rupees: 1340,
      payer: ["Leela Thomas", "le"],
      payee: ["Neem Tree Pharmacy", "ne"],
      paid: [18, "18:20"],
      reversal: [8, "11:02"],
    },
  },
  {
    customer: "Gurpreet Sandhu",
    complaint: "Advance for the tractor repair, ₹1,25,000. The workshop says no payment came.",
    opened: [15, "12:30"],
    started: "asha",
    payment: {
      ref: "600000000105",
      rupees: 125000,
      payer: ["Gurpreet Sandhu", "gu"],
      payee: ["Banyan Farm Workshop", "ba"],
      paid: [16, "10:44"],
    },
  },
  {
    customer: "Pooja Deshpande",
    complaint: "Paid ₹640 for books. The shop asked me to pay again because it did not show.",
    opened: [14, "16:18"],
    started: "neha",
    payment: {
      ref: "600000000106",
      rupees: 640,
      payer: ["Pooja Deshpande", "po"],
      payee: ["Kite and Key Books", "ki"],
      paid: [15, "17:59"],
      credit: "failed",
      reversal: [14, "18:40"],
    },
  },
  {
    customer: "Mohan Lal Verma",
    complaint:
      "बिजली का बिल ₹2,175 भरा था। पैसा कट गया पर बिल अभी भी बकाया दिखा रहा है। रसीद भी नहीं आई।",
    opened: [13, "10:05"],
    payment: {
      ref: "600000000107",
      rupees: 2175,
      payer: ["Mohan Lal Verma", "mo"],
      payee: ["Deepak Bill Centre", "de"],
      paid: [14, "08:27"],
    },
  },
  {
    customer: "Farah Siddiqui",
    complaint: "Rent transfer of ₹22,000 to my landlord has not arrived. He is asking every day.",
    opened: [12, "13:33"],
    started: "asha",
    reported: "600000000180",
    payment: {
      ref: "600000000108",
      rupees: 22000,
      type: "PERSON",
      payer: ["Farah Siddiqui", "fa"],
      payee: ["Joseph Pinto", "jo"],
      paid: [13, "21:10"],
      credit: "failed",
    },
  },
  {
    customer: "Anand Iyer",
    complaint: "I paid the wrong amount I think, 900 something, for lunch. It never went through.",
    opened: [11, "14:47"],
    reported: null,
  },
  {
    customer: "Rekha Solanki",
    complaint: "Paise kat gaye 3,250 lekin tailor bol raha hai kuch nahi aaya. Please check karo.",
    opened: [10, "11:26"],
    started: "neha",
    payment: {
      ref: "600000000110",
      rupees: 3250,
      payer: ["Rekha Solanki", "re"],
      payee: ["Lotus Lane Tailors", "lo"],
      paid: [11, "12:52"],
    },
  },
  {
    customer: "Dinesh Pawar",
    complaint: "₹500 sent to my friend is missing. My friend checked his statement too.",
    opened: [9, "09:41"],
    payment: {
      ref: "600000000111",
      rupees: 500,
      type: "PERSON",
      payer: ["Dinesh Pawar", "di"],
      payee: ["Nitin Gaikwad", "ni"],
      paid: [10, "22:15"],
      reversal: [9, "22:20"],
    },
  },
  {
    customer: "Meenakshi Sundaram",
    complaint: "The reference on my message is below. ₹7,800 left my account for a saree order.",
    opened: [9, "10:09"],
    reported: "600000000199",
    started: "asha",
  },
  {
    customer: "Yusuf Ansari",
    complaint: "दुकानदार को ₹1,120 का भुगतान किया, उसकी मशीन पर कुछ नहीं आया। मुझे दोबारा नकद देना पड़ा।",
    opened: [8, "18:36"],
    started: "neha",
    payment: {
      ref: "600000000113",
      rupees: 1120,
      payer: ["Yusuf Ansari", "yu"],
      payee: ["Gulmohar Stationers", "gu"],
      paid: [8, "17:50"],
    },
  },
  {
    customer: "Bhavna Trivedi",
    complaint: "School trip money, ₹4,500, debited. The class teacher has not received it.",
    opened: [7, "09:48"],
    payment: {
      ref: "600000000114",
      rupees: 4500,
      type: "PERSON",
      payer: ["Bhavna Trivedi", "bh"],
      payee: ["Smita Kulkarni", "sm"],
      paid: [8, "07:58"],
      credit: "failed",
      reversal: [2, "16:05"],
    },
  },
  {
    customer: "Oscar D'Mello",
    complaint: "Paid 975 for a cake. The shop did not get it that day, so I paid again in cash.",
    opened: [6, "12:14"],
    started: "asha",
    payment: {
      ref: "600000000115",
      rupees: 975,
      payer: ["Oscar D'Mello", "os"],
      payee: ["Blue Door Bakery", "bl"],
      paid: [7, "16:33"],
      credit: [6, "20:04"],
    },
  },
  {
    customer: "Kamala Devi",
    complaint: "बेटे को ₹3,000 भेजे थे, उसको नहीं मिले। मेरे पास मैसेज आया है कि पैसे कट गए।",
    opened: [6, "15:50"],
    payment: {
      ref: "600000000116",
      rupees: 3000,
      type: "PERSON",
      payer: ["Kamala Devi", "ka"],
      payee: ["Rohit Kumar", "ro"],
      paid: [6, "09:12"],
    },
  },
  {
    customer: "Tenzin Norbu",
    complaint: "Bus ticket of ₹1,860 not confirmed but the money has gone from my account.",
    opened: [5, "08:52"],
    started: "neha",
    payment: {
      ref: "600000000117",
      rupees: 1860,
      payer: ["Tenzin Norbu", "te"],
      payee: ["Pine Road Travels", "pi"],
      paid: [6, "23:31"],
    },
  },
  {
    customer: "Shalini Menon",
    complaint: "Chai wale ko 750 bheja, usne bola nahi aaya. Reference number nahi mil raha.",
    opened: [5, "19:20"],
    reported: null,
    started: "asha",
  },
  {
    customer: "Rajesh Chauhan",
    complaint: "₹9,999 paid for a phone. The seller says it was not received and will not send it.",
    opened: [4, "11:11"],
    payment: {
      ref: "600000000119",
      rupees: 9999,
      payer: ["Rajesh Chauhan", "ra"],
      payee: ["Paperplane Mobiles", "pa"],
      paid: [5, "14:26"],
      credit: "failed",
    },
  },
  {
    customer: "Nafisa Shaikh",
    complaint: "Doctor's fee ₹800 paid by phone. Clinic desk says it is not in their list.",
    opened: [4, "16:02"],
    payment: {
      ref: "600000000120",
      rupees: 800,
      payer: ["Nafisa Shaikh", "na"],
      payee: ["Marigold Clinic", "ma"],
      paid: [4, "12:40"],
      reversal: [3, "10:30"],
    },
  },
  {
    customer: "Arvind Kale",
    complaint: "Mandi mein 15,600 diya tha UPI se, vyapari ke khaate mein nahi pahuncha.",
    opened: [3, "10:28"],
    started: "asha",
    payment: {
      ref: "600000000121",
      rupees: 15600,
      payer: ["Arvind Kale", "ar"],
      payee: ["Sahyadri Grain Traders", "sa"],
      paid: [4, "06:47"],
    },
  },
  {
    customer: "Jyoti Prajapati",
    complaint: "The number in the message is cut off, I can read only this. Amount was ₹2,050.",
    opened: [3, "14:55"],
    reported: "600000000222",
  },
  {
    customer: "Ramesh Kulkarni",
    complaint: "Paid ₹2,400 to the shop on Monday, money gone, shop says not received.",
    opened: [monday - 1, "10:20"],
    payment: {
      ref: "600000000123",
      rupees: 2400,
      payer: ["Ramesh Kulkarni", "ra"],
      payee: ["Nandanvan Kirana", "na"],
      paid: [monday, "18:42"],
    },
  },
  {
    customer: "Sneha Patil",
    complaint: "₹1,499 for a yoga class. The studio cannot see it, so my seat is not booked.",
    opened: [1, "17:07"],
    payment: {
      ref: "600000000124",
      rupees: 1499,
      payer: ["Sneha Patil", "sn"],
      payee: ["Quiet River Yoga", "qu"],
      paid: [1, "15:36"],
      credit: "failed",
    },
  },
  {
    customer: "Abdul Rahman",
    complaint: "मैंने किराने की दुकान पर ₹860 दिए। पैसे कट गए पर दुकानदार कहता है कि नहीं आए।",
    opened: { minutesAgo: 130 },
    payment: {
      ref: "600000000125",
      rupees: 860,
      payer: ["Abdul Rahman", "ab"],
      payee: ["Nandanvan Kirana", "na"],
      paid: [1, "20:18"],
    },
  },
  {
    customer: "Vaishali More",
    complaint: "Papa ko 6,000 bheje the kal raat ko, unko nahi mile, mera balance kam ho gaya.",
    opened: { minutesAgo: 48 },
    payment: {
      ref: "600000000126",
      rupees: 6000,
      type: "PERSON",
      payer: ["Vaishali More", "va"],
      payee: ["Prakash More", "pr"],
      paid: [1, "21:55"],
    },
  },
  {
    customer: "Devika Rajan",
    complaint:
      "Money went for the flower order and the florist has nothing. I do not have a number.",
    opened: { minutesAgo: 9 },
    reported: null,
  },
];

// Held by no case, so they can be found and linked. The two of ₹750 on one day look alike.
const freePayments: PaymentSeed[] = [
  {
    ref: "600000000201",
    rupees: 750,
    payer: ["Shalini Menon", "sh"],
    payee: ["Tamarind Tea Stall", "ta"],
    paid: [6, "08:14"],
  },
  {
    ref: "600000000202",
    rupees: 750,
    payer: ["Shalini Menon", "sh"],
    payee: ["Tamarind Tea Stall", "ta"],
    paid: [6, "17:39"],
    credit: [6, "17:39"],
  },
  {
    ref: "600000000203",
    rupees: 7800,
    payer: ["Meenakshi Sundaram", "me"],
    payee: ["Indigo Leaf Sarees", "in"],
    paid: [10, "19:26"],
  },
  {
    ref: "600000000204",
    rupees: 2050,
    payer: ["Jyoti Prajapati", "jy"],
    payee: ["Gulmohar Stationers", "gu"],
    paid: [4, "13:03"],
    credit: "failed",
  },
  {
    ref: "600000000205",
    rupees: 1150,
    payer: ["Devika Rajan", "de"],
    payee: ["Champa Flowers", "ch"],
    paid: [1, "09:22"],
  },
];
