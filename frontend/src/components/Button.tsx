import type { ButtonHTMLAttributes } from "react";

const base =
  "inline-flex h-11 shrink-0 items-center justify-center rounded-sm border px-3.5 font-medium whitespace-nowrap transition-colors sm:h-8.5 disabled:cursor-default disabled:border-rule disabled:bg-band disabled:text-soft";

export const buttonStyles = {
  primary: `${base} border-accent bg-accent text-white hover:border-accent-deep hover:bg-accent-deep`,
  quiet: `${base} border-edge bg-white text-accent hover:border-accent hover:bg-accent-wash`,
};

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { look?: keyof typeof buttonStyles };

export function Button({ look = "quiet", type = "button", className = "", ...rest }: Props) {
  return <button type={type} className={`${buttonStyles[look]} ${className}`} {...rest} />;
}
