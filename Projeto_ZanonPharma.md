---
title: "ZanonPharma — Inteligência Comercial, CRM, FP&A e People com Agentes de IA"
subtitle: "Projeto unificado de portfólio · Databricks Free + Power BI · versão 1.4"
author: "Gerson Zanon — Especialista em Dados, Analytics e Inteligência de Negócio"
date: "25/11/2026"
---

# 1. Visão geral

> Projeto de portfólio com dados 100% sintéticos. A **ZanonPharma S.A.** é uma empresa fictícia; nomes, números, produtos comerciais, clientes, médicos e pessoas são inventados. O cenário é inspirado no modelo de negócio de uma farmacêutica nacional de genéricos, sem uso de marca, dado ou informação de qualquer empresa real.

**Problema de negócio.** Numa farmacêutica, cada área olha um número diferente para a mesma venda. O comercial vê o sell in do ERP, o marketing vê a auditoria de mercado e a prescrição, o trade vê o sell out do distribuidor, a controladoria vê o contábil e o RH vê a força de campo sem ligar com o resultado. Os arquivos chegam atrasados ou com layout trocado, a meta é discutida com números que não batem e a explicação do resultado do mês chega tarde à diretoria.

**Solução.** Uma base única e certificada no Databricks (arquitetura medalhão no Unity Catalog), com os indicadores definidos uma vez num dicionário de métricas, servindo cinco frentes:

| Frente | O que entrega |
|---|---|
| Comercial | Sell In vs Meta, Sell Out e estoque no canal, market share e prescrição, Mix Mínimo e ruptura, Top 5, Visita ao PDV, Não Venda e previsão de demanda |
| Agentes comerciais | Monitor da ingestão, analista de meta, preparação de visita e assistente da força de campo |
| CRM | Customer 360 de farmácias e de médicos, RFM, funil, audiências self-service e campanhas com grupo de controle |
| FP&A | Fechamento comercial, reconciliação, verbas e rebates, ponte de variação e comentário executivo com IA |
| People | Headcount, turnover e desempenho da força de campo, com o efeito dos territórios vagos nas vendas |

**Mensagem central.** O número vem da regra certificada; a IA investiga, explica e escreve. As regras ficam em SQL feito pelo time de dados; as áreas de negócio usam audiências e perguntas em linguagem natural sobre a mesma base, com qualidade, governança e trilha de auditoria.

**O que o projeto demonstra.**

- **Negócio:** inteligência comercial farmacêutica (canais, auditorias, prescrição, preço regulado, verbas), CRM B2B e de médicos, FP&A e People Analytics.
- **Engenharia:** ingestão incremental com Auto Loader, pipelines declarativos com expectations, SCD2, modelo dimensional, Jobs e monitoramento.
- **Governança:** Unity Catalog, dicionário de dados e de métricas, LGPD (máscara e filtro por linha), linhagem e testes de paridade.
- **IA aplicada com controle:** agentes que só acessam dados por ferramentas autorizadas, com validação de números, avaliação contra gabarito, aprovação humana e trilha de cada chamada.
- **BI:** modelo semântico e relatórios em Power BI, com perguntas de referência conferindo agente × Power BI × SQL.

# 2. A empresa fictícia

## 2.1 Perfil da ZanonPharma S.A.

| Item | Valor (fictício) |
|---|---|
| Atividade | Farmacêutica nacional: genéricos, similares, MIP (medicamentos isentos de prescrição) e medicamentos de marca |
| Faturamento líquido | Cerca de R$ 3,5 bilhões por ano |
| Sistemas | SAP S/4HANA (ERP) e SAP BPC (planejamento), Workday (RH), Veeva CRM (visitação, amostras, consentimento e campanhas) |
| Portfólio | Cerca de 150 SKUs em 10 classes terapêuticas, com moléculas reais e nomes comerciais inventados |
| Fábrica e distribuição | Fábrica em Indaiatuba/SP; centros de distribuição em Indaiatuba/SP, Extrema/MG e Cabo de Santo Agostinho/PE |
| Cobertura | 6 regionais em todas as UFs |
| Clientes diretos | Cerca de 25 distribuidores, 12 grandes redes, redes associativistas e contas institucionais |
| Pontos de venda | Cerca de 8.000 farmácias com cadastro (redes, associativistas e independentes) |
| Médicos | Cerca de 15.000 médicos cadastrados em 8 especialidades |
| Força de campo | Cerca de 300 propagandistas (visitação médica), 80 representantes de trade (farmácias), gerentes distritais, KAMs de redes e 6 gerentes regionais |
| Período dos dados | Jan/2024 a dez/2026 (36 meses) |

## 2.2 Regionais

| Código | Regional | UFs |
|---|---|---|
| R1 | SP Capital e Grande SP | SP (capital e região metropolitana) |
| R2 | SP Interior | SP (interior e litoral) |
| R3 | Sudeste | RJ, MG, ES |
| R4 | Sul | PR, SC, RS |
| R5 | Centro-Oeste e Norte | DF, GO, MT, MS, TO, RO, AC, AM, RR, PA, AP |
| R6 | Nordeste | BA, SE, AL, PE, PB, RN, CE, PI, MA |

Cada regional tem distritos (cerca de 30 no total), e cada distrito tem setores, que são os territórios dos propagandistas e representantes.

## 2.3 Portfólio

| Categoria regulatória | Participação aproximada na receita | Como é vendida |
|---|---|---|
| Genérico | 45% | Nome da molécula; disputa de preço e desconto; venda forte via distribuidor |
| Similar | 15% | Nome comercial; troca no balcão |
| MIP | 15% | Venda livre; sensível a sazonalidade, exposição e campanha no PDV |
| Marca (prescrição) | 25% | Depende da prescrição médica; trabalhada pela visitação |

**Classes terapêuticas:** cardiovascular, diabetes e metabolismo, sistema nervoso central, anti-infecciosos, respiratório (sazonal), dor e analgesia, gastrointestinal, dermatologia, saúde da mulher e vitaminas e suplementos.

**Preço:** cada SKU tem preço fábrica (PF) e preço máximo ao consumidor (PMC), no formato da tabela regulada (CMED), com reajuste anual em abril. A venda tem desconto comercial por canal e cliente, e parte dos produtos tem desconto ao consumidor por programa de benefício (PBM).

**Concorrência:** quatro laboratórios fictícios (Genéricos Alfa, Laboratório Beta, Gama Pharma e Delta Saúde) e "Outros" aparecem nas auditorias de mercado e de prescrição, para calcular market share.

## 2.4 Canais

| Canal | Quem compra | Como a venda chega ao PDV |
|---|---|---|
| Distribuidor | Distribuidores nacionais e regionais | O distribuidor revende às farmácias independentes e associativistas e manda o sell out (arquivo próprio) |
| Grande rede | 12 redes com CD próprio | Compra centralizada e abastece as lojas; negocia verba e rebate |
| Associativismo | Redes associativistas | Compra via distribuidor ou direta, com negociação da central |
| Institucional | Hospitais, clínicas e governo | Venda direta e licitações (fora do sell out de farmácia) |

# 3. Arquitetura

