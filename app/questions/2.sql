select count(a.show_id) as total
from acted_by as a
join person as p on a.person_id = p.person_id
join listed_as as la on a.show_id = la.show_id
join genre as g on la.genre_id = g.genre_id
where p.name = 'Scarlett Johansson' and g.name = 'Action-Adventure';
