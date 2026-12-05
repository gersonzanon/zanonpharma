---
title: "Lab 04 — Silver de cadastros"
subtitle: "Projeto ZanonPharma · Databricks Free + Power BI · executado em 01/12/2026"
author: "Gerson Zanon"
---

# Objetivo e resultado

**Objetivo:** transformar os cadastros da bronze (SAP, Veeva e Workday, com nomes técnicos) em tabelas silver com nomes de negócio, tipos corretos, histórico (SCD2) e de-para, e encontrar no sell out o que não tem cadastro: CNPJs sem cadastro ou inválidos (I4), médicos duplicados (I5) e EANs sem de-para (I6).

**Resultado:** 14 tabelas silver de cadastro, com nomes de negócio tirados do dicionário de dados da origem (377 campos em `meta.dicionario_origem`). Cliente, farmácia e médico ficaram em SCD2: 61 versões para 60 clientes e 15.134 versões para 15.025 médicos (109 mudanças de decil nos lotes de out a dez/2026). Os três problemas plantados do lab foram encontrados com os números do gabarito e gravados em `meta.cadastro_pendencias`: I4 com 40 CNPJs sem cadastro (20 no DIST07 e 20 no DIST11) e 15 inválidos, I5 com 25 médicos duplicados e I6 com 3 EANs do DIST18 e 139.264 caixas sem produto. As 32 checagens do checkpoint deram OK, sem nenhuma correção no notebook.

| Bloco | Recurso | Objetivo | Resultado | O que ficou provado |
|---|---|---|---|---|
| 4.1 | Dicionário de dados (`meta.dicionario_origem`) e views de trabalho | Traduzir os nomes técnicos pela fonte oficial, sem de-para escrito à mão | OK | Bronze conferida (3.322 OK ou quarentena); 377 campos gravados; 13 cadastros com 100% das colunas traduzidas |
| 4.2 | SAP: produto, preço e cliente (SCD2 com `MERGE`) | Ter produto e preço tipados e o histórico do cliente | OK | 155 produtos, 1.825 condições; cliente com 61 linhas e 60 atuais: só a REDE10 mudou (cidade); o DIST12, só com a data de alteração, não gerou versão |
| 4.3 | Estrutura do CRM | Ter a hierarquia comercial e quem ocupou cada setor | OK | 422 territórios com regional e distrito; 708 usuários; 744 ocupações; 78 produtos do CRM |
| 4.4 | Farmácias e médicos (SCD2) e de-para de médico | Ter as contas com endereço, setor e histórico, e ligar as duplicadas à principal | OK | 8.000 farmácias; 15.134 versões e 15.025 médicos atuais; 25 duplicadas ligadas à principal (I5) |
| 4.5 | Workday | Ter a força de campo e as movimentações | OK | 711 colaboradores (410 ativos e 301 desligados); 37 movimentações (26 transferências e 11 promoções) |
| 4.6 | De-para de EAN e pendências (`meta.cadastro_pendencias`) | Achar no sell out o que não tem cadastro, sem corrigir nem apagar | OK | 930 linhas de de-para; I4 40 + 15, I5 25 e I6 3 EANs com 139.264 caixas; nenhum código de distribuidor sem de-para |
| 4.7 | Conferência (`meta.silver_cadastros_conferencia`) | Provar consistência dos cadastros e bater com o gabarito | OK | 32 de 32 checagens OK |
| 4.8 | Documentação | Registrar o lab para continuidade e consulta | OK | Apostila, resumo e planilha |

**Arquivos do lab:** `notebooks\lab04_silver_cadastros` (`.ipynb` para importar; `.py` para leitura), `docs\Lab04_Roteiro.md` e `Resumo_Labs\Resumo_lab04.docx`. Antes do lab, o `meta\dicionario_dados.csv` foi enviado para o volume `landing.zips`, ao lado do manifesto.

**Evidências:** os resultados das células foram registrados em texto e estão nas tabelas desta apostila (sem prints de tela neste lab).

**O que o lab criou no Databricks:**

