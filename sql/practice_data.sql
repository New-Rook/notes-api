-- Practice data. It needs the two users you made in Studio.
insert into public.profiles (id, display_name)
select id, split_part(email, '@', 1)
from auth.users
where email in ('alice@example.com', 'bob@example.com');

insert into public.notes (owner_id, title, body)
select p.id, v.title, v.body
from public.profiles p
join (values
    ('alice', 'Shopping list', 'Milk, eggs, bread'),
    ('alice', 'Sunday lunch', 'Chicken, potatoes, carrots and gravy'),
    ('alice', 'Dentist', 'Tuesday at 10:00'),
    ('alice', 'Holiday ideas', ''),
    ('bob', 'Book club', 'Finish chapter 12 before Thursday'),
    ('bob', 'Shopping for the party', 'Crisps, lemonade, candles')
) as v (who, title, body) on v.who = p.display_name;

insert into public.tags (owner_id, name)
select p.id, v.name
from public.profiles p
join (values
    ('alice', 'home'),
    ('alice', 'food'),
    ('alice', 'health'),
    ('alice', 'work'),
    ('bob', 'books'),
    ('bob', 'party')
) as v (who, name) on v.who = p.display_name;

insert into public.note_tags (note_id, tag_id)
select n.id, t.id
from public.notes n
join public.tags t on t.owner_id = n.owner_id
where (n.title, t.name) in (values
    ('Shopping list', 'home'),
    ('Shopping list', 'food'),
    ('Sunday lunch', 'food'),
    ('Dentist', 'health'),
    ('Book club', 'books'),
    ('Shopping for the party', 'party')
);