create extension if not exists pgcrypto;

create table users (
  id uuid primary key default gen_random_uuid(),
  name text,
  phone text unique,
  email text unique,
  account_type text not null default 'EVENT_OWNER' check (account_type in ('EVENT_OWNER','SERVICE_PROVIDER')),
  status text not null default 'ACTIVE' check (status in ('ACTIVE','SUSPENDED','DELETED','DELETION_PENDING')),
  deleted_at timestamptz,
  created_at timestamptz default now(),
  check (
    (status in ('ACTIVE','SUSPENDED','DELETION_PENDING') and deleted_at is null)
    or (status = 'DELETED' and deleted_at is not null)
  ),
  check (phone is not null or email is not null)
);

create table customer_accounts (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  status text not null default 'ACTIVE' check (status in ('LEAD','ACTIVE','SUSPENDED','CANCELLED')),
  created_at timestamptz not null default now(),
  updated_at timestamptz
);

create table customer_account_members (
  id uuid primary key default gen_random_uuid(),
  customer_account_id uuid not null references customer_accounts(id) on delete cascade,
  user_id uuid not null references users(id) on delete cascade,
  role text not null default 'MEMBER' check (role in ('OWNER','MEMBER')),
  status text not null default 'ACTIVE' check (status in ('ACTIVE','INACTIVE')),
  created_at timestamptz not null default now(),
  unique(customer_account_id, user_id)
);

create table account_entitlements (
  id uuid primary key default gen_random_uuid(),
  customer_account_id uuid not null references customer_accounts(id) on delete cascade,
  key text not null,
  quantity integer,
  used_quantity integer not null default 0,
  status text not null default 'ACTIVE' check (status in ('ACTIVE','INACTIVE','EXPIRED','CANCELLED')),
  starts_at timestamptz,
  expires_at timestamptz,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  check (quantity is null or quantity >= 0),
  check (used_quantity >= 0)
);

create table entitlement_definitions (
  id uuid primary key default gen_random_uuid(),
  key text not null unique,
  name text not null,
  description text not null,
  value_type text not null check (value_type in ('BOOLEAN','QUANTITY','UNLIMITED')),
  scope text not null check (scope in ('ACCOUNT','EVENT')),
  is_usage_tracked boolean not null default false,
  status text not null default 'ACTIVE' check (status in ('ACTIVE','INACTIVE')),
  created_at timestamptz not null default now(),
  updated_at timestamptz
);

create table package_plans (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,
  name text not null,
  description text not null,
  status text not null default 'DRAFT' check (status in ('DRAFT','ACTIVE','INACTIVE','ARCHIVED')),
  is_public boolean not null default false,
  is_add_on boolean not null default false,
  display_order integer not null default 0,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);

create table package_prices (
  id uuid primary key default gen_random_uuid(),
  package_plan_id uuid not null references package_plans(id) on delete cascade,
  currency text not null default 'UGX' check (currency in ('UGX')),
  amount_minor integer not null check (amount_minor >= 0),
  billing_interval text not null default 'ONE_TIME' check (billing_interval in ('ONE_TIME','MONTHLY','YEARLY')),
  status text not null default 'DRAFT' check (status in ('DRAFT','ACTIVE','INACTIVE','ARCHIVED')),
  starts_at timestamptz,
  ends_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  check (ends_at is null or starts_at is null or ends_at > starts_at)
);

create table package_entitlement_grants (
  id uuid primary key default gen_random_uuid(),
  package_plan_id uuid not null references package_plans(id) on delete cascade,
  entitlement_key text not null references entitlement_definitions(key),
  scope text not null check (scope in ('ACCOUNT','EVENT')),
  value_type text not null check (value_type in ('BOOLEAN','QUANTITY','UNLIMITED')),
  quantity integer,
  duration_days integer,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  unique(package_plan_id, entitlement_key),
  check (quantity is null or quantity >= 0),
  check (duration_days is null or duration_days > 0),
  check (
    (value_type = 'QUANTITY' and quantity is not null and quantity > 0)
    or (value_type in ('BOOLEAN','UNLIMITED') and quantity is null)
  )
);

create table billing_customers (
  id uuid primary key default gen_random_uuid(),
  customer_account_id uuid not null references customer_accounts(id) on delete cascade,
  provider text not null default 'flutterwave',
  provider_customer_id text,
  status text not null default 'ACTIVE' check (status in ('ACTIVE','INACTIVE')),
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  unique(customer_account_id),
  unique(provider, provider_customer_id)
);

create table customer_subscriptions (
  id uuid primary key default gen_random_uuid(),
  customer_account_id uuid not null references customer_accounts(id) on delete cascade,
  package_plan_id uuid not null references package_plans(id),
  package_price_id uuid references package_prices(id),
  status text not null default 'INCOMPLETE' check (status in ('INCOMPLETE','ACTIVE','PAST_DUE','CANCELLED','EXPIRED','FAILED')),
  access_source text not null default 'PAID' check (access_source in ('PAID','MARKETING')),
  currency text not null default 'UGX' check (currency in ('UGX')),
  amount_minor integer not null default 0 check (amount_minor >= 0),
  billing_interval text not null default 'MONTHLY' check (billing_interval in ('ONE_TIME','MONTHLY','YEARLY')),
  current_period_start timestamptz,
  current_period_end timestamptz,
  cancel_at_period_end boolean not null default false,
  cancelled_at timestamptz,
  started_at timestamptz,
  ended_at timestamptz,
  provider text not null default 'flutterwave',
  provider_subscription_id text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  unique(provider, provider_subscription_id)
);

create table payment_transactions (
  id uuid primary key default gen_random_uuid(),
  customer_account_id uuid not null references customer_accounts(id) on delete cascade,
  subscription_id uuid references customer_subscriptions(id) on delete set null,
  package_price_id uuid references package_prices(id),
  amount_minor integer not null check (amount_minor >= 0),
  currency text not null default 'UGX' check (currency in ('UGX')),
  provider text not null default 'flutterwave',
  provider_transaction_id text,
  provider_reference text not null,
  status text not null default 'INITIATED' check (status in ('INITIATED','PENDING','SUCCESSFUL','FAILED','CANCELLED','REFUNDED')),
  checkout_url text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  unique(provider, provider_reference),
  unique(provider, provider_transaction_id)
);

create table payment_events (
  id uuid primary key default gen_random_uuid(),
  provider text not null default 'flutterwave',
  provider_event_id text not null,
  event_type text not null,
  provider_reference text,
  provider_transaction_id text,
  signature_valid boolean not null default false,
  status text not null default 'RECEIVED' check (status in ('RECEIVED','PROCESSED','IGNORED','FAILED')),
  payload jsonb not null default '{}'::jsonb,
  error text,
  processed_at timestamptz,
  created_at timestamptz not null default now(),
  unique(provider, provider_event_id)
);

create table subscription_reminders (
  id uuid primary key default gen_random_uuid(),
  subscription_id uuid not null references customer_subscriptions(id) on delete cascade,
  customer_account_id uuid not null references customer_accounts(id) on delete cascade,
  reminder_code text not null check (reminder_code in ('SEVEN_DAYS','THREE_DAYS','ONE_DAY','EXPIRY_DAY','AFTER_EXPIRY')),
  period_end timestamptz not null,
  created_at timestamptz not null default now(),
  acknowledged_at timestamptz,
  unique(subscription_id, reminder_code, period_end)
);

create index idx_subscription_reminders_account_created
  on subscription_reminders(customer_account_id, created_at desc);

create table marketing_access_tokens (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,
  package_plan_id uuid not null references package_plans(id),
  package_price_id uuid references package_prices(id),
  duration_days integer not null check (duration_days > 0),
  starts_at timestamptz,
  expires_at timestamptz,
  max_redemptions integer check (max_redemptions is null or max_redemptions > 0),
  redemption_count integer not null default 0 check (redemption_count >= 0),
  assigned_email text,
  assigned_user_id uuid references users(id),
  status text not null default 'ACTIVE' check (status in ('ACTIVE','INACTIVE','EXPIRED')),
  internal_notes text,
  created_by uuid references users(id),
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  check (expires_at is null or starts_at is null or expires_at > starts_at),
  constraint ck_marketing_access_token_redemption_max check (max_redemptions is null or redemption_count <= max_redemptions)
);

create table marketing_access_token_redemptions (
  id uuid primary key default gen_random_uuid(),
  access_token_id uuid not null references marketing_access_tokens(id) on delete cascade,
  customer_account_id uuid not null references customer_accounts(id) on delete cascade,
  user_id uuid not null references users(id),
  subscription_id uuid not null references customer_subscriptions(id) on delete cascade,
  redeemed_at timestamptz not null default now(),
  unique(access_token_id, customer_account_id),
  unique(access_token_id, user_id)
);

create table staff_members (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users(id) on delete cascade,
  role text not null default 'SUPPORT_AGENT' check (role in ('SUPER_ADMIN','PLATFORM_ADMIN','OPERATIONS_MANAGER','SUPPORT_AGENT','STAFF_VIEWER')),
  permissions jsonb not null default '{"permissions": []}'::jsonb,
  status text not null default 'active' check (status in ('active','inactive')),
  created_at timestamptz default now(),
  unique(user_id)
);

create table auth_challenges (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id),
  contact text not null,
  channel text not null check (channel in ('phone','email')),
  purpose text not null default 'login',
  code_hash text not null,
  status text not null default 'pending' check (status in ('pending','verified','expired','cancelled')),
  request_ip text,
  expires_at timestamptz not null,
  requested_at timestamptz default now(),
  verified_at timestamptz
);


create table projects (
  id uuid primary key default gen_random_uuid(),
  customer_account_id uuid not null references customer_accounts(id),
  type text not null check (type in ('wedding','introduction','linked')),
  title text not null,
  owner_user_id uuid not null references users(id),
  partner_user_id uuid references users(id),
  event_date date,
  status text not null default 'active',
  created_at timestamptz default now(),
  check (status in ('active','archived','completed','cancelled'))
);