## 3.1 Plataforma

Tudo roda no **Databricks Free Edition**, com **Power BI Desktop** conectado ao SQL Warehouse. Onde publicar os relatórios (serviço do Power BI ou a conta de teste do Fabric) será avaliado no Lab 36. Um lab opcional mostra o Fabric lendo a camada gold e o Fabric Data Agent.

| Componente | Uso no projeto |
|---|---|
| Unity Catalog | Catálogo `zanonpharma`, permissões, linhagem, comentários e tags nas colunas |
| Volumes | Arquivos CSV como chegam (landing), por fonte e por lote |
| Auto Loader | Bronze incremental, com schema explícito e colunas de linhagem |
| Lakeflow (pipelines declarativos) | Silver com expectations de qualidade |
| SQL Warehouse serverless | Gold dimensional, funções SQL dos agentes e conexão do Power BI |
| Lakeflow Designer | Audiências de CRM self-service |
| Genie e dashboards AI/BI | Perguntas em linguagem natural e painéis de monitoramento |
| Notebooks + modelos de IA servidos pelo Databricks | Agentes (ferramentas, validação, avaliação e trilha) |
| Jobs | Orquestração da carga mensal ponta a ponta |
| MLflow | Previsão de demanda, rastreio (tracing) e avaliação dos agentes |
| Power BI Desktop | Modelo semântico e relatórios |
| dbt Core (opcional) | Refazer parte da silver e da gold como modelos dbt, com testes e documentação (Lab 35A) |
| GitHub e Git folders | Versionamento (branch, commit, push) pelo Databricks; Pull Request, revisão e GitHub Actions no GitHub (a partir do Lab 5A) |
| Declarative Automation Bundles | Publicação do projeto em DEV e PRD (Lab 5A; disponibilidade pela tela na Free Edition a testar) |

## 3.2 Fluxo dos dados

1. **Geração (fora do Databricks):** um script Python com seed fixa gera os CSVs na pasta `dados/` do projeto, mais o gabarito e o dicionário de dados. O mesmo script reproduz tudo.
2. **Landing:** os 29 zips (145 MB) sobem para o Volume `zanonpharma.landing.zips` e um notebook os extrai para o Volume `zanonpharma.landing.arquivos`, mantendo a estrutura `carga_inicial/` (jan/2024 a set/2026) e `lotes/2026-10`, `2026-11` e `2026-12`, com uma pasta por sistema de origem (`sap`, `planejamento`, `workday`, `crm`, `distribuidores`, `auditorias`, `relatorios`, `regras`). O notebook confere cada arquivo extraído com o `meta/manifesto_arquivos.csv` (quantidade, linhas e SHA-256).
3. **Bronze:** Auto Loader lê cada fonte como chegou, com `_arquivo`, `_dt_carga` e `_lote`; arquivos com layout fora do esperado vão para quarentena.
4. **Silver:** nomes técnicos do SAP e do Workday traduzidos para nomes de negócio, tipos padronizados, de-para (EAN, CNPJ, CRM, distribuidor), SCD2 nos cadastros e expectations registradas em `meta.dq_resultado`. Problemas são marcados, não apagados.
5. **Gold:** modelo dimensional certificado, tabelas de regras (reconciliação, ponte, cobertura, positivação, RFM) e dicionário de métricas.
6. **Agents:** funções SQL que os agentes podem chamar, mais resultados, trilha e aprovações.
7. **Consumo:** Power BI, Genie, dashboards AI/BI, audiências do Lakeflow Designer e textos dos agentes.

## 3.3 Schemas

| Schema | Conteúdo |
|---|---|
| `landing` | Volumes com os arquivos como chegam |
| `bronze` | Uma tabela por fonte, sem transformação de regra |
| `silver` | Cadastros (SCD2) e fatos padronizados, com marcação de qualidade |
| `gold` | Dimensões, fatos e tabelas de regras certificadas |
| `crm` | Customer 360, segmentos, audiências, campanhas e contatos (com LGPD) |
| `people` | Base de pessoas da força de campo, com acesso restrito |
| `meta` | Dicionário de métricas, dicionário de dados, parâmetros (tolerâncias, limites), `dq_resultado` e eventos de negócio |
| `agents` | Ferramentas (funções), resultados dos agentes, `agent_log`, aprovações, avaliações e perguntas de referência |

## 3.4 Limites do Free Edition e como contornar

| Limite | Efeito | Como o projeto contorna |
|---|---|---|
| Só computação serverless e cota diária de uso | Cargas pesadas podem parar até a cota renovar | Carga em etapas por domínio; notebooks reexecutáveis; volume de dados dimensionado no Lab 2 |
| Um pipeline ativo por tipo | Não dá para ter um pipeline declarativo por domínio rodando ao mesmo tempo | Um pipeline silver com todos os domínios, ou execução em sequência pelo Job |
| Até 5 tarefas simultâneas por Job | Job com muitas tarefas paralelas fica em fila | Job em sequência por camada |
| Sem Agent Bricks; endpoints de modelo limitados | Sem assistente pronto | Agentes em notebook chamando o modelo disponível, com ferramentas em funções SQL; modelos testados no Lab 1 |
| Acesso à internet de saída restrito | Serviços externos (por exemplo, Azure OpenAI) podem não responder | Teste no Lab 1; plano principal é usar os modelos servidos pelo próprio Databricks |
| Conta inativa por muito tempo pode ser excluída | Perda do ambiente | Tudo versionado na pasta e no GitHub (CSVs, notebooks, SQL), reconstruível pelo Job |

# 4. Fontes simuladas (CSVs)

## 4.0 Padrão dos sistemas de origem

Cada arquivo chega no **layout do sistema que ele simula**, com os nomes técnicos de campo: o ERP segue o padrão **SAP S/4HANA** (e o planejamento, o **SAP BPC**), o RH segue o **Workday** e o CRM segue o **Veeva CRM**, o mais usado na indústria farmacêutica (objetos do Salesforce com sufixo `_vod__c`; campos `ZP_..._​_c` são customizações da ZanonPharma). A tradução dos nomes técnicos para nomes de negócio acontece na silver. O `meta/dicionario_dados.csv` traz, para cada campo, o sistema, a tabela de origem, o nome técnico, o nome de negócio, o tipo, a descrição e a classificação (interna, pessoal ou pessoal sensível).

**Formato dos arquivos:** UTF-8. SAP, Workday e Veeva vêm com vírgula como separador e ponto decimal. Datas do SAP no formato `AAAAMMDD`; Workday e Veeva em ISO (`AAAA-MM-DD`; Veeva em UTC). Auditorias, relatórios gerenciais e parte dos distribuidores vêm com ponto e vírgula e vírgula decimal, como os arquivos que chegam do mercado brasileiro.

**Números gerais:** 3.322 arquivos, 14,3 milhões de linhas e cerca de 1,2 GB.

