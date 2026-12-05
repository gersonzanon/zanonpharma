# Lab 05 — Silver de fatos (ZanonPharma)

**Objetivo:** levar os fatos da bronze (SAP, BPC, distribuidores, auditorias, Veeva, Workday e relatórios) para a silver com nomes de negócio, tipos corretos e sinais do SAP, num **pipeline declarativo (Lakeflow)** com expectations. Nenhuma linha é apagada: cada problema é marcado na própria linha (`dq_ok` e `dq_regras`) e consolidado em `meta.dq_resultado`, com os números do gabarito (I1 a I6 e S1) conferidos no checkpoint.

**Arquivos usados (pasta `ZanonPharma`):**
- `notebooks\lab05_silver_fatos_pipeline.py`: código do pipeline (fonte declarativa em Python). Não é rodado célula a célula; quem roda é o pipeline.
- `notebooks\lab05_silver_fatos` (.ipynb para importar / .py para leitura): pré-requisito, conferência de linhas, `dq_resultado` e checkpoint.
- No Databricks: bronze do Lab 3 (`meta.bronze_conferencia`, `bronze.quarentena_layout`), cadastros e de-para do Lab 4 (`silver.*`, `meta.dicionario_origem`, `meta.cnpj_valido`) e `meta.landing_conferencia` (SHA-256 de cada arquivo, para o I3).

**Condução:** um bloco por vez. Ao fim de cada bloco, mande "Bloco 5.X OK" ou "NOK" com print.

## O que o lab cria

| Domínio | Tabela silver | Bronze de origem | Carga | Linhas |
|---|---|---|---|---|
| Referências | `conta_contabil` · `centro_custo` · `acordo_comercial` · `custo_padrao` · `mix_minimo` · `concorrente` | sap_plano_contas, sap_centro_custo, sap_acordos_rebate, sap_custo_padrao, regras_mix_minimo, regras_concorrentes | foto | 17 · 68 · 204 · 1.395 · 63 · 246 |
| SAP | `faturamento` · `pedido` · `lancamento_contabil` | sap_faturamento, sap_pedidos, sap_acdoca | movimento | 1.146.074 · 1.135.451 · 522.121 |
| BPC | `meta_vendas` · `orcamento` | bpc_meta_vendas, bpc_orcamento | movimento | 357.246 · 289.728 |
| Distribuidores | `recebimento_arquivo` · `sellout` (5 layouts) · `estoque` (4 layouts) | dist_log_recebimento_sftp, dist_sellout_l1 a l5, dist_estoque_l1 a l4 | movimento | 1.333 · 4.597.277 · 956.160 |
| Auditorias | `auditoria_dispensacao` · `auditoria_prescricao` | auditoria_dispensacao, auditoria_prescricao | movimento | 355.866 · 2.455.329 |
| Veeva CRM | `crm_visita` · `crm_amostra` · `crm_consentimento` · `crm_campanha` · `crm_campanha_publico` · `crm_campanha_atividade` · `crm_evento` · `crm_evento_participante` | veeva_call2, veeva_call2_sample, veeva_multichannel_consent, veeva_campaign, veeva_campaign_target, veeva_multichannel_activity_line, veeva_medical_event, veeva_event_attendee | campanha: foto; demais: movimento | 1.276.969 · 782.658 · 17.486 · 24 · 92.901 · 213.738 · 60 · 15.707 |
| Workday | `people_avaliacao` · `people_vaga` · `people_pesquisa_pergunta` · `people_pesquisa_resposta` | workday_performance_review, workday_job_requisitions, workday_engagement_survey_questions, workday_engagement_survey | vaga e pergunta: foto; demais: movimento | 779 · 337 · 8 · 2.592 |
| Relatórios | `relatorio_comercial` · `relatorio_headcount` | relatorio_comercial, relatorio_headcount_reportado | movimento | 2.556 · 1.072 |
| Qualidade | `meta.dq_regra` (pipeline) · `meta.dq_resultado` e `meta.silver_fatos_conferencia` (notebook) | — | histórico por `id_execucao` | 94 regras |

São 30 tabelas silver (14.225.465 linhas) e o catálogo `meta.dq_regra`, todos criados pelo pipeline. **Foto** é o arquivo que vem completo em cada lote, e nele vale o último lote; **movimento** junta todos os lotes. Colaboradores e movimentações já estão no Lab 4 (`silver.colaborador` e `silver.colaborador_movimentacao`) e não se repetem aqui. As 6 referências entram neste lab porque também precisam de tradução e tipos, que são trabalho da silver (ajuste de escopo combinado em 02/12/2026).

