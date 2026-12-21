select sum(cd.duration_seasons) as total_temporadas
from conteudos_disney as cd
join type as t on cd.type_id = t.type_id
join listed_as as la on cd.show_id = la.show_id
join genre as g on la.genre_id = g.genre_id
where t.type_id = 'S' and g.name = 'Animation';