create table project_settings (
  project_id uuid primary key references projects(id) on delete cascade,
  whatsapp_first boolean not null default false,
  email_fallback boolean not null default true,
  rsvp_required boolean not null default false,
  budget_editing_mode text not null default 'owners_only' check (budget_editing_mode in ('owners_only','chair_can_propose','chair_can_edit')),
  vendor_mode text not null default 'directory' check (vendor_mode in ('directory','marketplace_later')),
  updated_at timestamptz default now()
);

create table audit_logs (
  id uuid primary key default gen_random_uuid(),
  actor_user_id uuid references users(id),
  project_id uuid references projects(id),
  action text not null,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz default now()
);

create table project_members (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  user_id uuid not null references users(id) on delete cascade,
  role text not null check (role in ('OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER','FAMILY_VIEWER','GUEST_VIEWER')),
  permissions_level text,
  permissions jsonb not null default '{"permissions": []}'::jsonb,
  budget_visibility_mode text not null default 'NO_ACCESS' check (budget_visibility_mode in ('FULL_ACCESS','SUMMARY_ACCESS','CONTRIBUTION_ONLY','NO_ACCESS')),
  created_at timestamptz default now(),
  unique(project_id, user_id)
);

create table project_links (
  id uuid primary key default gen_random_uuid(),
  primary_project_id uuid not null references projects(id) on delete cascade,
  linked_project_id uuid not null references projects(id) on delete cascade,
  relationship_type text not null default 'linked_ceremony' check (relationship_type in ('linked_ceremony','shared_committee','same_couple')),
  shared_committee boolean not null default false,
  shared_budget boolean not null default false,
  notes text,
  created_at timestamptz default now(),
  check (primary_project_id <> linked_project_id),
  unique(primary_project_id, linked_project_id)
);

create table participants (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  name text not null,
  contact text,
  role_type text not null,
  linked_user_id uuid references users(id)
);

create table vendors (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  name text not null,
  category text not null,
  contact text,
  contact_name text,
  phone text,
  email text,
  status text not null default 'shortlisted' check (status in ('shortlisted','contacted','confirmed','declined','cancelled','quote_requested','preferred','booked','rejected','completed')),
  notes text,
  external_url text,
  agreed_amount numeric(12,2) not null default 0,
  amount_paid numeric(12,2) not null default 0,
  balance_amount numeric(12,2) not null default 0,
  payment_status text not null default 'not_applicable' check (payment_status in ('not_applicable','unpaid','partially_paid','paid')),
  created_at timestamptz default now(),
  updated_at timestamptz,
  constraint ck_vendors_amounts_non_negative check (agreed_amount >= 0 and amount_paid >= 0 and balance_amount >= 0),
  constraint ck_vendors_amount_paid_not_over_agreed check (amount_paid <= agreed_amount)
);


create or replace function public.set_vendor_financials()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  new.agreed_amount := coalesce(new.agreed_amount, 0);
  new.amount_paid := coalesce(new.amount_paid, 0);

  if new.agreed_amount < 0 or new.amount_paid < 0 then
    raise exception 'Vendor amounts cannot be negative';
  end if;

  if new.amount_paid > new.agreed_amount then
    raise exception 'Amount paid cannot exceed agreed amount';
  end if;

  new.balance_amount := new.agreed_amount - new.amount_paid;
  new.payment_status := case
    when new.agreed_amount = 0 then 'not_applicable'
    when new.amount_paid = 0 then 'unpaid'
    when new.amount_paid < new.agreed_amount then 'partially_paid'
    else 'paid'
  end;
  new.updated_at := coalesce(new.updated_at, now());
  return new;
end;
$$;

create trigger trg_vendors_set_financials
before insert or update of agreed_amount, amount_paid
on public.vendors
for each row
execute function public.set_vendor_financials();

create table project_vendors (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  name text not null,
  category text not null,
  contact_person text,
  phone text,
  email text,
  address text,
  website text,
  service_description text,
  status text not null default 'SHORTLISTED',
  notes text,
  event_day_contact text,
  booking_date date,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  constraint ck_project_vendors_name_not_blank check (length(trim(name)) >= 2),
  constraint ck_project_vendors_category_not_blank check (length(trim(category)) >= 2),
  constraint ck_project_vendors_status check (status in ('PROSPECT','SHORTLISTED','CONTACTED','QUOTED','BOOKED','CONFIRMED','COMPLETED','CANCELLED'))
);

create index idx_project_vendors_project on project_vendors(project_id);
create index idx_project_vendors_project_category on project_vendors(project_id, category);
create index idx_project_vendors_project_status on project_vendors(project_id, status);
create index idx_project_vendors_project_name on project_vendors(project_id, lower(name));

create table project_budget_categories (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  name text not null,
  description text,
  sort_order integer not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  constraint ck_project_budget_categories_name_not_blank check (length(trim(name)) >= 2),
  constraint uq_project_budget_categories_project_name unique (project_id, name)
);

create table project_budget_items (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  name text not null,
  category_id uuid references project_budget_categories(id) on delete set null,
  category text not null,
  description text,
  vendor_id uuid references project_vendors(id),
  planned_amount numeric(12,2) not null default 0,
  committed_amount numeric(12,2) not null default 0,
  actual_amount numeric(12,2) not null default 0,
  paid_amount numeric(12,2) not null default 0,
  currency text not null default 'UGX',
  due_date date,
  status text not null default 'PLANNED',
  notes text,
  created_by_user_id uuid references users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  constraint ck_project_budget_items_status check (status in ('PLANNED','QUOTED','COMMITTED','PARTIALLY_PAID','PAID','CANCELLED')),
  constraint ck_project_budget_items_currency check (char_length(currency) = 3 and currency = upper(currency)),
  constraint ck_project_budget_items_amounts_non_negative check (planned_amount >= 0 and committed_amount >= 0 and actual_amount >= 0 and paid_amount >= 0),
  constraint ck_project_budget_items_paid_not_over_committed_or_actual check (paid_amount <= case when actual_amount > 0 then actual_amount else committed_amount end),
  constraint ck_project_budget_items_status_amount_consistency check (
    (status not in ('PLANNED','QUOTED') or paid_amount = 0)
    and (status <> 'PARTIALLY_PAID' or (paid_amount > 0 and paid_amount < case when actual_amount > 0 then actual_amount else committed_amount end))
    and (status <> 'PAID' or (case when actual_amount > 0 then actual_amount else committed_amount end > 0 and paid_amount = case when actual_amount > 0 then actual_amount else committed_amount end))
  )
);

create index idx_project_budget_categories_project on project_budget_categories(project_id);
create index idx_project_budget_categories_project_order on project_budget_categories(project_id, sort_order, name);
create index idx_project_budget_items_project on project_budget_items(project_id);
create index idx_project_budget_items_project_status on project_budget_items(project_id, status);
create index idx_project_budget_items_project_category on project_budget_items(project_id, category);
create index idx_project_budget_items_project_due_date on project_budget_items(project_id, due_date) where due_date is not null;
create index idx_project_budget_items_category_id on project_budget_items(category_id) where category_id is not null;
create index idx_project_budget_items_vendor on project_budget_items(vendor_id) where vendor_id is not null;
create index idx_project_budget_items_created_by on project_budget_items(created_by_user_id) where created_by_user_id is not null;
create index idx_project_budget_items_project_actual on project_budget_items(project_id, actual_amount);

create table notification_preferences (
  project_id uuid primary key references projects(id) on delete cascade,
  whatsapp_enabled boolean not null default false,
  email_fallback_enabled boolean not null default true,
  meeting_updates boolean not null default true,
  invite_updates boolean not null default true,
  budget_updates boolean not null default false,
  updated_at timestamptz default now()
);

create table notifications (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  recipient_user_id uuid references users(id),
  recipient_contact text,
  channel text not null default 'email' check (channel in ('whatsapp','email')),
  provider text not null default 'resend',
  subject text,
  body text not null,
  status text not null default 'prepared' check (status in ('prepared','sent','failed','retry_scheduled')),
  provider_payload jsonb not null default '{}'::jsonb,
  attempts integer not null default 0,
  max_attempts integer not null default 3,
  last_error text,
  next_retry_at timestamptz,
  prepared_at timestamptz default now(),
  sent_at timestamptz,
  created_at timestamptz default now()
);

create table invites (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  contact text not null,
  role_assigned text not null check (role_assigned in ('OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER','FAMILY_VIEWER','GUEST_VIEWER')),
  permissions jsonb not null default '{"permissions": []}'::jsonb,
  budget_visibility_mode text not null default 'NO_ACCESS' check (budget_visibility_mode in ('FULL_ACCESS','SUMMARY_ACCESS','CONTRIBUTION_ONLY','NO_ACCESS')),
  token text unique not null,
  status text not null default 'pending' check (status in ('pending','accepted','expired','cancelled')),
  delivery_channel text not null default 'email' check (delivery_channel in ('whatsapp','email')),
  sent_count integer not null default 1,
  opened_count integer not null default 0,
  accepted_user_id uuid references users(id),
  expires_at timestamptz not null,
  last_sent_at timestamptz,
  opened_at timestamptz,
  accepted_at timestamptz,
  cancelled_at timestamptz,
  created_at timestamptz default now()
);

create table guest_invites (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  guest_name text not null,
  email text,
  phone text,
  invitation_card_url text,
  token text unique not null,
  status text not null default 'draft' check (status in ('draft','sent','responded','cancelled')),
  attendance_status text not null default 'pending' check (attendance_status in ('pending','accepted','declined','cancelled','confirmed','rejected')),
  sent_count integer not null default 0,
  last_sent_at timestamptz,
  responded_at timestamptz,
  notes text,
  created_at timestamptz default now(),
  check (email is not null or phone is not null)
);


create table project_guests (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  first_name text not null,
  last_name text,
  display_name text not null,
  email text,
  phone text,
  category text,
  group_name text,
  notes text,
  invitation_card_url text,
  invitation_status text not null default 'NOT_SENT' check (invitation_status in ('NOT_SENT','SENT','OPENED','RESPONDED')),
  rsvp_status text not null default 'PENDING' check (rsvp_status in ('PENDING','ATTENDING','NOT_ATTENDING')),
  rsvp_responded_at timestamptz,
  rsvp_attendee_count integer not null default 1,
  rsvp_note text,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  check (email is not null or phone is not null),
  constraint ck_project_guests_rsvp_attendee_count check (rsvp_attendee_count >= 0)
);

