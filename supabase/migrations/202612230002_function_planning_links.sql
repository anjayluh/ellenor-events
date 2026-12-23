begin;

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

commit;
