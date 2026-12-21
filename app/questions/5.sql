select count(show_id) as total
from conteudos_disney
where type_id='M'
and release_year<2020
and description not in(
select show_id
from conteudos_disney
where type_id = 'M'
and description like '%!%');
