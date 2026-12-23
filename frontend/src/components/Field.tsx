import { useId, type ReactNode } from "react";
import { FaultIcon } from "./icons";

interface FieldControlProps {
  id: string;
  "aria-invalid": boolean;
  "aria-describedby": string | undefined;
}

interface Props {
  label: string;
  hint?: string;
  error?: string | undefined;
  className?: string;
  children: (control: FieldControlProps) => ReactNode;
}

/** A label, its hint and its error, tied to whatever control `children` renders. */
export function Field({ label, hint, error, className = "", children }: Props) {
  const id = useId();
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const describedBy = [hint && hintId, error && errorId].filter(Boolean).join(" ");
  return (
    <div className={className}>
      <label htmlFor={id} className="block font-medium">
        {label}
      </label>
      {hint && (
        <p id={hintId} className="text-sm text-soft">
          {hint}
        </p>
      )}
      <div className="mt-1">
        {children({
          id,
          "aria-invalid": Boolean(error),
          "aria-describedby": describedBy || undefined,
        })}
      </div>
      {error && (
        <p id={errorId} className="mt-1 flex items-start gap-1.5 text-sm text-open">
          <FaultIcon className="mt-0.5" />
          {error}
        </p>
      )}
    </div>
  );
}
