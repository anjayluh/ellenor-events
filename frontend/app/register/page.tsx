import { LoginForm } from "../../components/LoginForm";
import { PortalShell } from "../../components/PortalShell";

export default function RegisterPage() {
  return (
    <PortalShell>
      <section className="authPage">
        <div className="authIntro">
          <p className="eyebrow">Create your space</p>
          <h1>Bring your event plans together.</h1>
          <p>Create a private Ellenor Events workspace for the people, choices, and moments that matter.</p>
        </div>
        <LoginForm initialMode="register" />
      </section>
    </PortalShell>
  );
}
