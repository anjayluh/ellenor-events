begin;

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

commit;