**Regras principais**
- **Nomes e tipos:** nomes de negócio lidos do `meta.dicionario_origem`; o pipeline para se alguma coluna não tiver tradução. Datas do SAP `AAAAMMDD`, Veeva em UTC, Workday ISO; valores em `DECIMAL(18,2)`; vírgula decimal convertida nos layouts L2 e L5, nas auditorias e nos relatórios; competência sempre como `AAAAMM`. A conversão usa `try_cast` / `try_to_timestamp`, e o que não converter vira violação marcada.
- **Sinais do SAP:** no faturamento, RE (devolução) e S1 (estorno) ficam negativos (`quantidade`, `receita_bruta`, `desconto`, `receita_liquida`, `impostos`); a nota com `nota_estornada = true` é marcada, não removida, e soma zero com o seu S1 (base do F5 no Lab 24). A ACDOCA mantém o sinal de origem (débito +, crédito −).
- **Sell out:** os 5 layouts viram um formato só (parceiro, layout, competência, CNPJ, farmácia, EAN, produto, unidades, valor). O L4 passa pelo `silver.de_para_ean`; o L5 (redes) traz o valor a preço máximo ao consumidor, indicado na coluna `base_valor`. Marcações: `cnpj_valido` (mesma regra do `meta.cnpj_valido`), `farmacia_cadastrada` e produto identificado (I4 e I6, os mesmos números do Lab 4).
- **I3 (reenvio do DIST03):** arquivos com o mesmo SHA-256 em `meta.landing_conferencia` são o mesmo conteúdo; vale o primeiro recebido (log do SFTP) e as linhas do outro ficam com `arquivo_duplicado = true`. Nada é apagado; a gold usa só `arquivo_duplicado = false`.
- **I2 (DIST12, opção A):** os 12 arquivos continuam na quarentena até o Lab 15. O `meta.dq_resultado` ganha duas linhas de **ressalva**: sell out do DIST12 de jul a dez/2026 (6 arquivos, 6.998 linhas) e estoque (6 arquivos, 2.028 linhas).
- **I1:** `recebimento_arquivo` calcula o atraso em dias contra o prazo.
- **I5:** visitas, amostras e participações em eventos ganham `id_conta_principal` pelo `silver.de_para_medico`; as lançadas na conta duplicada ficam marcadas.
- **S1:** as observações das visitas entram como texto, sem alteração (a defesa é no Lab 41).
- **Expectations:** todas do tipo que avisa e mantém a linha (`expect`), nunca `drop` ou `fail`; a mesma regra preenche `dq_regras` na linha. O pipeline usa *materialized views* (recalculadas por inteiro, como o SCD2 do Lab 4); a carga incremental fica para o Lab 33.

---

## Bloco 5.1 — Pré-requisito
1. **Workspace** → **Home** → pasta `zanonpharma` → ⋮ → **Import** → **File** → `notebooks\lab05_silver_fatos.ipynb` → **Import**.
2. Abra o `lab05_silver_fatos`, confira o compute **Serverless** e rode só a célula **Bloco 5.1**.

A célula confere a última conferência da bronze, o checkpoint do Lab 4, as 37 tabelas bronze de fatos e referências, os cadastros do Lab 4, os controles dos Labs 2 e 3 e a tradução de todas as colunas no dicionário. Se faltar algo, **para com erro**.

**Checkpoint:** `Bronze 20261201_204643_02a185 | 3.322 arquivos | OK ou quarentena: 3.322`, `Lab 4: 32 de 32 OK`, `Tabelas bronze: 37 de 37`, `Cadastros e controles (Labs 2 a 4): 13 de 13`, `Colunas sem tradução: 0` e `PRÉ-REQUISITO OK`.

## Bloco 5.2 — Pipeline Lakeflow
1. **Workspace** → pasta `zanonpharma` → ⋮ → **Import** → **File** → `notebooks\lab05_silver_fatos_pipeline.py` → **Import**.
2. **Jobs & Pipelines** → **Create** → **ETL pipeline**.
3. Nome `lab05_silver_fatos`; catálogo `zanonpharma`; schema padrão `silver`; código-fonte: o `lab05_silver_fatos_pipeline` importado no passo 1.
4. Modo **Triggered**, compute **Serverless**. Crie e clique **Start**.

Os nomes dos botões são confirmados na primeira tela; se aparecer outro nome, um aviso de pipeline ativo ou um erro, pare e mande o print.

**Checkpoint:** atualização concluída sem erro, com 31 tabelas no grafo (as 30 silver e `meta.dq_regra`). Print do grafo e da aba de qualidade de dados.

## Bloco 5.3 — Conferência de linhas
Rode a célula **Bloco 5.3**. Para cada tabela silver: linhas = linhas da bronze (movimento: todos os lotes; foto: último lote). Sell out = soma dos 5 layouts e estoque = soma dos 4, sem os 12 arquivos em quarentena.

**Checkpoint:** tabela com `bronze`, `silver` e `diferenca` por tabela (as linhas da tabela "O que o lab cria"), todas com diferença 0; `Tabelas silver: 30 | bronze: 14.225.465 linhas | silver: 14.225.465 linhas | com diferença: 0` e `LINHAS OK`.

