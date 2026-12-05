---
title: "Lab 05 — Silver de fatos"
subtitle: "Projeto ZanonPharma · Databricks Free + Power BI · executado em 02/12/2026"
author: "Gerson Zanon"
---

# Objetivo e resultado

**Objetivo:** levar os fatos da bronze (SAP, BPC, distribuidores, auditorias, Veeva, Workday e relatórios gerenciais) para a silver com nomes de negócio, tipos corretos e sinais do SAP, num pipeline declarativo (Lakeflow) com expectations que marcam os problemas sem apagar nenhuma linha, e consolidar a qualidade em `meta.dq_resultado`.

**Resultado:** o pipeline `lab05_silver_fatos` criou 30 tabelas silver (14.225.465 linhas, iguais às da bronze) e o catálogo `meta.dq_regra`, com 94 regras de qualidade. Só as regras ligadas aos problemas plantados tiveram linhas violadas: I1 (2 arquivos fora do prazo), I3 (1.803 linhas do reenvio do DIST03), I4 (3.971 linhas com CNPJ inválido e 3.040 com CNPJ sem cadastro), I5 (252 visitas e 232 amostras na conta duplicada) e I6 (2.064 linhas com EAN sem produto). A lacuna do DIST12 (I2) ficou registrada como ressalva: 6.998 linhas de sell out e 2.028 de estoque em quarentena até o Lab 15. As violações marcadas nas linhas são iguais às do log de eventos do pipeline nas 94 regras, e as 54 checagens do checkpoint deram OK, sem correção de código.

| Bloco | Recurso | Objetivo | Resultado | O que ficou provado |
|---|---|---|---|---|
| 5.1 | Pré-requisito (notebook) | Só rodar o pipeline sobre uma bronze e cadastros conferidos, com tradução para todas as colunas | OK | Bronze 3.322 OK ou quarentena; Lab 4 32 de 32 OK; 37 tabelas bronze; 13 cadastros e controles; 0 colunas sem tradução |
| 5.2 | Pipeline declarativo Lakeflow (`lab05_silver_fatos`) | Criar a silver de fatos com tipos, sinais e expectations que só avisam | OK | 31 tabelas concluídas (30 silver e `meta.dq_regra`) sem erro; só `sellout`, `crm_visita`, `crm_amostra` e `recebimento_arquivo` com regra não cumprida |
| 5.3 | Conferência de linhas | Provar que nenhuma linha se perdeu ou se repetiu | OK | 30 tabelas, 14.225.465 linhas na bronze e na silver, 0 diferenças |
| 5.4 | Qualidade (`meta.dq_resultado`) e log de eventos | Medir cada regra e registrar a ressalva do DIST12 | OK | 94 regras + 2 ressalvas; 9 linhas com violação ou ressalva, todas do gabarito; log de eventos igual às linhas marcadas nas 94 regras |
| 5.5 | Checkpoint (`meta.silver_fatos_conferencia`) | Conferir sinais, conversões e gabarito | OK | 54 de 54 checagens OK (Linhas 30, Qualidade 3, Sinais 5, Gabarito 16) |
| 5.6 | Documentação | Registrar o lab para continuidade e consulta | OK | Apostila, resumo e planilha |

**Arquivos do lab:** `notebooks\lab05_silver_fatos_pipeline.py` (código do pipeline, importado como notebook), `notebooks\lab05_silver_fatos` (`.ipynb` para importar; `.py` para leitura), `docs\Lab05_Roteiro.md` e `Resumo_Labs\Resumo_lab05.docx`.

