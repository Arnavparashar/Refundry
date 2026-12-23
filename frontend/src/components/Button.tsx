import type { ButtonHTMLAttributes } from "react";

const base =
  "inline-flex h-11 shrink-0 items-center justify-center rounded-sm border px-3.5 whitespace-nowrap transition-colors sm:h-9 disabled:cursor-default disabled:border-rule disabled:bg-raised disabled:text-soft";

export const buttonStyles = {
  primary: `${base} border-accent bg-accent font-semibold text-on-accent hover:border-accent-bright hover:bg-accent-bright`,
  quiet: `${base} border-edge bg-raised font-medium text-ink hover:border-accent hover:text-accent`,
};

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { look?: keyof typeof buttonStyles };

export function Button({ look = "quiet", type = "button", className = "", ...rest }: Props) {
  return <button type={type} className={`${buttonStyles[look]} ${className}`} {...rest} />;
}