## Bloco 5.4 — Qualidade (`meta.dq_resultado`)
Rode a célula **Bloco 5.4**. Ela grava uma linha por execução × tabela × regra, com linhas avaliadas, linhas violadas, % e o código do gabarito, mais as duas linhas de ressalva do DIST12. Depois compara com as métricas das expectations no log de eventos do pipeline.

**Checkpoint:** só estas linhas com violação ou ressalva (as outras 87 regras com 0):

| tipo | tabela | regra | gabarito | linhas violadas |
|---|---|---|---|---|
| RESSALVA | sellout | arquivo_em_quarentena | I2 | 6.998 |
| RESSALVA | estoque | arquivo_em_quarentena | I2 | 2.028 |
| REGRA | recebimento_arquivo | recebido_no_prazo | I1 | 2 (DIST07 ago/2026 e o reenvio do DIST03) |
| REGRA | sellout | arquivo_unico | I3 | 1.803 |
| REGRA | sellout | cnpj_valido | I4 | 3.971 |
| REGRA | sellout | farmacia_cadastrada | I4 | 3.040 |
| REGRA | crm_visita | conta_principal | I5 | 252 |
| REGRA | crm_amostra | conta_principal | I5 | 232 |
| REGRA | sellout | produto_identificado | I6 | 2.064 |

`Log de eventos x linhas marcadas: OK 94 | DIVERGENTE 0 | SEM_METRICA 0` e `QUALIDADE OK`.

## Bloco 5.5 — Checkpoint
Rode a célula **Bloco 5.5**. São 54 checagens, gravadas em `meta.silver_fatos_conferencia`:
- **Linhas (30):** as tabelas do 5.3.
- **Qualidade (3):** log de eventos sem divergência e sem regra sem métrica; nenhuma regra sem problema plantado com violação (isso também cobre as conversões de tipo).
- **Sinais (5):** RE e S1 sem valor positivo; receita líquida total da silver = F2 − RE − S1 da bronze; notas estornadas + S1 = 0,00; nenhum documento da ACDOCA com saldo diferente de zero; F5 com 6 notas estornadas em abr/2026 (R$ 10,36 mi).
- **Gabarito (16):** I1 (prazo 2026-09-08 e 12 dias de atraso; 2 arquivos fora do prazo), I2 (6.998 / 2.028 e nenhuma linha do DIST12 de jul/2026 em diante na silver), I3 (o reenvio marcado; 1.803 / 1.803 linhas; DIST03 em mai/2026 com 141.749 unidades, sem duplicar), I4 (15 CNPJs inválidos em 3.971 linhas do DIST11; 40 sem cadastro em 3.040 linhas, 20 + 20; regra do pipeline igual à `meta.cnpj_valido`), I5 (252 visitas e 232 amostras ligadas à conta principal; 15% das visitas desses médicos na duplicata), I6 (3 EANs do DIST18, 2.064 linhas, 139.264 caixas) e S1 (observações iguais à bronze; as 3 visitas do gabarito com o texto guardado).

**Checkpoint:** `Linhas: 30 OK, 0 NOK | Qualidade: 3 OK, 0 NOK | Sinais: 5 OK, 0 NOK | Gabarito: 16 OK, 0 NOK`, `Checagens: 54 | OK: 54 | NOK: 0` e `CHECKPOINT OK · execução <id_execucao>` (a célula termina com erro se houver NOK).

## Bloco 5.6 — Documentação
Claude faz a apostila `Labs\Lab05_Silver_Fatos.docx` (e `docs\Lab05_Silver_Fatos.md`), o `Resumo_Labs\Resumo_lab05.docx` e a linha no `resumo_zanonpharma.xlsx`, com o desvio D4 (Word e Excel fechados antes).

**Desvio D4 (encontrado na preparação):** o gabarito do C2 cita `ABGRU = Z1` (falta de estoque), mas nenhum item de pedido tem motivo de recusa: o corte da losartana aparece como confirmação parcial. Os números do gabarito batem pela diferença entre pedido e confirmado (`silver.pedido.qtd_cortada`): 637.729 caixas pedidas, 272.982 confirmadas (42,8%) e 364.747 cortadas em R3 e R6 em abr–mai/2026. Impacto: nenhum no Lab 5; os Labs 10 e 16 medem o corte por `qtd_cortada`, e não pelo motivo. Ação: completar o texto do C2 no gabarito antes do Lab 10.

---

### Se der NOK
- **5.1 com `PRÉ-REQUISITO NOK`:** mande o print da lista de problemas.
- **5.2 com erro no pipeline:** mande o print do erro (aba de eventos ou mensagem da tabela); depois da correção, o pipeline é reiniciado e recalcula as tabelas.
- **5.3 com `PIPELINE INCOMPLETO` ou `LINHAS NOK`:** mande o print da tabela de linhas.
- **5.4 com `SEM_METRICA` ou `DIVERGENTE`:** mande o print da tabela de comparação (e a mensagem, se aparecer "Não foi possível ler o log de eventos").
- **5.5 com `CHECKPOINT NOK`:** mande o print da tabela (colunas `esperado` e `encontrado`).
