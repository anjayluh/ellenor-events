import { LoginForm } from "../../components/LoginForm";
import { PortalShell } from "../../components/PortalShell";

export default function LoginPage() {
  return (
    <PortalShell>
      <section className="authPage">
        <div className="authIntro">
          <p className="eyebrow">Welcome back</p>
          <h1>Your event, thoughtfully organised.</h1>
          <p>Sign in to keep your people, plans, and important details together in one calm workspace.</p>
          <div className="authPromise"><span>Private by design</span><span>Clear for everyone involved</span><span>Ready when you are</span></div>
        </div>
        <LoginForm initialMode="login" />
      </section>
    </PortalShell>
  );
}