| Objeto | Conteúdo |
|---|---|
| `meta.dicionario_origem` | Dicionário de dados da origem: nome técnico, nome de negócio, tipo, descrição e classificação (377 campos) |
| `silver.produto`, `silver.produto_preco` | Materiais do SAP e condições de preço (ZPF, ZPMC e ZDES) |
| `silver.cliente` | Clientes do SAP em SCD2 |
| `silver.territorio`, `silver.usuario_crm`, `silver.setor_ocupacao`, `silver.produto_crm` | Setores com a hierarquia, usuários do CRM, ocupação dos setores e produtos do CRM |
| `silver.farmacia`, `silver.medico` | Contas do Veeva com endereço e setor, em SCD2 |
| `silver.de_para_medico` | Cada conta de médico ligada à conta principal (mesmo CRM + UF) |
| `silver.colaborador`, `silver.colaborador_movimentacao` | Colaboradores (último relatório do Workday) e movimentações |
| `silver.de_para_ean` | EAN do SAP e código do produto nos distribuidores L4 |
| Função `meta.cnpj_valido(cnpj)` | Validação dos dígitos verificadores do CNPJ, para reutilizar no Lab 5 |
| `meta.cadastro_pendencias` | Pendências de cadastro por tipo, chave e parceiro (histórico por `id_execucao`) |
| `meta.silver_cadastros_conferencia` | Checagens do checkpoint (histórico por `id_execucao`) |

# Bloco 4.1 — Pré-requisito e dicionário

**Como fazer:** subir o `meta\dicionario_dados.csv` para o volume `landing.zips` (**Catalog** → `zanonpharma` → `landing` → **Volumes** → `zips` → **Upload to this volume**). Em **Workspace** → **Home** → `zanonpharma` → ⋮ → **Import** → **File**, importar `lab04_silver_cadastros.ipynb`, conferir o compute **Serverless** e rodar a célula do Bloco 4.1.

A célula confere que a última conferência da bronze (Lab 3) só tem arquivos OK ou em quarentena, grava o dicionário em `meta.dicionario_origem` e cria uma view de trabalho para cada cadastro (`stg_<tabela>`). A view troca cada nome técnico pelo nome de negócio do dicionário (por exemplo, `MATNR` vira `codigo_produto` e `ZP_CRM_Numero__c` vira `numero_crm`) e ganha a ordem do lote (`carga_inicial` antes de `lotes/AAAA-MM`). Se alguma coluna da bronze não tiver tradução, a célula para com erro e nada é gravado na silver.

**Checkpoint:** `Última conferência da bronze: 20261201_204643_02a185 | arquivos: 3.322 | OK ou quarentena: 3.322`, `Dicionário: 377 campos gravados`, `Problemas encontrados: 0` e `DICIONÁRIO OK`. Execução `20261201_214839_5f9550`.

| View | Colunas traduzidas | Linhas |
|---|---|---|
| `stg_sap_material` | 18 | 155 |
| `stg_sap_condicoes_preco` | 10 | 1.825 |
| `stg_sap_cliente` | 16 | 62 |
| `stg_veeva_account` | 19 | 23.145 |
| `stg_veeva_address` | 8 | 23.025 |
| `stg_veeva_account_territory_loader` | 3 | 23.025 |
| `stg_veeva_territory2` | 5 | 1.688 |
| `stg_veeva_user` | 8 | 2.761 |
| `stg_veeva_user_territory2_association` | 6 | 2.898 |
| `stg_veeva_product` | 6 | 78 |
| `stg_workday_worker_report` | 18 | 2.773 |
| `stg_workday_job_change_events` | 9 | 37 |
| `stg_regras_de_para_ean_distribuidor` | 5 | 775 |

# Bloco 4.2 — SAP

**Como fazer:** rodar a célula do Bloco 4.2.

- **`silver.produto`:** os 155 materiais, com as datas do SAP (`AAAAMMDD`) convertidas para data e a quantidade da embalagem como número.
- **`silver.produto_preco`:** as 1.825 condições de preço: preço fábrica (ZPF) e preço máximo ao consumidor (ZPMC) por produto, e desconto por cliente e grupo de preço (ZDES, em %), com início e fim de vigência. Valores em `DECIMAL(18,2)`.
- **`silver.cliente`:** os clientes em **SCD2**.

**Como o SCD2 foi montado:** a tabela é refeita da bronze a cada execução. O primeiro lote cria a versão 1 de cada cliente, válida desde a data de criação. Os lotes seguintes são aplicados em ordem com `MERGE`: o notebook calcula um hash dos atributos; se o hash mudou, a versão atual é fechada na data da alteração e a nova é inserida; se só mudou a data de alteração, nada acontece. Cada linha tem `valido_de`, `valido_ate` (9999-12-31 na atual), `atual` e `versao`.