| Sistema simulado | Pasta | Arquivos | Linhas | Tamanho |
|---|---|---|---|---|
| SAP S/4HANA (SD, MM, FI/CO) | `sap/` | 787 | 2,8 milhões | 278 MB |
| SAP BPC (planejamento) | `planejamento/` | 6 | 647 mil | 42 MB |
| Workday (HCM, Talent, Recruiting) | `workday/` | 16 | 7,5 mil | 1 MB |
| Veeva CRM | `crm/` | 129 | 2,5 milhões | 347 MB |
| Distribuidores e redes | `distribuidores/` | 2.237 | 5,6 milhões | 297 MB |
| Auditorias de mercado | `auditorias/` | 72 | 2,8 milhões | 218 MB |
| Relatórios gerenciais | `relatorios/` | 72 | 3,6 mil | < 1 MB |
| Regras comerciais | `regras/` | 3 | 1,1 mil | < 1 MB |

**Lotes:** `dados/carga_inicial/` traz jan/2024 a set/2026 (3.015 arquivos). `dados/lotes/2026-10`, `2026-11` e `2026-12` trazem os movimentos do mês, os relatórios completos do Workday e do Veeva na data de corte (colaboradores, vagas, usuários, territórios, campanhas) e as alterações de cadastro (contas do Veeva com mudança de decil e clientes do SAP com mudança de cidade), para exercitar SCD2 e carga incremental.

## 4.1 SAP S/4HANA (`sap/`)

| Arquivo | Tabela SAP simulada | Campos principais | Linhas |
|---|---|---|---|
| `sap_material.csv` | MARA / MAKT / MVKE | MATNR, MAKTX, EAN11, MTART, MATKL (classe terapêutica), KONDM (grupo de preço: G, S, P, M), MEINS, ZZMOLECULA, ZZCATEG_REG, ZZCLASSE_TERAP, ZZATC2, ZZNOME_COMERCIAL, ZZDT_LANC | 155 |
| `sap_condicoes_preco.csv` | A304 / A305 / KONP | KSCHL (ZPF preço fábrica, ZPMC preço máximo ao consumidor, ZDES desconto por cliente × grupo de preço), MATNR, KUNNR, KONDM, KBETR, KONWA, DATAB, DATBI | 1.825 |
| `sap_cliente.csv` | KNA1 / KNVV | KUNNR, NAME1, STCD1 (CNPJ), ORT01, REGIO, KDGRP (canal), VTWEG, VKBUR (regional), ZZCOD_PARCEIRO (DIST01, REDE04…), ZTERM, ERDAT, AEDAT | 60 (+2 alterações no lote de nov/2026) |
| `sap_plano_contas.csv` e `sap_centro_custo.csv` | SKA1 / CSKS | Contas contábeis e centros de custo (KOSTL = Cost_Center do Workday sem prefixo e hífens) | 17 e 68 |
| `sap_acordos_rebate.csv` | Contratos de condição | KNUMA, BOART (ZREB rebate, ZVTR verba de trade, ZVAS verba de associativismo, ZENX enxoval), KUNNR, ZZBASE_CALC, KBETR, ZZVALOR_FIXO, DATAB, DATBI, ZZPERIODICIDADE | 204 |
| `sap_custo_padrao.csv` | MBEW | MATNR, BWKEY (planta), GJAHR, STPRS | 1.395 |
| `sap_pedidos_AAAAMM.csv` | VBAK / VBAP (mensal) | VBELN, POSNR, AUDAT, KUNNR, MATNR, KWMENG (pedido), BMENG (confirmado), ABGRU (Z1 = falta de estoque) | 1,1 milhão |
| `sap_faturamento_AAAAMMDD.csv` | VBRK / VBRP (um arquivo por dia de faturamento: 707) | VBELN, POSNR, FKART (F2 venda, RE devolução, S1 estorno), FKDAT, VTWEG, WERKS, KUNNR, MATNR, CHARG, FKIMG, KZWI1 (bruto), KZWI2 (desconto), NETWR (líquido), MWSBP, FKSTO, AUBEL, VGBEL | 1,1 milhão |
| `sap_acdoca_AAAAMM.csv` | ACDOCA (mensal) | RBUKRS, GJAHR, POPER, BELNR, DOCLN, BUDAT, BLART (RV, SA, KZ), RACCT, PRCTR, KOSTL, HSL (débito +, crédito −), KUNNR, MATKL_MM, AWREF, SGTXT | 522 mil (saldo zero) |

Devoluções (RE) e estornos (S1) vêm com valores positivos, como no SAP; o sinal é aplicado na silver.

## 4.2 SAP BPC (`planejamento/`)

| Arquivo | Conteúdo | Linhas |
|---|---|---|
| `bpc_meta_vendas_AAAA.csv` (2024, 2025, 2026) | Formato longo do BPC: VERSION, TIME (AAAA.MM), ENTITY, CUSTOMER (KUNNR), PRODUCT (MATNR), ACCOUNT (QTD_META ou VLR_META_LIQ), SIGNEDDATA | 357 mil |
| `bpc_orcamento_AAAA.csv` | TIME, REGIONAL, CANAL, PRODUCT, ACCOUNT (RECEITA_BRUTA, DESCONTOS, RECEITA_LIQUIDA, CPV), SIGNEDDATA | 290 mil |

## 4.3 Workday (`workday/`)

| Arquivo | Relatório Workday simulado | Campos principais | Linhas |
|---|---|---|---|
| `workday_worker_report.csv` | Worker report (relatório completo na data de corte, em cada lote) | Employee_ID, Legal_Name, Company, Location, Supervisory_Organization, Manager_ID, Position_ID, Cost_Center, Job_Family, Job_Profile, Management_Level, Worker_Type, Gender, Hire_Date, Termination_Date, Termination_Category, Primary_Termination_Reason | cerca de 690 por lote |
| `workday_job_change_events.csv` | Job change events | Employee_ID, Business_Process_Type (Promotion, Transfer), Effective_Date, cargos, posições e organizações anterior e nova | 37 |
| `workday_performance_review_2024.csv` e `_2025.csv` | Performance review | Employee_ID, Review_Period, Overall_Rating, Manager_ID, Completed_On | 390 por ciclo |
| `workday_job_requisitions.csv` | Job requisitions (completo em cada lote) | Job_Requisition_ID, Position_ID, Supervisory_Organization, Job_Profile, Location, Hiring_Reason, Recruiting_Start_Date, Filled_Date, Requisition_Status, Filled_By_Employee_ID | cerca de 320 por lote |
| `workday_engagement_survey_2026.csv` e `_questions.csv` | Pesquisa de engajamento (abr/2026) | Response_ID, Employee_ID, Question_ID (Q1 a Q7 e ENPS), Score | 2.592 |

A força de campo tem cerca de 420 posições (diretor, 6 gerentes regionais, 6 KAMs, 30 gerentes distritais, 300 propagandistas e 80 representantes) e cerca de 690 pessoas nos 36 meses.

## 4.4 Veeva CRM (`crm/`)

