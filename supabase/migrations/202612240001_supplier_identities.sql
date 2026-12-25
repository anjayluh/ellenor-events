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
