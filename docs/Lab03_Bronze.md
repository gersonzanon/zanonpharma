---
title: "Lab 03 — Bronze com Auto Loader"
subtitle: "Projeto ZanonPharma · Databricks Free + Power BI · executado em 01/12/2026"
author: "Gerson Zanon"
---

# Objetivo e resultado

**Objetivo:** carregar os arquivos de `landing.arquivos` na camada bronze com o Auto Loader, **como chegaram** (todas as colunas como texto, mais as colunas de linhagem), barrar na quarentena os arquivos com layout fora do contrato e provar, arquivo a arquivo, que as linhas da bronze são iguais às do manifesto.

**Resultado:** 50 tabelas bronze com 3.310 arquivos e 14.308.732 linhas, todas iguais ao manifesto, e 0 linhas em `_rescued_data`. Os 12 arquivos do DIST12 com layout novo (9.026 linhas) ficaram em `bronze.quarentena_layout`: os 6 de sell out são o problema plantado I2; os 6 de estoque foram um achado do lab, fora do gabarito (desvio D2). Bronze mais quarentena somam as 14.317.758 linhas do manifesto. A primeira conferência deu NOK por um erro da própria conferência (arquivos só com cabeçalho), corrigido no lab; a carga não precisou ser refeita.

| Bloco | Recurso | Objetivo | Resultado | O que ficou provado |
|---|---|---|---|---|
| 3.1 | Contrato de layout (`meta.bronze_layout`) | Garantir que a landing está conferida e que cada arquivo tem um destino único na bronze | OK | Última conferência da landing com 3.322 OK; 3.322 arquivos com exatamente um contrato; 50 tabelas; 0 problemas |
| 3.2 | Roteamento e quarentena (`bronze.quarentena_layout`) | Barrar, antes da carga, os arquivos com cabeçalho fora do contrato | OK | 3.310 aprovados e 12 em quarentena (9.026 linhas), cada um com o motivo; I2 encontrado |
| 3.3 | Auto Loader (`cloudFiles`, `availableNow`) | Carregar as 50 tabelas com schema explícito, linhagem e checkpoint | OK | 50 de 50 tabelas carregadas em 173 s, 4 ao mesmo tempo |
| 3.4 | Conferência com o manifesto (`meta.bronze_conferencia`) | Provar que cada arquivo chegou à bronze com as linhas do manifesto | OK, com 1 correção | 3.310 OK, 12 em quarentena, 0 resgatadas; 14.308.732 + 9.026 = 14.317.758; histórico com 1 execução |
| 3.5 | Documentação | Registrar o lab para continuidade e consulta | OK | Apostila, resumo e planilha de resumo |

**Arquivos do lab:** `notebooks\lab03_bronze` (`.ipynb` para importar; `.py` para leitura), `docs\Lab03_Roteiro.md` e `Resumo_Labs\Resumo_lab03.docx`.

**O que o lab criou no Databricks:**

| Objeto | Conteúdo |
|---|---|
| `meta.bronze_layout` | Contrato de layout vigente: 50 tabelas, com padrão do nome, layout, parceiros, separador, filtro de nome (glob) e cabeçalho esperado |
| Volume `meta.checkpoints` | Checkpoints do Auto Loader, um por tabela (`bronze/<tabela>`) |
| `bronze.<tabela>` (50) | Uma tabela por família de arquivo e, nos distribuidores, por layout (`dist_sellout_l1` a `l5`, `dist_estoque_l1` a `l4`) |
| `bronze.quarentena_layout` | Arquivos barrados, com cabeçalho esperado, encontrado e motivo (histórico por `id_execucao`) |
| `meta.bronze_conferencia` | Conferência bronze × manifesto por arquivo (histórico por `id_execucao`) |

# Bloco 3.1 — Pré-requisito e contrato de layout

**Como fazer:** em **Workspace** → **Home** → `zanonpharma` → ⋮ → **Import** → **File**, importar `lab03_bronze.ipynb`. Abrir o notebook, conferir o compute **Serverless** e rodar a célula do Bloco 3.1.

A célula faz três coisas antes de qualquer carga:

- **pré-requisito:** a última execução de `meta.landing_conferencia` (Lab 2) precisa estar toda OK. Assim, a bronze nunca carrega uma landing que não foi conferida;
- **contrato de layout:** para cada família de arquivo, o notebook declara a tabela bronze, o sistema, o padrão do nome, o layout, o separador e as colunas na ordem do cabeçalho. Nos distribuidores, o layout vem do cadastro do parceiro (o DIST12 é L1). O contrato vigente é gravado em `meta.bronze_layout`;
- **classificação:** cada arquivo do manifesto precisa cair em **exatamente uma** tabela. Arquivo sem contrato, contrato ambíguo ou contrato sem arquivo param a execução (`PRÉ-REQUISITO/CONTRATO NOK`).

O contrato foi montado a partir dos próprios arquivos e do `meta\dicionario_dados.csv`, e testado com os 3.322 arquivos reais antes de ir para o Databricks.

**Checkpoint:** `Última conferência da landing: 20261130_120921_e7d6b1 | arquivos: 3.322 | OK: 3.322`, `Arquivos no manifesto: 3.322 | com contrato: 3.322 | linhas: 14.317.758`, `Tabelas bronze no contrato: 50`, `Problemas encontrados: 0` e `CONTRATO OK`.

![Bloco 3.1: pré-requisito e contrato de layout](prints/lab03/lab03_b31_contrato.png)

| Sistema | Tabelas bronze |
|---|---|
| sap | 10 |
| planejamento (SAP BPC) | 2 |
| workday | 6 |
| crm (Veeva) | 15 |
| distribuidores | 10 (sell out L1 a L5, estoque L1 a L4 e log do SFTP) |
| auditorias | 2 |
| relatorios | 2 |
| regras | 3 |
| **Total** | **50** |

# Bloco 3.2 — Roteamento e quarentena de layout

**Como fazer:** rodar a célula do Bloco 3.2. Ela lê só a primeira linha de cada arquivo e compara com o cabeçalho do contrato (separador e colunas, na ordem). O que bate vai para a lista de arquivos aprovados da tabela; o que não bate vai para `bronze.quarentena_layout`, com o cabeçalho esperado, o encontrado e o motivo em texto. O arquivo em quarentena continua na landing, para ser carregado quando o contrato for ajustado (Lab 15).

**Checkpoint:** `Arquivos com contrato: 3.322 | aprovados para a bronze: 3.310 | em quarentena: 12`, `Linhas em quarentena: 9.026`, em 170 s.

| Arquivos em quarentena | Lotes | Motivo | Linhas |
|---|---|---|---|
| `sellout_DIST12_202607` a `202612` (6) | carga_inicial (jul a set) e lotes de out, nov e dez | separador `,` esperado, `;` encontrado; colunas que faltam: `cnpj_farmacia, ean, ano_mes, quantidade, valor_venda`; colunas novas: `CNPJ, COD_BARRAS, DATA, QTD, VLR` | 6.998 |
| `estoque_DIST12_202607` a `202612` (6) | carga_inicial (jul a set) e lotes de out, nov e dez | separador `,` esperado, `;` encontrado (mesmas colunas) | 2.028 |
| **Total** | | | **9.026** |

**I2 encontrado:** o sell out do DIST12 a partir de jul/2026 é exatamente a mudança de layout plantada no gabarito (separador, nome da coluna do EAN, formato da data e decimal).

**Achado fora do gabarito (desvio D2):** na mesma data, o DIST12 passou a mandar também o **estoque** com ponto e vírgula. O gabarito do I2 cita só os 6 arquivos de sell out. Pelo contrato, o DIST12 é L1 (vírgula) e, por isso, os 6 de estoque também foram barrados. O resultado não muda: os arquivos estão na quarentena com o motivo, e o ajuste é o mesmo do sell out. O gabarito do I2 será completado.

**Tempo:** os 170 s vêm de abrir 3.322 arquivos no volume, e não da leitura (só a primeira linha). Nos lotes mensais, a checagem passa a ser só dos arquivos novos (carga incremental, Lab 33; desvio D3).

# Bloco 3.3 — Auto Loader: landing → bronze

**Como fazer:** rodar a célula do Bloco 3.3. Para cada uma das 50 tabelas, um stream do Auto Loader:

- lê com `cloudFiles.format = csv` a pasta `landing.arquivos/dados/`, com um filtro de nome (`pathGlobFilter`) para ler só a família de arquivos e, nos distribuidores, só os parceiros do layout;
- usa o **schema explícito** do contrato, com todas as colunas como STRING, e o separador do layout;
- guarda em `_rescued_data` qualquer valor que não caiba no schema;
- filtra os arquivos aprovados no Bloco 3.2, pelo caminho do arquivo (`_metadata.file_path`);
- acrescenta a linhagem: `_arquivo` (caminho igual ao do manifesto), `_lote`, `_dt_carga` e `_id_execucao`;
- grava em `zanonpharma.bronze.<tabela>` com `trigger(availableNow=True)` e um checkpoint por tabela em `meta.checkpoints`, e registra um comentário na tabela.

Quatro tabelas rodam ao mesmo tempo. Uma falha numa tabela não interrompe as outras; no fim, se alguma falhou, a célula termina com erro (`AUTO LOADER NOK`).

**Checkpoint:** 50 linhas `bronze.<tabela> ... arquivos  N s`, `Tabelas carregadas: 50 de 50 | tempo: 173 s` e `AUTO LOADER OK`. Cada tabela levou entre 8 e 23 s; a maior em arquivos foi a `sap_faturamento` (707 arquivos, 23 s).

Nomes de coluna com espaço ou parênteses, como `Receita Bruta (R$)` no relatório comercial, não são aceitos pelo Delta. O stream lê com o nome original (para casar com o cabeçalho) e grava com `_` no lugar do caractere inválido (`Receita_Bruta_R$`); a correspondência fica em `meta.bronze_layout`.

# Bloco 3.4 — Conferência com o manifesto

**Como fazer:** rodar a célula **Bloco 3.4 - Conferência** e depois a célula **Bloco 3.4 - Resumo**.

A conferência conta as linhas por arquivo em cada tabela bronze (a tabela inteira, não só a execução) e compara com o manifesto. Cada arquivo recebe um status: `OK`, `QUARENTENA`, `FALTANDO`, `SOBRANDO`, `DIVERGENTE` (linhas diferentes), `TABELA_ERRADA`, `RESGATADO` (linhas com `_rescued_data`) ou `QUARENTENA_NA_BRONZE`. O resultado é acrescentado em `meta.bronze_conferencia` com o `id_execucao`.

**Ocorrência — 3 arquivos FALTANDO:** a primeira conferência deu `OK na bronze: 3.307` e `Outros status: FALTANDO 3`, mas com as linhas certas (14.308.732). Os três arquivos só têm cabeçalho; o manifesto registra 0 linhas:

- `lotes/2026-11/workday/workday_job_change_events.csv` (nenhuma promoção ou transferência em novembro);
- `lotes/2026-10/crm/veeva_campaign_target_vod__c.csv`;
- `lotes/2026-12/crm/veeva_campaign_target_vod__c.csv`.

Um arquivo sem linhas não gera nenhuma linha na bronze, e a conferência o procurava pelo `_arquivo`. O teste local não pegou o caso porque o Spark simulado registrava o arquivo com 0 linhas. **Correção:** arquivo com 0 linhas no manifesto e nada na bronze passa a ser `OK`. Junto, a gravação ficou idempotente: antes do `append`, a célula apaga as linhas da própria execução, e rodar o 3.4 de novo não duplica o histórico. A carga não foi refeita; só as duas células do 3.4 rodaram de novo.

![Correção 1: arquivo só com cabeçalho passa a ser OK](prints/lab03/lab03_b34_correcao_status.png)

![Correção 2: apagar a própria execução antes de gravar](prints/lab03/lab03_b34_correcao_delete.png)

**Checkpoint (após a correção):** `Arquivos no manifesto: 3.322 | OK na bronze: 3.310 | em quarentena: 12`, `Outros status: nenhum`, `Linhas: manifesto 14.317.758 | bronze 14.308.732 | quarentena 9.026 | bronze + quarentena 14.317.758`, `Linhas com _rescued_data: 0`, `I2 (gabarito): ... 6 de 6`, `Outros arquivos em quarentena (fora do I2): 6` e `CHECKPOINT OK`, em 25 s.

O resumo por tabela mostra `ok` igual a `arquivos` e `linhas_bronze` igual a `linhas_manifesto` nas 50 tabelas, menos nas duas L1, onde a diferença é exatamente a quarentena:

| Tabela | Arquivos | OK | Quarentena | Linhas no manifesto | Linhas na bronze |
|---|---|---|---|---|---|
| `dist_sellout_l1` | 325 | 319 | 6 | 965.375 | 958.377 |
| `dist_estoque_l1` | 324 | 318 | 6 | 341.850 | 339.822 |

Linhas na bronze por sistema:

| Sistema | Arquivos | Linhas |
|---|---|---|
| sap | 787 | 2.807.372 |
| planejamento | 6 | 646.974 |
| workday | 16 | 7.478 |
| crm | 129 | 2.476.231 |
| distribuidores | 2.225 | 5.554.770 |
| auditorias | 72 | 2.811.195 |
| relatorios | 72 | 3.628 |
| regras | 3 | 1.084 |
| **Total** | **3.310** | **14.308.732** |

Maiores tabelas: `auditoria_prescricao` (2.455.329), `dist_sellout_l5` (2.062.459), `veeva_call2` (1.276.969), `sap_faturamento` (1.146.074) e `sap_pedidos` (1.135.451). O reenvio do DIST03 (I3) entrou na `dist_sellout_l1` como chegou: a bronze não deduplica; a duplicidade é tratada na silver (Lab 5), pelo conteúdo.

A tabela de arquivos com problema veio vazia, e o histórico ficou com uma única linha: execução `20261201_204643_02a185`, com 3.322 arquivos, 3.310 OK, 12 em quarentena e 14.308.732 linhas na bronze.

![Checkpoint final](prints/lab03/lab03_b34_checkpoint_final.png)

# Decisões e achados

| Tema | Decisão ou achado |
|---|---|
| Tipos na bronze | Todas as colunas como STRING: a bronze guarda o dado como chegou; tipos, sinais e formatos (vírgula decimal, datas `AAAAMMDD` e `dd/mm/aaaa`) ficam para a silver |
| Granularidade | Uma tabela por família de arquivo e, nos distribuidores, por layout (5 de sell out e 4 de estoque), porque cada layout tem colunas diferentes |
| Contrato de layout | Declarado no notebook e gravado em `meta.bronze_layout`; layout do distribuidor vem do cadastro do parceiro, não do arquivo |
| Quarentena | Por arquivo, antes da carga, comparando o cabeçalho; o arquivo fica na landing, e o motivo vai para `bronze.quarentena_layout` |
| Linhagem | `_arquivo`, `_lote`, `_dt_carga`, `_id_execucao` e `_rescued_data` em todas as tabelas |
| Seleção de arquivos | `pathGlobFilter` para ler só a família (desempenho) e filtro por `_metadata.file_path` para carregar só os aprovados (regra) |
| Nomes de coluna | Lidos com o nome do cabeçalho e gravados sem os caracteres que o Delta não aceita |
| Execução | `availableNow` com checkpoint por tabela: rodar de novo não duplica; só arquivos novos entram |
| Conferência | Sobre a tabela inteira, com status por arquivo e histórico por `id_execucao`; arquivo só com cabeçalho conta como OK; gravação idempotente |
| D2 | Gabarito do I2 sem os 6 arquivos de estoque do DIST12, que também mudaram de separador |
| D3 | Leitura dos 3.322 cabeçalhos levou 170 s; a checagem incremental fica para o Lab 33 |
| Notebooks | A primeira linha de cada célula de código indica o bloco (ex.: `# Bloco 3.3 — Auto Loader...`) |

# Resumo para o README

Lab 3: camada bronze com Auto Loader. Um contrato de layout (`meta.bronze_layout`) leva cada um dos 3.322 arquivos da landing a uma das 50 tabelas bronze, por família e, nos distribuidores, por layout. Antes da carga, o cabeçalho de cada arquivo é comparado com o contrato: 12 arquivos do DIST12 com layout novo (I2, mais 6 de estoque fora do gabarito) foram para `bronze.quarentena_layout` com o motivo. O Auto Loader carregou 3.310 arquivos e 14.308.732 linhas, com schema explícito em STRING, linhagem (`_arquivo`, `_lote`, `_dt_carga`, `_id_execucao`) e `_rescued_data` vazio. A conferência com o manifesto, arquivo a arquivo, fechou as 14.317.758 linhas da origem (bronze + quarentena), com histórico em `meta.bronze_conferencia`.