create table project_guest_invitations (
  id uuid primary key default gen_random_uuid(),
  project_guest_id uuid not null references project_guests(id) on delete cascade,
  project_id uuid not null references projects(id) on delete cascade,
  recipient_email text not null,
  recipient_name text not null,
  token text not null unique,
  status text not null default 'SENT' check (status in ('SENT','OPENED','RESPONDED','FAILED','CANCELLED')),
  sent_at timestamptz,
  opened_at timestamptz,
  responded_at timestamptz,
  notification_id uuid,
  provider_reference text,
  created_at timestamptz not null default now(),
  check (recipient_email <> '')
);

create table vendor_profiles (
  user_id uuid primary key references users(id) on delete cascade,
  business_name text not null,
  category text not null,
  category_aliases json not null default '[]',
  search_keywords json not null default '[]',
  listing_priority integer not null default 0,
  contact_email text,
  contact_phone text,
  location text,
  bio text,
  payment_details text,
  status text not null default 'active' check (status in ('active','hidden','suspended')),
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table vendor_portfolio_items (
  id uuid primary key default gen_random_uuid(),
  vendor_user_id uuid not null references vendor_profiles(user_id) on delete cascade,
  title text not null,
  image_url text not null,
  description text,
  created_at timestamptz default now()
);

create table vendor_bookings (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  vendor_user_id uuid not null references vendor_profiles(user_id) on delete cascade,
  requested_by uuid not null references users(id),
  status text not null default 'requested' check (status in ('requested','meeting_requested','meeting_scheduled','booked','declined','completed','cancelled')),
  meeting_requested_at timestamptz,
  meeting_notes text,
  quoted_amount numeric(12, 2) not null default 0,
  agreed_amount numeric(12, 2) not null default 0,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  unique(project_id, vendor_user_id)
);

create table vendor_payments (
  id uuid primary key default gen_random_uuid(),
  booking_id uuid not null references vendor_bookings(id) on delete cascade,
  amount numeric(12, 2) not null default 0,
  received_at date,
  payment_method text,
  payment_reference text,
  notes text,
  created_at timestamptz default now(),
  check (amount >= 0)
);

create table meetings (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  type text not null,
  title text not null,
  agenda text,
  notes text,
  decisions_log text,
  status text not null default 'scheduled' check (status in ('scheduled','completed','cancelled')),
  scheduled_time timestamptz not null,
  created_by uuid not null references users(id),
  updated_at timestamptz,
  created_at timestamptz default now()
);

create table meeting_rsvp (
  id uuid primary key default gen_random_uuid(),
  meeting_id uuid not null references meetings(id) on delete cascade,
  user_id uuid not null references users(id),
  status text not null check (status in ('accepted','declined','tentative')),
  comment text,
  responded_at timestamptz default now(),
  unique(meeting_id, user_id)
);

create table tasks (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  title text not null,
  description text,
  assigned_to uuid references users(id),
  created_by_user_id uuid references users(id),
  status text not null default 'TODO' check (status in ('TODO','IN_PROGRESS','DONE','CANCELLED')),
  priority text not null default 'MEDIUM' check (priority in ('LOW','MEDIUM','HIGH','URGENT')),
  category text not null default 'GENERAL' check (category in ('GENERAL','PROGRAM','FINANCE','GUESTS','VENDORS','LOGISTICS','VENUE','DECOR','COMMUNICATION','FAMILY','COMMITTEE')),
  due_date date,
  completed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  constraint ck_tasks_completed_at_status check (status = 'DONE' or completed_at is null)
);

create or replace function public.set_task_timestamps()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  if new.status = 'DONE' and (tg_op = 'INSERT' or old.status is distinct from 'DONE') then
    new.completed_at := coalesce(new.completed_at, now());
  elsif new.status <> 'DONE' then
    new.completed_at := null;
  end if;

  if tg_op = 'UPDATE' then
    new.updated_at := now();
  end if;

  return new;
end;
$$;

create trigger trg_tasks_set_timestamps
before insert or update of status, title, description, priority, category, assigned_to, due_date
on public.tasks
for each row
execute function public.set_task_timestamps();

create table budgets (
  project_id uuid primary key references projects(id) on delete cascade,
  total numeric(12, 2) not null default 0,
  spent numeric(12, 2) not null default 0,
  check (total >= 0 and spent >= 0)
);

create table budget_line_items (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  category text not null,
  description text not null,
  item_name text,
  unit_cost numeric(12, 2) not null default 0,
  quantity numeric(12, 2) not null default 1,
  total_cost numeric(12, 2) not null default 0,
  deposited_amount numeric(12, 2) not null default 0,
  balance numeric(12, 2) not null default 0,
  next_deposit_date date,
  payment_details text,
  estimated_amount numeric(12, 2) not null default 0,
  actual_amount numeric(12, 2) not null default 0,
  status text not null default 'planned' check (status in ('planned','approved','paid','cancelled')),
  created_at timestamptz default now(),
  check (estimated_amount >= 0 and actual_amount >= 0 and unit_cost >= 0 and quantity >= 0 and total_cost >= 0 and deposited_amount >= 0 and balance >= 0)
);

create table budget_proposals (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  proposed_by uuid not null references users(id),
  title text not null,
  description text,
  amount numeric(12, 2) not null default 0,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  reviewed_by uuid references users(id),
  reviewed_at timestamptz,
  created_at timestamptz default now(),
  check (amount >= 0)
);

create table contributions (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  contributor text not null,
  pledged numeric(12, 2) not null default 0,
  paid numeric(12, 2) not null default 0,
  status text not null default 'pledged',
  check (pledged >= 0 and paid >= 0)
);

create table testimonials (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  type text not null,
  url text not null,
  caption text
);

create index idx_staff_members_user_status on staff_members(user_id, status);
create index idx_customer_account_members_user on customer_account_members(user_id, status);
create index idx_customer_account_members_account on customer_account_members(customer_account_id, status);
create unique index uq_customer_account_one_active_owner on customer_account_members(customer_account_id) where role = 'OWNER' and status = 'ACTIVE';
create index idx_account_entitlements_account_key on account_entitlements(customer_account_id, key, status);
create unique index uq_account_entitlements_subscription_key on account_entitlements(customer_account_id, key, (metadata->>'subscription_id')) where metadata ? 'subscription_id';
create index idx_entitlement_definitions_status on entitlement_definitions(status);
create index idx_package_plans_public_status on package_plans(is_public, status, display_order);
create index idx_package_prices_plan_status on package_prices(package_plan_id, status, starts_at, ends_at);
create index idx_package_entitlement_grants_plan on package_entitlement_grants(package_plan_id);
create index idx_package_entitlement_grants_key on package_entitlement_grants(entitlement_key);
create index idx_billing_customers_account on billing_customers(customer_account_id, status);
create index idx_customer_subscriptions_account_status on customer_subscriptions(customer_account_id, status);
create index idx_customer_subscriptions_period_end on customer_subscriptions(current_period_end);
create index idx_payment_transactions_account_status on payment_transactions(customer_account_id, status);
create index idx_payment_transactions_subscription on payment_transactions(subscription_id);
create index idx_payment_events_reference on payment_events(provider, provider_reference);
create index idx_marketing_access_tokens_code_status on marketing_access_tokens(code, status);
create index idx_marketing_token_redemptions_account on marketing_access_token_redemptions(customer_account_id);
create index idx_auth_challenges_contact_status on auth_challenges(contact, status, requested_at);
create index idx_audit_logs_actor_action on audit_logs(actor_user_id, action, created_at);
create index idx_audit_logs_project_action on audit_logs(project_id, action, created_at);
create index idx_project_settings_project on project_settings(project_id);
create index idx_projects_customer_account on projects(customer_account_id);
create index idx_project_members_project_user on project_members(project_id, user_id);
create index idx_project_links_primary on project_links(primary_project_id);
create index idx_project_links_linked on project_links(linked_project_id);
create index idx_participants_project on participants(project_id);
create index idx_vendors_project on vendors(project_id);
create index idx_vendors_project_status on vendors(project_id, status);
create index idx_vendors_project_payment_status on vendors(project_id, payment_status);
create index idx_vendors_project_category on vendors(project_id, category);
create index idx_vendors_project_email on vendors(project_id, email) where email is not null;
create index idx_notifications_project_status on notifications(project_id, status);
create index idx_notifications_next_retry on notifications(next_retry_at) where next_retry_at is not null;
create index idx_invites_project on invites(project_id);
create index idx_guest_invites_project on guest_invites(project_id);
create index idx_guest_invites_token on guest_invites(token);
create index idx_guest_invites_attendance on guest_invites(project_id, attendance_status);

create index idx_project_guests_project on project_guests(project_id);
create index idx_project_guests_invitation_status on project_guests(project_id, invitation_status);
create index idx_project_guests_rsvp_status on project_guests(project_id, rsvp_status);
create index idx_project_guests_email on project_guests(project_id, lower(email)) where email is not null;
create index idx_project_guests_category_group on project_guests(project_id, category, group_name);
create index idx_project_guest_invitations_guest on project_guest_invitations(project_guest_id);
create index idx_project_guest_invitations_project on project_guest_invitations(project_id, status);
create index idx_project_guest_invitations_token on project_guest_invitations(token);
create index idx_vendor_profiles_category_status on vendor_profiles(category, status);
create index idx_vendor_portfolio_vendor on vendor_portfolio_items(vendor_user_id);
create index idx_vendor_bookings_project on vendor_bookings(project_id);
create index idx_vendor_bookings_vendor on vendor_bookings(vendor_user_id);
create index idx_vendor_payments_booking on vendor_payments(booking_id);
create index idx_meetings_project_time on meetings(project_id, scheduled_time);
create index idx_tasks_project on tasks(project_id);
create index idx_tasks_project_status on tasks(project_id, status);
create index idx_tasks_project_priority on tasks(project_id, priority);
create index idx_tasks_project_category on tasks(project_id, category);
create index idx_tasks_project_assignee on tasks(project_id, assigned_to);
create index idx_tasks_project_due_date on tasks(project_id, due_date);
create index idx_budget_line_items_project on budget_line_items(project_id);
create index idx_budget_proposals_project on budget_proposals(project_id);
create index idx_contributions_project on contributions(project_id);
create index idx_testimonials_project on testimonials(project_id);

comment on table public.users is 'Application profile table mapped to Supabase Auth. Password hashes live only in auth.users, never in public.users.';

create or replace function public.sync_auth_user_profile()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
  requested_account_type text;
begin
  requested_account_type := upper(coalesce(new.raw_user_meta_data ->> 'account_type', 'EVENT_OWNER'));
  if requested_account_type not in ('EVENT_OWNER', 'SERVICE_PROVIDER') then
    requested_account_type := 'EVENT_OWNER';
  end if;

  insert into public.users (id, name, phone, email, account_type, status, deleted_at)
  values (
    new.id,
    coalesce(new.raw_user_meta_data ->> 'name', new.raw_user_meta_data ->> 'full_name'),
    new.phone,
    new.email,
    requested_account_type,
    'ACTIVE',
    null
  )
  on conflict (id) do update
  set
    name = coalesce(public.users.name, excluded.name),
    phone = coalesce(public.users.phone, excluded.phone),
    email = coalesce(public.users.email, excluded.email);

  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert or update on auth.users
  for each row execute function public.sync_auth_user_profile();

create or replace function public.is_platform_admin(required_permission text default null)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select exists (
    select 1
    from public.staff_members sm
    join public.users u on u.id = sm.user_id
    where sm.user_id = auth.uid()
      and sm.status = 'active'
      and u.status = 'ACTIVE'
      and u.deleted_at is null
      and (
        sm.role = 'SUPER_ADMIN'
        or required_permission is null
        or (sm.permissions -> 'permissions') ? required_permission
      )
  );
$$;

create or replace function public.write_audit_log(
  actor_user_id uuid,
  project_id uuid,
  action text,
  metadata jsonb default '{}'::jsonb
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  audit_id uuid;
begin
  insert into public.audit_logs (actor_user_id, project_id, action, metadata)
  values (actor_user_id, project_id, action, coalesce(metadata, '{}'::jsonb))
  returning id into audit_id;

  return audit_id;
end;
$$;

create or replace function public.create_notification(
  project_id uuid,
  recipient_user_id uuid,
  recipient_contact text,
  channel text,
  provider text,
  subject text,
  body text,
  provider_payload jsonb,
  max_attempts integer default 3
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  notification_id uuid;
begin
  if not public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) then
    raise insufficient_privilege using message = 'Insufficient project permissions to create notifications';
  end if;

  insert into public.notifications (
    project_id,
    recipient_user_id,
    recipient_contact,
    channel,
    provider,
    subject,
    body,
    provider_payload,
    max_attempts
  )
  values (
    project_id,
    recipient_user_id,
    recipient_contact,
    channel,
    provider,
    subject,
    body,
    coalesce(provider_payload, '{}'::jsonb),
    coalesce(max_attempts, 3)
  )
  returning id into notification_id;

  return notification_id;
end;
$$;

create or replace function public.create_project_with_owner(
  project_type text,
  project_title text,
  owner_user_id uuid,
  partner_user_id uuid default null,
  event_date date default null
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  project_id uuid;
  account_id uuid;
  entitlement_id uuid;
  entitlement_quantity integer;
  entitlement_used integer;
begin
  if owner_user_id <> auth.uid() then
    raise insufficient_privilege using message = 'Project owner must match authenticated user';
  end if;

  select cam.customer_account_id
    into account_id
  from public.customer_account_members cam
  join public.customer_accounts ca on ca.id = cam.customer_account_id
  where cam.user_id = owner_user_id
    and cam.role = 'OWNER'
    and cam.status = 'ACTIVE'
    and ca.status in ('LEAD','ACTIVE')
  order by ca.created_at asc
  limit 1;

  if account_id is null then
    insert into public.customer_accounts (name, status)
    select coalesce(nullif(u.name, ''), u.email, u.phone, 'Ellenor Events Customer') || ' Account', 'ACTIVE'
    from public.users u
    where u.id = owner_user_id
    returning id into account_id;

    insert into public.customer_account_members (customer_account_id, user_id, role, status)
    values (account_id, owner_user_id, 'OWNER', 'ACTIVE');
  end if;

  select ae.id, ae.quantity, ae.used_quantity
    into entitlement_id, entitlement_quantity, entitlement_used
  from public.account_entitlements ae
  where ae.customer_account_id = account_id
    and ae.key = 'events'
    and ae.status = 'ACTIVE'
    and (ae.starts_at is null or ae.starts_at <= now())
    and (ae.expires_at is null or ae.expires_at > now())
    and (ae.quantity is null or ae.used_quantity + 1 <= ae.quantity)
  order by
    case
      when upper(coalesce(ae.metadata->>'source', '')) = 'PAID' then 1
      when upper(coalesce(ae.metadata->>'source', '')) = 'MARKETING' then 2
      when coalesce((ae.metadata->>'compatibility')::boolean, false) = true then 9
      else 5
    end,
    ae.created_at asc,
    ae.id asc
  limit 1;

  if entitlement_id is null then
    raise insufficient_privilege using message = 'No active events entitlement is available for this customer account';
  end if;

  insert into public.projects (customer_account_id, type, title, owner_user_id, partner_user_id, event_date, status)
  values (account_id, project_type, project_title, owner_user_id, partner_user_id, event_date, 'active')
  returning id into project_id;

  insert into public.project_members (project_id, user_id, role, permissions_level, budget_visibility_mode)
  values (project_id, owner_user_id, 'OWNER', 'admin', 'FULL_ACCESS');

  insert into public.project_settings (project_id)
  values (project_id);

  update public.account_entitlements
  set used_quantity = used_quantity + 1,
      updated_at = now()
  where id = entitlement_id;

  return project_id;
end;
$$;

alter table project_guests enable row level security;
alter table project_guest_invitations enable row level security;

create policy project_guests_select_planning_team on project_guests
  for select
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']));

create policy project_guests_mutate_guest_managers on project_guests
  for all
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']))
  with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']));

create policy project_guest_invitations_select_planning_team on project_guest_invitations
  for select
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']));

create policy project_guest_invitations_mutate_guest_managers on project_guest_invitations
  for all
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']))
  with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']));

alter table project_budget_categories enable row level security;
alter table project_budget_items enable row level security;
alter table project_vendors enable row level security;

create policy project_vendors_select_members on project_vendors
  for select
  using (public.is_project_member(project_id));

create policy project_vendors_insert_vendor_managers on project_vendors
  for insert
  with check (public.has_project_permission(project_id, 'vendors.manage'));

create policy project_vendors_update_vendor_managers on project_vendors
  for update
  using (public.has_project_permission(project_id, 'vendors.manage'))
  with check (public.has_project_permission(project_id, 'vendors.manage'));

create policy project_vendors_delete_vendor_managers on project_vendors
  for delete
  using (public.has_project_permission(project_id, 'vendors.manage'));

create policy project_budget_categories_select_members on project_budget_categories
  for select
  using (public.is_project_member(project_id));

create policy project_budget_categories_insert_budget_managers on project_budget_categories
  for insert
  with check (public.has_project_permission(project_id, 'budget.edit'));

create policy project_budget_categories_update_budget_managers on project_budget_categories
  for update
  using (public.has_project_permission(project_id, 'budget.edit'))
  with check (public.has_project_permission(project_id, 'budget.edit'));

create policy project_budget_categories_delete_budget_managers on project_budget_categories
  for delete
  using (public.has_project_permission(project_id, 'budget.edit'));

create policy project_budget_items_select_members on project_budget_items
  for select
  using (public.is_project_member(project_id));

create policy project_budget_items_insert_budget_managers on project_budget_items
  for insert
  with check (public.has_project_permission(project_id, 'budget.edit'));

create policy project_budget_items_update_budget_managers on project_budget_items
  for update
  using (public.has_project_permission(project_id, 'budget.edit'))
  with check (public.has_project_permission(project_id, 'budget.edit'));

create policy project_budget_items_delete_budget_managers on project_budget_items
  for delete
  using (public.has_project_permission(project_id, 'budget.edit'));

create table project_communications (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  author_user_id uuid not null references users(id),
  title text not null,
  body text not null,
  communication_type text not null default 'UPDATE',
  priority text not null default 'NORMAL',
  audience_mode text not null default 'ALL_MEMBERS',
  is_pinned boolean not null default false,
  is_archived boolean not null default false,
  published_at timestamptz not null default now(),
  expires_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  archived_at timestamptz,
  constraint uq_project_communications_id_project unique (id, project_id),
  constraint ck_project_communications_title check (length(trim(title)) between 3 and 180),
  constraint ck_project_communications_body check (length(trim(body)) between 1 and 10000),
  constraint ck_project_communications_type check (communication_type in ('ANNOUNCEMENT','UPDATE','REMINDER','PLANNING_NOTE')),
  constraint ck_project_communications_priority check (priority in ('NORMAL','IMPORTANT','URGENT')),
  constraint ck_project_communications_audience check (audience_mode in ('ALL_MEMBERS','SELECTED_MEMBERS'))
);

create table project_communication_recipients (
  id uuid primary key default gen_random_uuid(),
  communication_id uuid not null references project_communications(id) on delete cascade,
  project_id uuid not null references projects(id) on delete cascade,
  recipient_user_id uuid not null references users(id) on delete cascade,
  created_at timestamptz not null default now(),
  constraint uq_project_communication_recipient unique (communication_id, recipient_user_id),
  constraint fk_project_communication_recipient_communication foreign key (communication_id, project_id) references project_communications(id, project_id) on delete cascade,
  constraint fk_project_communication_recipient_membership foreign key (project_id, recipient_user_id)
    references project_members(project_id, user_id) on delete cascade
);

create table project_communication_reads (
  id uuid primary key default gen_random_uuid(),
  communication_id uuid not null references project_communications(id) on delete cascade,
  project_id uuid not null references projects(id) on delete cascade,
  user_id uuid not null references users(id) on delete cascade,
  read_at timestamptz not null default now(),
  constraint uq_project_communication_read unique (communication_id, user_id),
  constraint fk_project_communication_read_communication foreign key (communication_id, project_id) references project_communications(id, project_id) on delete cascade,
  constraint fk_project_communication_read_membership foreign key (project_id, user_id)
    references project_members(project_id, user_id) on delete cascade
);

create index idx_project_communications_project_created on project_communications(project_id, created_at desc);
create index idx_project_communications_project_active on project_communications(project_id, is_archived, is_pinned);
create index idx_project_communications_project_type on project_communications(project_id, communication_type);
create index idx_project_communications_project_expires on project_communications(project_id, expires_at);
create index idx_project_communication_recipients_project_user on project_communication_recipients(project_id, recipient_user_id);
create index idx_project_communication_reads_project_user on project_communication_reads(project_id, user_id);

create or replace function public.prevent_communication_author_change()
returns trigger language plpgsql set search_path = public as $$
begin
  if tg_op = 'UPDATE' and new.author_user_id is distinct from old.author_user_id then
    raise exception 'Communication authorship cannot be changed';
  end if;
  return new;
end;
$$;

create trigger trg_prevent_communication_author_change
before update on project_communications
for each row execute function public.prevent_communication_author_change();

create or replace function public.can_manage_project_communications(target_project_id uuid)
returns boolean language sql security definer set search_path = public stable as $$
  select public.has_project_role(target_project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR'])
    or public.has_project_permission(target_project_id, 'communications.manage');
$$;

create or replace function public.can_view_project_communication(target_communication_id uuid)
returns boolean language plpgsql security definer set search_path = public stable as $$
declare
  target_project_id uuid;
  target_author_user_id uuid;
  target_type text;
  target_audience text;
  target_expires_at timestamptz;
  member_role text;
begin
  select pc.project_id, pc.author_user_id, pc.communication_type, pc.audience_mode, pc.expires_at
    into target_project_id, target_author_user_id, target_type, target_audience, target_expires_at
  from public.project_communications pc where pc.id = target_communication_id;
  if target_project_id is null then return false; end if;
  select pm.role into member_role from public.project_members pm
  where pm.project_id = target_project_id and pm.user_id = auth.uid();
  if member_role is null then return false; end if;
  if target_author_user_id = auth.uid() or public.can_manage_project_communications(target_project_id) then return true; end if;
  if target_expires_at is not null and target_expires_at <= now() then return false; end if;
  if target_type = 'PLANNING_NOTE' and member_role not in ('OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER') then return false; end if;
  if target_audience = 'ALL_MEMBERS' then return member_role <> 'GUEST_VIEWER'; end if;
  return exists (select 1 from public.project_communication_recipients pcr where pcr.communication_id = target_communication_id and pcr.recipient_user_id = auth.uid());
end;
$$;

alter table project_communications enable row level security;
alter table project_communication_recipients enable row level security;
alter table project_communication_reads enable row level security;

create policy project_communications_select_visible on project_communications for select using (public.can_view_project_communication(id));
create policy project_communications_insert_managers on project_communications for insert with check (public.can_manage_project_communications(project_id) and author_user_id = auth.uid());
create policy project_communications_update_managers on project_communications for update using (public.can_manage_project_communications(project_id)) with check (public.can_manage_project_communications(project_id));
create policy project_communication_recipients_select_visible on project_communication_recipients for select using ((public.can_manage_project_communications(project_id) and public.can_view_project_communication(communication_id)) or (recipient_user_id = auth.uid() and public.can_view_project_communication(communication_id)));
create policy project_communication_recipients_insert_managers on project_communication_recipients for insert with check (public.can_manage_project_communications(project_id) and exists (select 1 from project_communications pc where pc.id = communication_id and pc.project_id = project_communication_recipients.project_id) and exists (select 1 from project_members pm where pm.project_id = project_communication_recipients.project_id and pm.user_id = project_communication_recipients.recipient_user_id and pm.role <> 'GUEST_VIEWER'));
create policy project_communication_reads_select_own on project_communication_reads for select using ((user_id = auth.uid() and public.can_view_project_communication(communication_id)) or (public.can_manage_project_communications(project_id) and public.can_view_project_communication(communication_id)));
create policy project_communication_reads_insert_own on project_communication_reads for insert with check (user_id = auth.uid() and public.can_view_project_communication(communication_id));
create policy project_communication_reads_update_own on project_communication_reads for update using (user_id = auth.uid() and public.can_view_project_communication(communication_id)) with check (user_id = auth.uid() and public.can_view_project_communication(communication_id));
create policy project_communication_reads_delete_own on project_communication_reads for delete using (user_id = auth.uid() and public.can_view_project_communication(communication_id));

create table project_documents (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  uploaded_by_user_id uuid not null references users(id),
  original_filename text not null,
  storage_path text not null unique,
  mime_type text not null,
  file_size_bytes bigint not null,
  category text not null default 'OTHER',
  description text,
  is_archived boolean not null default false,
  archived_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  constraint ck_project_documents_filename check (length(trim(original_filename)) between 1 and 255),
  constraint ck_project_documents_storage_path check (storage_path like 'projects/%/documents/%/%'),
  constraint ck_project_documents_size check (file_size_bytes > 0 and file_size_bytes <= 10485760),
  constraint ck_project_documents_category check (category in ('INVITATION','CONTRACT','QUOTATION','INVOICE','RECEIPT','VENUE','PLANNING','FAMILY','COMMITTEE','OTHER'))
);

create index idx_project_documents_project_active on project_documents(project_id, is_archived, created_at desc);
create index idx_project_documents_project_category on project_documents(project_id, category);
create index idx_project_documents_project_uploader on project_documents(project_id, uploaded_by_user_id);
create index idx_project_documents_filename on project_documents(project_id, lower(original_filename));

alter table project_documents enable row level security;
create policy project_documents_select_members on project_documents for select using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER','FAMILY_VIEWER']));
create policy project_documents_insert_managers on project_documents for insert with check ((public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']) or public.has_project_permission(project_id, 'documents.manage')) and uploaded_by_user_id = auth.uid());
create policy project_documents_update_managers on project_documents for update using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']) or public.has_project_permission(project_id, 'documents.manage')) with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']) or public.has_project_permission(project_id, 'documents.manage'));
create policy project_documents_delete_managers on project_documents for delete using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']) or public.has_project_permission(project_id, 'documents.manage'));

-- Event meetings collaboration extensions
alter table meetings
  add column category text not null default 'PLANNING',
  add column description text,
  add column location text,
  add column meeting_link text,
  add column start_at timestamptz,
  add column end_at timestamptz,
  add column timezone text,
  add column completed_at timestamptz,
  add column cancelled_at timestamptz,
  add column updated_by_user_id uuid references users(id);
alter table meetings add constraint uq_meetings_id_project unique (id, project_id);
alter table project_documents add constraint uq_project_documents_id_project unique (id, project_id);
alter table tasks add column meeting_id uuid;
alter table tasks add constraint fk_tasks_meeting_project foreign key (meeting_id, project_id) references meetings(id, project_id) on delete set null;

create table meeting_participants (
  id uuid primary key default gen_random_uuid(),
  meeting_id uuid not null,
  project_id uuid not null references projects(id) on delete cascade,
  user_id uuid not null,
  attendance_status text not null default 'INVITED',
  responded_at timestamptz,
  created_at timestamptz not null default now(),
  constraint uq_meeting_participant_user unique (meeting_id, user_id),
  constraint fk_meeting_participant_meeting_project foreign key (meeting_id, project_id) references meetings(id, project_id) on delete cascade,
  constraint fk_meeting_participant_project_member foreign key (project_id, user_id) references project_members(project_id, user_id) on delete cascade,
  constraint ck_meeting_participant_status check (attendance_status in ('INVITED','ACCEPTED','DECLINED','TENTATIVE'))
);
create table meeting_agenda_items (
  id uuid primary key default gen_random_uuid(), meeting_id uuid not null, project_id uuid not null references projects(id) on delete cascade,
  title text not null, description text, sort_order integer not null default 0, owner_user_id uuid,
  created_at timestamptz not null default now(), updated_at timestamptz,
  constraint fk_meeting_agenda_meeting_project foreign key (meeting_id, project_id) references meetings(id, project_id) on delete cascade,
  constraint fk_meeting_agenda_owner_member foreign key (project_id, owner_user_id) references project_members(project_id, user_id) on delete set null
);
create table meeting_decisions (
  id uuid primary key default gen_random_uuid(), meeting_id uuid not null, project_id uuid not null references projects(id) on delete cascade,
  decision_text text not null, context text, recorded_by_user_id uuid not null references users(id),
  created_at timestamptz not null default now(), updated_at timestamptz,
  constraint fk_meeting_decision_meeting_project foreign key (meeting_id, project_id) references meetings(id, project_id) on delete cascade
);
create table meeting_documents (
  id uuid primary key default gen_random_uuid(), meeting_id uuid not null, project_id uuid not null references projects(id) on delete cascade,
  document_id uuid not null, created_at timestamptz not null default now(),
  constraint uq_meeting_document unique (meeting_id, document_id),
  constraint fk_meeting_document_meeting_project foreign key (meeting_id, project_id) references meetings(id, project_id) on delete cascade,
  constraint fk_meeting_document_project_document foreign key (document_id, project_id) references project_documents(id, project_id) on delete cascade
);
create index idx_meetings_project_start on meetings(project_id, start_at);
create index idx_meeting_participants_project_meeting on meeting_participants(project_id, meeting_id);
create index idx_meeting_agenda_project_meeting on meeting_agenda_items(project_id, meeting_id, sort_order);
create index idx_meeting_decisions_project_meeting on meeting_decisions(project_id, meeting_id, created_at);
create index idx_meeting_documents_project_meeting on meeting_documents(project_id, meeting_id);
alter table meeting_participants enable row level security;
alter table meeting_agenda_items enable row level security;
alter table meeting_decisions enable row level security;
alter table meeting_documents enable row level security;
create policy meeting_participants_select_members on meeting_participants for select using (public.is_project_member(project_id));
create policy meeting_participants_mutate_managers on meeting_participants for all using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage')) with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage'));
create policy meeting_agenda_select_members on meeting_agenda_items for select using (public.is_project_member(project_id));
create policy meeting_agenda_mutate_managers on meeting_agenda_items for all using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage')) with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage'));
create policy meeting_decisions_select_members on meeting_decisions for select using (public.is_project_member(project_id));
create policy meeting_decisions_mutate_managers on meeting_decisions for all using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage')) with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage'));
create policy meeting_documents_select_members on meeting_documents for select using (public.is_project_member(project_id));
create policy meeting_documents_mutate_managers on meeting_documents for all using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage')) with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER']) or public.has_project_permission(project_id, 'meetings.manage'));

