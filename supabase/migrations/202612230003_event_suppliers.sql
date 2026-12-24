begin;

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

commit;
