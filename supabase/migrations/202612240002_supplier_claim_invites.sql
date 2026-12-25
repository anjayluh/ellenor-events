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