**Checkpoint:** `silver.produto 155 linhas`, `silver.produto_preco 1.825 linhas` e `silver.cliente 61 linhas | 60 atuais | 2 lotes aplicados`.

| codigo_cliente | nome_cliente | cidade | versao | valido_de | valido_ate | atual | _lote |
|---|---|---|---|---|---|---|---|
| 0001000035 | Drogarias Popular Express | Ribeirão Preto | 1 | 2012-03-15 | 2026-11-09 | false | carga_inicial |
| 0001000035 | Drogarias Popular Express | Sorocaba | 2 | 2026-11-09 | 9999-12-31 | true | lotes/2026-11 |

O lote de novembro trouxe dois clientes. A REDE10 mudou de cidade e ganhou a versão 2. O DIST12 veio só com a data de alteração preenchida, sem mudança de atributo, e não gerou versão: é para isso que serve o hash.

# Bloco 4.3 — Estrutura do CRM

**Como fazer:** rodar a célula do Bloco 4.3. Território, usuários e ocupação vêm completos em cada lote; vale o último (dez/2026).

- **`silver.territorio`:** cada território com o distrito e a regional a que pertence (setor → distrito → regional, por até dois níveis de pai).
- **`silver.usuario_crm`:** usuários do Veeva, com o número do colaborador (o mesmo `Employee_ID` do Workday).
- **`silver.setor_ocupacao`:** quem ocupou cada território, com papel, início e fim, já com o colaborador, o distrito e a regional.
- **`silver.produto_crm`:** produtos de detalhe e de amostra, com o código do SAP.

**Checkpoint:** `silver.territorio 422`, `silver.usuario_crm 708`, `silver.setor_ocupacao 744` e `silver.produto_crm 78`.

| tipo_territorio | territorios | sem_regional | setor_sem_distrito |
|---|---|---|---|
| Visitação médica | 300 | 0 | 0 |
| Trade | 80 | 0 | 0 |
| Distrito | 30 | 0 | 0 |
| Regional | 6 | 0 | 0 |
| Key Account | 6 | 0 | 0 |

# Bloco 4.4 — Farmácias e médicos

**Como fazer:** rodar a célula do Bloco 4.4. As contas do Veeva ganham o endereço principal (cidade, UF, CEP e região da auditoria) e o setor, e passam pelo mesmo SCD2 do cliente: farmácias e médicos separados pelo tipo de conta.

**Deduplicação (I5):** médicos com o mesmo CRM e UF são o mesmo médico. A `silver.de_para_medico` liga cada conta à conta principal, escolhida pela regra: tem `id_externo`, depois a criada primeiro. As duplicadas não são apagadas; ficam marcadas (`duplicada = true`) para que as visitas lançadas nelas sejam somadas à principal (Lab 19).

**Checkpoint:** `silver.farmacia 8.000 linhas | 8.000 atuais | 1 lote(s) aplicado(s)`, `silver.medico 15.134 linhas | 15.025 atuais | 4 lote(s) aplicado(s)` e `silver.de_para_medico 15.025 linhas | contas duplicadas ligadas ao principal: 25`.

| versao | versoes_de_medico | primeira_data | ultima_data |
|---|---|---|---|
| 1 | 15.025 | 2018-01-01 | 2025-05-23 |
| 2 | 109 | 2026-10-20 | 2026-12-22 |

Os lotes de out, nov e dez trouxeram 120 contas de médicos, mas 11 vieram só com a data de alteração nova; as outras 109 mudaram de decil e ganharam a versão 2 (38 em outubro, 35 em novembro e 36 em dezembro).

