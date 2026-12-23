/** Shown when a page throws while rendering. */
export function CrashPage() {
  return (
    <main className="max-w-prose p-4 sm:p-6">
      <h1 className="text-xl font-semibold">This page stopped working</h1>
      <p className="mt-1">Reload it to carry on. Anything already saved is safe.</p>
      <p className="mt-3">
        <a href="/cases" className="link">
          Go to all cases
        </a>
      </p>
    </main>
  );
}
