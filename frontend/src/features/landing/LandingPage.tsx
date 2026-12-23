import { useEffect } from "react";
import { Link, Navigate } from "react-router";
import { Brand } from "@/components/Brand";
import { buttonStyles } from "@/components/Button";
import { Loading } from "@/components/Loading";
import { SimulatedNotice } from "@/components/SimulatedNotice";
import { useSession } from "@/features/auth/session";
import { SampleCase } from "./SampleCase";

const CODE = "https://github.com/Arnavparashar/Refundry";

/** Every part of the page starts and ends on the same two edges. */
const width = "mx-auto w-full max-w-300 px-4 sm:px-6";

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
  "AI that reads Hindi, English and Hinglish",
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
  return (
    <>
      <SimulatedNotice className={width} />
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
        <div
          className={`${width} grid items-baseline-last gap-x-6 gap-y-6 pt-10 pb-12 sm:pt-16 lg:grid-cols-3`}
        >
          <h1 className="text-[clamp(2.625rem,7.5vw,6rem)] -ml-[0.025em] leading-none font-bold tracking-tight lg:col-span-2">
            The money left.
            <br />
            It never arrived.
          </h1>
          <div className="max-w-[56ch]">
            <p className="text-lg text-soft">
              When a UPI payment fails, it usually comes back on its own. Refundry is a desk for
              bank staff to sort out the ones that don’t.
            </p>
            <div className="flex flex-wrap gap-3 pt-5">
              <Link to="/login" className={buttonStyles.primary}>
                Sign in to the desk
              </Link>
              <a href="#sample" className={buttonStyles.quiet}>
                Follow one payment
              </a>
            </div>
          </div>
        </div>

        <div id="sample" className={`${width} scroll-mt-4`}>
          <SampleCase />
        </div>

        <section aria-labelledby="trust" className={`${width} pt-20`}>
          <h2 id="trust" className="text-3xl font-semibold">
            Built so a refund can be trusted
          </h2>
          <dl className="grid gap-x-6 gap-y-7 pt-6 md:grid-cols-3">
            {promises.map(([title, text]) => (
              <div key={title} className="md:pr-6">
                <dt className="text-xl font-semibold">{title}</dt>
                <dd className="pt-1 text-lg text-soft">{text}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section
          aria-labelledby="progress"
          className={`${width} grid items-baseline gap-x-6 gap-y-7 py-20 md:grid-cols-3`}
        >
          <h2 id="progress" className="text-3xl font-semibold">
            What works today
          </h2>
          <Progress title="Working" items={built} />
          <Progress title="Not built yet" items={planned} />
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

function Progress({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="md:pr-6">
      <h3 className="text-xl font-semibold">{title}</h3>
      <ul className="space-y-2 pt-3 text-lg text-soft">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