**Evidências:** prints em `docs\prints\lab05\` (pipeline, linhas, qualidade e checkpoint) e resultados das células nas tabelas desta apostila.

**O que o lab criou no Databricks:**

| Objeto | Conteúdo |
|---|---|
| Pipeline `lab05_silver_fatos` | Pipeline declarativo (ETL pipeline, Triggered, Serverless), catálogo `zanonpharma`, schema padrão `silver`, código-fonte no notebook `zanonpharma/lab05_silver_fatos_pipeline` |
| `silver.conta_contabil`, `centro_custo`, `acordo_comercial`, `custo_padrao`, `mix_minimo`, `concorrente` | Referências do SAP e regras comerciais (último lote) |
| `silver.faturamento`, `pedido`, `lancamento_contabil` | Notas (RE e S1 negativos, nota estornada marcada), itens de pedido (pedido, confirmado e cortado) e ACDOCA (sinal de origem) |
| `silver.meta_vendas`, `orcamento` | Meta e orçamento do BPC em formato longo, com competência `AAAAMM` |
| `silver.recebimento_arquivo`, `sellout`, `estoque` | Log do SFTP com atraso; sell out dos 5 layouts e estoque dos 4 layouts num formato só, com produto, farmácia, CNPJ validado e reenvio marcado |
| `silver.auditoria_dispensacao`, `auditoria_prescricao` | Auditorias de mercado, com o médico ligado pelo CRM + UF |
| `silver.crm_visita`, `crm_amostra`, `crm_consentimento`, `crm_campanha`, `crm_campanha_publico`, `crm_campanha_atividade`, `crm_evento`, `crm_evento_participante` | Veeva CRM, com conta principal do médico (I5) e observações guardadas como texto |
| `silver.people_avaliacao`, `people_vaga`, `people_pesquisa_pergunta`, `people_pesquisa_resposta` | Workday: avaliações, vagas (último lote) e pesquisa de engajamento |
| `silver.relatorio_comercial`, `relatorio_headcount` | Relatórios gerenciais, com vírgula decimal convertida |
| `meta.dq_regra` | Catálogo das 94 regras: tabela, regra, expressão, descrição e código do gabarito (criado pelo pipeline) |
| `meta.dq_resultado` | Linhas avaliadas e violadas por regra, mais as ressalvas (histórico por `id_execucao`) |
| `meta.silver_fatos_conferencia` | Checagens do checkpoint (histórico por `id_execucao`) |

Todas as tabelas silver de fatos têm `dq_regras` (regras violadas pela linha), `dq_ok` e a linhagem `_arquivo` e `_lote`.

# Bloco 5.1 — Pré-requisito

**Como fazer:** em **Workspace** → **Home** → `zanonpharma` → ⋮ → **Import** → **File**, importar `lab05_silver_fatos.ipynb`, conferir o compute **Serverless** e rodar a célula do Bloco 5.1.

A célula confere a última conferência da bronze (Lab 3), o checkpoint do Lab 4, as 37 tabelas bronze de fatos e referências, os 10 cadastros do Lab 4 e 3 controles (`meta.dicionario_origem`, `meta.landing_conferencia` e `bronze.quarentena_layout`), e se o dicionário traduz todas as colunas. Se faltar algo, para com erro antes do pipeline.

**Checkpoint:** `Bronze 20261201_204643_02a185 | 3.322 arquivos | OK ou quarentena: 3.322`, `Lab 4: 32 de 32 OK (execução 20261201_214839_5f9550)`, `Tabelas bronze: 37 de 37`, `Cadastros e controles (Labs 2 a 4): 13 de 13`, `Colunas sem tradução: 0`, `Problemas encontrados: 0` e `PRÉ-REQUISITO OK`.

# Bloco 5.2 — Pipeline Lakeflow

**Como fazer:**

1. **Workspace** → `zanonpharma` → ⋮ → **Import** → **File** → `lab05_silver_fatos_pipeline.py` (vira o notebook `lab05_silver_fatos_pipeline`).
2. **Jobs & Pipelines** → **Create** → **ETL pipeline**, com o nome `lab05_silver_fatos`. O editor novo cria o pipeline com `workspace.default` e um arquivo de exemplo vazio (`transformations/my_transformation.py`).
3. Na engrenagem (**Pipeline settings**) → **Default location for data assets** → **Edit catalog and schema**: **Default catalog** `zanonpharma` e **Default schema** `silver` → **Save**. **Pipeline mode** já estava **Triggered**.
4. **Code assets** → **Configure paths**: o caminho `transformations/` não pode ser excluído (o pipeline precisa de pelo menos um); pelo ícone de pasta, ele foi trocado pelo notebook `/Workspace/Users/<usuário>/zanonpharma/lab05_silver_fatos_pipeline` → **Save**. O editor avisa que prefere arquivos a notebooks; o notebook funciona normalmente.
5. **Run pipeline**. A barra inferior mostra *Initializing* (cerca de 1 a 2 minutos do Serverless) e depois as tabelas.

**Como o pipeline funciona:** cada tabela é uma *materialized view* definida por uma função Python. A função `stg` lê a tabela bronze e troca cada nome técnico pelo nome de negócio do `meta.dicionario_origem`; se faltar tradução, o pipeline para. O decorador `silver(nome, comentário, regras)` registra as regras da tabela como expectations do tipo que só avisa (`expect_all`) e, com as mesmas expressões, preenche `dq_regras` e `dq_ok` em cada linha. Nenhuma regra usa `drop` ou `fail`. As tabelas internas do pipeline são lidas pelo nome (ex.: `crm_visita` é usada por `crm_amostra`), e o Lakeflow decide a ordem de execução pelo grafo.

**Checkpoint:** as 31 tabelas concluídas (*Full recompute*), sem erro e sem aviso de execução. Na aba **Tables**:

| Tabela | Linhas | Expectations |
|---|---|---|
| `dq_regra` | 94 | — |
| `sellout` | 4,6M | 3 met · 4 unmet (cerca de 11 mil linhas: 3.971 + 3.040 + 2.064 + 1.803) |
| `crm_visita` | 1,3M | 4 met · 1 unmet (252) |
| `crm_amostra` | 783K | 3 met · 1 unmet (232) |
| `recebimento_arquivo` | 1,3K | 1 met · 1 unmet (2) |
| As outras 26 tabelas | conforme o Bloco 5.3 | todas *met* |

![Tabelas do pipeline (1 de 4)](prints/lab05/lab05_b52_tabelas_1.png)

![Tabelas do pipeline (4 de 4), com o sellout e o recebimento_arquivo](prints/lab05/lab05_b52_tabelas_4.png)

# Bloco 5.3 — Conferência de linhas

**Como fazer:** rodar a célula do Bloco 5.3. Para cada tabela silver, as linhas são comparadas com as da bronze: tabelas de movimento juntam todos os lotes; tabelas de foto (referências, campanhas, vagas e perguntas da pesquisa) usam só o último lote. O sell out soma os 5 layouts e o estoque os 4, sem os 12 arquivos em quarentena.

Na primeira tentativa, a célula deu `NameError: name 'SILVER' is not defined`: a sessão do Serverless foi encerrada enquanto o pipeline rodava, e as variáveis do Bloco 5.1 se perderam. A solução foi rodar o 5.1 de novo (execução `20261202_132738_6be4ac`) e, em seguida, o 5.3. Não houve mudança de código.

**Checkpoint:** `Tabelas silver: 30 | bronze: 14.225.465 linhas | silver: 14.225.465 linhas | com diferença: 0` e `LINHAS OK`.

| Domínio | Tabelas e linhas |
|---|---|
| Referências (foto) | conta_contabil 17 · centro_custo 68 · acordo_comercial 204 · custo_padrao 1.395 · mix_minimo 63 · concorrente 246 |
| SAP e BPC | faturamento 1.146.074 · pedido 1.135.451 · lancamento_contabil 522.121 · meta_vendas 357.246 · orcamento 289.728 |
| Distribuidores | recebimento_arquivo 1.333 · sellout 4.597.277 · estoque 956.160 |
| Auditorias | auditoria_dispensacao 355.866 · auditoria_prescricao 2.455.329 |
| Veeva CRM | crm_visita 1.276.969 · crm_amostra 782.658 · crm_consentimento 17.486 · crm_campanha 24 · crm_campanha_publico 92.901 · crm_campanha_atividade 213.738 · crm_evento 60 · crm_evento_participante 15.707 |
| Workday | people_avaliacao 779 · people_vaga 337 · people_pesquisa_pergunta 8 · people_pesquisa_resposta 2.592 |
| Relatórios | relatorio_comercial 2.556 · relatorio_headcount 1.072 |

# Bloco 5.4 — Qualidade

**Como fazer:** rodar a célula do Bloco 5.4. Ela lê o catálogo `meta.dq_regra`, conta as linhas avaliadas e as violadas por regra (pelo `dq_regras` de cada linha) e grava em `meta.dq_resultado`, junto com as ressalvas lidas de `bronze.quarentena_layout`. Depois compara cada regra com as métricas das expectations no log de eventos do pipeline (`event_log(TABLE(...))`, última atualização).

**Checkpoint:** `meta.dq_resultado · execução 20261202_132738_6be4ac: 94 regras em 30 tabelas + 2 ressalva(s)`, `Log de eventos x linhas marcadas: OK 94 | DIVERGENTE 0 | SEM_METRICA 0` e `QUALIDADE OK`.

| Tipo | Tabela | Regra | Gabarito | Linhas avaliadas | Linhas violadas | % |
|---|---|---|---|---|---|---|
| RESSALVA | estoque | arquivo_em_quarentena | I2 | — | 2.028 | — |
| RESSALVA | sellout | arquivo_em_quarentena | I2 | — | 6.998 | — |
| REGRA | recebimento_arquivo | recebido_no_prazo | I1 | 1.333 | 2 | 0,15 |
| REGRA | sellout | arquivo_unico | I3 | 4.597.277 | 1.803 | 0,04 |
| REGRA | sellout | cnpj_valido | I4 | 4.597.277 | 3.971 | 0,09 |
| REGRA | sellout | farmacia_cadastrada | I4 | 4.597.277 | 3.040 | 0,07 |
| REGRA | crm_amostra | conta_principal | I5 | 782.658 | 232 | 0,03 |
| REGRA | crm_visita | conta_principal | I5 | 1.276.969 | 252 | 0,02 |
| REGRA | sellout | produto_identificado | I6 | 4.597.277 | 2.064 | 0,04 |

As outras 85 regras (conversão de datas e valores, competência igual à do arquivo, chaves cadastradas, receita líquida = bruta − desconto, confirmado ≤ pedido etc.) tiveram 0 linhas violadas.

![Comparação com o log de eventos do pipeline](prints/lab05/lab05_b54_log_eventos.png)

# Bloco 5.5 — Checkpoint

**Como fazer:** rodar a célula do Bloco 5.5. Ela faz as checagens de sinais e de gabarito, junta com as de linhas (5.3) e de qualidade (5.4), grava tudo em `meta.silver_fatos_conferencia` (histórico por `id_execucao`, idempotente) e termina com erro se alguma der NOK.

| Grupo | Checagens | O que confere | Resultado |
|---|---|---|---|
| Linhas | 30 | Cada tabela silver com as linhas da bronze | 30 OK |
| Qualidade | 3 | Log de eventos sem divergência e sem regra sem métrica; nenhuma regra sem problema plantado com violação | 3 OK |
| Sinais | 5 | RE e S1 sem valor positivo; receita líquida da silver (10.351.575.165,36) = F2 − RE − S1 da bronze; notas estornadas + S1 = 0,00; nenhum documento da ACDOCA com saldo diferente de zero; F5 com 6 notas estornadas em abr/2026 (R$ 10,36 mi) | 5 OK |
| Gabarito | 16 | I1: DIST07 ago/2026 com prazo 2026-09-08 e 12 dias de atraso; 2 arquivos fora do prazo. I2: 6.998 / 2.028 e nenhuma linha do DIST12 de jul/2026 em diante. I3: reenvio marcado; 1.803 / 1.803 linhas; 141.749 unidades do DIST03 em mai/2026, sem duplicar. I4: 15 CNPJs inválidos (3.971 linhas, DIST11); 40 sem cadastro (3.040 linhas, 20 + 20); regra igual à `meta.cnpj_valido`. I5: 252 visitas e 232 amostras ligadas à principal; 15% das visitas desses médicos na duplicata. I6: 3 EANs do DIST18, 2.064 linhas, 139.264 caixas. S1: observações iguais à bronze; as 3 visitas do gabarito com o texto guardado | 16 OK |

**Checkpoint:** `Linhas: 30 OK, 0 NOK | Qualidade: 3 OK, 0 NOK | Sinais: 5 OK, 0 NOK | Gabarito: 16 OK, 0 NOK`, `Checagens: 54 | OK: 54 | NOK: 0` e `CHECKPOINT OK · execução 20261202_132738_6be4ac`.

# Decisões e achados

| Tema | Decisão ou achado |
|---|---|
| Ferramenta | Pipeline declarativo (Lakeflow) em vez de notebook: as tabelas são declaradas, o Lakeflow monta o grafo e a ordem, e as expectations medem a qualidade de cada execução |
| Tipo de tabela | *Materialized views* recalculadas por inteiro (*Full recompute*), como o SCD2 do Lab 4; a carga incremental fica para o Lab 33 |
| Expectations | Todas do tipo que avisa (`expect_all`); nenhuma linha é descartada. A mesma expressão preenche `dq_regras` e `dq_ok`, e o Bloco 5.4 prova que linha marcada = métrica do pipeline |
| Catálogo de regras | As 94 regras ficam em `meta.dq_regra`, gravado pelo próprio pipeline (fora do schema padrão), com o código do gabarito quando a regra mede um problema plantado |
| Escopo | As 6 referências do SAP e das regras comerciais entraram no Lab 5 (decisão de 02/12/2026), porque também precisam de tradução e tipos; o Lab 6 fica só com o modelo dimensional e os dicionários |
| Foto × movimento | Campanhas, vagas, perguntas da pesquisa e referências vêm completas em cada lote: vale o último. Os demais fatos juntam todos os lotes |
| Sinais do SAP | RE e S1 com sinal negativo em quantidade e valores; a nota estornada fica marcada (`nota_estornada`) e soma zero com o seu S1; a ACDOCA mantém o sinal de origem |
| Sell out | 5 layouts num formato só; L4 convertido pelo de-para; L5 com valor a preço máximo ao consumidor (`base_valor`); CNPJ validado com a mesma regra da `meta.cnpj_valido` (conferida no checkpoint) |
| I3 | Duplicidade pelo conteúdo: SHA-256 da conferência da landing; vale o primeiro recebido (log do SFTP); o reenvio é marcado, não apagado |
| I2 | Lacuna do DIST12 registrada como ressalva em `meta.dq_resultado` (6.998 + 2.028 linhas), conforme a decisão de 01/12/2026 |
| Sessão do notebook | O Serverless encerra a sessão parada; depois do pipeline, o 5.1 precisou ser rodado de novo. Os Blocos 5.3 a 5.5 devem rodar em sequência |
| Editor de pipelines | O editor novo cria o pipeline com `workspace.default` e um arquivo de exemplo; catálogo, schema e código-fonte foram ajustados em **Pipeline settings** antes de rodar |
| Desvio D4 | O gabarito do C2 cita `ABGRU = Z1`, mas nenhum item de pedido tem motivo de recusa: o corte da losartana é confirmação parcial. Os números batem por `qtd_pedida − qtd_confirmada` (637.729 pedidas, 272.982 confirmadas, 42,8%, 364.747 cortadas em R3 e R6, abr–mai/2026). Sem impacto no Lab 5; os Labs 10 e 16 usam `silver.pedido.qtd_cortada` |
| Teste local | Sem Spark no ambiente de preparação: números esperados calculados com pandas nos CSVs; o código do pipeline passou por um simulador que confere colunas, joins e expressões contra os esquemas reais. O pipeline e o notebook rodaram sem correção |

# Resumo para o README

Lab 5: silver de fatos com pipeline declarativo (Lakeflow). Trinta *materialized views* levam faturamento, pedidos, contabilidade (ACDOCA), meta e orçamento do BPC, sell out dos 5 layouts, estoque, auditorias, visitas, amostras, consentimentos, campanhas, eventos, avaliações, vagas, pesquisa de engajamento e relatórios gerenciais da bronze para a silver, com nomes de negócio pelo dicionário da origem, tipos corretos e devolução e estorno com sinal negativo: 14.225.465 linhas, iguais às da bronze. As 94 regras de qualidade são expectations que só avisam e marcam a linha (`dq_regras`); só os problemas plantados violaram regras: arquivo atrasado (I1), reenvio detectado pelo SHA-256 (I3), CNPJ inválido ou sem cadastro (I4), visitas e amostras no médico duplicado (I5) e EAN sem produto (I6). A lacuna do DIST12 em quarentena (I2) ficou como ressalva. O resultado está em `meta.dq_resultado`, igual ao log de eventos do pipeline, e as 54 checagens do checkpoint deram OK.
