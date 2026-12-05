-- Lab 01 (teste de viabilidade do dbt): receita por regional a partir da tabela de teste
select
    regional,
    year(mes)          as ano,
    sum(receita)       as receita,
    sum(unidades)      as unidades
from {{ source('meta', 'teste_vendas') }}
group by regional, year(mes)
