-- The titles of notes whose body mentions Tuesday or Thursday.
select title from notes
where body ilike ANY (ARRAY['%Tuesday%', '%Thursday%']);

-- How many notes have an empty body.
select count(*) from notes
where body = '';

-- The note with the longest title. Hint: char_length(title).
select * from notes
order by char_length(title) desc
limit 1;

-- Every note whose title starts with a capital S. Hint: like 'S%'. Then try like 's%', and explain the difference.
select * from notes
where title like 'S%';

