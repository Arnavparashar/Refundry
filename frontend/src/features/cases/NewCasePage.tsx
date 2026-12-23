import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState, type SyntheticEvent } from "react";
import { Link, useNavigate } from "react-router";
import { Button } from "@/components/Button";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Field } from "@/components/Field";
import { MessagePage } from "@/components/MessagePage";
import { PageHeading } from "@/components/PageHeading";
import { hasSessionEnded, useUser } from "@/features/auth/session";
import { ApiError, hasCode } from "@/lib/errors";
import { draftOf, dropDraft, keepDraft } from "./draft";
import { HoldingCase } from "./HoldingCase";
import {
  checkNewCase,
  newCaseBody,
  newCaseFields,
  problemsFromServer,
  type NewCaseField,
  type NewCaseForm,
  type NewCaseProblems,
} from "./new-case-form";
import { useCreateCase } from "./queries";

export function NewCasePage() {
  const user = useUser();
  if (user.role !== "STAFF") {
    return (
      <MessagePage title="You cannot open cases">
        <p>Only staff can open a case. Your account is for approvals and can read every case.</p>
        <p>
          <Link to="/cases" className="link">
            Go to all cases
          </Link>
        </p>
      </MessagePage>
    );
  }
  return <NewCaseFormView userId={user.id} />;
}

const blank: NewCaseForm = { customer_name: "", complaint: "", payment_reference: "" };

function NewCaseFormView({ userId }: { userId: string }) {
  const navigate = useNavigate();
  const create = useCreateCase();
  const formRef = useRef<HTMLFormElement>(null);
  const client = useQueryClient();
  const [form, setForm] = useState(() => draftOf(userId) ?? blank);
  const latestForm = useRef(form);
  const [problems, setProblems] = useState<NewCaseProblems>({});

  useEffect(() => {
    dropDraft();
    return () => {
      if (hasSessionEnded(client)) keepDraft(userId, latestForm.current);
    };
  }, [client, userId]);

  function show(next: NewCaseProblems): boolean {
    setProblems(next);
    const first = newCaseFields.find((name) => next[name]);
    if (!first) return false;
    formRef.current?.querySelector<HTMLElement>(`[name="${first}"]`)?.focus();
    return true;
  }

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    if (create.isPending) return;
    create.reset();
    if (show(checkNewCase(form))) return;
    create.mutate(newCaseBody(form), {
      onSuccess: (created) => void navigate(`/cases/${created.id}`),
      onError: (error) => {
        if (error instanceof ApiError) show(problemsFromServer(error.fields));
      },
    });
  }

  const input = (name: NewCaseField) => ({
    name,
    value: form[name],
    onChange: (event: { target: { value: string } }) => {
      latestForm.current = { ...form, [name]: event.target.value };
      setForm(latestForm.current);
    },
  });
  const isOnFields =
    create.error instanceof ApiError &&
    Object.keys(problemsFromServer(create.error.fields)).length > 0;

  return (
    <div className="mx-auto max-w-2xl py-5">
      <PageHeading title="New case">New case</PageHeading>
      <form
        ref={formRef}
        noValidate
        onSubmit={submit}
        className="mt-3 space-y-5 rounded-lg border border-rule bg-panel p-4 sm:p-6"
      >
        <Field label="Customer name" error={problems.customer_name}>
          {(control) => (
            <input
              {...control}
              {...input("customer_name")}
              required
              autoComplete="off"
              className="control w-full max-w-96"
            />
          )}
        </Field>
        <Field
          label="Complaint"
          hint="Write it as the customer said it, in any language."
          error={problems.complaint}
        >
          {(control) => (
            <textarea
              {...control}
              {...input("complaint")}
              required
              rows={7}
              className="control h-auto! w-full py-2 text-lg"
            />
          )}
        </Field>
        <Field
          label="Payment reference (optional)"
          hint="12 digits. If it matches a payment, that payment is linked to the case."
          error={problems.payment_reference}
        >
          {(control) => (
            <input
              {...control}
              {...input("payment_reference")}
              inputMode="numeric"
              autoComplete="off"
              className="control w-full max-w-56"
            />
          )}
        </Field>
        {create.error && !isOnFields && (
          <ErrorNotice title="The case was not opened." error={create.error}>
            {hasCode(create.error, "PAYMENT_ALREADY_LINKED") && (
              <HoldingCase reference={create.variables.payment_reference ?? ""} />
            )}
          </ErrorNotice>
        )}
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-rule pt-4">
          <Button
            type="submit"
            look="primary"
            disabled={create.isPending}
            className="max-sm:w-full"
          >
            {create.isPending ? "Opening…" : "Open case"}
          </Button>
          <Link to="/cases" className="link">
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}