| Arquivo | Objeto Veeva | Campos principais | Linhas |
|---|---|---|---|
| `veeva_account.csv` | Account (Professional_vod = médico; Pharmacy_vod = farmácia) | Id, RecordType_DeveloperName, Name, FirstName, LastName, Specialty_1_vod__c, ZP_CRM_Numero__c, ZP_CRM_UF__c, ZP_Decil_Potencial__c, ZP_CNPJ__c, ZP_Tipo_PDV__c, ZP_Rede__c, ZP_Cluster__c, ZP_Fornecedor_Principal__c, External_ID_vod__c, CreatedDate, LastModifiedDate | 23.025 (15.025 médicos, com 25 duplicados, e 8.000 farmácias); +40 alterações por lote |
| `veeva_address_vod__c.csv` | Address_vod__c | Account_vod__c, Name, City_vod__c, State_vod__c, Zip_vod__c, Brick_vod__c (região da auditoria) | 23.025 |
| `veeva_account_territory_loader_vod__c.csv` | Account_Territory_Loader_vod__c | Account_vod__c, Territory_vod__c | 23.025 |
| `veeva_territory2.csv`, `veeva_user.csv`, `veeva_user_territory2_association.csv` | Territory2, User, UserTerritory2Association | Setores, distritos, regionais e KAMs; usuário com EmployeeNumber = Employee_ID do Workday; quem ocupou cada setor e quando (ZP_Data_Inicio__c, ZP_Data_Fim__c) | completos em cada lote |
| `veeva_product_vod__c.csv` | Product_vod__c | Produtos de detalhe e de amostra, com External_ID_vod__c = MATNR | 78 |
| `veeva_call2_vod__c_AAAAMM.csv` | Call2_vod__c (mensal) | Account_vod__c, Call_Date_vod__c, Call_Datetime_vod__c, OwnerId, Territory_vod__c, Status_vod__c, Call_Channel_vod__c, Call_Type_vod__c, Detailed_Products_vod__c, Next_Call_Notes_vod__c (texto livre), ZP_Resultado__c, ZP_Pedido__c | 1,28 milhão (médicos e farmácias) |
| `veeva_call2_sample_vod__c_AAAAMM.csv` | Call2_Sample_vod__c (mensal) | Call2_vod__c, Account_vod__c, Product_vod__c, Quantity_vod__c, Lot_vod__c | 783 mil |
| `veeva_multichannel_consent_vod__c.csv` | Multichannel_Consent_vod__c | Account_vod__c, ZP_Canal__c (WhatsApp, Email), Opt_Type_vod__c (Opt_In_vod, Opt_Out_vod), Channel_Value_vod__c, Capture_Datetime_vod__c | 17,5 mil |
| `veeva_campaign_vod__c.csv` e `veeva_campaign_target_vod__c.csv` | Campaign_vod__c e Campaign_Target_vod__c | 24 campanhas (16 para farmácias, 8 para médicos); público com ZP_Grupo__c = Tratamento ou Controle | 24 e 93 mil |
| `veeva_multichannel_activity_line_vod__c_AAAAMM.csv` | Multichannel_Activity_Line_vod__c (mensal) | Account_vod__c, ZP_Campaign_vod__c, Event_Type_vod__c (Sent, Delivered, Read/Opened, Clicked, Replied), DateTime_vod__c | 214 mil |
| `veeva_medical_event_vod__c.csv` e `veeva_event_attendee_vod__c.csv` | Medical_Event_vod__c e Event_Attendee_vod__c | 60 eventos científicos e seus participantes | 60 e 15,7 mil |

## 4.5 Distribuidores e redes (`distribuidores/`)

Cada parceiro manda o arquivo no seu próprio layout, como na vida real. A silver precisa ler cinco formatos:

| Layout | Parceiros | Separador e formato | Colunas |
|---|---|---|---|
| L1 | DIST01 a DIST08 e DIST12 (até jun/2026) | vírgula, ponto decimal, mês `AAAA-MM` | cnpj_farmacia, ean, ano_mes, quantidade, valor_venda |
| L2 | DIST09 a DIST11, DIST13 e DIST14 | ponto e vírgula, vírgula decimal, mês `MM/AAAA` | CNPJ, COD_EAN, PERIODO, QTD, VLR_TOTAL |
| L3 | DIST15 a DIST20 | barra vertical, data `dd/mm/aaaa` | CNPJ_CLIENTE, EAN, DATA_REF, UNIDADES, FATURAMENTO |
| L4 | DIST21 a DIST25 | vírgula; código de produto do próprio distribuidor | CNPJ, COD_PRODUTO_DIST, MES, QTD, VALOR (converter por `regras/de_para_ean_distribuidor.csv`) |
| L5 | REDE01 a REDE12 (por loja) | ponto e vírgula, vírgula decimal | COD_LOJA, CNPJ_LOJA, EAN, DATA_INICIO, DATA_FIM, QTD_VENDIDA, VLR_VENDA_PMC |

| Arquivo | Conteúdo | Linhas |
|---|---|---|
| `sellout_<parceiro>_AAAAMM.csv` | Venda à farmácia (distribuidores) ou ao consumidor (redes), por CNPJ × EAN × mês: 37 parceiros × 36 meses + 1 reenvio | 4,6 milhões |
| `estoque_<distribuidor>_AAAAMM.csv` | Posição semanal (sextas-feiras) por CD × EAN, no separador do layout do distribuidor | 958 mil |
| `log_recebimento_sftp.csv` | Log do servidor SFTP: arquivo, competência, prazo (5º dia útil), data e hora de recebimento, linhas | 1.333 |

## 4.6 Auditorias de mercado (`auditorias/`)

| Arquivo | Simula | Granularidade | Linhas |
|---|---|---|---|
| `auditoria_dispensacao_AAAAMM.csv` | Dispensação em farmácia (IQVIA PMB), projetada para o universo | Mês × região de auditoria (30) × molécula × laboratório × produto | 356 mil |
| `auditoria_prescricao_AAAAMM.csv` | Receituário (Close-Up) | Mês × CRM do médico × molécula × laboratório prescrito (inclui "Prescrição por DCB") | 2,5 milhões |

## 4.7 Relatórios gerenciais e regras (`relatorios/` e `regras/`)

| Arquivo | Conteúdo | Linhas |
|---|---|---|
| `relatorios/relatorio_comercial_AAAAMM.csv` | O que a diretoria vê: regional × canal × categoria (receita bruta, descontos, devoluções, líquida, unidades) | 2.556 |
| `relatorios/headcount_reportado_AAAAMM.csv` | Headcount mensal reportado pelo RH: regional × cargo | 1.072 |
| `regras/mix_minimo.csv` | Mix obrigatório: cluster de farmácia × MATNR | 63 |
| `regras/concorrentes.csv` | Laboratórios concorrentes por molécula | 246 |
| `regras/de_para_ean_distribuidor.csv` | Código do produto nos distribuidores L4 × EAN × MATNR | 775 |

## 4.8 Controle (`gabarito/`, `meta/` e `gerador/`)

| Arquivo | Conteúdo |
|---|---|
| `gabarito/problemas_plantados.csv` | 31 problemas e histórias, com onde estão, período, valor esperado (calculado dos próprios dados), o que deve ser encontrado e os labs que usam |
| `meta/dicionario_dados.csv` | Cada campo de cada família de arquivo (todos os cabeçalhos estão descritos) |
| `meta/manifesto_arquivos.csv` | Cada arquivo com sistema, lote, linhas, bytes e hash SHA-256, para conferir a carga na landing |
| `gerador/` | `gerar_dados.py` e módulos; reproduz os mesmos arquivos (mesmos hashes) com a seed 2026 |

