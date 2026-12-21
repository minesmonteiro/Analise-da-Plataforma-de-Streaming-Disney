select ator.name as ator, realizador.name as realizador
from acted_by
join directed_by using (show_id)
join person as ator on acted_by.person_id = ator.person_id
join person as realizador on directed_by.person_id = realizador.person_id
where ator.person_id != realizador.person_id
group by ator.person_id, realizador.person_id, ator.name, realizador.name
having count(distinct acted_by.show_id) = (
select count(show_id) from acted_by where person_id = ator.person_id
)
and count(distinct acted_by.show_id) = (
select count(show_id) from directed_by where person_id = realizador.person_id
);
