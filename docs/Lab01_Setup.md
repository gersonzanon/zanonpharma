---
title: "Lab 01 — Setup e testes de viabilidade"
subtitle: "Projeto ZanonPharma · Databricks Free + Power BI · executado em 26/11/2026"
author: "Gerson Zanon"
---

# Objetivo e resultado

**Objetivo:** criar a estrutura do projeto no Databricks Free e provar, antes de construir, que cada recurso que o projeto vai usar funciona nesta conta.

**Resultado:** a estrutura do Unity Catalog está criada e oito dos nove testes passaram. O teste do dbt (Bloco 1.9) foi adiado por decisão do projeto e será feito antes do Lab 35A (desvio D1).

| Bloco | Recurso | Objetivo | Resultado | O que ficou provado |
|---|---|---|---|---|
| 1.1 | Catálogo, schemas e volumes | Ter onde guardar os dados de cada camada, com nomes e permissões no padrão do mercado | OK | `CREATE CATALOG` funciona no Free: catálogo `zanonpharma`, 8 schemas e os volumes `arquivos` e `zips` |
| 1.2 | Ambiente | Saber as versões disponíveis, para escrever o código certo desde o primeiro lab | OK | Spark 4.2.0, Python 3.12.3, compute Serverless |
| 1.3 | Capacidade | Confirmar que a versão gratuita aguenta os 14 milhões de linhas do projeto | OK, com correção | 5 milhões de linhas gravadas em 3 s, agregação em 3 s, 24 MB em Delta |
| 1.4 | Extração de zip | Validar a forma de carga da landing (zips extraídos por notebook) antes do Lab 2 | OK | Zip enviado ao volume e extraído por Python; bytes e SHA-256 iguais ao manifesto |
| 1.5 | IA e MLflow | Escolher o modelo de IA dos agentes e confirmar que é possível registrar cada execução | OK | 11 modelos disponíveis; `ai_query` e resposta em JSON; internet de saída liberada; MLflow registra |
| 1.6 | Genie | Confirmar que o time de negócio pode perguntar em português e receber o número certo | OK | Resposta em linguagem natural igual ao SQL |
| 1.7 | Lakeflow Designer | Confirmar que o time de CRM pode montar audiências sem escrever código (Lab 21) | OK | Fluxo montado pelo Genie Code; 36 linhas, igual ao SQL |
| 1.8 | Power BI | Confirmar que o Power BI lê a gold com segurança, sem chave fixa | OK | Conexão OAuth; total do cartão igual ao SQL |
| 1.9 | dbt | Confirmar que o dbt roda sobre o Databricks (Lab 35A) | Adiado (D1) | Será feito antes do Lab 35A |
| 1.10 | Limpeza | Deixar o catálogo limpo para o Lab 2, sem tabelas de teste | OK | Só a tabela `meta.teste_vendas` foi mantida |

