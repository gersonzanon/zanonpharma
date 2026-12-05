# Lab 01 — Setup e testes de viabilidade (ZanonPharma)

**Objetivo:** criar a estrutura do projeto no Databricks Free e provar, antes de construir, que cada recurso que o projeto usa funciona nesta conta.

**Arquivos do lab** (pasta `ZanonPharma`):
- `notebooks\lab01_setup` (.ipynb para importar, .sql para leitura)
- `notebooks\lab01_testes_viabilidade` (.ipynb / .py)
- `notebooks\lab01_limpeza` (.ipynb / .sql)
- `dbt\` (profiles_exemplo.yml e o projeto `zanonpharma_dbt`)
- `zips\dados_carga_inicial_regras_01.zip` (usado no Bloco 1.4)

**Condução:** um bloco por vez. Ao fim de cada bloco, mande "Bloco 1.X OK" ou "NOK" com print.

---

## Bloco 1.1 — Estrutura do Unity Catalog
1. No menu da esquerda, **Workspace** → **Home** → botão **Create** → **Folder** → nome `zanonpharma`.
2. Dentro da pasta: botão de três pontos (⋮) → **Import** → **File** → arraste `lab01_setup.ipynb` → **Import**. Repita para `lab01_testes_viabilidade.ipynb` e `lab01_limpeza.ipynb`.
3. Abra `lab01_setup`, confira no canto superior direito que o compute é **Serverless** e clique em **Run all**.

**Checkpoint:** a célula 4 mostra 10 schemas (`agents, bronze, crm, default, gold, information_schema, landing, meta, people, silver`) e a célula 5 mostra 2 volumes (`arquivos, zips`).

## Bloco 1.2 — Ambiente
Abra `lab01_testes_viabilidade` e rode **só a primeira célula de código** (Bloco 1.2).

**Checkpoint:** aparecem as versões de Spark e Python, o seu usuário e o catálogo atual. Mande o print: as versões ficam registradas.

## Bloco 1.3 — Capacidade
Rode a célula do Bloco 1.3. Ela cria 5 milhões de linhas parecidas com o sell out, grava em Delta e agrega.

**Checkpoint:** `Linhas gravadas: 5,000,000` e `Linhas em teste_vendas: 216`. Anote os tempos e o tamanho em Delta: são a referência de cota para os próximos labs.

## Bloco 1.4 — Extração de zip no Volume
1. **Catalog** → `zanonpharma` → `landing` → **Volumes** → `zips` (confira o caminho `/Volumes/zanonpharma/landing/zips` no topo) → botão **Upload to this volume** → selecione `zips\dados_carga_inicial_regras_01.zip` da pasta `ZanonPharma` → **Upload**.
2. Volte ao notebook e rode a célula do Bloco 1.4.

**Checkpoint:** `Arquivos no zip: 3` (concorrentes, de_para_ean_distribuidor e mix_minimo). Os 12 primeiros caracteres do sha256 de cada um devem bater com a coluna `sha256` do `meta\manifesto_arquivos.csv`.

## Bloco 1.5 — IA e MLflow
1. Rode o Bloco 1.5a. Ele lista os endpoints de modelo disponíveis na conta. **Mande o print da lista.**
2. No Bloco 1.5b, troque `ENDPOINT` por um modelo de chat da lista (se `databricks-meta-llama-3-3-70b-instruct` existir, pode manter) e rode. Depois rode o 1.5c (resposta em JSON).
3. Rode o 1.5d (internet de saída) e o 1.5e (MLflow). Para conferir o MLflow: menu **Experiments** → `zanonpharma_lab01_teste`.

**Checkpoint:** o 1.5b devolve uma frase sobre sell out; o 1.5c devolve um JSON com `categoria` e `explicacao`; o 1.5d mostra se `api.openai.com` e `pypi.org` são alcançáveis; o 1.5e mostra o id da execução e ela aparece em Experiments.

## Bloco 1.6 — Genie
1. Menu **Genie Agents** → **New** → em **Data**, adicione a tabela `zanonpharma.meta.teste_vendas` → **Create**. Nome do espaço: `ZanonPharma - teste`.
2. Pergunte: **"Qual regional teve a maior receita em 2025?"**
3. Confira no **SQL Editor**:
   ```sql
   SELECT regional, ROUND(SUM(receita), 2) AS receita
   FROM zanonpharma.meta.teste_vendas WHERE year(mes) = 2025
   GROUP BY regional ORDER BY receita DESC;
   ```
**Checkpoint:** a regional e o valor do Genie são iguais aos da primeira linha da consulta.

## Bloco 1.7 — Lakeflow Designer
1. Menu **Visual Data Prep** → criar um novo → nome `teste_designer`.
2. Fonte: `zanonpharma.meta.teste_vendas`. Na caixa do Genie Code ("Edit or extend your workflow..."), peça: `Filtre regional = 'Sul' e grave na tabela zanonpharma.meta.teste_designer`.
3. **Run all**.

**Checkpoint:** `SELECT COUNT(*) FROM zanonpharma.meta.teste_designer` = **36** (um por mês).

## Bloco 1.8 — Power BI
1. **SQL Warehouses** → **Serverless Starter Warehouse** → **Connection details** → ícone do **Power BI** → **Download connection file** (.pbids).
2. Abra o .pbids no Power BI Desktop → entre com **OAuth** (conta Databricks) → navegue até `zanonpharma` → `meta` → `teste_vendas` → **Load** (Importar).
3. Crie um cartão com a soma de `receita`.

**Checkpoint:** o cartão mostra o mesmo total de `SELECT ROUND(SUM(receita), 2) FROM zanonpharma.meta.teste_vendas`. Guarde o .pbids na pasta `ZanonPharma\powerbi`.

## Bloco 1.9 — dbt (para o Lab 35A opcional) — ADIADO
> Adiado em 26/11/2026 por decisão do Gerson: será feito até o fim do projeto, antes do Lab 35A. A tabela `meta.teste_vendas` fica até lá.

No seu computador (Prompt de Comando):
1. `py --list` para ver as versões de Python instaladas. O dbt precisa de **Python 3.10 a 3.13**; se só houver a 3.14, instale a 3.12 pelo site python.org.
2. Na pasta `ZanonPharma\dbt`:
   ```
   py -3.12 -m venv .venv
   .venv\Scripts\activate
   pip install dbt-databricks
   ```
3. Copie `profiles_exemplo.yml` para `%USERPROFILE%\.dbt\profiles.yml` e troque `host` (Server hostname) e `http_path` (HTTP path) pelos valores de **Connection details** do warehouse.
4. Na pasta `ZanonPharma\dbt\zanonpharma_dbt`: `dbt debug` (abre o navegador para o login) e depois `dbt build`.

**Checkpoint:** `dbt debug` termina com **All checks passed!** e `dbt build` cria a tabela `zanonpharma.dbt_teste.teste_receita_regional` (18 linhas = 6 regionais × 3 anos) com os 2 testes aprovados (PASS=3 no total: 1 modelo e 2 testes).

## Bloco 1.10 — Limpeza e documentação
1. Rode o notebook `lab01_limpeza` (**Run all**). Ele apaga as tabelas de teste e o schema do dbt; mantém `teste_vendas` para referência.
2. Mande "Lab 1 OK". Claude registra o resultado de cada teste na tabela de viabilidade e gera a apostila `Lab01_Setup.docx` com os seus prints.

---

## Se algo falhar (plano B por recurso)
| Recurso | Se não funcionar |
|---|---|
| `CREATE CATALOG` | Usar o catálogo `workspace` com prefixo `zp_` nos schemas |
| Capacidade (Bloco 1.3) lenta ou cota estourada | Carregar por sistema nos labs 2 e 3 e reduzir o sell out pelo gerador |
| Extração de zip | Subir os CSVs da pasta `dados` (após `extrair_dados.bat`) direto no Volume |
| `ai_query` | Testar outro endpoint da lista; se nenhum responder, os agentes usam um modelo externo via API (se o 1.5d mostrar internet liberada) |
| Genie ou Designer indisponível | SQL de referência e registro do desvio |
| Power BI | Dashboard AI/BI do Databricks |
| dbt | Rodar o dbt num notebook do Databricks (`%pip install dbt-databricks`), ou deixar o Lab 35A de fora |
