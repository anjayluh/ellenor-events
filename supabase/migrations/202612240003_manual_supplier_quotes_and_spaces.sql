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
