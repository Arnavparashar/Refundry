import { useEffect, useRef, type ReactNode } from "react";
import { useLocation } from "react-router";

interface Props {
  /** For the browser tab. */
  title: string;
  children: ReactNode;
  className?: string;
}

/** The page's h1. Sets the tab title, and takes focus when the page was reached inside the app. */
export function PageHeading({ title, children, className = "" }: Props) {
  const ref = useRef<HTMLHeadingElement>(null);
  const isFirstLoad = useLocation().key === "default";
  const shouldFocus = useRef(!isFirstLoad);

  useEffect(() => {
    document.title = `${title} | Refundry`;
  }, [title]);

  useEffect(() => {
    if (shouldFocus.current) ref.current?.focus({ preventScroll: true });
  }, []);

  return (
    <h1 ref={ref} tabIndex={-1} className={`text-xl font-semibold ${className}`}>
      {children}
    </h1>
  );
}