-- Account-lifecycle and provider-security corrections. These definitions mirror
-- the forward correction migration and intentionally preserve existing staff rows.
create or replace function public.is_active_application_user(target_user_id uuid)
returns boolean language sql security definer set search_path = public stable as $$
  select exists (
    select 1 from public.users
    where id = target_user_id and status = 'ACTIVE' and deleted_at is null
  );
$$;

create or replace function public.is_customer_account_member(target_customer_account_id uuid)
returns boolean language sql security definer set search_path = public stable as $$
  select public.is_active_application_user(auth.uid())
    and exists (
      select 1 from public.customer_account_members cam
      where cam.customer_account_id = target_customer_account_id
        and cam.user_id = auth.uid()
        and cam.status = 'ACTIVE'
    );
$$;

create or replace function public.is_super_admin()
returns boolean language sql security definer set search_path = public stable as $$
  select exists (
    select 1 from public.staff_members sm
    join public.users u on u.id = sm.user_id
    where sm.user_id = auth.uid()
      and sm.role = 'SUPER_ADMIN'
      and sm.status = 'active'
      and u.status = 'ACTIVE'
      and u.deleted_at is null
  );
$$;

create or replace function public.is_platform_admin(required_permission text default null)
returns boolean language sql security definer set search_path = public stable as $$
  select exists (
    select 1 from public.staff_members sm
    join public.users u on u.id = sm.user_id
    where sm.user_id = auth.uid()
      and sm.status = 'active'
      and u.status = 'ACTIVE'
      and u.deleted_at is null
      and (
        sm.role = 'SUPER_ADMIN'
        or required_permission is null
        or (sm.permissions -> 'permissions') ? required_permission
      )
  );
