import { PortalShell } from "../../components/PortalShell";
import { ResetPasswordForm } from "../../components/ResetPasswordForm";

export default function ResetPasswordPage() {
  return (
    <PortalShell>
      <section className="authPage">
        <div className="authIntro">
          <p className="eyebrow">Account access</p>
          <h1>Choose a new password.</h1>
          <p>Use the secure reset link from your email to update your Ellenor Events password, then sign in again.</p>
        </div>
        <ResetPasswordForm />
      </section>
    </PortalShell>
  );
}
