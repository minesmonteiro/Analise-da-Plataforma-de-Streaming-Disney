select cd.title, cd.duration_minutes
from conteudos_disney as cd natural join type as t
where t.name = 'Movie'
and cd.duration_minutes > (
select avg(duration_minutes)
from conteudos_disney as sub_cd
natural join type as sub_t
where sub_t.name = 'Movie'
)
and cd.show_id in (
select show_id
from listed_as
natural join genre as g
where g.name like 'A%')
and cd.rating_id is not null
and cd.show_id in (
select show_id
from created_in
group by show_id
having count(country_id) > 2)
order by cd.title;
