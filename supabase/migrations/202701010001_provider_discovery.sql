alter table public.vendor_profiles
  add column if not exists category_aliases json not null default '[]',
  add column if not exists search_keywords json not null default '[]',
  add column if not exists listing_priority integer not null default 0;
