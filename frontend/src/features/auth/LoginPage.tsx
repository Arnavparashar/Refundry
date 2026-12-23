import { useEffect, useRef, useState, type SyntheticEvent } from "react";
import { Navigate, useLocation, useNavigate, useSearchParams } from "react-router";
import { Button } from "@/components/Button";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Field } from "@/components/Field";
import { FaultIcon } from "@/components/icons";
import { SimulatedNotice } from "@/components/SimulatedNotice";
import { hasCode, type ApiError } from "@/lib/errors";
import { isMockMode } from "@/lib/mock-mode";
import { safePath } from "@/lib/safe-path";
import { useClearSessionOnArrival, useLogin, useSession } from "./session";

export function LoginPage() {
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const session = useSession();
  const login = useLogin();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [missing, setMissing] = useState({ username: false, password: false });
  const usernameRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const next = safePath(params.get("next"));
  const justSignedOut = (location.state as { signedOut?: boolean } | null)?.signedOut === true;
  useClearSessionOnArrival(justSignedOut);

  useEffect(() => {
    document.title = "Sign in | Refundry";
    usernameRef.current?.focus();
  }, []);

  if (session.data && !justSignedOut) return <Navigate to={next} replace />;

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    const blank = { username: !username.trim(), password: !password };
    setMissing(blank);
    if (blank.username) usernameRef.current?.focus();
    else if (blank.password) passwordRef.current?.focus();
    else {
      login.mutate(
        { username: username.trim(), password },
        {
          onSuccess: () => void navigate(next, { replace: true }),
          onError: () => {
            setPassword("");
            passwordRef.current?.focus();
          },
        },
      );
    }
  }

  return (
    <>
      <SimulatedNotice />
      <main className="mx-auto w-full max-w-88 px-4 pt-[14vh] pb-10">
        <h1 className="text-2xl font-semibold">Refundry</h1>
        <p className="text-soft">Sign in to the UPI refund desk.</p>
        <form noValidate onSubmit={submit} className="mt-6 space-y-4 border-t border-ink pt-5">
          {login.error && <LoginProblem error={login.error} />}
          <Field label="Username" error={missing.username ? "Enter your username." : undefined}>
            {(control) => (
              <input
                {...control}
                ref={usernameRef}
                className="control w-full"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                maxLength={64}
                value={username}
                onChange={(event) => {
                  setUsername(event.target.value);
                }}
              />
            )}
          </Field>
          <Field label="Password" error={missing.password ? "Enter your password." : undefined}>
            {(control) => (
              <input
                {...control}
                ref={passwordRef}
                type="password"
                className="control w-full"
                autoComplete="current-password"
                maxLength={256}
                value={password}
                onChange={(event) => {
                  setPassword(event.target.value);
                }}
              />
            )}
          </Field>
          <Button type="submit" look="primary" className="w-full" disabled={login.isPending}>
            {login.isPending ? "Signing in…" : "Sign in"}
          </Button>
        </form>
        {isMockMode && (
          <div className="mt-6 border-t border-rule pt-3 text-sm text-soft">
            <p>Mock sign-ins, password “demo” for both:</p>
            <p>
              <b className="font-semibold text-ink">asha</b> is staff.{" "}
              <b className="font-semibold text-ink">vikram</b> is an approver, read-only.
            </p>
          </div>
        )}
      </main>
    </>
  );
}

function LoginProblem({ error }: { error: ApiError | Error }) {
  if (hasCode(error, "INVALID_CREDENTIALS")) {
    return (
      <p role="alert" className="flex items-start gap-1.5 text-open">
        <FaultIcon className="mt-1" />
        That username and password do not match. Check both and try again.
      </p>
    );
  }
  if (hasCode(error, "TOO_MANY_ATTEMPTS")) {
    return (
      <p role="alert" className="flex items-start gap-1.5 text-open">
        <FaultIcon className="mt-1" />
        Too many failed sign-ins. {waitText(error)}
      </p>
    );
  }
  return <ErrorNotice error={error} title="You are not signed in." />;
}

function waitText(error: Error): string {
  const seconds = "retryAfterSeconds" in error ? error.retryAfterSeconds : null;
  if (typeof seconds !== "number") return "Wait a while, then try again.";
  if (seconds < 60) return `Try again in ${seconds} seconds.`;
  const minutes = Math.ceil(seconds / 60);
  return `Try again in ${minutes} ${minutes === 1 ? "minute" : "minutes"}.`;
}