**Arquivos do lab:** `notebooks\lab01_setup`, `notebooks\lab01_testes_viabilidade` e `notebooks\lab01_limpeza` (`.ipynb` para importar; `.sql`/`.py` para leitura), `dbt\` (teste adiado) e `docs\Lab01_Roteiro.md`.

# Bloco 1.1 — Estrutura do Unity Catalog

**Como fazer:** em **Workspace** → **Home** → **Create** → **Folder**, criar a pasta `zanonpharma`. Dentro dela, em ⋮ → **Import** → **File**, importar os três notebooks do lab. Abrir `lab01_setup`, conferir o compute **Serverless** e clicar em **Run all**.

O notebook cria o catálogo `zanonpharma`, os schemas `landing`, `bronze`, `silver`, `gold`, `crm`, `people`, `meta` e `agents`, e os volumes `landing.zips`, `landing.arquivos` e `meta.testes`.

**Checkpoint:** 10 schemas (os 8 do projeto mais `default` e `information_schema`) e 2 volumes em `landing`.

![Schemas do catálogo zanonpharma](prints/lab01/lab01_b11_schemas.png)

![Volumes do schema landing](prints/lab01/lab01_b11_volumes.png)

# Bloco 1.2 — Ambiente

**Como fazer:** no notebook `lab01_testes_viabilidade`, rodar só a primeira célula de código.

**Resultado:** Spark 4.2.0 e Python 3.12.3. O catálogo padrão da sessão é `workspace`; por isso todos os notebooks usam sempre o nome completo (`zanonpharma.schema.tabela`).

![Versões do ambiente](prints/lab01/lab01_b12_ambiente.png)

# Bloco 1.3 — Capacidade

**Como fazer:** rodar a célula do Bloco 1.3. Ela gera 5 milhões de linhas parecidas com o sell out, grava em Delta, agrega por regional e mês e grava a tabela `meta.teste_vendas`.

**Correção:** a primeira execução gravou as 5 milhões de linhas em 12 s, mas a `teste_vendas` saiu com 108 linhas em vez de 216. O erro era do notebook: o mês e a regional eram calculados a partir do mesmo número de linha, e metade das combinações não aparecia. A linha do mês foi trocada por `cast(floor(id / 8000) % 36 as int)` e a célula foi rodada de novo.

![Primeira execução: 108 linhas (erro do notebook)](prints/lab01/lab01_b13_capacidade_1a_execucao.png)

**Checkpoint:** 5.000.000 de linhas gravadas em 3 s, agregação em 3 s, 24 MB em Delta (8 arquivos) e 216 linhas na `teste_vendas`. O volume total do projeto (14,3 milhões de linhas) é tranquilo para o Free.

![Execução corrigida: 216 linhas](prints/lab01/lab01_b13_capacidade.png)

# Bloco 1.4 — Extração de zip no Volume

**Como fazer:** em **Catalog** → `zanonpharma` → `landing` → **Volumes** → `zips`, conferir o caminho `/Volumes/zanonpharma/landing/zips` no topo, clicar em **Upload to this volume** e enviar `zips\dados_carga_inicial_regras_01.zip`. Depois, rodar a célula do Bloco 1.4.

**Achado:** a primeira tentativa falhou com `FileNotFoundError` porque o volume ainda estava vazio. Para diagnosticar: `display(dbutils.fs.ls("/Volumes/zanonpharma/landing/zips/"))`.

![Upload do zip no volume](prints/lab01/lab01_b14_upload_zip.png)

**Checkpoint:** 3 arquivos extraídos, com bytes e hashes iguais aos do `meta\manifesto_arquivos.csv`: concorrentes.csv (9.736 bytes, ae3104d21227), de_para_ean_distribuidor.csv (57.667 bytes, bc74962ec849) e mix_minimo.csv (1.874 bytes, 91c12149f9e6). Isso valida a estratégia do Lab 2: subir os 29 zips e extraí-los por notebook.

![Extração e hashes](prints/lab01/lab01_b14_extracao.png)

# Bloco 1.5 — IA e MLflow

**1.5a · Modelos disponíveis:** 11 endpoints prontos (READY), entre modelos de chat e de embeddings.

![Endpoints de modelo disponíveis](prints/lab01/lab01_b15a_endpoints.png)

**1.5b · Comparação de modelos:** a mesma pergunta ("explique o que é sell out na indústria farmacêutica") foi feita a três modelos.

| Modelo | Tempo | Resposta |
|---|---|---|
| databricks-meta-llama-3-3-70b-instruct | 4,7 s | Errada: definiu sell out como venda direta do laboratório ao consumidor por canais próprios |
| databricks-gpt-oss-120b | 2,8 s | Correta |
| databricks-qwen35-122b-a10b | 11,3 s | Correta |

**Decisão:** `databricks-gpt-oss-120b` é o modelo principal dos agentes, e `databricks-qwen35-122b-a10b` fica como segundo modelo, para a comparação de custo e qualidade do Lab 38. O erro do Llama é o primeiro exemplo de por que os agentes só usam números vindos das ferramentas e são avaliados contra o gabarito.

![Llama 3.3 70B: definição errada](prints/lab01/lab01_b15b_ai_query_llama.png)

![gpt-oss-120b: definição correta](prints/lab01/lab01_b15b_ai_query_gpt_oss_120b.png)

![Qwen 3.5 122B: definição correta](prints/lab01/lab01_b15b_ai_query_qwen35_122b.png)

**1.5c · Resposta em JSON:** com `responseFormat` (json_schema), o gpt-oss-120b devolveu o JSON com `categoria` e `explicacao`, que é o formato que os agentes vão usar.

![Resposta em JSON](prints/lab01/lab01_b15c_json.png)

**1.5d · Internet de saída:** liberada. A API da OpenAI respondeu HTTP 401 (alcançável; faltaria só a chave) e o PyPI respondeu 200 (dá para instalar pacotes, como o dbt, dentro do Databricks).

![Teste de internet de saída](prints/lab01/lab01_b15d_internet.png)

**1.5e · MLflow:** o experimento `zanonpharma_lab01_teste` foi criado e a execução `teste_viabilidade` foi registrada com seus parâmetros.

![Execução registrada no MLflow](prints/lab01/lab01_b15e_mlflow.png)

# Bloco 1.6 — Genie

**Como fazer:** em **Genie Agents** → **New**, criar um espaço sobre `zanonpharma.meta.teste_vendas` (o Genie sugeriu o nome "Zanonpharma Sales Test Analysis Agent"). No modo **Chat**, perguntar: "Qual regional teve a maior receita em 2025?". Conferir no **SQL Editor**.

![Espaço do Genie criado](prints/lab01/lab01_b16_genie_espaco.png)

![Resposta do Genie](prints/lab01/lab01_b16_genie_resposta.png)

![Ranking completo do Genie](prints/lab01/lab01_b16_genie_ranking.png)

**Checkpoint:** o Genie respondeu SP Capital com R$ 618,6 milhões, e o SQL deu 618.647.340,99, com as 6 regionais na mesma ordem. Os valores das regionais são muito próximos porque a tabela de teste foi gerada com valores aleatórios; por isso a conferência foi feita pelo valor, não só pela ordem.

![Conferência no SQL Editor](prints/lab01/lab01_b16_sql_conferencia.png)

# Bloco 1.7 — Lakeflow Designer

**Como fazer:** em **Visual Data Prep**, criar o fluxo `teste_designer` com a fonte `zanonpharma.meta.teste_vendas`. Na caixa do Genie Code ("Edit or extend your workflow..."), pedir: "Filtre regional = 'Sul' e grave na tabela zanonpharma.meta.teste_designer". Clicar em **Run all**.

![Fluxo montado pelo Genie Code](prints/lab01/lab01_b17_designer_fluxo.png)

**Achado:** no preview, a receita aparece com casas como 51180482.49999994, porque a tabela de teste usa o tipo `double`. No projeto, valores em reais vão usar `DECIMAL(18,2)`, para que as conciliações batam ao centavo.

![Preview com o tipo double](prints/lab01/lab01_b17_designer_preview.png)

**Checkpoint:** `SELECT COUNT(*) FROM zanonpharma.meta.teste_designer` = 36 (uma linha por mês da regional Sul).

![Contagem no SQL Editor](prints/lab01/lab01_b17_sql_contagem.png)

# Bloco 1.8 — Power BI

**Como fazer:** em **SQL Warehouses** → **Serverless Starter Warehouse** → **Connection details**, clicar no ícone do **Power BI** e em **Download connection file**. Abrir o `.pbids` no Power BI Desktop, entrar com **OAuth** e carregar `zanonpharma` → `meta` → `teste_vendas`. Criar um cartão com a soma de receita.

**Achado:** a conexão abriu em **DirectQuery**, que é o modo que vem no `.pbids` do Databricks. A escolha entre Import e DirectQuery fica para o Lab 13.

**Checkpoint:** o cartão mostra 11,30 bi, igual ao total do SQL (11.298.939.943,29).

![Cartão no Power BI](prints/lab01/lab01_b18_powerbi_cartao.png)

![Total no SQL Editor](prints/lab01/lab01_b18_sql_total.png)

# Bloco 1.9 — dbt (adiado)

Adiado em 26/11/2026 por decisão do projeto: será feito antes do Lab 35A (opcional), até o fim do projeto. Os arquivos estão prontos em `dbt\` (`profiles_exemplo.yml` e o projeto `zanonpharma_dbt`), e a tabela `meta.teste_vendas` fica mantida para esse teste. Registrado como desvio D1.

# Bloco 1.10 — Limpeza

**Como fazer:** rodar o notebook `lab01_limpeza` (**Run all**). Ele apaga `meta.teste_capacidade`, `meta.teste_designer` e o schema `dbt_teste`.

**Checkpoint:** em `zanonpharma.meta` ficou só `teste_vendas`.

![Tabelas restantes em meta](prints/lab01/lab01_b110_limpeza.png)

# Decisões e achados

| Tema | Decisão ou achado |
|---|---|
| Modelo de IA dos agentes | `databricks-gpt-oss-120b` (principal) e `databricks-qwen35-122b-a10b` (comparação no Lab 38) |
| Internet de saída | Liberada (api.openai.com e pypi.org alcançáveis) |
| Carga da landing | Zips extraídos por notebook, conferidos pelo SHA-256 do manifesto (validado no Bloco 1.4) |
| Valores monetários | `DECIMAL(18,2)` no projeto (o `double` gera resíduos como ,49999994) |
| Power BI | `.pbids` abre em DirectQuery; Import × DirectQuery decidido no Lab 13 |
| Catálogo da sessão | `workspace` por padrão; notebooks sempre com o nome completo `zanonpharma.` |
| dbt | Teste adiado para antes do Lab 35A (D1) |

# Resumo para o README

Lab 1: estrutura do Unity Catalog (catálogo `zanonpharma`, 8 schemas e 3 volumes) e testes de viabilidade do Databricks Free: 5 milhões de linhas gravadas em 3 s, extração de zip conferida por SHA-256, 11 modelos de IA testados (gpt-oss-120b escolhido), resposta em JSON, MLflow, e Genie, Lakeflow Designer e Power BI conferidos contra SQL. Teste do dbt adiado para antes do Lab 35A.
