-- The titles of Alice's notes tagged food.
select n.title
from notes n
join note_tags nt on nt.note_id = n.id
join tags t on t.id = nt.tag_id
join profiles p on p.id = n.owner_id
where p.display_name = 'alice' and t.name = 'food'
order by n.title;

-- How many notes each person has.
select p.display_name, count(n.id) as notes
from profiles p
left join notes n on n.owner_id = p.id
group by p.display_name
order by p.display_name;

-- Tags that no note uses.
select t.name
from tags t
left join note_tags nt on nt.tag_id = t.id
where nt.tag_id is null
order by t.name;

-- Every tag with how many notes use it, including tags used by none.
select t.name, count(nt.tag_id) as notes
from tags t
left join note_tags nt on nt.tag_id = t.id
group by t.id, t.name
order by notes desc, t.name;