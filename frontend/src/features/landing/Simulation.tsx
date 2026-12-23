import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/Button";
import { SimulationStage } from "./SimulationStage";
import { lastStep, steps } from "./steps";

/** Plays the whole process once when it scrolls into view. Any step can be chosen. */
export function Simulation() {
  // `run` changes on every start, so choosing the current step plays it again.
  const [{ index, run }, setPlace] = useState({ index: 0, run: 0 });
  const [isPlaying, setIsPlaying] = useState(false);
  const section = useRef<HTMLElement>(null);
  const step = steps[index];

  function go(to: number) {
    setPlace((place) => ({ index: to, run: place.run + 1 }));
  }

  useEffect(() => {
    if (!section.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry?.isIntersecting) return;
        observer.disconnect();
        setPlace((place) => ({ ...place, run: place.run + 1 }));
        setIsPlaying(true);
      },
      { threshold: 0.4 },
    );
    observer.observe(section.current);
    return () => {
      observer.disconnect();
    };
  }, []);

  useEffect(() => {
    if (!isPlaying || !step) return;
    const timer = setTimeout(() => {
      if (index === lastStep) setIsPlaying(false);
      else setPlace((place) => ({ index: place.index + 1, run: place.run + 1 }));
    }, step.seconds * 1000);
    return () => {
      clearTimeout(timer);
    };
  }, [isPlaying, index, run, step]);

  if (!step) return null;
  const isFinished = !isPlaying && index === lastStep;
  return (
    <section
      ref={section}
      aria-labelledby="simulation"
      className="grid gap-x-6 gap-y-5 border-t border-rule py-8 lg:grid-cols-3"
    >
      <div className="flex items-center justify-between gap-4 lg:col-span-3">
        <h2 id="simulation" className="text-2xl font-semibold sm:text-3xl">
          Follow one payment
        </h2>
        <Button
          className="min-w-22"
          onClick={() => {
            if (isFinished) go(0);
            setIsPlaying(!isPlaying);
          }}
        >
          {isPlaying ? "Pause" : isFinished ? "Replay" : "Play"}
        </Button>
      </div>
      <ol className="order-last lg:order-none">
        {steps.map(({ title }, each) => (
          <li key={title}>
            <button
              type="button"
              aria-current={each === index ? "step" : undefined}
              className="group flex min-h-11 w-full items-center gap-3 text-left text-lg text-soft hover:text-ink aria-[current=step]:font-semibold aria-[current=step]:text-ink"
              onClick={() => {
                setIsPlaying(false);
                go(each);
              }}
            >
              <span
                className={`flex size-6 shrink-0 items-center justify-center rounded-full border text-sm font-semibold group-aria-[current=step]:border-accent group-aria-[current=step]:bg-accent group-aria-[current=step]:text-on-accent ${each < index ? "border-accent text-accent" : "border-edge"}`}
              >
                {each + 1}
              </span>
              {title}
            </button>
          </li>
        ))}
      </ol>
      <div className="min-w-0 rounded-lg border border-rule bg-panel p-4 sm:p-6 lg:col-span-2">
        <p aria-live={isPlaying ? "off" : "polite"} className="min-h-21 text-xl sm:min-h-14">
          {step.text}
        </p>
        <SimulationStage key={run} index={index} step={step} />
      </div>
    </section>
  );
}
