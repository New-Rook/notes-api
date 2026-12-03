-- Practice schema for Week 2. Session 4 rebuilds it with Alembic.
-- Running this file again deletes these tables and every row in them.
drop table if exists public.note_tags;
drop table if exists public.tags;
drop table if exists public.notes;
drop table if exists public.profiles;

-- One row per user. Supabase's auth schema owns the user; this holds the public bits.
create table public.profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    display_name text not null check (char_length(display_name) between 1 and 50),
    created_at timestamptz not null default now()
);

create table public.notes (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references public.profiles (id) on delete cascade,
    title text not null check (char_length(title) between 1 and 200),
    body text not null default '' check (char_length(body) <= 10000),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index notes_owner_id_idx on public.notes (owner_id);

create table public.tags (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references public.profiles (id) on delete cascade,
    name text not null check (char_length(name) between 1 and 50),
    created_at timestamptz not null default now(),
    unique (owner_id, name)
);

create table public.note_tags (
    note_id uuid not null references public.notes (id) on delete cascade,
    tag_id uuid not null references public.tags (id) on delete cascade,
    primary key (note_id, tag_id)
);
create index note_tags_tag_id_idx on public.note_tags (tag_id);
