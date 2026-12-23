begin;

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

insert into public.project_functions (project_id, name, function_type, event_date)
select id, left(coalesce(nullif(trim(title), ''), 'Main event'), 160),
  case lower(type::text) when 'introduction' then 'Introduction' when 'wedding' then 'Wedding' else 'Celebration' end,
  event_date
from public.projects;

commit;
