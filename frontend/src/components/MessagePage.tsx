import type { ReactNode } from "react";
import { PageHeading } from "./PageHeading";

/** A page that only says something: not found, or no permission. */
export function MessagePage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="max-w-prose py-8">
      <PageHeading title={title}>{title}</PageHeading>
      <div className="mt-1 space-y-3">{children}</div>
    </div>
  );
}