| numero_crm | uf_crm | conta_duplicada | nome_duplicada | id_conta_principal | nome_principal | id_externo_principal |
|---|---|---|---|---|---|---|
| 170699 | BA | 001ZP0000000003m8G | Dra. Raquel Brito | 001ZP00000000001PQ | Dra. Raquel Brito Pereira | HCP-5419 |
| 121574 | CE | 001ZP0000000003m8K | Dra. Isabela Andrade | 001ZP00000000001l7 | Dra. Isabela Andrade Nascimento | HCP-6764 |
| 151923 | CE | 001ZP0000000003m8J | Dra. Elaine Alves | 001ZP00000000001aM | Dra. Elaine Alves Souza | HCP-6097 |
| 159540 | DF | 001ZP0000000003m8X | Dra. Tatiane Rocha | 001ZP00000000003bl | Dra. Tatiane Rocha Costa | HCP-13872 |
| 37174 | GO | 001ZP0000000003m8B | Dra. Luciana Siqueira | 001ZP00000000000qM | Dra. Luciana Siqueira Batista | HCP-3245 |
| 24428 | MG | 001ZP0000000003m8V | Dra. Maria Fernandes | 001ZP00000000003Ql | Dra. Maria Fernandes Santana | HCP-13190 |
| 90407 | MG | 001ZP0000000003m89 | Dra. Daniela Campos | 001ZP00000000000OR | Dra. Daniela Campos Vieira | HCP-1514 |
| 119972 | MT | 001ZP0000000003m8L | Dra. Helena Santos | 001ZP00000000001rE | Dra. Helena Santos Santos | HCP-7143 |
| 254440 | PA | 001ZP0000000003m8P | Dr. Paulo Queiroz | 001ZP00000000002Wi | Dr. Paulo Queiroz Ribeiro | HCP-9715 |
| 39217 | PA | 001ZP0000000003m8M | Dr. Igor Freitas | 001ZP000000000020P | Dr. Igor Freitas Vieira | HCP-7712 |

# Bloco 4.5 — Workday

**Como fazer:** rodar a célula do Bloco 4.5.

- **`silver.colaborador`:** o último relatório de colaboradores (dez/2026), com as datas tipadas e o campo `ativo` (sem data de desligamento).
- **`silver.colaborador_movimentacao`:** promoções e transferências de todos os lotes, sem repetir, com a data efetiva. É daqui que sai o histórico de cargos dos 36 meses (Labs 29 a 31).

**Checkpoint:** `silver.colaborador 711 linhas` e `silver.colaborador_movimentacao 37 linhas`.

| ativo | colaboradores | primeira_admissao | ultimo_desligamento |
|---|---|---|---|
| true | 410 | 2009-01-13 | — |
| false | 301 | 2008-12-22 | 2026-12-27 |

| tipo_movimentacao | movimentacoes | primeira | ultima |
|---|---|---|---|
| Promotion | 11 | 2024-02-29 | 2026-10-14 |
| Transfer | 26 | 2024-04-04 | 2026-12-06 |

# Bloco 4.6 — De-para e pendências de cadastro

**Como fazer:** rodar a célula do Bloco 4.6. Ela faz três coisas:

- cria a função **`meta.cnpj_valido(cnpj)`**, que confere os 14 dígitos, descarta sequências repetidas e calcula os dois dígitos verificadores. A função fica no catálogo para ser usada de novo nas expectations do Lab 5;
- monta o **`silver.de_para_ean`**: os 155 EANs do SAP e os 775 códigos de produto dos distribuidores L4 (que mandam código próprio), conferindo que o código aponta para um produto existente e com o mesmo EAN;
- junta o sell out dos cinco layouts da bronze num formato só (parceiro, competência, CNPJ, EAN e unidades; o L4 ganha o EAN pelo de-para) e cruza com os cadastros. O que não tem cadastro vai para **`meta.cadastro_pendencias`**, agrupado por tipo, chave e parceiro, com primeira e última competência, arquivos, linhas e unidades. Nada é corrigido nem apagado.

O sell out cruzado é o que está na bronze: os 12 arquivos do DIST12 em quarentena (Lab 3) ficam de fora até o Lab 15.

**Checkpoint:** `silver.de_para_ean 930 linhas` e a tabela de pendências:

| codigo_gabarito | tipo | chaves | parceiros | desde | linhas | unidades |
|---|---|---|---|---|---|---|
| I4 | CNPJ_INVALIDO | 15 | 1 | 202508 | 3.971 | 285.165 |
| I4 | CNPJ_SEM_CADASTRO | 40 | 2 | 202506 | 3.040 | 62.935 |
| I5 | MEDICO_DUPLICADO | 25 | 0 | — | — | — |
| I6 | EAN_SEM_DEPARA | 3 | 1 | 202501 | 2.064 | 139.264 |

Não apareceu a pendência `CODIGO_DIST_SEM_DEPARA`: todos os códigos dos distribuidores L4 têm de-para.

# Bloco 4.7 — Conferência e checkpoint

