with tabela as(
select cd.duration_minutes
from conteudos_disney cd
join rating r ON cd.rating_id = r.rating_id
where r.rating = 'PG-13'and cd.type_id = 'M')
select sum(duration_minutes) as total
from tabela;
