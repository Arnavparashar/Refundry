import type { ReactNode } from "react";
import { ApiError, hasCode, isTransient } from "@/lib/errors";
import { Button } from "./Button";
import { FaultIcon } from "./icons";

interface Props {
  error: unknown;
  /** Said before the reason, such as "The cases could not be loaded." */
  title?: string;
  onRetry?: () => void;
  children?: ReactNode;
}

export function ErrorNotice({ error, title, onRetry, children }: Props) {
  const known = error instanceof ApiError ? error : null;
  return (
    <div
      role="alert"
      className="flex gap-2.5 rounded-sm border border-open bg-open-wash px-3 py-2.5"
    >
      <FaultIcon className="mt-1 text-open" />
      <div className="min-w-0">
        {title && <p className="font-semibold">{title}</p>}
        <p>{known?.message ?? "Something went wrong. Try again in a moment."}</p>
        {known?.fields.length === 0 || !known ? null : (
          <ul className="list-disc pl-4">
            {known.fields.map((field) => (
              <li key={field.field}>{field.message}</li>
            ))}
          </ul>
        )}
        {children}
        {known?.requestId && (
          <p className="mt-1 text-xs break-all text-soft">Request ID {known.requestId}</p>
        )}
        {onRetry && (isTransient(error) || hasCode(error, "TOO_MANY_REQUESTS")) && (
          <Button className="mt-2" onClick={onRetry}>
            Try again
          </Button>
        )}
      </div>
    </div>
  );
}
