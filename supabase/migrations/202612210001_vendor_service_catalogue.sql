begin;

create table if not exists public.vendor_services (
  id uuid primary key default gen_random_uuid(),
  vendor_user_id uuid not null references public.vendor_profiles(user_id) on delete cascade,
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

create table if not exists public.vendor_packages (
  id uuid primary key default gen_random_uuid(),
  vendor_user_id uuid not null references public.vendor_profiles(user_id) on delete cascade,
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

create table if not exists public.vendor_package_services (
  package_id uuid not null references public.vendor_packages(id) on delete cascade,
  service_id uuid not null references public.vendor_services(id) on delete cascade,
  primary key (package_id, service_id)
);

create table if not exists public.vendor_media (
  id uuid primary key default gen_random_uuid(),
  vendor_user_id uuid not null references public.vendor_profiles(user_id) on delete cascade,
  service_id uuid references public.vendor_services(id) on delete cascade,
  package_id uuid references public.vendor_packages(id) on delete cascade,
  media_kind text not null default 'PORTFOLIO' check (media_kind in ('COVER','PROFILE','PORTFOLIO','SERVICE','PACKAGE')),
  media_url text not null,
  alt_text text not null,
  caption text,
  sort_order integer not null default 0,
  is_public boolean not null default true,
  created_at timestamptz not null default now(),
  constraint vendor_media_target_check check (service_id is null or package_id is null)
);

create table if not exists public.vendor_enquiries (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  vendor_user_id uuid not null references public.vendor_profiles(user_id) on delete cascade,
  requested_by uuid not null references public.users(id),
  service_id uuid references public.vendor_services(id) on delete set null,
  package_id uuid references public.vendor_packages(id) on delete set null,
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

create index if not exists idx_vendor_services_vendor_active on public.vendor_services(vendor_user_id, is_active, sort_order);
create index if not exists idx_vendor_services_category on public.vendor_services(category);
create index if not exists idx_vendor_packages_vendor_active on public.vendor_packages(vendor_user_id, is_active, sort_order);
create index if not exists idx_vendor_media_vendor_public on public.vendor_media(vendor_user_id, is_public, sort_order);
create index if not exists idx_vendor_enquiries_project on public.vendor_enquiries(project_id, created_at desc);
create index if not exists idx_vendor_enquiries_vendor on public.vendor_enquiries(vendor_user_id, status, created_at desc);

create or replace function public.validate_vendor_catalogue_owner()
returns trigger
language plpgsql
set search_path = public
as $$
declare
  service_vendor uuid;
  package_vendor uuid;
begin
  if tg_table_name = 'vendor_package_services' then
    select vendor_user_id into service_vendor from public.vendor_services where id = new.service_id;
    select vendor_user_id into package_vendor from public.vendor_packages where id = new.package_id;
    if service_vendor is null or package_vendor is null or service_vendor <> package_vendor then
      raise exception 'Service and package must belong to the same provider';
    end if;
  elsif tg_table_name = 'vendor_media' then
    if new.service_id is not null then
      select vendor_user_id into service_vendor from public.vendor_services where id = new.service_id;
      if service_vendor is null or service_vendor <> new.vendor_user_id then
        raise exception 'Media service must belong to the provider';
      end if;
    end if;
    if new.package_id is not null then
      select vendor_user_id into package_vendor from public.vendor_packages where id = new.package_id;
      if package_vendor is null or package_vendor <> new.vendor_user_id then
        raise exception 'Media package must belong to the provider';
      end if;
    end if;
  end if;
  return new;
end;
$$;

drop trigger if exists vendor_package_services_owner on public.vendor_package_services;
create trigger vendor_package_services_owner
before insert or update on public.vendor_package_services
for each row execute function public.validate_vendor_catalogue_owner();

drop trigger if exists vendor_media_owner on public.vendor_media;
create trigger vendor_media_owner
before insert or update on public.vendor_media
for each row execute function public.validate_vendor_catalogue_owner();

alter table public.vendor_services enable row level security;
alter table public.vendor_packages enable row level security;
alter table public.vendor_package_services enable row level security;
alter table public.vendor_media enable row level security;
alter table public.vendor_enquiries enable row level security;

drop policy if exists vendor_services_public_read_active on public.vendor_services;
create policy vendor_services_public_read_active on public.vendor_services
for select using (
  vendor_user_id = auth.uid()
  or (is_active and exists (
    select 1 from public.vendor_profiles vp
    join public.users u on u.id = vp.user_id
    where vp.user_id = vendor_services.vendor_user_id
      and vp.status = 'active' and u.account_type = 'SERVICE_PROVIDER'
      and u.status = 'ACTIVE' and u.deleted_at is null
  ))
);

drop policy if exists vendor_services_self_mutate on public.vendor_services;
create policy vendor_services_self_mutate on public.vendor_services
for all using (vendor_user_id = auth.uid()) with check (vendor_user_id = auth.uid());

drop policy if exists vendor_packages_public_read_active on public.vendor_packages;
create policy vendor_packages_public_read_active on public.vendor_packages
for select using (
  vendor_user_id = auth.uid()
  or (is_active and exists (
    select 1 from public.vendor_profiles vp
    join public.users u on u.id = vp.user_id
    where vp.user_id = vendor_packages.vendor_user_id
      and vp.status = 'active' and u.account_type = 'SERVICE_PROVIDER'
      and u.status = 'ACTIVE' and u.deleted_at is null
  ))
);

drop policy if exists vendor_packages_self_mutate on public.vendor_packages;
create policy vendor_packages_self_mutate on public.vendor_packages
for all using (vendor_user_id = auth.uid()) with check (vendor_user_id = auth.uid());

drop policy if exists vendor_package_services_public_read on public.vendor_package_services;
create policy vendor_package_services_public_read on public.vendor_package_services
for select using (exists (select 1 from public.vendor_packages p where p.id = package_id and p.is_active));

drop policy if exists vendor_package_services_self_mutate on public.vendor_package_services;
create policy vendor_package_services_self_mutate on public.vendor_package_services
for all using (exists (select 1 from public.vendor_packages p where p.id = package_id and p.vendor_user_id = auth.uid()))
with check (exists (select 1 from public.vendor_packages p where p.id = package_id and p.vendor_user_id = auth.uid()));

drop policy if exists vendor_media_public_read on public.vendor_media;
create policy vendor_media_public_read on public.vendor_media
for select using (
  vendor_user_id = auth.uid()
  or (is_public and exists (
    select 1 from public.vendor_profiles vp
    join public.users u on u.id = vp.user_id
    where vp.user_id = vendor_media.vendor_user_id
      and vp.status = 'active' and u.account_type = 'SERVICE_PROVIDER'
      and u.status = 'ACTIVE' and u.deleted_at is null
  ))
);

drop policy if exists vendor_media_self_mutate on public.vendor_media;
create policy vendor_media_self_mutate on public.vendor_media
for all using (vendor_user_id = auth.uid()) with check (vendor_user_id = auth.uid());

drop policy if exists vendor_enquiries_related_read on public.vendor_enquiries;
create policy vendor_enquiries_related_read on public.vendor_enquiries
for select using (
  requested_by = auth.uid()
  or vendor_user_id = auth.uid()
  or public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR'])
);

drop policy if exists vendor_enquiries_project_insert on public.vendor_enquiries;
create policy vendor_enquiries_project_insert on public.vendor_enquiries
for insert with check (
  requested_by = auth.uid()
  and public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR'])
);

drop policy if exists vendor_enquiries_related_update on public.vendor_enquiries;
create policy vendor_enquiries_related_update on public.vendor_enquiries
for update using (
  requested_by = auth.uid() or vendor_user_id = auth.uid()
  or public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR'])
) with check (
  requested_by = auth.uid() or vendor_user_id = auth.uid()
  or public.has_project_role(project_id, array['OWNER','PARTNER','COMMITTEE_CHAIR'])
);

commit;
