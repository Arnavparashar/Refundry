import { useEffect } from "react";
import { Link, Navigate } from "react-router";
import { Brand } from "@/components/Brand";
import { buttonStyles } from "@/components/Button";
import { Loading } from "@/components/Loading";
import { SimulatedNotice } from "@/components/SimulatedNotice";
import { useSession } from "@/features/auth/session";
import { SampleCase } from "./SampleCase";

const CODE = "https://github.com/Arnavparashar/Refundry";

const promises = [
  [
    "The amount is never a guess",
    "Fixed rules work out the refund, the deadline and the compensation from the payment record. If a record contradicts itself, staff are told to check it by hand.",
  ],
  [
    "The history cannot be rewritten",
    "Every step is saved with who did it and when. The app itself has no permission to change or delete it.",
  ],
  [
    "One payment, one case",
    "A payment can belong to a single case, even if two people try to claim it at the same moment.",
  ],
];

const built = [
  "Cases and payment search",
  "Payment timeline",
  "Refund, deadline and compensation",
  "Permanent case history",
  "Staff and approver sign-in",
];
const planned = [
  "Approval by a second person",
  "A ledger that pays each refund once",
  "Reading Hindi, English and Hinglish complaints with AI",
];

export function LandingPage() {
  const session = useSession();
  if (session.isPending) {
    return (
      <main className="px-4 sm:px-6">
        <Loading>Loading…</Loading>
      </main>
    );
  }
  // If the check fails the page still shows: it needs nothing from the server.
  if (session.data) return <Navigate to="/cases" replace />;
  return <Landing />;
}

function Landing() {
  useEffect(() => {
    document.title = "Refundry: find the money, return the money";
  }, []);
  const width = "mx-auto w-full max-w-280 px-4 sm:px-6";
  return (
    <>
      <SimulatedNotice />
      <header className={`${width} flex items-center justify-between gap-4 py-4`}>
        <Brand className="text-lg" />
        <nav aria-label="Main" className="flex items-center gap-5">
          <a href={CODE} className="text-soft underline-offset-3 hover:text-ink hover:underline">
            Code
          </a>
          <Link to="/login" className={buttonStyles.quiet}>
            Sign in
          </Link>
        </nav>
      </header>

      <main>
        <div className={`${width} pt-10 pb-10 sm:pt-16`}>
          <h1 className="text-[clamp(2.625rem,7vw,5rem)] leading-[1.02] font-bold tracking-tight">
            The money left.
            <br />
            It never arrived.
          </h1>
          <p className="max-w-[56ch] pt-5 text-xl text-soft">
            When a UPI payment fails, it usually comes back on its own. Refundry is a desk for bank
            staff to sort out the ones that don’t.
          </p>
          <div className="flex flex-wrap gap-3 pt-7">
            <Link to="/login" className={buttonStyles.primary}>
              Sign in to the desk
            </Link>
            <a href="#sample" className={buttonStyles.quiet}>
              Follow one payment
            </a>
          </div>
        </div>

        <div id="sample" className={`${width} scroll-mt-4`}>
          <SampleCase />
        </div>

        <section aria-labelledby="trust" className={`${width} pt-20`}>
          <h2 id="trust" className="max-w-[24ch] text-3xl font-semibold">
            Built so a refund can be trusted
          </h2>
          <dl className="grid gap-x-10 gap-y-7 pt-6 md:grid-cols-3">
            {promises.map(([title, text]) => (
              <div key={title}>
                <dt className="text-xl font-semibold">{title}</dt>
                <dd className="pt-1 text-lg text-soft">{text}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section aria-labelledby="progress" className={`${width} py-20`}>
          <h2 id="progress" className="text-3xl font-semibold">
            What works today
          </h2>
          <div className="grid gap-x-10 gap-y-8 pt-6 md:grid-cols-2">
            <ul className="space-y-2 text-lg">
              {built.map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <svg viewBox="0 0 16 16" aria-hidden className="mt-1 size-4 shrink-0 text-done">
                    <path
                      d="m2.5 8.5 3.5 3.5 7.5-8"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    />
                  </svg>
                  {item}
                </li>
              ))}
            </ul>
            <div>
              <h3 className="text-xl font-semibold">Not built yet</h3>
              <ul className="space-y-2 pt-3 text-lg text-soft">
                {planned.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-rule">
        <div className={`${width} flex flex-wrap justify-between gap-x-8 gap-y-2 py-6 text-soft`}>
          <p>A portfolio project. It is not a bank service and moves no real money.</p>
          <a href={CODE} className="underline underline-offset-3 hover:text-ink">
            Read the code on GitHub
          </a>
        </div>
      </footer>
    </>
  );
}
