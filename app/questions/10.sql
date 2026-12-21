with tabela as (
select release_year, count(title) as total
from conteudos_disney
where title like '%Christmas%' or lower(description) like '%christmas%'
group by release_year )
select release_year, total
from tabela
order by total desc limit 1;