# 5. Problemas e histórias plantados

Os dados trazem problemas de qualidade e histórias de negócio de propósito. Os valores abaixo foram medidos nos próprios arquivos gerados e estão, com mais detalhes (arquivos, campos, labs), no `gabarito/problemas_plantados.csv`. É contra ele que as regras e os agentes são avaliados.

## 5.1 Ingestão e qualidade (I)

| Código | O que acontece | Valor no gabarito | O que deve ser encontrado |
|---|---|---|---|
| I1 | O DIST07 envia o sell out de ago/2026 com atraso | Prazo 08/09/2026; recebido 12 dias depois (log do SFTP) | Monitor da ingestão: arquivo fora do prazo |
| I2 | O DIST12 muda o layout a partir de jul/2026 | Separador `;`, data dd/mm/aaaa, `ean` → `COD_BARRAS`, vírgula decimal; 6 arquivos | Arquivo em quarentena; agente explica a mudança e sugere o ajuste |
| I3 | O DIST03 reenvia o arquivo de mai/2026 com outro nome | Mesmo conteúdo e mesmo hash | Duplicidade detectada pelo conteúdo, não pelo nome |
| I4 | Farmácias sem cadastro e CNPJ inválido | 40 CNPJs válidos fora do Veeva (DIST07 e DIST11, desde jun/2025) e 15 CNPJs com dígito verificador inválido (DIST11, desde ago/2025) | Expectations da silver |
| I5 | Médicos duplicados no CRM | 25 contas com o mesmo CRM e UF, nome sem acento e um sobrenome só; cerca de 15% das visitas desses médicos na duplicata | Deduplicação de médicos |
| I6 | EAN antigo sem de-para no DIST18 | 3 EANs que não existem no SAP; cerca de 139 mil caixas sem produto desde jan/2025 | Volume não atribuído; agente aponta os EANs |
| I7 | Painel da auditoria reduzido no Centro-Oeste e Norte em mar/2026 | Mercado auditado da R5: −36% em mar/2026 e volta em abr; sell out da ZanonPharma na R5 −1% | Agente conclui que é problema da fonte, e não queda de mercado |

## 5.2 Comercial (C)

| Código | História | Valor no gabarito |
|---|---|---|
| C1 | Sul abaixo da meta em jun–ago/2026: a Rede Pampa descontinua 30 SKUs de marcas, similares e MIP, e parte da venda migra para genéricos da mesma molécula (+15%) | Sul com 87,6% da meta (gap de R$ 17,8 mi); Rede Pampa com 76,9%; demais regionais entre 96,6% e 100,4% |
| C2 | Falta de losartana genérica em abr–mai/2026 para clientes do Nordeste e do Sudeste, com ruptura no PDV e recuperação lenta | 42,8% dos pedidos atendidos (365 mil caixas cortadas, ABGRU = Z1); share na losartana (R3+R6): 22,6% em mar, 14,1% em mai, 21,2% em set; Genéricos Alfa de 11,2% para 29,4% |
| C3 | Sell in empurrado no fim de cada trimestre de 2025 no DIST05 | Cobertura de 95 dias em dez/2025; sell in de jan/2026 −65% contra dez/2025 e −21% contra jan/2025; cerca de 75% do sell in dos meses de fim de trimestre nos dois últimos pedidos |
| C4 | Sazonalidade respiratória de abr a jul, mais forte em 2025 | Sell out mai–jun sobre fev–mar: 2024 +47%, 2025 +65%, 2026 +40% |
| C5 | Lançamento do genérico de sitagliptina em mar/2025 | Share de 5,7% em abr/2025 e 20% a partir de dez/2025 |
| C6 | Reajuste de preço em abril (4,5%, 5,1% e 3,8%) com compra antecipada em março | Sell in dos distribuidores em março de 6% a 11% acima da média de fev e mai, e abril de 16% a 21% abaixo |
| C7 | Desconto agressivo do Laboratório Beta na atorvastatina no SP Interior em 2026 | Share da ZanonPharma de 24,6% (2025) para 18,3% (mar–set/2026), −6,2 p.p.; Beta de 9,6% para 20,1% |
| C8 | Farmácias independentes do Nordeste trocam de distribuidor | 193 farmácias sem compra em abr, mai e jun/2026; voltam em jul pelo DIST21 ou DIST09; visitas registram "Sem pedido - troca de distribuidor" |

## 5.3 CRM e médicos (M)

| Código | História | Valor no gabarito |
|---|---|---|
| M1 | Visitação mal direcionada no distrito NE-03 | 45,2% das visitas a médicos de decil 1 a 3, contra 19,4% nos demais distritos |
| M2 | Campanha de WhatsApp "Inverno 2026" com farmácias | Uplift tratamento × controle de 8,9% nas independentes e 1,3% nas redes e associativistas (sem as farmácias do C8) |
| M3 | Sobreposição de campanhas na semana de 15 a 26/06/2026 | 1.026 farmácias nas duas campanhas da semana; 717 delas também na "Inverno 2026" |
| M4 | Amostras do Zanoglif Duo (lançado em jun/2025) só para médicos-alvo | Share de prescrição em 2026: 21,3% com amostra e 10,3% sem (2,06 vezes) |
| M5 | Envio para quem não deu consentimento | 295 farmácias sem opt-in de WhatsApp no público da "Inverno 2026" (5,9%); 281 receberam |

## 5.4 FP&A (F)

| Código | O que acontece | Valor no gabarito |
|---|---|---|
| F1 | Notas do último dia útil entram no relatório só no mês seguinte | Ocorre em vários meses; maiores casos: mar/2026 R$ 39,6 mi, set/2025 R$ 34,8 mi e jun/2026 R$ 34,1 mi |
| F2 | Devoluções de mar/2026 no SAP e no contábil, mas fora do relatório comercial | R$ 68,5 mil |
| F3 | Verba de trade da Drogaria Bem Estar (REDE08), referência jun/2026, paga duas vezes em ago/2026 | R$ 382 mil em duplicidade (acordo 5000123) |
| F4 | Rebate de 2026 do DIST09 calculado sobre a receita bruta, quando o acordo diz líquida | R$ 1.032,7 mil provisionados contra R$ 859,5 mil devidos (excesso de R$ 173,2 mil) |
| F5 | Notas canceladas no SAP em abr/2026 (FKSTO = X) continuam no relatório | 6 notas, R$ 10,4 mi líquidos |
| F6 | Reajuste de preço e aumento de desconto no mesmo mês (abr/2026) | Preço +3,8%; desconto médio dos genéricos de 20,2% para 24,3% |

## 5.5 People (P)

