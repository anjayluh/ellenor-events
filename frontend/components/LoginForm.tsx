"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError, apiPost } from "../lib/api";
import { saveSession } from "../lib/session";
import type { AuthMessage, AuthToken } from "../lib/types";
import { Icon } from "./Icon";

type Mode = "login" | "register" | "reset";

type ConfirmationState = {
  email: string;
  kind: "created" | "existing" | "unconfirmed";
};

export function LoginForm({ initialMode }: { initialMode?: Mode }) {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>(initialMode ?? "login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [name, setName] = useState("");
  const [accountType, setAccountType] = useState<"EVENT_OWNER" | "SERVICE_PROVIDER">("EVENT_OWNER");
  const [message, setMessage] = useState(
    initialMode === "register"
      ? "Create your account in a few simple steps."
      : initialMode === "reset"
        ? "We will help you get back into your account safely."
        : "Sign in to continue to your Ellenor Events workspace."
  );
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const [confirmation, setConfirmation] = useState<ConfirmationState | null>(null);
  const dedicatedMode = initialMode !== undefined;

  useEffect(() => {
    const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    if (params.get("type") === "recovery" && params.get("access_token")) {
      router.replace(`/reset-password${window.location.hash}`);
    }
  }, [router]);

  const emailError = email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? "Enter a valid email address." : "";
  const passwordError = password && password.length < 8 ? "Password must be at least 8 characters." : "";
  const confirmPasswordError = mode === "register" && confirmPassword && confirmPassword !== password ? "Passwords do not match." : "";
  const nameError = mode === "register" && name && name.trim().length < 2 ? "Display name must be at least 2 characters." : "";

  const isValid = useMemo(() => {
    const hasEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
    const hasPassword = mode === "reset" || password.length >= 8;
    const hasMatchingPassword = mode !== "register" || (confirmPassword.length > 0 && confirmPassword === password);
    const hasNameIfRegistering = mode !== "register" || name.trim().length >= 2;
    return hasEmail && hasPassword && hasMatchingPassword && hasNameIfRegistering && !emailError && !passwordError && !confirmPasswordError && !nameError;
  }, [email, password, confirmPassword, name, mode, emailError, passwordError, confirmPasswordError, nameError]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isValid || isSubmitting) return;

    setIsSubmitting(true);
    setConfirmation(null);
    setMessage(mode === "reset" ? "Sending your reset link..." : mode === "login" ? "Signing you in..." : "Creating your account...");
    try {
      if (mode === "reset") {
        const result = await apiPost<AuthMessage, { email: string }>("/auth/password-reset/request", { email });
        setMessage(result.message);
        return;
      }
      const path = mode === "login" ? "/auth/login" : "/auth/register";
      const payload = mode === "login" ? { email, password } : { email, password, name, account_type: accountType };
      const result = await apiPost<AuthToken | { detail?: string; message?: string }, typeof payload>(path, payload);
      if (!("access_token" in result)) {
        setConfirmation({ email, kind: "created" });
        setMode("login");
        setPassword("");
        setMessage("Your account is almost ready.");
        return;
      }
      saveSession(result);
      setMessage(`Signed in as ${result.user.name ?? result.user.email}. Taking you to your workspace...`);
      router.replace(result.user.account_type === "SERVICE_PROVIDER"
        ? (sessionStorage.getItem("supplier-claim-token") ? "/supplier-claim" : "/vendor-portal")
        : "/");
    } catch (error) {
      const errorMessage = mode === "login" && error instanceof ApiError && error.status === 0
        ? "We couldn’t reach the Ellenor Events sign-in service. Try again in a moment."
        : mode === "login" && error instanceof ApiError && error.status >= 500
          ? "Sign-in is temporarily unavailable. Please try again in a few minutes."
          : error instanceof Error ? error.message : "We could not complete that step. Please try again.";
      const normalizedErrorMessage = errorMessage.toLowerCase();
      if (mode === "register" && (normalizedErrorMessage.includes("already confirmed") || normalizedErrorMessage.includes("confirmed ellenor events account"))) {
        setConfirmation({ email, kind: "existing" });
        setMode("login");
        setPassword("");
        setMessage("Your email is already confirmed. Please sign in instead.");
      } else if (mode === "register" && normalizedErrorMessage.includes("already exists")) {
        setMessage("An account already exists with this email. Choose Sign in or Reset password instead.");
      } else if (errorMessage.toLowerCase().includes("not confirmed") || errorMessage.toLowerCase().includes("confirmation")) {
        setConfirmation({ email, kind: "unconfirmed" });
        setMessage("Your email address needs confirmation before you can sign in.");
      } else {
        setMessage(errorMessage);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  function selectMode(nextMode: Mode) {
    setMode(nextMode);
    setConfirmation(null);
    setConfirmPassword("");
    setShowPassword(false);
    setShowConfirmPassword(false);
    setMessage(
      nextMode === "login"
        ? "Sign in to continue to your Ellenor Events workspace."
        : nextMode === "register"
          ? "Create your account in a few simple steps."
          : "We will help you get back into your account safely."
    );
    setTouched({});
  }

  async function resendConfirmation(emailToConfirm: string) {
    setIsSubmitting(true);
    try {
      const result = await apiPost<AuthMessage, { email: string }>("/auth/confirmation/resend", { email: emailToConfirm });
      setMessage(result.message);
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "We could not request another confirmation email yet.";
      if (errorMessage.toLowerCase().includes("already confirmed") || errorMessage.toLowerCase().includes("already verified")) {
        setConfirmation({ email: emailToConfirm, kind: "existing" });
        setMode("login");
        setPassword("");
        setMessage("Your email is already confirmed. Please sign in instead.");
        return;
      }
      setMessage(errorMessage);
    } finally {
      setIsSubmitting(false);
    }
  }

  const formGuidance = mode === "register"
    ? "Enter your name, email, and a password with at least 8 characters to continue."
    : mode === "reset"
      ? "Enter the email address you used to create your account."
      : "Enter your email and password to continue.";

  return (
    <div className="panel authPanel">
      {!dedicatedMode ? <div className="segmentedControl" aria-label="Account access options" role="tablist">
        <button aria-selected={mode === "login"} className={mode === "login" ? "active" : ""} role="tab" type="button" disabled={isSubmitting} onClick={() => selectMode("login")}>Sign in</button>
        <button aria-selected={mode === "register"} className={mode === "register" ? "active" : ""} role="tab" type="button" disabled={isSubmitting} onClick={() => selectMode("register")}>Create account</button>
        <button aria-selected={mode === "reset"} className={mode === "reset" ? "active" : ""} role="tab" type="button" disabled={isSubmitting} onClick={() => selectMode("reset")}>Reset password</button>
      </div> : null}

      <form className="stack" onSubmit={submit}>
        {mode === "register" ? (
          <label className="formField">
            Display name
            <input id="display-name" value={name} onBlur={() => setTouched((current) => ({ ...current, name: true }))} onChange={(event) => setName(event.target.value)} placeholder="Your full name" autoComplete="name" aria-describedby="display-name-help" aria-invalid={Boolean(nameError)} />
            <span className="helperText" id="display-name-help">At least 2 characters, so family and committee members can recognize you.</span>
            {touched.name && nameError ? <span className="errorText">{nameError}</span> : null}
          </label>
        ) : null}
        {mode === "register" ? (
          <fieldset className="formField">
            <legend>How will you use Ellenor Events?</legend>
            <div className="segmentedControl accountTypeChoice">
              <button type="button" className={accountType === "EVENT_OWNER" ? "active" : ""} aria-pressed={accountType === "EVENT_OWNER"} onClick={() => setAccountType("EVENT_OWNER")}>Plan an event</button>
              <button type="button" className={accountType === "SERVICE_PROVIDER" ? "active" : ""} aria-pressed={accountType === "SERVICE_PROVIDER"} onClick={() => setAccountType("SERVICE_PROVIDER")}>Offer event services</button>
            </div>
            <span className="helperText">You can complete your event or provider profile after confirming your email.</span>
          </fieldset>
        ) : null}
        <label className="formField">
          Email
          <input id="auth-email" value={email} onBlur={() => setTouched((current) => ({ ...current, email: true }))} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" type="email" autoComplete="email" aria-describedby="auth-email-help" aria-invalid={Boolean(emailError)} />
          <span className="helperText" id="auth-email-help">Use the email connected to your Ellenor Events account or invitation.</span>
            {touched.email && emailError ? <span className="errorText">{emailError}</span> : null}
          </label>
        {mode === "reset" ? (
          <span className="helperText">We will email a secure reset link. Open it to choose a new password.</span>
        ) : (
          <label className="formField">
            Password
            <div className="passwordInputRow">
              <input id="auth-password" value={password} onBlur={() => setTouched((current) => ({ ...current, password: true }))} onChange={(event) => setPassword(event.target.value)} placeholder="At least 8 characters" type={showPassword ? "text" : "password"} autoComplete={mode === "login" ? "current-password" : "new-password"} aria-describedby="auth-password-help" aria-invalid={Boolean(passwordError)} />
              <button className="passwordToggle" type="button" onClick={() => setShowPassword((current) => !current)} aria-label={showPassword ? "Hide password" : "Show password"} title={showPassword ? "Hide password" : "Show password"}><Icon name={showPassword ? "eye-off" : "eye"} size={18} /></button>
            </div>
            <span className="helperText" id="auth-password-help">{mode === "register" ? "Use at least 8 characters. Keep it somewhere safe." : "Use the password you created for Ellenor Events."}</span>
            {touched.password && passwordError ? <span className="errorText">{passwordError}</span> : null}
          </label>
        )}
        {mode === "register" ? (
          <label className="formField">
            Confirm password
            <div className="passwordInputRow">
              <input id="auth-confirm-password" value={confirmPassword} onBlur={() => setTouched((current) => ({ ...current, confirmPassword: true }))} onChange={(event) => setConfirmPassword(event.target.value)} placeholder="Type your password again" type={showConfirmPassword ? "text" : "password"} autoComplete="new-password" aria-describedby="auth-confirm-password-help" aria-invalid={Boolean(confirmPasswordError)} />
              <button className="passwordToggle" type="button" onClick={() => setShowConfirmPassword((current) => !current)} aria-label={showConfirmPassword ? "Hide confirmed password" : "Show confirmed password"} title={showConfirmPassword ? "Hide confirmed password" : "Show confirmed password"}><Icon name={showConfirmPassword ? "eye-off" : "eye"} size={18} /></button>
            </div>
            <span className="helperText" id="auth-confirm-password-help">Enter it again so you can catch typing mistakes before continuing.</span>
            {touched.confirmPassword && confirmPasswordError ? <span className="errorText">{confirmPasswordError}</span> : null}
          </label>
        ) : null}
        <p className="authFormGuidance" aria-live="polite">{formGuidance}</p>
        <button className="primaryButton" disabled={!isValid || isSubmitting} type="submit">
          {isSubmitting ? (mode === "reset" ? "Sending..." : mode === "login" ? "Signing in..." : "Creating...") : (mode === "reset" ? "Send reset link" : mode === "login" ? "Sign in" : "Create account")}
        </button>
      </form>

      {confirmation ? (
        <section className="confirmationCard" aria-live="polite">
          {confirmation.kind === "created" ? (
            <>
              <p className="eyebrow">One last step</p>
              <h2>Check your email to confirm your account.</h2>
              <p>We requested a confirmation email for <strong>{confirmation.email}</strong>. It may take a few minutes to arrive.</p>
              <ol>
                <li>Open the email you used to sign up.</li>
                <li>Select the confirmation link inside it.</li>
                <li>Return here and sign in with your email and password.</li>
              </ol>
              <p className="helperText">If it does not arrive, check your spam or junk folder, then request another confirmation email below.</p>
              <button className="secondaryButton light" type="button" disabled={isSubmitting} onClick={() => void resendConfirmation(confirmation.email)}>Request confirmation email again</button>
            </>
          ) : confirmation.kind === "unconfirmed" ? (
            <>
              <p className="eyebrow">Email confirmation needed</p>
              <h2>Check your inbox before signing in.</h2>
              <p>Check <strong>{confirmation.email}</strong> for your confirmation link, including spam or junk. If you can’t find it, request a new email below.</p>
              <button className="secondaryButton light" type="button" disabled={isSubmitting} onClick={() => void resendConfirmation(confirmation.email)}>Send confirmation email again</button>
            </>
          ) : (
            <>
              <p className="eyebrow">You are ready to sign in</p>
              <h2>This email already has an account and is confirmed.</h2>
              <p>Your Ellenor Events account is ready. Choose <strong>Sign in</strong> below to continue to your workspace.</p>
              <p>If you do not remember your password, choose <strong>Reset password</strong> and we will send a secure reset link.</p>
              <button className="secondaryButton light" type="button" onClick={() => selectMode("login")}>Go to sign in</button>
            </>
          )}
          <button className="secondaryButton light" type="button" onClick={() => selectMode("login")}>Return to sign in</button>
        </section>
      ) : null}

      <div className="authLinks">
        {mode === "login" ? <><Link href="/register">Create an account</Link><Link href="/forgot-password">Forgot password?</Link></> : <Link href="/login">Back to sign in</Link>}
      </div>

      <p className="authMessage" aria-live="polite">{message}</p>
    </div>
  );
}
