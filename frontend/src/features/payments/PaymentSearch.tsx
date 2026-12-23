import { useRef, useState, type SyntheticEvent } from "react";
import { Button } from "@/components/Button";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Field } from "@/components/Field";
import { FaultIcon } from "@/components/icons";
import { Loading } from "@/components/Loading";
import { ApiError } from "@/lib/errors";
import { PaymentResults } from "./PaymentResults";
import { usePaymentSearch } from "./queries";
import {
  readSearchForm,
  serverProblems,
  type PaymentCriteria,
  type SearchForm,
} from "./search-form";

interface Props {
  caseId: string;
  isReplacing: boolean;
  /** The payment being linked right now, if any. */
  linkingId: string | null;
  /** Why the last link failed. */
  error: Error | null;
  onChoose: (paymentId: string, reference: string) => void;
}

const inputs = [
  { name: "reference", label: "Payment reference", type: "text", mode: "numeric" },
  { name: "amount", label: "Amount in rupees", type: "text", mode: "decimal" },
  { name: "date", label: "Date paid", type: "date", mode: undefined },
] as const;

export function PaymentSearch({ caseId, isReplacing, linkingId, error, onChoose }: Props) {
  const [form, setForm] = useState<SearchForm>({ reference: "", amount: "", date: "" });
  const [problems, setProblems] = useState<Partial<Record<keyof SearchForm, string>>>({});
  const [isEmpty, setIsEmpty] = useState(false);
  const [criteria, setCriteria] = useState<PaymentCriteria | null>(null);
  const [page, setPage] = useState(1);
  const formRef = useRef<HTMLFormElement>(null);
  const results = usePaymentSearch(criteria, page);

  const refused = results.error instanceof ApiError ? serverProblems(results.error.fields) : {};
  const shown = { ...refused, ...problems };

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    const read = readSearchForm(form);
    const firstBad = inputs.find(({ name }) => read.problems[name]);
    const nothingTyped = !firstBad && Object.keys(read.criteria).length === 0;
    setProblems(read.problems);
    setIsEmpty(nothingTyped);
    if (firstBad ?? nothingTyped) {
      setCriteria(null);
      const name = firstBad?.name ?? "reference";
      formRef.current?.querySelector<HTMLInputElement>(`[name="${name}"]`)?.focus();
      return;
    }
    setPage(1);
    setCriteria(read.criteria);
  }

  return (
    <div className="border-b border-rule pt-3 pb-1">
      <form ref={formRef} noValidate onSubmit={submit} aria-label="Find a payment">
        <p>Fill in at least one. A payment must match everything you enter.</p>
        <div className="mt-2 flex flex-wrap items-start gap-x-4 gap-y-3">
          {inputs.map(({ name, label, type, mode }) => (
            <Field key={name} label={label} error={shown[name]} className="w-full sm:w-44">
              {(control) => (
                <input
                  {...control}
                  name={name}
                  type={type}
                  inputMode={mode}
                  autoComplete="off"
                  className="control w-full"
                  value={form[name]}
                  onChange={(event) => {
                    setForm({ ...form, [name]: event.target.value });
                  }}
                />
              )}
            </Field>
          ))}
          <Button type="submit" className="max-sm:w-full sm:mt-6.5" look="primary">
            Search payments
          </Button>
        </div>
        {isEmpty && (
          <p role="alert" className="mt-2 flex gap-1.5 text-sm text-open">
            <FaultIcon className="mt-0.5" />
            Enter a payment reference, an amount or a date.
          </p>
        )}
      </form>

      <div className="mt-3">
        {error && <ErrorNotice title="The payment was not linked." error={error} />}
        {criteria && results.isPending && <Loading>Searching…</Loading>}
        {results.isError && Object.keys(refused).length === 0 && (
          <ErrorNotice
            title="The search did not work."
            error={results.error}
            onRetry={() => void results.refetch()}
          />
        )}
        {criteria && results.data && (
          <PaymentResults
            list={results.data}
            isStale={results.isPlaceholderData}
            caseId={caseId}
            isReplacing={isReplacing}
            linkingId={linkingId}
            onChoose={onChoose}
            onPage={setPage}
          />
        )}
      </div>
    </div>
  );
}
