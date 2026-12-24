import { useEffect, useState, type ReactNode } from "react";
import { Brand } from "@/components/Brand";
import { Loading } from "@/components/Loading";
import { SimulatedNotice } from "@/components/SimulatedNotice";
import { Simulation } from "@/features/landing/Simulation";

const SLOW_MS = 3_000;
const width = "mx-auto w-full max-w-300 px-4 sm:px-6";

/** The page before there is a session: the same top as the desk, without its links. */
export function BeforeDesk({ children }: { children: ReactNode }) {
  return (
    <>
      <SimulatedNotice className={width} />
      <header className="border-b border-rule bg-panel">
        <div className={`${width} flex h-11 items-center`}>
          <Brand className="text-lg" />
        </div>
      </header>
      <main className={width}>{children}</main>
    </>
  );
}

/** The free server sleeps when nobody is using it, so there is something to watch while it wakes. */
export function Opening() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const started = Date.now();
    const timer = setInterval(() => {
      // A tick can come a moment early, so round to the nearest second.
      setSeconds(Math.round((Date.now() - started) / 1000));
    }, 1000);
    return () => {
      clearInterval(timer);
    };
  }, []);

  if (seconds * 1000 < SLOW_MS) return <Loading>Opening the desk…</Loading>;
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3 py-8">
        <div role="status" className="max-w-[56ch]">
          <h1 className="text-3xl font-semibold">Starting the demo</h1>
          <p className="pt-1 text-lg text-soft">
            Its free server sleeps when nobody is using it, so this can take about a minute. The
            desk opens by itself when it is ready.
          </p>
        </div>
        <p aria-hidden className="text-soft">
          {seconds} seconds so far
        </p>
      </div>
      <Simulation />
    </>
  );
}