$$;

create or replace function public.can_update_own_vendor_profile(target_user_id uuid, next_status text)
returns boolean language sql security definer set search_path = public stable as $$
  select target_user_id = auth.uid()
    and next_status = (select status from public.vendor_profiles where user_id = target_user_id);
$$;

create or replace function public.can_update_own_profile(
  target_user_id uuid,
  next_account_type text,
  next_status text,
  next_deleted_at timestamptz
)
returns boolean language sql security definer set search_path = public stable as $$
  select target_user_id = auth.uid()
    and next_account_type = (select account_type from public.users where id = target_user_id)
    and next_status = (select status from public.users where id = target_user_id)
    and next_deleted_at is not distinct from (select deleted_at from public.users where id = target_user_id);
$$;

revoke all on function public.is_active_application_user(uuid) from public;
grant execute on function public.is_active_application_user(uuid) to authenticated;
revoke all on function public.is_customer_account_member(uuid) from public;
grant execute on function public.is_customer_account_member(uuid) to authenticated;
revoke all on function public.is_super_admin() from public;
grant execute on function public.is_super_admin() to authenticated;
revoke all on function public.is_platform_admin(text) from public;
grant execute on function public.is_platform_admin(text) to authenticated;
revoke all on function public.can_update_own_vendor_profile(uuid, text) from public;
grant execute on function public.can_update_own_vendor_profile(uuid, text) to authenticated;
revoke all on function public.can_update_own_profile(uuid, text, text, timestamptz) from public;
grant execute on function public.can_update_own_profile(uuid, text, text, timestamptz) to authenticated;

