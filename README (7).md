# Análise da Plataforma de Streaming Disney+

Projeto da unidade curricular de **Bases de Dados (CC2005)** — Grupo G74.

Modelação, implementação e exploração de uma base de dados relacional com o catálogo do Disney+ (filmes e séries), incluindo um script de povoamento a partir de Excel, interrogações em SQL e uma aplicação web em Python para consultar os dados.

## Autoras

- Beatriz Aguiar Teixeira
- Maria Inês Alvarenga Miranda Monteiro
- Vera Vasiljevna Kuzmik

## Sobre o projeto

O objetivo é etiquetar e organizar os conteúdos da plataforma de forma a facilitar a sua consulta e navegação, dado o grande volume de dados. O trabalho divide-se em três partes:

1. **Modelação**: modelo Entidade-Relação (ER) e modelo relacional.
2. **Implementação**: criação e povoamento da base de dados em SQLite e 10 interrogações SQL.
3. **Aplicação Python**: site para navegar pelos filmes, séries, elenco, géneros, países e ratings.

## Modelo de dados

A tabela principal, `CONTEUDOS_DISNEY`, contém os atributos comuns a todos os conteúdos e liga-se às restantes tabelas.

| Tabela | Descrição |
|---|---|
| `CONTEUDOS_DISNEY` | Conteúdos (filmes e séries): título, descrição, data de adição, ano de lançamento, duração, rating e tipo |
| `TYPE` | Tipo de conteúdo: Movie (`M`) ou TV Show (`S`) |
| `RATING` | Classificação etária |
| `GENRE` | Géneros |
| `COUNTRY` | Países de origem |
| `PERSON` | Pessoas (atores e realizadores) |
| `ACTED_BY` | Relação conteúdo ↔ elenco (N:N) |
| `DIRECTED_BY` | Relação conteúdo ↔ realizadores (N:N) |
| `CREATED_IN` | Relação conteúdo ↔ países (N:N) |
| `LISTED_AS` | Relação conteúdo ↔ géneros (N:N) |

**Decisões de modelação**

- A coluna original `duration` misturava minutos e temporadas (ex.: `90 min`, `2 Seasons`). Foi dividida em `duration_minutes` (filmes) e `duration_seasons` (séries), para permitir cálculos em SQL.
- Colunas com vários valores separados por vírgulas (países, géneros, elenco, realizadores) foram normalizadas em tabelas de relação.
- As tabelas `LISTED_AS` e `CREATED_IN` foram acrescentadas numa segunda versão do modelo, quando se percebeu que algumas das interrogações propostas não eram possíveis sem elas.

**Dimensão da base de dados**

| Tabela | Nº de entradas |
|---|---|
| `CONTEUDOS_DISNEY` | 1450 |
| `RATING` | 9 |
| `GENRE` | 44 |
| `COUNTRY` | 47 |
| `PERSON` | 4337 |
| `ACTED_BY` | 5899 |
| `DIRECTED_BY` | 1121 |
| `CREATED_IN` | 1528 |
| `LISTED_AS` | 3910 |
| `TYPE` | 2 |

## Estrutura do repositório

```
.
├── DisneyPlus.db        # Base de dados SQLite já povoada
├── DisneyPlus.xlsx      # Dados de origem (necessário para voltar a povoar a BD)
├── povoar_sql.py        # Script de limpeza e povoamento da base de dados
├── Relatorio_G74.pdf    # Relatório completo do projeto
└── ...                  # Ficheiros da aplicação web
```

## Como usar

### Requisitos

- Python 3
- `pandas` e `openpyxl` (para ler o Excel)

```bash
pip install pandas openpyxl
```

O módulo `sqlite3` já vem incluído no Python.

### Povoar a base de dados

Com o `DisneyPlus.xlsx` na mesma pasta do script:

```bash
python povoar_sql.py
```

O script:

- lê o Excel para um DataFrame com `pandas`;
- cria as tabelas (`CREATE TABLE IF NOT EXISTS`) e insere os tipos `Movie` e `TV Show`;
- normaliza valores em falta (`normalize()`);
- gera IDs para ratings, géneros, países e pessoas (`make_id_getter()`);
- extrai minutos ou temporadas da coluna de duração, consoante o tipo (`extract_minutes()`, `extract_duration_seasons()`);
- separa células com vários valores (`split_list()`) e preenche as tabelas de relação;
- usa `INSERT OR IGNORE` para evitar duplicados.

No fim imprime `foi importado`.

Se não quiseres voltar a povoar, podes usar diretamente o `DisneyPlus.db`, por exemplo com o [DB Browser for SQLite](https://sqlitebrowser.org/) ou com `sqlite3 DisneyPlus.db`.

### Executar a aplicação web

```bash
python <ficheiro_da_aplicacao>.py
```

> Substitui `<ficheiro_da_aplicacao>` pelo nome do ficheiro principal da aplicação e acrescenta aqui as dependências usadas.

## Interrogações SQL

O relatório inclui 10 interrogações, entre elas:

1. Filme com maior duração.
2. Número de vezes que Scarlett Johansson aparece na categoria Action-Adventure.
3. Pares ator–realizador que trabalham sempre juntos.
4. Total de minutos dos filmes com rating PG-13.
5. Filmes anteriores a 2020 sem `!` na descrição.
6. Filmes adicionados em setembro com mais de um país de origem, nenhum deles os Estados Unidos.
7. Total de temporadas necessárias para ver todas as séries de animação.
8. Filmes acima da duração média, de género começado por "A", com rating e mais de dois países.
9. Atores que participaram em filmes de Natal com mais de 100 minutos.
10. Ano em que mais conteúdos de Natal foram lançados.

As queries completas e os resultados estão no [relatório](Relatorio_G74.pdf).

## Aplicação web

O site permite navegar pelo catálogo. Alguns dos endpoints:

| Endpoint | Funcionalidade |
|---|---|
| `/` | Página de entrada |
| `/movies/` e `/tvshows` | Listas de filmes e de séries |
| `/movies/<show_id>/cast` | Realizadores e elenco de um filme (o mesmo para séries) |
| `/movies/ratings`, `/movies/genres`, `/movies/countries/` | Listagens por rating, género e país (o mesmo para séries) |
| `/movies/cast/` | Atores e realizadores que participaram em filmes (o mesmo para séries) |
| `/questions` | Perguntas sobre a base de dados |
| `/query-result/<file_number>` | Query SQL e respetiva resposta |
| `/conteudos_disney/`, `/person/`, `/genre/`, `/rating/`, `/type/`, `/country/` | Listagens gerais e páginas de detalhe por `id` |

A lista completa de endpoints está na secção 2.3 do relatório.

## Tecnologias

- Python (`pandas`, `sqlite3`, `re`)
- SQLite
- HTML

## Dados

Os dados de origem vêm do ficheiro `DisneyPlus.xlsx`. *(Indica aqui a fonte do dataset e a respetiva licença.)*

Projeto desenvolvido para fins académicos.
