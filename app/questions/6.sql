select cd.title
from conteudos_disney as cd
natural join type as t
where t.name = 'Movie'
and strftime('%m', cd.date_added) = '09'
and cd.show_id in (
select show_id from created_in
group by show_id
having count(country_id) > 1
)
and cd.show_id not in (
select ci.show_id
from created_in as ci
natural join country as c
where c.name = 'United States'
)
order by show_id;
