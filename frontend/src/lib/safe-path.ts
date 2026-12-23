/** Where to go after login. Anything that is not a page of this site becomes the case list. */
export function safePath(target: string | null): string {
  const home = "/cases";
  if (!target?.startsWith("/")) return home;
  if (!URL.canParse(target, window.location.origin)) return home;
  const url = new URL(target, window.location.origin);
  const leavesSite = url.origin !== window.location.origin || url.pathname.startsWith("//");
  if (leavesSite || url.pathname === "/login") return home;
  return url.pathname + url.search + url.hash;
}
