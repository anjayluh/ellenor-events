import { LoginForm } from "../../components/LoginForm";
import { PortalShell } from "../../components/PortalShell";

export default function ForgotPasswordPage() {
  return (
    <PortalShell>
      <section className="authPage">
        <div className="authIntro">
          <p className="eyebrow">Account access</p>
          <h1>We’ll help you get back in.</h1>
          <p>Enter the email connected to your Ellenor Events account and we’ll send a secure reset link.</p>
        </div>
        <LoginForm initialMode="reset" />
      </section>
    </PortalShell>
  );
}