alter table public.vendor_profiles enable row level security;
drop policy if exists vendor_profiles_public_read_active on public.vendor_profiles;
create policy vendor_profiles_public_read_active on public.vendor_profiles
  for select using (
    user_id = auth.uid()
    or (
      status = 'active'
      and exists (
        select 1 from public.users u
        where u.id = vendor_profiles.user_id
          and u.account_type = 'SERVICE_PROVIDER'
          and u.status = 'ACTIVE'
          and u.deleted_at is null
      )
    )
  );
drop policy if exists vendor_profiles_self_insert on public.vendor_profiles;
create policy vendor_profiles_self_insert on public.vendor_profiles
  for insert with check (
    user_id = auth.uid()
    and public.is_active_application_user(auth.uid())
    and exists (select 1 from public.users where id = auth.uid() and account_type = 'SERVICE_PROVIDER')
  );
drop policy if exists vendor_profiles_self_update on public.vendor_profiles;
create policy vendor_profiles_self_update on public.vendor_profiles
  for update using (user_id = auth.uid() and public.is_active_application_user(auth.uid()))
  with check (user_id = auth.uid() and public.can_update_own_vendor_profile(user_id, status));
drop policy if exists vendor_profiles_admin_manage on public.vendor_profiles;
create policy vendor_profiles_admin_manage on public.vendor_profiles
  for all using (public.is_platform_admin('admin.vendors.manage'))
  with check (public.is_platform_admin('admin.vendors.manage'));

revoke all on public.vendor_profiles from anon, authenticated;
create or replace view public.vendor_profiles_public as
select vp.user_id, vp.business_name, vp.category, vp.contact_email,
       vp.contact_phone, vp.location, vp.bio, vp.status
from public.vendor_profiles vp
join public.users u on u.id = vp.user_id
where vp.status = 'active'
  and u.account_type = 'SERVICE_PROVIDER'
  and u.status = 'ACTIVE'
  and u.deleted_at is null;
revoke all on public.vendor_profiles_public from public;
grant select on public.vendor_profiles_public to anon, authenticated;

drop policy if exists staff_members_mutate_permission_admins on public.staff_members;
create policy staff_members_mutate_permission_admins on public.staff_members
  for all using (public.is_platform_admin('admin.permissions.manage'))
  with check (
    public.is_platform_admin('admin.permissions.manage')
    and (role <> 'SUPER_ADMIN' or public.is_super_admin())
  );

alter table public.users enable row level security;
drop policy if exists users_insert_self on public.users;
create policy users_insert_self on public.users
  for insert with check (id = auth.uid() and account_type = 'EVENT_OWNER' and status = 'ACTIVE' and deleted_at is null);
drop policy if exists users_update_self on public.users;
create policy users_update_self on public.users
  for update using (id = auth.uid())
  with check (public.can_update_own_profile(id, account_type, status, deleted_at));

alter table public.customer_accounts enable row level security;
alter table public.customer_account_members enable row level security;
alter table public.account_entitlements enable row level security;
alter table public.projects enable row level security;
drop policy if exists customer_accounts_select_members on public.customer_accounts;
create policy customer_accounts_select_members on public.customer_accounts
  for select using (public.is_customer_account_member(id) or public.is_platform_admin('admin.projects.view'));
drop policy if exists customer_account_members_select_members on public.customer_account_members;
create policy customer_account_members_select_members on public.customer_account_members
  for select using (public.is_customer_account_member(customer_account_id) or public.is_platform_admin('admin.projects.view'));
drop policy if exists account_entitlements_select_members on public.account_entitlements;
create policy account_entitlements_select_members on public.account_entitlements
  for select using (public.is_customer_account_member(customer_account_id) or public.is_platform_admin('admin.projects.view'));
drop policy if exists projects_select_account_members on public.projects;
create policy projects_select_account_members on public.projects
  for select using (public.is_customer_account_member(customer_account_id));

alter table public.billing_customers enable row level security;
alter table public.customer_subscriptions enable row level security;
alter table public.payment_transactions enable row level security;
alter table public.payment_events enable row level security;
alter table public.subscription_reminders enable row level security;
alter table public.marketing_access_tokens enable row level security;
alter table public.marketing_access_token_redemptions enable row level security;
drop policy if exists billing_customers_select_members_admins on public.billing_customers;
create policy billing_customers_select_members_admins on public.billing_customers
  for select using (public.is_customer_account_member(customer_account_id) or public.is_platform_admin('admin.billing.view'));
drop policy if exists customer_subscriptions_select_members_admins on public.customer_subscriptions;
create policy customer_subscriptions_select_members_admins on public.customer_subscriptions
  for select using (public.is_customer_account_member(customer_account_id) or public.is_platform_admin('admin.billing.view'));
drop policy if exists payment_transactions_select_members_admins on public.payment_transactions;
create policy payment_transactions_select_members_admins on public.payment_transactions
  for select using (public.is_customer_account_member(customer_account_id) or public.is_platform_admin('admin.billing.view'));
drop policy if exists payment_events_admin_select on public.payment_events;
create policy payment_events_admin_select on public.payment_events
  for select using (public.is_platform_admin('admin.billing.view'));
drop policy if exists subscription_reminders_select_members on public.subscription_reminders;
create policy subscription_reminders_select_members on public.subscription_reminders
  for select using (
    public.is_customer_account_member(customer_account_id)
    or public.is_platform_admin('admin.billing.view')
  );
drop policy if exists marketing_access_tokens_admin_select on public.marketing_access_tokens;
create policy marketing_access_tokens_admin_select on public.marketing_access_tokens
  for select using (public.is_platform_admin('admin.billing.view'));
drop policy if exists marketing_token_redemptions_select_members_admins on public.marketing_access_token_redemptions;
create policy marketing_token_redemptions_select_members_admins on public.marketing_access_token_redemptions
  for select using (public.is_customer_account_member(customer_account_id) or public.is_platform_admin('admin.billing.view'));
drop policy if exists customer_accounts_platform_admin_mutate on public.customer_accounts;
create policy customer_accounts_platform_admin_mutate on public.customer_accounts
  for all using (public.is_platform_admin('admin.projects.manage'))
  with check (public.is_platform_admin('admin.projects.manage'));
