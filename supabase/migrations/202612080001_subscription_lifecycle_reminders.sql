create table if not exists public.subscription_reminders (
  id uuid primary key default gen_random_uuid(),
  subscription_id uuid not null references public.customer_subscriptions(id) on delete cascade,
  customer_account_id uuid not null references public.customer_accounts(id) on delete cascade,
  reminder_code text not null check (reminder_code in ('SEVEN_DAYS','THREE_DAYS','ONE_DAY','EXPIRY_DAY','AFTER_EXPIRY')),
  period_end timestamptz not null,
  created_at timestamptz not null default now(),
  acknowledged_at timestamptz,
  unique(subscription_id, reminder_code, period_end)
);

create index if not exists idx_subscription_reminders_account_created
  on public.subscription_reminders(customer_account_id, created_at desc);

alter table public.subscription_reminders enable row level security;

drop policy if exists subscription_reminders_select_members on public.subscription_reminders;
create policy subscription_reminders_select_members on public.subscription_reminders
  for select using (
    public.is_customer_account_member(customer_account_id)
    or public.is_platform_admin('admin.billing.view')
  );
