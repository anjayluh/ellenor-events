begin;

-- Remove the legacy email-based privilege escalation path. Existing staff rows
-- are preserved; future privileged bootstrap must be explicit and server-side.
drop trigger if exists grant_configured_super_admin_on_user on public.users;
drop function if exists public.grant_configured_super_admin();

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

create or replace function public.is_active_application_user(target_user_id uuid)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select exists (
    select 1
    from public.users
    where id = target_user_id
      and status = 'ACTIVE'
      and deleted_at is null
  );
$$;

create or replace function public.is_customer_account_member(target_customer_account_id uuid)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select public.is_active_application_user(auth.uid())
    and exists (
      select 1
      from public.customer_account_members cam
      where cam.customer_account_id = target_customer_account_id
        and cam.user_id = auth.uid()
        and cam.status = 'ACTIVE'
    );
$$;

create or replace function public.is_super_admin()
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
      and sm.role = 'SUPER_ADMIN'
      and sm.status = 'active'
      and u.status = 'ACTIVE'
      and u.deleted_at is null
  );
$$;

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

create or replace function public.can_update_own_vendor_profile(
  target_user_id uuid,
  next_status text
)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select target_user_id = auth.uid()
    and next_status = (
      select status
      from public.vendor_profiles
      where user_id = target_user_id
    );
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

-- Keep project creation on the existing entitlement path, but require an
-- active application account before creating a customer account implicitly.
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

  if not public.is_active_application_user(auth.uid()) then
    raise insufficient_privilege using message = 'Active application account required';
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

revoke all on function public.create_project_with_owner(text, text, uuid, uuid, date) from public;
grant execute on function public.create_project_with_owner(text, text, uuid, uuid, date) to authenticated;

drop policy if exists vendor_profiles_public_read_active on public.vendor_profiles;
create policy vendor_profiles_public_read_active on public.vendor_profiles
  for select using (
    user_id = auth.uid()
    or (
      status = 'active'
      and exists (
        select 1
        from public.users u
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
    and exists (
      select 1 from public.users
      where id = auth.uid() and account_type = 'SERVICE_PROVIDER'
    )
  );

drop policy if exists vendor_profiles_self_update on public.vendor_profiles;
create policy vendor_profiles_self_update on public.vendor_profiles
  for update
  using (user_id = auth.uid() and public.is_active_application_user(auth.uid()))
  with check (
    user_id = auth.uid()
    and public.is_active_application_user(auth.uid())
    and public.can_update_own_vendor_profile(user_id, status)
  );

drop policy if exists vendor_profiles_admin_manage on public.vendor_profiles;
create policy vendor_profiles_admin_manage on public.vendor_profiles
  for all
  using (public.is_platform_admin('admin.vendors.manage'))
  with check (public.is_platform_admin('admin.vendors.manage'));

-- RLS does not hide columns. Keep the private table unavailable to browser
-- roles and expose only an intentional public projection when needed.
revoke all on public.vendor_profiles from anon, authenticated;
create or replace view public.vendor_profiles_public as
select
  vp.user_id,
  vp.business_name,
  vp.category,
  vp.contact_email,
  vp.contact_phone,
  vp.location,
  vp.bio,
  vp.status
from public.vendor_profiles vp
join public.users u on u.id = vp.user_id
where vp.status = 'active'
  and u.account_type = 'SERVICE_PROVIDER'
  and u.status = 'ACTIVE'
  and u.deleted_at is null;

revoke all on public.vendor_profiles_public from public;
grant select on public.vendor_profiles_public to anon, authenticated;

drop policy if exists vendor_portfolio_read_active on public.vendor_portfolio_items;
create policy vendor_portfolio_read_active on public.vendor_portfolio_items
  for select using (
    vendor_user_id = auth.uid()
    or exists (
      select 1
      from public.vendor_profiles_public vp
      where vp.user_id = vendor_portfolio_items.vendor_user_id
    )
  );

drop policy if exists staff_members_mutate_permission_admins on public.staff_members;
create policy staff_members_mutate_permission_admins on public.staff_members
  for all
  using (public.is_platform_admin('admin.permissions.manage'))
  with check (
    public.is_platform_admin('admin.permissions.manage')
    and (role <> 'SUPER_ADMIN' or public.is_super_admin())
  );

commit;