drop policy if exists customer_account_members_platform_admin_mutate on public.customer_account_members;
create policy customer_account_members_platform_admin_mutate on public.customer_account_members
  for all using (public.is_platform_admin('admin.projects.manage'))
  with check (public.is_platform_admin('admin.projects.manage'));
drop policy if exists account_entitlements_platform_admin_mutate on public.account_entitlements;
create policy account_entitlements_platform_admin_mutate on public.account_entitlements
  for all using (public.is_platform_admin('admin.projects.manage'))
  with check (public.is_platform_admin('admin.projects.manage'));
drop policy if exists billing_customers_admin_mutate on public.billing_customers;
create policy billing_customers_admin_mutate on public.billing_customers
  for all using (public.is_platform_admin('admin.billing.manage'))
  with check (public.is_platform_admin('admin.billing.manage'));
drop policy if exists customer_subscriptions_admin_mutate on public.customer_subscriptions;
create policy customer_subscriptions_admin_mutate on public.customer_subscriptions
  for all using (public.is_platform_admin('admin.billing.manage'))
  with check (public.is_platform_admin('admin.billing.manage'));
drop policy if exists payment_transactions_admin_mutate on public.payment_transactions;
create policy payment_transactions_admin_mutate on public.payment_transactions
  for all using (public.is_platform_admin('admin.billing.manage'))
  with check (public.is_platform_admin('admin.billing.manage'));
drop policy if exists payment_events_admin_mutate on public.payment_events;
create policy payment_events_admin_mutate on public.payment_events
  for all using (public.is_platform_admin('admin.billing.manage'))
  with check (public.is_platform_admin('admin.billing.manage'));
drop policy if exists marketing_access_tokens_admin_mutate on public.marketing_access_tokens;
create policy marketing_access_tokens_admin_mutate on public.marketing_access_tokens
  for all using (public.is_platform_admin('admin.billing.manage'))
  with check (public.is_platform_admin('admin.billing.manage'));
drop policy if exists marketing_token_redemptions_admin_mutate on public.marketing_access_token_redemptions;
create policy marketing_token_redemptions_admin_mutate on public.marketing_access_token_redemptions
  for all using (public.is_platform_admin('admin.billing.manage'))
  with check (public.is_platform_admin('admin.billing.manage'));

alter table tasks drop constraint fk_tasks_meeting_project;
alter table tasks add constraint fk_tasks_meeting_project foreign key (meeting_id, project_id) references meetings(id, project_id) on delete restrict;
alter table meeting_agenda_items drop constraint fk_meeting_agenda_owner_member;
alter table meeting_agenda_items add constraint fk_meeting_agenda_owner_user foreign key (owner_user_id) references users(id) on delete set null;

create table vendor_services (
  id uuid primary key default gen_random_uuid(),
  vendor_user_id uuid not null references vendor_profiles(user_id) on delete cascade,
  name text not null,
  category text not null,
  description text,
  price_amount numeric(12, 2) not null default 0 check (price_amount >= 0),
  currency text not null default 'UGX',
  price_unit text not null default 'PACKAGE',
  duration_minutes integer check (duration_minutes is null or duration_minutes > 0),
  inclusions jsonb not null default '[]'::jsonb,
  exclusions jsonb not null default '[]'::jsonb,
  optional_extras jsonb not null default '[]'::jsonb,
  image_url text,
  is_active boolean not null default true,
  sort_order integer not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);

create table vendor_packages (
  id uuid primary key default gen_random_uuid(),
  vendor_user_id uuid not null references vendor_profiles(user_id) on delete cascade,
  name text not null,
  description text,
  price_amount numeric(12, 2) not null default 0 check (price_amount >= 0),
  currency text not null default 'UGX',
  price_unit text not null default 'PACKAGE',
  inclusions jsonb not null default '[]'::jsonb,
  exclusions jsonb not null default '[]'::jsonb,
  optional_extras jsonb not null default '[]'::jsonb,
  promotional_label text,
  image_url text,
  is_active boolean not null default true,
  sort_order integer not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);

create table vendor_package_services (
  package_id uuid not null references vendor_packages(id) on delete cascade,
  service_id uuid not null references vendor_services(id) on delete cascade,
  primary key (package_id, service_id)
);

create table vendor_media (
  id uuid primary key default gen_random_uuid(),
  vendor_user_id uuid not null references vendor_profiles(user_id) on delete cascade,
  service_id uuid references vendor_services(id) on delete cascade,
  package_id uuid references vendor_packages(id) on delete cascade,
  media_kind text not null default 'PORTFOLIO' check (media_kind in ('COVER','PROFILE','PORTFOLIO','SERVICE','PACKAGE')),
  media_url text not null,
  alt_text text not null,
  caption text,
  sort_order integer not null default 0,
  is_public boolean not null default true,
  created_at timestamptz not null default now(),
  constraint vendor_media_target_check check (service_id is null or package_id is null)
);

create table vendor_enquiries (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  vendor_user_id uuid not null references vendor_profiles(user_id) on delete cascade,
  requested_by uuid not null references users(id),
  service_id uuid references vendor_services(id) on delete set null,
  package_id uuid references vendor_packages(id) on delete set null,
  subject text not null,
  message text not null,
  status text not null default 'PENDING' check (status in ('PENDING','QUOTED','ACCEPTED','DECLINED','CLOSED')),
  quote_amount numeric(12, 2) check (quote_amount is null or quote_amount >= 0),
  quote_currency text not null default 'UGX',
  quote_notes text,
  responded_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);

create index idx_vendor_services_vendor_active on vendor_services(vendor_user_id, is_active, sort_order);
create index idx_vendor_services_category on vendor_services(category);
create index idx_vendor_packages_vendor_active on vendor_packages(vendor_user_id, is_active, sort_order);
create index idx_vendor_media_vendor_public on vendor_media(vendor_user_id, is_public, sort_order);
create index idx_vendor_enquiries_project on vendor_enquiries(project_id, created_at desc);
create index idx_vendor_enquiries_vendor on vendor_enquiries(vendor_user_id, status, created_at desc);

alter table vendor_services enable row level security;
alter table vendor_packages enable row level security;
alter table vendor_package_services enable row level security;
alter table vendor_media enable row level security;
alter table vendor_enquiries enable row level security;

create unique index if not exists project_guests_project_id_id_uidx on public.project_guests(project_id, id);
create unique index if not exists guest_invitations_project_guest_id_uidx
  on public.project_guest_invitations(project_id, project_guest_id, id);
alter table public.project_guest_invitations
  add column if not exists is_function_invitation boolean not null default false;

create table public.project_functions (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  name varchar(160) not null check (length(trim(name)) > 0),
  function_type varchar(80) not null check (length(trim(function_type)) > 0),
  event_date date,
  starts_at timestamptz,
  ends_at timestamptz,
  venue varchar(240),
  position integer not null default 0 check (position >= 0),
  unique (project_id, id),
  check (ends_at is null or (starts_at is not null and ends_at >= starts_at))
);

create table public.project_function_guests (
  project_id uuid not null,
  function_id uuid not null,
  guest_id uuid not null,
  invitation_id uuid,
  invitation_status varchar(16) not null default 'INVITED'
    check (invitation_status in ('INVITED', 'PREPARED', 'SENT')),
  rsvp_status varchar(16) not null default 'PENDING'
    check (rsvp_status in ('PENDING', 'ATTENDING', 'DECLINED')),
  attendance_status varchar(16) not null default 'NOT_RECORDED'
    check (attendance_status in ('NOT_RECORDED', 'ATTENDED', 'ABSENT')),
  requirements varchar(500),
  responded_at timestamptz,
  primary key (function_id, guest_id),
  foreign key (project_id, function_id) references public.project_functions(project_id, id) on delete cascade,
  foreign key (project_id, guest_id) references public.project_guests(project_id, id) on delete cascade,
  foreign key (project_id, guest_id, invitation_id)
    references public.project_guest_invitations(project_id, project_guest_id, id)
    deferrable initially deferred
);

create index project_function_guests_project_guest_idx on public.project_function_guests(project_id, guest_id);
create index project_function_guests_invitation_idx on public.project_function_guests(invitation_id);

alter table public.project_functions enable row level security;
alter table public.project_function_guests enable row level security;
grant select, insert, update on public.project_functions to authenticated;
grant select, insert, update, delete on public.project_function_guests to authenticated;

create policy functions_read_members on public.project_functions for select to authenticated
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR','COMMITTEE_MEMBER','FAMILY_VIEWER','GUEST_VIEWER']));
create policy functions_write_managers on public.project_functions for all to authenticated
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']))
  with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']));
