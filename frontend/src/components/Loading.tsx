/** Plain words instead of a spinner. Nothing flashes on a fast reply because it fades in late. */
export function Loading({ children }: { children: string }) {
  return (
    <p role="status" className="loading py-6 text-soft">
      {children}
    </p>
  );
}