**Como fazer:** rodar a célula do Bloco 4.7. Ela faz 32 checagens, grava o resultado em `meta.silver_cadastros_conferencia` (histórico por `id_execucao`, idempotente) e termina com erro se alguma der NOK.

| Grupo | Checagens | O que confere | Resultado |
|---|---|---|---|
| SCD2 | 9 | Cliente, farmácia e médico: chaves atuais = chaves na bronze (60, 8.000 e 15.025), uma versão atual por chave e vigências sem buraco nem sobreposição | 9 OK |
| Linhas | 8 | Cada cadastro de foto com as linhas do último lote da bronze (155, 1.825, 422, 708, 744, 78 e 711) e 37 movimentações distintas | 8 OK |
| Integridade | 7 | EAN sem repetição; de-para de distribuidor com produto e EAN iguais ao SAP; hierarquia completa; contas com setor e endereço; ocupação e usuários ligados ao Workday; nenhum código L4 sem de-para | 7 OK |
| Gabarito | 8 | I4: 40 (20 + 20) sem cadastro e 15 inválidos, desde 202506 e 202508; I5: 25 duplicadas, todas com id externo vazio; I6: 3 EANs do DIST18 e 139.264 caixas | 8 OK |

**Checkpoint:** `Checagens: 32 | OK: 32 | NOK: 0` e `CHECKPOINT OK · execução 20261201_214839_5f9550`.

# Decisões e achados

| Tema | Decisão ou achado |
|---|---|
| Nomes de negócio | Vêm do `dicionario_dados.csv` da origem, gravado em `meta.dicionario_origem`; o notebook não tem de-para de nomes escrito à mão e para se faltar tradução |
| Dicionário no Databricks | Enviado para `landing.zips`, junto com o manifesto (arquivos de controle da origem); `landing.arquivos` continua só com o que veio dos zips |
| SCD2 | Cliente, farmácia e médico; a tabela é refeita da bronze a cada execução, aplicando os lotes em ordem com `MERGE`; versão nova só quando o hash dos atributos muda |
| Vigência | Versão 1 desde a data de criação; versões seguintes desde a data de alteração; `valido_ate` da versão fechada = `valido_de` da seguinte; atual com 9999-12-31 |
| Cadastros de foto | Território, usuários, ocupação e colaboradores vêm completos em cada lote: vale o último |
| Colaborador | Estado do último relatório; o histórico de 36 meses vem das movimentações com data efetiva, e não da comparação entre relatórios |
| Duplicidade de médico (I5) | Mesmo CRM + UF; principal = conta com id externo, depois a mais antiga; duplicadas marcadas, não apagadas |
| Pendências (I4, I6) | Marcadas em `meta.cadastro_pendencias`, não corrigidas; quem usa são as expectations (Lab 5) e o agente de ingestão (Lab 15) |
| CNPJ | Função SQL `meta.cnpj_valido` no catálogo, para a mesma regra valer em todos os labs |
| Tipos | Datas do SAP com `try_to_timestamp` e valores com `try_cast`: um valor inválido vira nulo em vez de derrubar a carga (o modo ANSI do Serverless faria a consulta falhar) |
| Dados pessoais | Nomes, CRM e gênero entram na silver como estão; máscaras e permissões no Lab 32 (a classificação já está no dicionário) |
| Teste local | Sem Spark no ambiente de preparação: os números esperados foram calculados com pandas e a regra do CNPJ testada em sqlite; o notebook rodou no Databricks sem correção |

# Resumo para o README

Lab 4: silver de cadastros. Os nomes técnicos do SAP, do Veeva e do Workday foram traduzidos pelo dicionário de dados da origem (377 campos em `meta.dicionario_origem`), com tipos corretos. Cliente, farmácia e médico ficaram em SCD2 com `MERGE` aplicado lote a lote e versão nova só quando o hash dos atributos muda: 61 versões para 60 clientes e 15.134 para 15.025 médicos. Também entraram a hierarquia de territórios, a ocupação dos setores, os colaboradores e as movimentações do Workday, e o de-para de EAN e de médico. O cruzamento do sell out da bronze com os cadastros encontrou os problemas plantados com os números do gabarito: 40 CNPJs sem cadastro e 15 inválidos (I4), 25 médicos duplicados (I5) e 3 EANs com 139.264 caixas sem produto (I6), registrados em `meta.cadastro_pendencias`. As 32 checagens do checkpoint deram OK.
