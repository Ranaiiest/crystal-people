create table if not exists public.reviews (
    id uuid primary key default gen_random_uuid(),
    employee_id text not null check (employee_id ~ '^emp-(0[1-9]|1[0-9]|20)$'),
    manager_id text not null check (manager_id = 'mgr-01'),
    month date not null check (extract(day from month) = 1),
    output_quality smallint not null check (output_quality between 1 and 5),
    attendance smallint not null check (attendance between 1 and 5),
    teamwork smallint not null check (teamwork between 1 and 5),
    comment text not null check (char_length(btrim(comment)) between 1 and 2000),
    created_at timestamptz not null default now(),
    unique (employee_id, month)
);

alter table public.reviews enable row level security;
revoke all on table public.reviews from public, anon, authenticated;
grant select, insert on table public.reviews to service_role;
