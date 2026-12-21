select title, duration_minutes
from conteudos_disney
group by title
order by duration_minutes desc limit 1;
