-- Every role that may read notes, directly or through a group.
select rolname
from pg_roles
where has_table_privilege(rolname, 'public.notes', 'select')
order by rolname;