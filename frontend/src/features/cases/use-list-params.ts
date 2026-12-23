import { useEffect, useState } from "react";
import { useLocation, useSearchParams } from "react-router";
import { changeListParams, readListParams, writeListParams, type ListParams } from "./list-params";

const TYPING_PAUSE = 250;

/**
 * The list's search, filters, sort and page. The address bar is the only place they are kept,
 * apart from search text still being typed, which is written there after a short pause.
 */
export function useListParams() {
  const [search, setSearch] = useSearchParams();
  const location = useLocation();
  const params = readListParams(search);
  const [draft, setDraft] = useState<{ text: string; key: string } | null>(null);

  // Typed text belongs to the history entry it was typed on. After Back, the address wins.
  const isCurrent = draft?.key === location.key || draft?.text.trim() === params.q;
  const text = draft && isCurrent ? draft.text : params.q;
  const pending = text.trim() === params.q ? null : text.trim();

  useEffect(() => {
    if (pending === null) return;
    const timer = setTimeout(() => {
      setSearch(
        (current) => writeListParams(changeListParams(readListParams(current), { q: pending })),
        { replace: true },
      );
    }, TYPING_PAUSE);
    return () => {
      clearTimeout(timer);
    };
  }, [pending, setSearch]);

  return {
    params,
    text,
    setText: (next: string) => {
      setDraft({ text: next, key: location.key });
    },
    change: (next: Partial<ListParams>) => {
      setDraft(null);
      setSearch(writeListParams(changeListParams({ ...params, q: text.trim() }, next)));
    },
  };
}