create policy function_guests_manage on public.project_function_guests for all to authenticated
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']) or public.has_project_permission(project_id, 'guest_invites.manage'))
  with check (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']) or public.has_project_permission(project_id, 'guest_invites.manage'));

alter table public.tasks
  add column function_id uuid,
  add constraint fk_tasks_project_function foreign key (project_id, function_id)
    references public.project_functions(project_id, id) deferrable initially deferred;
create index idx_tasks_project_function on public.tasks(project_id, function_id) where function_id is not null;

alter table public.project_timeline_items
  add column function_id uuid,
  add constraint fk_timeline_project_function foreign key (project_id, function_id)
    references public.project_functions(project_id, id) deferrable initially deferred;
create index idx_timeline_project_function on public.project_timeline_items(project_id, function_id) where function_id is not null;

alter table public.project_budget_items
  add column function_id uuid,
  add constraint fk_budget_items_project_function foreign key (project_id, function_id)
    references public.project_functions(project_id, id) deferrable initially deferred;
create index idx_budget_items_project_function on public.project_budget_items(project_id, function_id) where function_id is not null;

alter table public.project_vendors
  add column provider_user_id uuid references public.vendor_profiles(user_id) on delete set null,
  add constraint uq_project_vendors_provider unique (project_id, provider_user_id),
  add constraint uq_project_vendors_project_id unique (project_id, id);

create table public.project_vendor_functions (
  project_id uuid not null,
  vendor_id uuid not null,
  function_id uuid not null,
  primary key (vendor_id, function_id),
  foreign key (project_id, vendor_id) references public.project_vendors(project_id, id) on delete cascade,
  foreign key (project_id, function_id) references public.project_functions(project_id, id) on delete cascade
);
create index idx_project_vendor_functions_function on public.project_vendor_functions(project_id, function_id);
alter table public.project_vendor_functions enable row level security;
grant select, insert, delete on public.project_vendor_functions to authenticated;

create policy vendor_functions_read_members on public.project_vendor_functions for select to authenticated
  using (public.is_project_member(project_id));
create policy vendor_functions_add_managers on public.project_vendor_functions for insert to authenticated
  with check (public.is_project_member(project_id) and public.has_project_permission(project_id, 'vendors.manage'));
create policy vendor_functions_remove_managers on public.project_vendor_functions for delete to authenticated
  using (public.is_project_member(project_id) and public.has_project_permission(project_id, 'vendors.manage'));

alter table public.vendor_enquiries
  add column approved_at timestamptz,
  add column approved_by uuid references public.users(id),
  add constraint vendor_enquiry_approval_pair check ((approved_at is null) = (approved_by is null)),
  add unique (project_id, vendor_user_id, id);

alter table public.vendor_bookings
  add column enquiry_id uuid unique,
  add unique (project_id, id),
  add constraint booking_enquiry_same_event_provider
    foreign key (project_id, vendor_user_id, enquiry_id)
    references public.vendor_enquiries(project_id, vendor_user_id, id) deferrable initially deferred;

alter table public.project_budget_items
  add column booking_id uuid unique,
  add constraint budget_booking_same_event foreign key (project_id, booking_id)
    references public.vendor_bookings(project_id, id) deferrable initially deferred;

create function public.guard_vendor_quote_approval()
returns trigger language plpgsql set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    if new.status <> 'PENDING' or new.approved_at is not null or new.approved_by is not null
        or new.quote_amount is not null or new.quote_notes is not null then
      raise exception 'Enquiries must start pending' using errcode = '23514';
    end if;
    return new;
  end if;

  if (new.project_id, new.vendor_user_id, new.requested_by, new.subject, new.message)
      is distinct from (old.project_id, old.vendor_user_id, old.requested_by, old.subject, old.message) then
    raise exception 'Enquiry identity cannot be changed' using errcode = '23514';
  end if;
  if old.status = 'ACCEPTED' and
      (new.status, new.quote_amount, new.quote_currency, new.quote_notes, new.approved_at, new.approved_by)
      is distinct from (old.status, old.quote_amount, old.quote_currency, old.quote_notes, old.approved_at, old.approved_by) then
    raise exception 'Accepted quotation terms cannot be changed' using errcode = '23514';
  end if;
  if old.status <> 'ACCEPTED' and new.status = 'ACCEPTED' then
    if old.status <> 'QUOTED' or old.quote_amount is null or new.approved_at is null or new.approved_by is null or
       (new.quote_amount, new.quote_currency, new.quote_notes) is distinct from (old.quote_amount, old.quote_currency, old.quote_notes) or
       (auth.uid() is not null and (new.approved_by is distinct from auth.uid()
         or not public.has_project_role(old.project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']))) then
      raise exception 'Only event planning leads can approve unchanged quotation terms' using errcode = '42501';
    end if;
  elsif old.status <> 'ACCEPTED' then
    if new.approved_at is not null or new.approved_by is not null or
       (auth.uid() is not null and auth.uid() <> old.vendor_user_id and
        (new.status, new.quote_amount, new.quote_currency, new.quote_notes, new.responded_at)
        is distinct from (old.status, old.quote_amount, old.quote_currency, old.quote_notes, old.responded_at)) then
      raise exception 'Only the provider can change unapproved quotation terms' using errcode = '42501';
    end if;
  end if;
  return new;
end;
$$;

create trigger guard_vendor_quote_approval before insert or update on public.vendor_enquiries
for each row execute function public.guard_vendor_quote_approval();

begin;

create table public.supplier_identities (
  id uuid primary key default gen_random_uuid(),
  customer_account_id uuid not null references public.customer_accounts(id),
  provider_user_id uuid references public.vendor_profiles(user_id),
  merged_into_id uuid references public.supplier_identities(id),
  name varchar(180) not null check (length(trim(name)) >= 2),
  category varchar(80) not null,
  aliases jsonb not null default '[]'::jsonb check (jsonb_typeof(aliases) = 'array'),
  created_at timestamptz not null default now(),
  unique (customer_account_id, provider_user_id)
);
create index idx_supplier_identities_account on public.supplier_identities(customer_account_id);
alter table public.supplier_identities enable row level security;
revoke all on public.supplier_identities from anon, authenticated;
grant select on public.supplier_identities to authenticated;
create policy supplier_identities_account_read on public.supplier_identities for select to authenticated
  using (public.is_customer_account_member(customer_account_id));

alter table public.project_vendors add column supplier_identity_id uuid references public.supplier_identities(id);
create index idx_project_vendors_supplier_identity on public.project_vendors(supplier_identity_id);
create unique index uq_project_vendors_supplier_identity on public.project_vendors(project_id, supplier_identity_id)
  where supplier_identity_id is not null;

create function public.guard_supplier_identity_project() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.supplier_identity_id is not null and not exists (
    select 1 from public.supplier_identities s join public.projects p on p.customer_account_id = s.customer_account_id
    where s.id = new.supplier_identity_id and p.id = new.project_id and s.merged_into_id is null
      and (new.provider_user_id is null or s.provider_user_id = new.provider_user_id)
  ) then
    raise exception 'Supplier identity must belong to the event account' using errcode = '23514';
  end if;
  return new;
end;
$$;
create trigger guard_supplier_identity_project before insert or update of project_id, supplier_identity_id, provider_user_id
  on public.project_vendors for each row execute function public.guard_supplier_identity_project();

create function public.guard_project_supplier_account() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.customer_account_id is distinct from old.customer_account_id and exists (
    select 1 from public.project_vendors where project_id = old.id and supplier_identity_id is not null
  ) then
    raise exception 'Cannot move an event with linked supplier identities' using errcode = '23514';
  end if;
  return new;
end;
$$;
create trigger guard_project_supplier_account before update of customer_account_id on public.projects
  for each row execute function public.guard_project_supplier_account();

commit;
begin;

create table public.supplier_claim_invites (
  id uuid primary key default gen_random_uuid(),
  supplier_identity_id uuid not null references public.supplier_identities(id),
  project_id uuid not null,
  vendor_id uuid not null,
  invited_email text not null,
  token_hash text not null unique check (length(token_hash) = 64),
  expires_at timestamptz not null,
  created_by uuid not null references public.users(id),
  claimed_by uuid references public.users(id),
  claimed_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz not null default now(),
  foreign key (project_id, vendor_id) references public.project_vendors(project_id, id),
  check ((claimed_by is null) = (claimed_at is null))
);
create index idx_supplier_claim_identity on public.supplier_claim_invites(supplier_identity_id);
alter table public.supplier_claim_invites enable row level security;
revoke all on public.supplier_claim_invites from anon, authenticated;

commit;
begin;

alter table public.vendor_enquiries
  alter column vendor_user_id drop not null,
  add column project_vendor_id uuid,
  add constraint enquiry_supplier_same_project foreign key (project_id, project_vendor_id)
    references public.project_vendors(project_id, id),
  add constraint enquiry_supplier_kind check ((vendor_user_id is null) <> (project_vendor_id is null)),
  add unique (project_id, project_vendor_id, id);

alter table public.vendor_bookings
  alter column vendor_user_id drop not null,
  add column project_vendor_id uuid,
  add constraint booking_supplier_same_project foreign key (project_id, project_vendor_id)
    references public.project_vendors(project_id, id),
  add constraint booking_supplier_kind check ((vendor_user_id is null) <> (project_vendor_id is null)),
  add constraint booking_manual_enquiry_same_supplier foreign key (project_id, project_vendor_id, enquiry_id)
    references public.vendor_enquiries(project_id, project_vendor_id, id) deferrable initially deferred;

create function public.guard_manual_supplier_quotes() returns trigger
language plpgsql set search_path = public as $$
begin
  if (new.project_vendor_id is not null or (tg_op = 'UPDATE' and old.project_vendor_id is not null))
      and current_user in ('anon', 'authenticated') then
    raise exception 'Manual supplier records must be managed through the event API' using errcode = '42501';
  end if;
  if tg_op = 'UPDATE' and new.project_vendor_id is distinct from old.project_vendor_id then
    raise exception 'Supplier identity cannot be changed' using errcode = '23514';
  end if;
  return new;
end;
$$;
create trigger guard_manual_enquiry before insert or update on public.vendor_enquiries
  for each row execute function public.guard_manual_supplier_quotes();
create trigger guard_manual_booking before insert or update on public.vendor_bookings
  for each row execute function public.guard_manual_supplier_quotes();

create table public.project_vendor_spaces (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null,
  vendor_id uuid not null,
  name varchar(180) not null check (length(trim(name)) >= 2),
  description text,
  capacity integer check (capacity is null or capacity > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz,
  foreign key (project_id, vendor_id) references public.project_vendors(project_id, id) on delete cascade
);
create index idx_project_vendor_spaces_vendor on public.project_vendor_spaces(project_id, vendor_id);
create unique index uq_project_vendor_space_name on public.project_vendor_spaces(vendor_id, lower(trim(name)));
alter table public.project_vendor_spaces enable row level security;
revoke all on public.project_vendor_spaces from anon, authenticated;
grant select on public.project_vendor_spaces to authenticated;
create policy project_vendor_spaces_read on public.project_vendor_spaces for select to authenticated
  using (public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR']));

alter table public.tasks add column project_vendor_id uuid,
  add constraint task_supplier_same_project foreign key (project_id, project_vendor_id)
    references public.project_vendors(project_id, id);
alter table public.project_documents add column project_vendor_id uuid,
  add constraint document_supplier_same_project foreign key (project_id, project_vendor_id)
    references public.project_vendors(project_id, id);
create index idx_tasks_project_supplier on public.tasks(project_id, project_vendor_id);
create index idx_documents_project_supplier on public.project_documents(project_id, project_vendor_id);

commit;