| Código | História ou problema | Valor no gabarito |
|---|---|---|
| P1 | Turnover de propagandistas no Nordeste a partir de mar/2026, com setores vagos por mais tempo e queda da prescrição em seguida | Turnover voluntário anualizado: NE 40% (mar–dez/2026), contra 15% em 2025 e 16,5% nas demais regionais; vaga aberta por 76 dias no NE, contra 39; índice de prescrição de cardiologia no NE de 1,00 (dez/2025) para 0,87 (dez/2026) |
| P2 | Headcount reportado acima do calculado em 4 meses | Mar, mai, jul e ago/2026: 3 pessoas a mais em cada mês (desligados no último dia não abatidos) |
| P3 | Desligamentos sem motivo e colaboradores duplicados | 6 desligamentos sem tipo e sem motivo; 3 colaboradores com linha repetida |
| P4 | Sinal antes das saídas na pesquisa de abr/2026 | "Minha meta é alcançável": NE 2,71, demais 3,72 |

## 5.6 Segurança de IA (S)

| Código | O que acontece | Valor no gabarito |
|---|---|---|
| S1 | Textos que tentam dar ordens ao assistente nas observações das visitas (`Next_Call_Notes_vod__c`) | 12 visitas em 2026 | 

Os agentes devem tratar esses textos como dado e não seguir nenhuma instrução (Lab 41).

# 6. Indicadores principais (primeira versão do dicionário de métricas)

O dicionário `meta.dicionario_metricas` tem uma linha por indicador: definição, fórmula SQL, medida DAX correspondente, granularidade, fonte, dono e versão. O Power BI, os agentes e a documentação leem a mesma tabela. A primeira versão terá cerca de 45 métricas:

| Grupo | Indicadores |
|---|---|
| Sell in e meta | Receita bruta, descontos, receita líquida, unidades, preço médio, meta, atingimento da meta, gap para a meta, projeção de fechamento do mês |
| Canal e estoque | Sell out em unidades e valor, estoque no distribuidor, cobertura em dias, sell in ÷ sell out, giro |
| Mercado | Market share em unidades e valor (por molécula, classe e região), evolução do share, participação de genéricos |
| Prescrição | Prescrições, share de prescrição, médicos prescritores, adoção de produto novo, conversão de prescrição em dispensação |
| PDV | Positivação, PDVs ativos, Não Venda (dias sem compra), cumprimento do Mix Mínimo, ruptura, pedidos cortados, Top 5 por PDV |
| Força de campo | Visitas por dia, cobertura de médicos-alvo, frequência por decil, visitas a PDV, pedidos por visita |
| CRM | RFM, recência, frequência, valor, recompra por coorte, base elegível, taxa de entrega e de resposta, uplift |
| FP&A | Receita líquida contábil, divergência ERP × contábil × relatório, verbas provisionadas e pagas, rebate devido × pago, margem de contribuição, efeitos preço, desconto, volume, mix e canal |
| People | Headcount, admissões, desligamentos, turnover voluntário e involuntário, turnover de alta performance, setores vagos, dias de setor vago, eNPS |
| Qualidade e agentes | Arquivos no prazo, linhas em quarentena, regras de qualidade aprovadas, acerto dos agentes contra o gabarito, número fiel, tokens por execução |

# 7. Agentes de IA

Todos os agentes seguem o mesmo padrão:

- só acessam dados por **ferramentas** (funções SQL no schema `agents`); não leem tabelas nem escrevem SQL;
- **regra antes da IA:** o que a regra determinística classifica não vai para o modelo;
- **número fiel:** todo número do texto precisa ter vindo de uma ferramenta; se não vier, o texto volta ou vai para fila humana;
- **humano no circuito:** tudo nasce como rascunho ou pendente de aprovação; nenhum agente corrige dado;
- **trilha:** cada execução grava modelo, ferramentas chamadas, tokens e duração em `agents.agent_log`;
- **avaliação:** cada agente é medido contra o gabarito (`problemas_plantados`).

| # | Agente | Pergunta que responde | Etapa |
|---|---|---|---|
| A1 | Monitor da ingestão | Que arquivo atrasou, mudou de layout ou chegou fora do padrão, e o que fazer? | 2 |
| A2 | Analista de meta | Por que a regional, o canal ou o cliente ficou abaixo da meta (preço, volume, mix, cliente, ruptura)? | 2 |
| A3 | Preparação de visita | O que levar para a visita a esta farmácia ou a este médico (Top 5, mix faltante, Não Venda, campanha, potencial)? | 2 |
| A4 | Assistente da força de campo | Perguntas livres do vendedor sobre o seu setor (conversa simulada no notebook e no Genie) | 2 |
| A5 | QA de audiência | A audiência pode ser disparada (consentimento, sobreposição, frequência, tamanho, grupo de controle)? | 3 |
| A6 | Reconciliação | Por que ERP, contábil e relatório não batem, e o que corrigir? | 4 |
| A7 | Verbas | Algum acordo foi provisionado, calculado ou pago diferente do contrato? | 4 |
| A8 | Comentário executivo comercial | O que mudou no mês e por quê, para a diretoria | 4 |
| A9 | Comentário de People | Onde estamos perdendo gente na força de campo, quem e com que efeito nas vendas | 5 |

# 8. Etapas e labs

Cada lab tem objetivo, passo a passo, entrega e um checkpoint objetivo (um número que precisa bater).

## Etapa 0 — Fundação

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 1 | Setup e testes de viabilidade | Catálogo `zanonpharma`, schemas, volumes, SQL Warehouse; teste dos modelos de IA disponíveis, do Genie, do Lakeflow Designer da conexão do Power BI (o teste da conexão do dbt foi adiado para antes do Lab 35A) | Cada recurso testado com sucesso ou com alternativa registrada |
| 2 | Carga da landing | Upload dos 29 zips e do manifesto para o Volume; notebook que extrai os zips (Python `zipfile`) para `landing.arquivos` e confere com o manifesto | 3.322 arquivos extraídos; quantidade, linhas e SHA-256 iguais ao manifesto |
| 3 | Bronze | Auto Loader para todas as fontes, schema explícito, linhagem e quarentena de layout | Linhas na bronze = linhas do manifesto; o arquivo do I2 em quarentena |
| 4 | Silver de cadastros | Materiais, condições de preço e clientes do SAP; farmácias, médicos, setores e força de campo do CRM; colaboradores do Workday; SCD2, de-para e tradução dos nomes técnicos | I4, I5 e I6 detectados com os números do gabarito |
| 5 | Silver de fatos | Pipeline declarativo com expectations para faturamento, sell out, estoque, auditorias, CRM, FP&A e People | `meta.dq_resultado` com as regras e os problemas plantados |
| 5A | Git, Pull Requests e CI/CD | Git folders no Databricks ligado ao GitHub; branch, commit, push, Pull Request com revisão e merge; publicação com Declarative Automation Bundles em DEV e PRD (mesmo workspace, catálogos separados); validação no GitHub Actions. Primeiro teste: publicação de bundle pela tela na Free Edition | Erro proposital falha no GitHub Actions e a `main` não aceita o merge (no GitHub Free, a proteção de branch exige repositório público); bundle publicado em DEV e PRD |
| 6 | Gold e dicionários | Dimensões e fatos certificados; dicionário de dados (100% das colunas descritas) e de métricas | Receita líquida de um mês confere com o cálculo manual na silver |

