select name
from conteudos_disney natural join acted_by
natural join person
where lower(description) like '%christmas%' and duration_minutes >=100 and type_id ='M';
