# Ellenor Events email delivery

## What is implemented

Member invitations, guest RSVP invitations, and meeting notifications use the shared backend notification service. The service renders branded HTML and plain-text content, sends through the configured provider, records the provider message ID, and records whether the provider accepted or rejected the message.

Provider acceptance is not the same as inbox delivery. Delivery, bounce, complaint, and spam outcomes require provider event tracking and a controlled real-email check.

The QA provider is `mock`. It is deterministic and is used by automated tests and local QA only. Production rejects `EMAIL_PROVIDER=mock`.

## Gmail SMTP configuration

Gmail can be used without a paid email platform. Use a dedicated Ellenor Events Gmail account and a Google app password; do not use the account's normal password. Two-step verification must be enabled on that Google account before an app password can be created.

```text
EMAIL_PROVIDER=gmail
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=ellenoreventsug@gmail.com
SMTP_PASSWORD=<server-side Google app password>
SMTP_USE_TLS=true
EMAIL_FROM_NAME=Ellenor Events
EMAIL_FROM_ADDRESS=ellenoreventsug@gmail.com
EMAIL_DELIVERY_TIMEOUT_SECONDS=15
```

The SMTP password is server-only. Do not put it in `NEXT_PUBLIC_*` variables, frontend code, source control, screenshots, or chat messages. Gmail applies its own sending limits; this is suitable for early controlled delivery, not a high-volume campaign sender. The application uses STARTTLS on port 587 and validates the server certificate.

Authentication failures and permanent SMTP rejections fail without automatic retries; temporary connection failures use the existing bounded notification retry limit. Each notification also receives a deterministic `Message-ID` and is not sent again after the application records it as sent.

## Auth redirect configuration

Signup confirmation and password-reset links use the browser's exact allowed origin, so local signups return to the local login page and deployed signups return to the deployed login page. Configure the backend with the origins that are genuinely in use:

```text
FRONTEND_URL=https://ellenor-events.vercel.app
PRODUCTION_FRONTEND_URL=https://ellenor-events.vercel.app
AUTH_ALLOWED_REDIRECT_ORIGINS=https://ellenor-events.vercel.app,http://localhost:3000
```

The backend rejects unapproved origins and falls back to `FRONTEND_URL`; it does not trust arbitrary host or forwarded-header values. Add the same exact URLs to Supabase Auth's allowed redirect URL list in the correct project.

## Resend configuration

The production provider is Resend:

```text
EMAIL_PROVIDER=resend
RESEND_API_KEY=<server-side secret>
RESEND_FROM_EMAIL=Ellenor Events <noreply@your-verified-domain.example>
RESEND_API_BASE_URL=https://api.resend.com
EMAIL_DELIVERY_TIMEOUT_SECONDS=10
```

The API key is server-only. Do not put it in `NEXT_PUBLIC_*` variables, frontend code, source control, or chat messages.

Resend requires a verified sender/domain before production delivery. Add the domain in the Resend dashboard, copy the exact SPF/DKIM records Resend provides into the DNS provider for that domain, and check the domain status in Resend. Do not add a second SPF record if the domain already has one; merge the required mechanism into the existing SPF policy. Add or review DMARC separately with the domain owner.

The repository does not contain an authenticated Resend account or live DNS values, so those values cannot be verified here and no provider credentials have been configured.

## Supabase Auth password-reset troubleshooting

Password-reset and signup-confirmation messages are sent by Supabase Auth, so the SMTP settings on the Supabase project's Authentication → Emails → SMTP Settings page must be valid. The backend's `EMAIL_PROVIDER`, Gmail, and Resend settings are used for Ellenor application notifications; they do not replace Supabase Auth's own SMTP configuration.

If the reset endpoint reports that reset emails are temporarily unavailable, check the Supabase Auth logs for `Error sending recovery email`. For Gmail SMTP, generate a fresh Google app password for `ellenoreventsug@gmail.com`, enter it in the confirmed Ellenor Events Supabase project's SMTP Password field, save the settings, and retry once. A normal Gmail password will be rejected. The application cannot verify inbox delivery from the reset request response, so also check the recipient's spam folder and the sender account's delivery activity.

Official references:

- [Resend introduction](https://resend.com/docs/introduction)
- [Resend domain management](https://resend.com/docs/dashboard/domains/introduction)
- [Resend sending email](https://resend.com/docs/send-with-nodejs)
- [Resend webhooks](https://resend.com/docs/dashboard/webhooks/introduction)

## Environment and deployment

Set the variables above in the backend deployment environment only, then redeploy the backend. Keep automated tests on `EMAIL_PROVIDER=mock`. For local/QA Gmail testing, use a dedicated test Gmail account and app password. In production, set `EMAIL_PROVIDER=gmail` only after the server-side SMTP credentials are ready, or use `EMAIL_PROVIDER=resend` after its key and sender are ready. Production rejects `mock` and rejects either live provider when its required credentials are missing.

If the key is missing or Resend rejects a message, the API records a failed/retry-scheduled notification and returns a clear delivery error. It does not report the message as sent.

## Safe QA

Use `EMAIL_PROVIDER=mock` for automated tests and non-delivery local development. Invite creation, guest RSVP invitation, and meeting notification routes still use the normal notification lifecycle while the mock provider returns a deterministic message ID. Tests never call Gmail or Resend.

## Controlled production verification

After configuring a verified sender, send one invitation to a recipient who has explicitly agreed to receive the test. Confirm all of the following:

1. The API response succeeds.
2. The notification record is `sent` with a provider message ID.
3. Gmail SMTP accepts the message, or Resend shows it as accepted and, where available, delivered.
4. The recipient mailbox receives the message and the links open the deployed application.

Do not treat an accepted API response as proof of inbox placement. Inspect spam/junk classification and provider delivery events separately.

## Remaining setup actions

1. If using Gmail, enable two-step verification and create an app password for the dedicated sending account.
2. Configure the Gmail variables in the backend deployment environment, or complete the Resend domain/key setup below.
3. Configure the Supabase Auth allowed redirect URLs and branded templates in the correct Supabase project.
4. Configure the variables in the backend deployment environment and redeploy.
5. Perform one controlled real-recipient test.

For Resend, create or access the Ellenor Events account, verify the actual sending domain, publish the exact SPF/DKIM records shown by Resend, review DMARC with the domain owner, and create a restricted server-side API key.

Until these actions are complete, the application code is delivery-ready but real outbound email is not configured or verified.