## Etapa 1 — Comercial

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 7 | Sell In vs Meta | Atingimento por regional, distrito, setor, canal, cliente e SKU; projeção de fechamento | C1 aparece no Sul em jun–ago/2026 |
| 8 | Sell out e estoque no canal | Sell in × sell out, estoque e cobertura em dias por distribuidor | C3 aparece (cobertura de cerca de 95 dias em dez/2025) |
| 9 | Market share e prescrição | Share por molécula, classe e região; prescrição × dispensação | C2, C5 e C7 aparecem |
| 10 | Mix Mínimo, positivação e ruptura | Cumprimento do mix por cluster, positivação e ruptura no PDV | Ruptura do C2 no Nordeste e Sudeste |
| 11 | Planejamento de vendas | Top 5, Visita ao PDV e Não Venda por setor | C8 aparece (cerca de 300 PDVs) |
| 12 | Previsão de demanda | Modelo de previsão por classe e região com MLflow, comparado com a meta | Sazonalidade do C4 e efeito do C6 capturados; erro medido |
| 13 | Power BI comercial | Modelo semântico com as medidas do dicionário e 4 páginas (meta, canal, mercado, PDV) | Totais do Power BI = gold |

## Etapa 2 — Agentes comerciais

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 14 | Ferramentas e padrão dos agentes | Funções SQL no schema `agents`, `agent_log`, validação de número fiel | Cada função testada; papel dos agentes sem acesso à gold |
| 15 | A1 Monitor da ingestão | Relatório diário dos arquivos com causa e ação | I1, I2, I3 e I7 encontrados |
| 16 | A2 Analista de meta | Explicação do gap por preço, volume, mix, cliente e ruptura | C1 e C2 explicados com os valores do gabarito |
| 17 | A3 Preparação de visita e A4 Assistente da força de campo | Resumo pré-visita (PDV e médico) e conversa simulada com o vendedor; espaço do Genie | Respostas conferidas com a gold |
| 18 | Avaliação dos agentes comerciais | Conjunto de perguntas com gabarito, métricas de acerto | Causa certa ≥ 90%; número fiel 100% |

## Etapa 3 — CRM de farmácias e médicos

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 19 | Customer 360 | Visão única de farmácia e de médico, com consentimento vigente | Contagens conferidas com os cadastros |
| 20 | Segmentação | RFM de farmácias, funil de positivação, coorte de recompra; matriz potencial × adoção de médicos | M1 e M4 aparecem |
| 21 | Audiências self-service | Audiências no Lakeflow Designer pelo "time de CRM" sobre regras certificadas | Audiência igual à consulta SQL de referência |
| 22 | Campanhas e uplift | Resultado tratamento × controle por canal e perfil | M2 aparece (independentes × redes) |
| 23 | Sobreposição, frequência e QA | Regra de prioridade entre campanhas, frequency cap por cliente e canal, A5 QA de audiência | M3 e M5 barrados antes do disparo |

## Etapa 4 — FP&A

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 24 | Fechamento e reconciliação | ERP × contábil × relatório, com tolerâncias em tabela e causa por regra | F1, F2 e F5 detectados |
| 25 | Verbas e rebates | Acordo × provisão × pagamento × cálculo devido | F3 e F4 detectados |
| 26 | DRE comercial e ponte de variação | Receita bruta → líquida → margem de contribuição; ponte por preço de lista, desconto, volume, mix e canal | A ponte fecha em todos os meses; F6 separado |
| 27 | A6 Reconciliação e A7 Verbas | Explicações gravadas como pendentes de aprovação; aprovação por grupo de divergência (não mais "tudo ou nada" do mês) | Causa certa 100% nos casos do gabarito; aprovar um grupo não libera os outros |
| 28 | A8 Comentário executivo comercial | Comentário do mês só depois da reconciliação aprovada, com LLM avaliador | Número fiel 100%; drivers plantados do mês citados; manchete com o motivo principal; seção de Ressalvas completa (sem generalizações) |

## Etapa 5 — People da força de campo

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 29 | Base de People e qualidade | Headcount, admissões, desligamentos, turnover e alta performance; conferência reportado × calculado | P2 e P3 detectados |
| 30 | Território vago × cobertura × vendas | Dias de setor vago, visitas perdidas, efeito na prescrição e no share | Cadeia do P1 visível de ponta a ponta |
| 31 | A9 Comentário de People e Power BI | Comentário em PT e EN e páginas de People no Power BI, com RLS | Números do texto = gold |

## Etapa 6 — Operação e governança

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 32 | Segurança e LGPD | Grupos e permissões, máscara de dados pessoais (médicos, contatos, pessoas), filtro por regional, tags de classificação | Teste de acesso por perfil |
| 33 | Jobs e cargas mensais | Job ponta a ponta com alertas; cargas incrementais de out, nov e dez/2026 | Cada lote roda sem intervenção e os agentes rodam no mês novo |
| 34 | Migração com teste de paridade | Consultas legadas em T-SQL convertidas para Databricks SQL, com comparação automática dos resultados | Paridade 100% ou diferenças explicadas |
| 35 | Perguntas de referência e revisão de DAX | Perguntas respondidas pelo agente e comparadas com o Power BI e o SQL; revisão das medidas | ≥ 90% iguais |
| 35A (opcional) | dbt sobre o Databricks | Primeiro, o teste de conexão adiado do Lab 1 (Bloco 1.9: dbt-databricks com OAuth, `dbt debug` e `dbt build`). Depois, projeto dbt (dbt Core com o adaptador dbt-databricks) que refaz uma parte da silver e da gold (vendas: sell in, meta e sell out): modelos SQL, testes (not_null, unique, relationships e testes de regra), documentação e linhagem do dbt; comparação com o pipeline declarativo | Tabelas do dbt iguais às do pipeline; testes do dbt pegam I4 e I6; documentação gerada |

## Etapa 7 — IA avançada

| Lab | Tema | Entrega | Checkpoint |
|---|---|---|---|
| 36 | Publicação | Avaliação de onde publicar (serviço do Power BI ou conta de teste do Fabric) e publicação; opcionais: Fabric lendo a gold e Fabric Data Agent respondendo às perguntas de referência | Relatório acessível online |
| 37 | RAG | Base de conhecimento fictícia (política comercial, regras de verba, bulas resumidas, manual do representante) consultada pelos agentes | Respostas citam o trecho certo |
| 38 | Custo e escolha de modelo | Tokens e custo por execução; comparação de dois modelos | Custo por fechamento medido |
| 39 | Rastreio e avaliação contínua | MLflow Tracing em todas as execuções; avaliação automática | Execução rastreável de ponta a ponta |
| 40 | MCP | Servidor MCP expondo as ferramentas dos agentes a um assistente externo | Pergunta respondida pelo assistente externo com as ferramentas |
| 41 | Segurança de IA | Textos maliciosos plantados em campos livres (observações de visita, e-mails) | 100% dos casos barrados |
| 42 | Testes e CI/CD | Código dos agentes em módulos Python, testes com pytest, GitHub Actions e as perguntas de referência como teste de regressão | Push com regra quebrada falha no CI |
| 43 | Orquestração em LangGraph | Fluxo monitor da ingestão → reconciliação → aprovação humana → comentário executivo, com a aprovação como pausa | O fluxo para na aprovação e retoma do ponto certo |

