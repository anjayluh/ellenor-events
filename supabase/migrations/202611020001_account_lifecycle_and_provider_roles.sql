begin;

alter table public.users
  add column if not exists account_type text not null default 'EVENT_OWNER',
  add column if not exists status text not null default 'ACTIVE',
  add column if not exists deleted_at timestamptz;

do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'users_account_type_check') then
    alter table public.users
      add constraint users_account_type_check check (account_type in ('EVENT_OWNER', 'SERVICE_PROVIDER'));
  end if;
  if not exists (select 1 from pg_constraint where conname = 'users_status_check') then
    alter table public.users
      add constraint users_status_check check (status in ('ACTIVE', 'SUSPENDED', 'DELETED', 'DELETION_PENDING'));
  end if;
end
$$;

update public.users
set account_type = 'SERVICE_PROVIDER'
where id in (select user_id from public.vendor_profiles)
  and not exists (select 1 from public.staff_members where staff_members.user_id = users.id);

create index if not exists idx_users_account_type_status on public.users(account_type, status);

create or replace function public.is_active_application_user(target_user_id uuid)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select exists (
    select 1 from public.users
    where id = target_user_id and status = 'ACTIVE'
  );
$$;

create or replace function public.is_project_member(target_project_id uuid)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select exists (
    select 1
    from public.project_members pm
    where pm.project_id = target_project_id
      and pm.user_id = auth.uid()
      and public.is_active_application_user(pm.user_id)
  );
$$;

create or replace function public.has_project_role(target_project_id uuid, allowed_roles text[])
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select exists (
    select 1
    from public.project_members pm
    where pm.project_id = target_project_id
      and pm.user_id = auth.uid()
      and pm.role = any(allowed_roles)
      and public.is_active_application_user(pm.user_id)
  );
$$;

create or replace function public.shares_project_with_user(target_user_id uuid)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select public.is_active_application_user(auth.uid())
    and public.is_active_application_user(target_user_id)
    and (
      target_user_id = auth.uid()
      or exists (
        select 1
        from public.project_members mine
        join public.project_members theirs on theirs.project_id = mine.project_id
        where mine.user_id = auth.uid()
          and theirs.user_id = target_user_id
      )
    );
$$;

create or replace function public.can_update_own_profile(
  target_user_id uuid,
  next_account_type text,
  next_status text,
  next_deleted_at timestamptz
)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select target_user_id = auth.uid()
    and next_account_type = (select account_type from public.users where id = target_user_id)
    and next_status = (select status from public.users where id = target_user_id)
    and next_deleted_at is not distinct from (select deleted_at from public.users where id = target_user_id);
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
      and (
        sm.role = 'SUPER_ADMIN'
        or required_permission is null
        or (sm.permissions -> 'permissions') ? required_permission
      )
  );
$$;

drop policy if exists users_insert_self on public.users;
create policy users_insert_self on public.users
  for insert with check (id = auth.uid() and account_type = 'EVENT_OWNER' and status = 'ACTIVE' and deleted_at is null);

drop policy if exists users_update_self on public.users;
create policy users_update_self on public.users
  for update using (id = auth.uid())
  with check (public.can_update_own_profile(id, account_type, status, deleted_at));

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
      )
    )
  );

commit;