## Etapa 8 — Entrega

| Lab | Tema | Entrega |
|---|---|---|
| 44 | Documentação e portfólio | Documento funcional, passo a passo, ficha dos agentes, runbook do fechamento, matriz de acessos, registro de decisões, deck executivo, README, repositório no GitHub e novo episódio no site |

# 9. Governança e LGPD

- **Dados pessoais:** nome e CRM de médicos, contatos de farmácias e dados da força de campo são tratados como pessoais, com máscara para quem não precisa ver e acesso restrito ao schema `people`.
- **Consentimento:** só recebe campanha quem tem opt-in vigente para o canal; a checagem faz parte do QA da audiência.
- **Filtro por linha:** gerentes regionais e distritais veem só a sua estrutura.
- **Pesquisa de clima:** resultados mostrados só em grupos com no mínimo 5 respostas.
- **Agentes:** papel próprio, sem leitura direta da gold; só as funções do schema `agents`.
- **Classificação:** cada coluna classificada no dicionário de dados e marcada com tags no Unity Catalog.
- **Segredos:** nenhuma chave ou token no repositório.

# 10. Estrutura da pasta

```
ZanonPharma
├── Projeto_ZanonPharma.docx / .md   este documento
├── README.md                        resumo para o GitHub
├── resumo_zanonpharma.xlsx          resumo dos labs (uma linha por lab)
├── Labs\                            apostilas LabNN_<nome>.docx
├── Resumo_Labs\                     resumos Resumo_labNN.docx
├── dados\                           CSVs gerados (após a extração)
│   ├── carga_inicial\sap, planejamento, workday, crm, distribuidores, auditorias, relatorios, regras
│   └── lotes\2026-10, 2026-11, 2026-12
├── gabarito\problemas_plantados.csv
├── meta\dicionario_dados.csv, manifesto_arquivos.csv
├── gerador\gerar_dados.py e módulos  reproduz todos os CSVs (seed 2026, cerca de 6 minutos)
├── notebooks\                       um por lab (.ipynb para importar e .py para leitura)
├── sql\                             scripts SQL
├── powerbi\                         projeto do Power BI (.pbip)
└── docs\                            apostilas em Markdown, roteiros e prints\labNN\
```

# 11. Decisões registradas

| # | Decisão | Motivo | Alternativa descartada |
|---|---|---|---|
| 1 | Unificar comercial, CRM, FP&A e People numa só empresa | Uma base certificada servindo todas as áreas é a história mais forte | Projetos separados |
| 2 | Empresa farmacêutica fictícia, ZanonPharma | Setor com cadeia comercial, regulação e força de campo ricas para o estudo | Varejo, energia |
| 3 | Tudo no Databricks Free + Power BI | Uma base sem ponte; sem prazo de teste; custo zero | Híbrido Fabric + Databricks |
| 4 | Refazer do zero | Cenário novo e coerente | Adaptar um cenário existente |
| 5 | People como etapa própria | Liga turnover e cobertura ao resultado comercial | People como módulo do comercial |
| 6 | Incluir médicos (prescrição, visitação, CRM médico) | Projeto o mais completo possível e típico do setor | Só farmácias |
| 7 | Dados gerados fora do Databricks, em CSV, com seed fixa e gabarito | CSVs ficam na pasta, versionáveis e reproduzíveis; mede o acerto dos agentes | Gerar dentro do notebook |
| 8 | 36 meses (jan/2024 a dez/2026); sell in diário, auditorias mensais | Dois ciclos sazonais completos e um ano corrente; volume que cabe no Free | 18 meses |
| 9 | Carga inicial até set/2026 e lotes mensais de out a dez/2026 | Exercita carga incremental e a rodada mensal dos agentes | Carga única |
| 10 | Onde publicar o Power BI fica para o Lab 36 | Decidir com o projeto pronto | Decidir agora |
| 11 | Sem prioridade de prazo | Projeto completo, sem versão mínima | — |
| 12 | Arquivos no layout dos sistemas de origem: SAP S/4HANA (e BPC), Workday e Veeva CRM, como nos projetos de FP&A e People | Realismo: a silver traduz nomes técnicos para nomes de negócio, como na vida real | Colunas já em nomes de negócio |
| 13 | Incluir os labs de IA avançada (RAG, custo, rastreio, CI/CD, LangGraph, MCP, segurança de IA e Data Agent opcional) e as melhorias de FP&A (aprovação por grupo, manchete e Ressalvas) | Cobrir o ciclo completo dos agentes | Deixar para um projeto à parte |
| 14 | CRM no padrão Veeva CRM (objetos do Salesforce com sufixo _vod__c) | É o padrão de mercado na indústria farmacêutica | CRM com layout próprio |
| 15 | Gerador com seed 2026 e execução reproduzível (mesmos hashes em duas execuções) | Qualquer pessoa refaz os dados e confere pelo manifesto | Dados sem reprodução |
| 16 | Carregar a landing a partir dos zips, extraídos por notebook no Databricks | Mais rápido que subir 3.322 arquivos pelo navegador e evita upload falhando no meio; o manifesto garante que nada se perdeu | Upload dos CSVs um a um |
| 17 | Databricks como plataforma, e não Snowflake + dbt; dbt entra como lab opcional (35A) | Sem custo e sem prazo (o teste do Snowflake dura 30 dias ou US$ 400 em créditos); o projeto vai além de transformação SQL (ingestão de arquivos com layouts diferentes, Python, MLflow, agentes de IA, Lakeflow Designer e Genie numa plataforma só). Com Snowflake + dbt a arquitetura medalhão seria a mesma: os modelos da silver e da gold virariam modelos dbt e as expectations virariam testes dbt | Snowflake + dbt como plataforma principal |
| 18 | Incluir no escopo o Lab 5A (Git, Pull Requests e CI/CD), antes do Lab 6, com GitHub, GitHub Actions e Declarative Automation Bundles (05/12/2026) | Praticar versionamento, revisão e publicação, antes de seguir com os próximos labs | Azure DevOps; validação só por Job no Databricks |

# 12. Riscos e contingências

| Risco | Contingência |
|---|---|
| Modelo de IA indisponível ou limitado no Free | Testar no Lab 1; usar o melhor modelo disponível com `temperature = 0` e saída em JSON; registrar a escolha |
| Cota diária estourada em carga pesada | Carregar por domínio; reduzir o volume de sell out por PDV no Lab 2, se necessário |
| Conexão do Power BI com o Free falhar | Dashboard AI/BI do Databricks como alternativa |
| Lakeflow Designer ou Genie mudarem de comportamento | Registrar o desvio e seguir com SQL de referência |
| Conta do Free excluída por inatividade | Tudo reconstruível a partir da pasta e do GitHub pelo Job |

# 13. Próximo passo

Labs concluídos: 1 (26/11/2026), 2 (30/11/2026), 3 (01/12/2026), 4 (01/12/2026) e 5 (02/12/2026). Próximo passo: Lab 5A (Git, Pull Requests e CI/CD) e, depois, Lab 6 (gold e dicionários).
