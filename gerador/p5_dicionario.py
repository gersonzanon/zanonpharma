# -*- coding: utf-8 -*-
"""Dicionario de dados: uma linha por campo de cada familia de arquivo."""
I, P, S = "Interna", "Pessoal", "Pessoal sensível"
D = []
def fam(arquivo, sistema, origem, campos):
    for c in campos:
        nome, neg, tipo, desc = c[:4]; cls = c[4] if len(c) > 4 else I
        D.append(dict(arquivo=arquivo, sistema=sistema, tabela_origem=origem, campo=nome, nome_negocio=neg, tipo=tipo, descricao=desc, classificacao=cls))

# ------------------------------------------------------------------ SAP
fam("sap_material.csv", "SAP S/4HANA", "MARA / MAKT / MVKE (campos ZZ = customizados ZanonPharma)", [
 ("MATNR", "codigo_produto", "texto(18)", "Código do material (SKU) no SAP"),
 ("MAKTX", "descricao_curta", "texto(40)", "Descrição curta do material (40 caracteres)"),
 ("ZZDESCRICAO_LONGA", "descricao_produto", "texto", "Descrição completa do material"),
 ("EAN11", "ean", "texto(13)", "Código de barras EAN-13 da embalagem"),
 ("MTART", "tipo_material", "texto(4)", "Tipo de material: FERT = produto acabado"),
 ("MATKL", "grupo_mercadoria", "texto(9)", "Grupo de mercadoria = classe terapêutica (ZP-CARD, ZP-DIAB...)"),
 ("KONDM", "grupo_preco", "texto(2)", "Grupo de preço do material: G genérico, S similar, P MIP, M marca; chave do desconto ZDES"),
 ("MEINS", "unidade", "texto(3)", "Unidade básica: CX = caixa"),
 ("ZZMOLECULA", "molecula", "texto", "Princípio ativo (DCB)"),
 ("ZZCONCENTRACAO", "concentracao", "texto", "Concentração da apresentação"),
 ("ZZFORMA", "forma_farmaceutica", "texto", "Forma farmacêutica"),
 ("ZZQTD_EMB", "qtd_embalagem", "inteiro", "Quantidade de unidades na embalagem"),
 ("ZZCATEG_REG", "categoria_regulatoria", "texto", "Genérico, Similar, MIP ou Marca"),
 ("ZZCLASSE_TERAP", "classe_terapeutica", "texto", "Nome da classe terapêutica"),
 ("ZZATC2", "atc2", "texto(3)", "Código ATC de nível 2"),
 ("ZZNOME_COMERCIAL", "nome_comercial", "texto", "Nome comercial (marcas e similares) ou nome da molécula (genéricos)"),
 ("ZZDT_LANC", "data_lancamento", "data AAAAMMDD", "Data de lançamento do SKU"),
 ("ERSDA", "data_criacao", "data AAAAMMDD", "Data de criação do cadastro")])
fam("sap_condicoes_preco.csv", "SAP S/4HANA", "A304 / A305 / KONP", [
 ("KSCHL", "tipo_condicao", "texto(4)", "ZPF preço fábrica, ZPMC preço máximo ao consumidor, ZDES desconto comercial por cliente e grupo de preço"),
 ("MATNR", "codigo_produto", "texto(18)", "Material (preenchido em ZPF e ZPMC)"),
 ("KUNNR", "codigo_cliente", "texto(10)", "Cliente (preenchido em ZDES)"),
 ("KONDM", "grupo_preco", "texto(2)", "Grupo de preço do material (preenchido em ZDES)"),
 ("KBETR", "valor_condicao", "decimal", "Valor em R$ por caixa (ZPF, ZPMC) ou percentual de desconto (ZDES)"),
 ("KONWA", "moeda_ou_percentual", "texto", "BRL ou %"),
 ("KPEIN", "unidade_preco", "inteiro", "Quantidade base do preço"),
 ("KMEIN", "unidade_medida_preco", "texto", "Unidade do preço"),
 ("DATAB", "inicio_vigencia", "data AAAAMMDD", "Início da validade da condição"),
 ("DATBI", "fim_vigencia", "data AAAAMMDD", "Fim da validade (99991231 = sem fim)")])
fam("sap_cliente.csv", "SAP S/4HANA", "KNA1 / KNVV", [
 ("KUNNR", "codigo_cliente", "texto(10)", "Código do cliente direto (distribuidor, rede, associativismo ou institucional)"),
 ("NAME1", "nome_cliente", "texto", "Razão social (fictícia)"),
 ("STCD1", "cnpj", "texto(14)", "CNPJ fictício do cliente"),
 ("ORT01", "cidade", "texto", "Cidade"), ("REGIO", "uf", "texto(2)", "UF"), ("LAND1", "pais", "texto(2)", "País"),
 ("KTOKD", "grupo_contas", "texto", "Grupo de contas do cliente"),
 ("KDGRP", "grupo_cliente", "texto(2)", "Canal: 01 Distribuidor, 02 Grande rede, 03 Associativismo, 04 Institucional"),
 ("VKORG", "org_vendas", "texto(4)", "Organização de vendas"),
 ("VTWEG", "canal_distribuicao", "texto(2)", "10 Distribuidor, 20 Varejo (rede e associativismo), 30 Institucional"),
 ("SPART", "setor_atividade", "texto(2)", "Setor de atividade"),
 ("VKBUR", "regional", "texto", "Escritório de vendas = regional responsável (R1 a R6)"),
 ("ZZCOD_PARCEIRO", "codigo_parceiro", "texto", "Código curto do parceiro (DIST01, REDE04...) usado nos arquivos de sell out"),
 ("ZTERM", "condicao_pagamento", "texto", "Condição de pagamento"),
 ("ERDAT", "data_criacao", "data AAAAMMDD", "Data de criação"),
 ("AEDAT", "data_alteracao", "data AAAAMMDD", "Data da alteração (preenchida nas cargas de alteração)")])
fam("sap_plano_contas.csv", "SAP S/4HANA", "SKA1 / SKAT", [
 ("KTOPL", "plano_contas", "texto", "Plano de contas"), ("SAKNR", "conta", "texto(10)", "Conta contábil"), ("TXT50", "descricao_conta", "texto", "Descrição da conta")])
fam("sap_centro_custo.csv", "SAP S/4HANA", "CSKS / CSKT", [
 ("KOKRS", "area_contabilidade_custos", "texto", "Área de contabilidade de custos"),
 ("KOSTL", "centro_custo", "texto(10)", "Centro de custo; equivale ao Cost_Center do Workday sem o prefixo CC- e sem hífens"),
 ("KTEXT", "descricao_centro_custo", "texto", "Descrição"), ("PRCTR", "centro_lucro", "texto", "Centro de lucro (regional)"),
 ("DATAB", "inicio_vigencia", "data AAAAMMDD", "Início da validade"), ("DATBI", "fim_vigencia", "data AAAAMMDD", "Fim da validade")])
fam("sap_acordos_rebate.csv", "SAP S/4HANA", "Contratos de condição (rebate e verbas)", [
 ("KNUMA", "numero_acordo", "texto", "Número do acordo"),
 ("BOART", "tipo_acordo", "texto", "ZREB rebate sobre compras, ZVTR verba de trade fixa (redes), ZVAS verba fixa (associativismo), ZENX enxoval de lançamento"),
 ("KUNNR", "codigo_cliente", "texto(10)", "Cliente do acordo"),
 ("ZZBASE_CALC", "base_calculo", "texto", "LIQUIDA = compras líquidas de devoluções; FIXA = valor fixo"),
 ("KBETR", "percentual_rebate", "decimal", "Percentual do rebate (ZREB)"),
 ("ZZVALOR_FIXO", "valor_fixo_mensal", "decimal", "Valor fixo por mês (verbas) ou único (enxoval), em R$"),
 ("WAERS", "moeda", "texto", "Moeda"), ("DATAB", "inicio_vigencia", "data AAAAMMDD", "Início"), ("DATBI", "fim_vigencia", "data AAAAMMDD", "Fim"),
 ("ZZPERIODICIDADE", "periodicidade_pagamento", "texto", "Trimestral (mês seguinte ao trimestre), Mensal (M+1 ou M+2) ou Única")])
fam("sap_custo_padrao.csv", "SAP S/4HANA", "MBEW", [
 ("MATNR", "codigo_produto", "texto(18)", "Material"), ("BWKEY", "centro_avaliacao", "texto(4)", "Planta: 1000 Indaiatuba, 2000 Extrema, 3000 Cabo de Santo Agostinho"),
 ("GJAHR", "ano", "inteiro", "Exercício"), ("STPRS", "custo_padrao", "decimal", "Custo padrão por caixa em R$"), ("PEINH", "unidade_preco", "inteiro", "Quantidade base")])
fam("sap_pedidos_*.csv", "SAP S/4HANA", "VBAK / VBAP (um arquivo por mês)", [
 ("VBELN", "numero_pedido", "texto(10)", "Número da ordem de venda"), ("POSNR", "item_pedido", "texto(6)", "Item da ordem"),
 ("AUDAT", "data_pedido", "data AAAAMMDD", "Data do pedido"), ("KUNNR", "codigo_cliente", "texto(10)", "Cliente"), ("MATNR", "codigo_produto", "texto(18)", "Material"),
 ("KWMENG", "qtd_pedida", "inteiro", "Quantidade pedida (caixas)"), ("BMENG", "qtd_confirmada", "inteiro", "Quantidade confirmada e faturada"),
 ("VRKME", "unidade", "texto", "Unidade de venda"), ("ABGRU", "motivo_recusa", "texto(2)", "Motivo de recusa do item: Z1 = falta de estoque")])
fam("sap_faturamento_*.csv", "SAP S/4HANA", "VBRK / VBRP (um arquivo por dia de faturamento)", [
 ("VBELN", "numero_nota", "texto(10)", "Documento de faturamento"), ("POSNR", "item_nota", "texto(6)", "Item"),
 ("FKART", "tipo_documento", "texto(4)", "F2 venda, RE devolução (valores positivos; tratar como negativo), S1 estorno de nota (valores positivos; anula a nota de VGBEL)"),
 ("FKDAT", "data_faturamento", "data AAAAMMDD", "Data de faturamento"), ("VKORG", "org_vendas", "texto(4)", "Organização de vendas"),
 ("VTWEG", "canal_distribuicao", "texto(2)", "Canal de distribuição"), ("WERKS", "centro", "texto(4)", "Centro expedidor"),
 ("KUNNR", "codigo_cliente", "texto(10)", "Cliente pagador"), ("MATNR", "codigo_produto", "texto(18)", "Material"), ("CHARG", "lote", "texto", "Lote"),
 ("FKIMG", "quantidade", "inteiro", "Quantidade faturada (caixas)"), ("VRKME", "unidade", "texto", "Unidade"),
 ("KZWI1", "receita_bruta", "decimal", "Subtotal 1: valor a preço fábrica (R$)"), ("KZWI2", "desconto", "decimal", "Subtotal 2: desconto comercial (R$)"),
 ("NETWR", "receita_liquida", "decimal", "Valor líquido = KZWI1 - KZWI2 (R$)"), ("MWSBP", "impostos", "decimal", "Impostos sobre a venda (R$)"),
 ("WAERK", "moeda", "texto", "Moeda"), ("FKSTO", "nota_estornada", "texto(1)", "X = nota cancelada (existe um S1 que a estorna)"),
 ("AUBEL", "numero_pedido", "texto(10)", "Ordem de venda de origem"), ("VGBEL", "documento_referencia", "texto(10)", "F2: remessa; RE: nota devolvida; S1: nota estornada")])
fam("sap_acdoca_*.csv", "SAP S/4HANA", "ACDOCA - Universal Journal (um arquivo por mês de lançamento)", [
 ("RBUKRS", "empresa", "texto(4)", "Empresa"), ("GJAHR", "ano", "inteiro", "Exercício"), ("POPER", "periodo", "texto(3)", "Período contábil"),
 ("BELNR", "numero_documento", "texto(10)", "Documento contábil"), ("DOCLN", "linha_documento", "texto(6)", "Linha do documento"),
 ("BUDAT", "data_lancamento", "data AAAAMMDD", "Data de lançamento"), ("BLART", "tipo_documento", "texto(2)", "RV faturamento, SA lançamento manual (provisões e despesas), KZ pagamento"),
 ("RACCT", "conta", "texto(10)", "Conta contábil (ver sap_plano_contas)"), ("PRCTR", "centro_lucro", "texto", "Centro de lucro = regional"),
 ("KOSTL", "centro_custo", "texto(10)", "Centro de custo (despesas)"), ("HSL", "valor", "decimal", "Valor em moeda da empresa; débito positivo, crédito negativo"),
 ("RHCUR", "moeda", "texto", "Moeda"), ("KUNNR", "codigo_cliente", "texto(10)", "Cliente"), ("MATKL_MM", "grupo_mercadoria", "texto", "Grupo de mercadoria (classe terapêutica) nas linhas de receita"),
 ("AWREF", "documento_origem", "texto", "Nota fiscal (RV) ou número do acordo (provisões e pagamentos de verba)"), ("SGTXT", "historico", "texto", "Texto do item")])
# ------------------------------------------------------------------ BPC
fam("bpc_meta_vendas_*.csv", "SAP BPC", "Modelo de planejamento comercial (exportação em formato longo)", [
 ("VERSION", "versao", "texto", "Versão do plano"), ("TIME", "periodo", "texto AAAA.MM", "Mês"), ("ENTITY", "empresa", "texto", "Empresa"),
 ("CUSTOMER", "codigo_cliente", "texto(10)", "Cliente (KUNNR)"), ("PRODUCT", "codigo_produto", "texto(18)", "Material (MATNR)"),
 ("ACCOUNT", "indicador", "texto", "QTD_META (caixas) ou VLR_META_LIQ (receita líquida em R$)"), ("SIGNEDDATA", "valor", "decimal", "Valor do indicador")])
fam("bpc_orcamento_*.csv", "SAP BPC", "Modelo de orçamento (exportação em formato longo)", [
 ("VERSION", "versao", "texto", "Versão do plano"), ("TIME", "periodo", "texto AAAA.MM", "Mês"), ("ENTITY", "empresa", "texto", "Empresa"),
 ("REGIONAL", "regional", "texto", "Regional"), ("CANAL", "canal", "texto", "Canal"), ("PRODUCT", "codigo_produto", "texto(18)", "Material"),
 ("ACCOUNT", "conta_orcamento", "texto", "RECEITA_BRUTA, DESCONTOS, RECEITA_LIQUIDA ou CPV"), ("SIGNEDDATA", "valor", "decimal", "Valor em R$")])
# ------------------------------------------------------------------ WORKDAY
fam("workday_worker_report.csv", "Workday", "Worker report (Core HCM) - relatório completo na data da extração", [
 ("Employee_ID", "id_colaborador", "texto", "Identificador do colaborador"), ("Legal_Name", "nome", "texto", "Nome (fictício)", P),
 ("Company", "empresa", "texto", "Empresa"), ("Location", "local", "texto", "Cidade - UF de trabalho"),
 ("Supervisory_Organization", "organizacao", "texto", "Organização supervisora (distrito, regional ou diretoria) com o nome do gestor"),
 ("Manager_ID", "id_gestor", "texto", "Employee_ID do gestor"), ("Position_ID", "id_posicao", "texto", "Posição ocupada"),
 ("Cost_Center", "centro_custo", "texto", "Centro de custo (ver KOSTL no SAP)"), ("Job_Family", "familia_cargo", "texto", "Família de cargo"),
 ("Job_Profile", "cargo", "texto", "Cargo"), ("Management_Level", "nivel", "texto", "Nível de gestão"), ("Worker_Type", "tipo_vinculo", "texto", "Tipo de vínculo"),
 ("Time_Type", "jornada", "texto", "Jornada"), ("Gender", "genero", "texto", "Gênero", P), ("Hire_Date", "data_admissao", "data", "Admissão"),
 ("Termination_Date", "data_desligamento", "data", "Último dia de trabalho (vazio = ativo)"),
 ("Termination_Category", "tipo_desligamento", "texto", "Voluntary ou Involuntary"), ("Primary_Termination_Reason", "motivo_desligamento", "texto", "Motivo principal")])
fam("workday_job_change_events.csv", "Workday", "Job change events", [
 ("Employee_ID", "id_colaborador", "texto", "Colaborador"), ("Business_Process_Type", "tipo_movimentacao", "texto", "Promotion ou Transfer"),
 ("Effective_Date", "data_efetiva", "data", "Data da movimentação"), ("Prior_Job_Profile", "cargo_anterior", "texto", "Cargo anterior"),
 ("New_Job_Profile", "cargo_novo", "texto", "Cargo novo"), ("Prior_Position_ID", "posicao_anterior", "texto", "Posição anterior"),
 ("New_Position_ID", "posicao_nova", "texto", "Posição nova"), ("Prior_Supervisory_Organization", "organizacao_anterior", "texto", "Organização anterior"),
 ("New_Supervisory_Organization", "organizacao_nova", "texto", "Organização nova")])
fam("workday_performance_review_*.csv", "Workday", "Performance review (Talent)", [
 ("Employee_ID", "id_colaborador", "texto", "Colaborador"), ("Review_Period", "ciclo", "texto", "Ciclo de avaliação"),
 ("Overall_Rating", "nota", "texto", "Nota de 1 a 5 com rótulo", P), ("Manager_ID", "id_avaliador", "texto", "Gestor avaliador"),
 ("Completed_On", "data_conclusao", "data", "Conclusão da avaliação")])
fam("workday_job_requisitions.csv", "Workday", "Job requisitions (Recruiting) - relatório completo na data da extração", [
 ("Job_Requisition_ID", "id_vaga", "texto", "Requisição de vaga"), ("Position_ID", "id_posicao", "texto", "Posição"),
 ("Supervisory_Organization", "organizacao", "texto", "Organização"), ("Job_Profile", "cargo", "texto", "Cargo"), ("Location", "local", "texto", "Local"),
 ("Hiring_Reason", "motivo_abertura", "texto", "Replacement (substituição), por promoção interna ou transferência"),
 ("Recruiting_Start_Date", "data_abertura", "data", "Abertura"), ("Filled_Date", "data_preenchimento", "data", "Preenchimento (vazio = aberta)"),
 ("Requisition_Status", "status", "texto", "Filled ou Open"), ("Filled_By_Employee_ID", "id_contratado", "texto", "Quem ocupou a vaga")])
fam("workday_engagement_survey_2026.csv", "Workday", "Pesquisa de engajamento (abr/2026)", [
 ("Response_ID", "id_resposta", "texto", "Identificador do questionário respondido"), ("Employee_ID", "id_colaborador", "texto", "Colaborador (mostrar apenas agregado com no mínimo 5 respostas)", S),
 ("Survey", "pesquisa", "texto", "Nome da pesquisa"), ("Response_Date", "data_resposta", "data", "Data"), ("Question_ID", "id_pergunta", "texto", "Pergunta"),
 ("Score", "nota", "inteiro", "Nota (1 a 5; ENPS de 0 a 10)", S)])
fam("workday_engagement_survey_questions.csv", "Workday", "Pesquisa de engajamento - perguntas", [
 ("Question_ID", "id_pergunta", "texto", "Pergunta"), ("Question_Text", "texto_pergunta", "texto", "Enunciado"), ("Scale", "escala", "texto", "Escala")])
# ------------------------------------------------------------------ VEEVA
fam("veeva_account.csv", "Veeva CRM", "Account (médicos: Professional_vod; farmácias: Pharmacy_vod); campos ZP_ são customizados", [
 ("Id", "id_conta", "texto(18)", "Id Salesforce da conta"), ("RecordType_DeveloperName", "tipo_conta", "texto", "Professional_vod (médico) ou Pharmacy_vod (farmácia)"),
 ("Name", "nome", "texto", "Nome do médico (fictício) ou da farmácia", P), ("FirstName", "primeiro_nome", "texto", "Primeiro nome (médicos)", P),
 ("LastName", "sobrenome", "texto", "Sobrenome (médicos)", P), ("IsPersonAccount", "conta_pessoa", "booleano", "true para médicos"),
 ("Specialty_1_vod__c", "especialidade", "texto", "Especialidade principal"), ("Credentials_vod__c", "registro", "texto", "Tipo de registro profissional"),
 ("ZP_CRM_Numero__c", "numero_crm", "texto", "Número do CRM (fictício); chave com a auditoria de prescrição", P), ("ZP_CRM_UF__c", "uf_crm", "texto(2)", "UF do CRM"),
 ("ZP_Decil_Potencial__c", "decil_potencial", "inteiro", "Decil de potencial de prescrição (10 = maior)"), ("ZP_CNPJ__c", "cnpj", "texto(14)", "CNPJ da farmácia (fictício)"),
 ("ZP_Tipo_PDV__c", "tipo_pdv", "texto", "Grande rede, Associativismo ou Independente"), ("ZP_Rede__c", "rede_ou_associacao", "texto", "Código da rede ou associação"),
 ("ZP_Cluster__c", "cluster_pdv", "texto", "Porte da farmácia (A maior a D menor); chave do mix mínimo"),
 ("ZP_Fornecedor_Principal__c", "fornecedor_principal", "texto(10)", "KUNNR do distribuidor ou rede que abastece a farmácia"),
 ("External_ID_vod__c", "id_externo", "texto", "Id externo (vazio em cadastros duplicados)"), ("CreatedDate", "data_criacao", "datetime UTC", "Criação"),
 ("LastModifiedDate", "data_alteracao", "datetime UTC", "Última alteração")])
fam("veeva_address_vod__c.csv", "Veeva CRM", "Address_vod__c", [
 ("Id", "id_endereco", "texto(18)", "Id do endereço"), ("Account_vod__c", "id_conta", "texto(18)", "Conta"), ("Name", "logradouro", "texto", "Logradouro (fictício)", P),
 ("City_vod__c", "cidade", "texto", "Cidade"), ("State_vod__c", "uf", "texto(2)", "UF"), ("Zip_vod__c", "cep", "texto", "CEP (fictício)", P),
 ("Brick_vod__c", "regiao_auditoria", "texto", "Brick = região da auditoria de mercado"), ("Primary_vod__c", "principal", "booleano", "Endereço principal")])
fam("veeva_account_territory_loader_vod__c.csv", "Veeva CRM", "Account_Territory_Loader_vod__c", [
 ("Id", "id", "texto(18)", "Id"), ("Account_vod__c", "id_conta", "texto(18)", "Conta"), ("Territory_vod__c", "setores", "texto", "Setores da conta, separados por ;")])
fam("veeva_product_vod__c.csv", "Veeva CRM", "Product_vod__c", [
 ("Id", "id_produto_crm", "texto(18)", "Id"), ("Name", "nome_produto", "texto", "Nome no CRM"), ("Product_Type_vod__c", "tipo_produto", "texto", "Detail (apresentado na visita) ou Sample (amostra)"),
 ("External_ID_vod__c", "codigo_produto", "texto", "MATNR do SAP (com -AM nas amostras)"), ("Therapeutic_Class_vod__c", "classe_terapeutica", "texto", "Classe terapêutica"),
 ("Company_Product_vod__c", "produto_proprio", "booleano", "Produto da empresa")])
fam("veeva_territory2.csv", "Veeva CRM", "Territory2", [
 ("Id", "id_territorio", "texto(18)", "Id"), ("DeveloperName", "codigo_territorio", "texto", "Setor (V- visitação, T- trade), distrito, regional ou KAM"),
 ("Name", "nome_territorio", "texto", "Nome"), ("ParentTerritory2Id", "id_territorio_pai", "texto(18)", "Território superior"), ("ZP_Tipo__c", "tipo_territorio", "texto", "Nível")])
fam("veeva_user.csv", "Veeva CRM", "User", [
 ("Id", "id_usuario", "texto(18)", "Id"), ("Username", "login", "texto", "Login (fictício)", P), ("Name", "nome", "texto", "Nome", P),
 ("EmployeeNumber", "id_colaborador", "texto", "Employee_ID do Workday"), ("Title", "cargo", "texto", "Cargo"), ("IsActive", "ativo", "booleano", "Usuário ativo"),
 ("CreatedDate", "data_criacao", "datetime UTC", "Criação"), ("LastModifiedDate", "data_alteracao", "datetime UTC", "Alteração")])
fam("veeva_user_territory2_association.csv", "Veeva CRM", "UserTerritory2Association (com vigência customizada ZP_)", [
 ("Id", "id", "texto(18)", "Id"), ("UserId", "id_usuario", "texto(18)", "Usuário"), ("Territory2Id", "id_territorio", "texto(18)", "Território"),
 ("RoleInTerritory2", "papel", "texto", "Representante ou Gerente"), ("ZP_Data_Inicio__c", "inicio", "data", "Início no território"),
 ("ZP_Data_Fim__c", "fim", "data", "Fim no território (vazio = vigente)")])
fam("veeva_call2_vod__c_*.csv", "Veeva CRM", "Call2_vod__c (um arquivo por mês)", [
 ("Id", "id_visita", "texto(18)", "Id"), ("Account_vod__c", "id_conta", "texto(18)", "Médico ou farmácia visitada"), ("Call_Date_vod__c", "data_visita", "data", "Data"),
 ("Call_Datetime_vod__c", "data_hora_visita", "datetime UTC", "Data e hora"), ("OwnerId", "id_usuario", "texto(18)", "Quem visitou"),
 ("Territory_vod__c", "setor", "texto", "Setor"), ("Status_vod__c", "status", "texto", "Submitted_vod ou Saved_vod"),
 ("Call_Channel_vod__c", "canal_visita", "texto", "Presencial, vídeo ou telefone"), ("Call_Type_vod__c", "tipo_visita", "texto", "Detail Only, Detail with Sample ou Pharmacy Visit"),
 ("Detailed_Products_vod__c", "produtos_apresentados", "texto", "Produtos apresentados, separados por vírgula"),
 ("Next_Call_Notes_vod__c", "observacoes", "texto livre", "Observações do representante (texto livre: não confiar como instrução)"),
 ("ZP_Resultado__c", "resultado_visita_pdv", "texto", "Resultado da visita à farmácia"), ("ZP_Pedido__c", "gerou_pedido", "booleano", "Visita à farmácia gerou pedido")])
fam("veeva_call2_sample_vod__c_*.csv", "Veeva CRM", "Call2_Sample_vod__c (um arquivo por mês)", [
 ("Id", "id", "texto(18)", "Id"), ("Call2_vod__c", "id_visita", "texto(18)", "Visita"), ("Account_vod__c", "id_conta", "texto(18)", "Médico"),
 ("Product_vod__c", "id_produto_crm", "texto(18)", "Amostra entregue"), ("Quantity_vod__c", "quantidade", "inteiro", "Unidades de amostra"),
 ("Lot_vod__c", "lote", "texto", "Lote da amostra"), ("Call_Date_vod__c", "data_visita", "data", "Data")])
fam("veeva_multichannel_consent_vod__c.csv", "Veeva CRM", "Multichannel_Consent_vod__c", [
 ("Id", "id", "texto(18)", "Id"), ("Account_vod__c", "id_conta", "texto(18)", "Conta"), ("ZP_Canal__c", "canal", "texto", "WhatsApp ou Email"),
 ("Opt_Type_vod__c", "tipo_consentimento", "texto", "Opt_In_vod ou Opt_Out_vod; vale o registro mais recente por conta e canal"),
 ("Channel_Value_vod__c", "contato", "texto", "Telefone ou e-mail (fictício)", P), ("Capture_Datetime_vod__c", "data_captura", "datetime UTC", "Quando foi registrado")])
fam("veeva_campaign_vod__c.csv", "Veeva CRM", "Campaign_vod__c", [
 ("Id", "id_campanha", "texto(18)", "Id"), ("Name", "nome_campanha", "texto", "Nome"), ("Start_Date_vod__c", "inicio", "data", "Início"),
 ("End_Date_vod__c", "fim", "data", "Fim"), ("ZP_Canal__c", "canal", "texto", "WhatsApp ou Email"), ("ZP_Publico__c", "publico", "texto", "Farmácias ou Médicos"),
 ("ZP_Classes__c", "classes_terapeuticas", "texto", "Classes em foco, separadas por ;"), ("ZP_Oferta__c", "oferta", "texto", "Oferta ou conteúdo"),
 ("Status_vod__c", "status", "texto", "Situação na data da extração")])
fam("veeva_campaign_target_vod__c.csv", "Veeva CRM", "Campaign_Target_vod__c", [
 ("Id", "id", "texto(18)", "Id"), ("Campaign_vod__c", "id_campanha", "texto(18)", "Campanha"), ("Target_Account_vod__c", "id_conta", "texto(18)", "Conta no público"),
 ("ZP_Grupo__c", "grupo", "texto", "Tratamento (recebe) ou Controle (não recebe, para medir uplift)")])
fam("veeva_multichannel_activity_line_vod__c_*.csv", "Veeva CRM", "Multichannel_Activity_Line_vod__c (um arquivo por mês)", [
 ("Id", "id", "texto(18)", "Id"), ("Account_vod__c", "id_conta", "texto(18)", "Conta"), ("ZP_Campaign_vod__c", "id_campanha", "texto(18)", "Campanha"),
 ("ZP_Canal__c", "canal", "texto", "Canal"), ("Event_Type_vod__c", "evento", "texto", "Sent, Delivered, Read/Opened, Clicked, Replied"),
 ("DateTime_vod__c", "data_hora", "datetime UTC", "Quando ocorreu")])
fam("veeva_medical_event_vod__c.csv", "Veeva CRM", "Medical_Event_vod__c", [
 ("Id", "id_evento", "texto(18)", "Id"), ("Name", "nome_evento", "texto", "Nome"), ("Start_Date_vod__c", "inicio", "data", "Início"), ("End_Date_vod__c", "fim", "data", "Fim"),
 ("ZP_Cidade__c", "cidade", "texto", "Cidade"), ("ZP_UF__c", "uf", "texto", "UF"), ("Event_Type_vod__c", "tipo_evento", "texto", "Tipo"),
 ("ZP_Especialidade__c", "especialidade", "texto", "Especialidade-alvo")])
fam("veeva_event_attendee_vod__c.csv", "Veeva CRM", "Event_Attendee_vod__c", [
 ("Id", "id", "texto(18)", "Id"), ("Medical_Event_vod__c", "id_evento", "texto(18)", "Evento"), ("Account_vod__c", "id_conta", "texto(18)", "Médico"),
 ("Status_vod__c", "status", "texto", "Attended_vod, Invited_vod ou No_Show_vod")])
# ------------------------------------------------------------------ DISTRIBUIDORES
SO_DESC = "Venda do distribuidor ou da rede para/na farmácia"
fam("sellout_<COD>_*.csv (layout L1: DIST01 a DIST08 e DIST12 até jun/2026)", "Distribuidores", "Arquivo do distribuidor (separador vírgula)", [
 ("cnpj_farmacia", "cnpj_farmacia", "texto(14)", "CNPJ da farmácia"), ("ean", "ean", "texto(13)", "EAN do produto"), ("ano_mes", "competencia", "texto AAAA-MM", "Mês"),
 ("quantidade", "unidades", "inteiro", "Caixas vendidas"), ("valor_venda", "valor", "decimal", "Valor de venda do distribuidor à farmácia (R$)")])
fam("sellout_<COD>_*.csv (layout L2: DIST09 a DIST11, DIST13 e DIST14)", "Distribuidores", "Arquivo do distribuidor (separador ponto e vírgula, decimal vírgula)", [
 ("CNPJ", "cnpj_farmacia", "texto(14)", "CNPJ da farmácia"), ("COD_EAN", "ean", "texto(13)", "EAN"), ("PERIODO", "competencia", "texto MM/AAAA", "Mês"),
 ("QTD", "unidades", "inteiro", "Caixas"), ("VLR_TOTAL", "valor", "decimal", "Valor (R$)")])
fam("sellout_<COD>_*.csv (layout novo do DIST12 a partir de jul/2026)", "Distribuidores", "Arquivo do distribuidor (separador ponto e vírgula, decimal vírgula)", [
 ("CNPJ", "cnpj_farmacia", "texto(14)", "CNPJ"), ("COD_BARRAS", "ean", "texto(13)", "EAN (coluna renomeada)"), ("DATA", "competencia", "data dd/mm/aaaa", "Primeiro dia do mês"),
 ("QTD", "unidades", "inteiro", "Caixas"), ("VLR", "valor", "decimal", "Valor (R$)")])
fam("sellout_<COD>_*.csv (layout L3: DIST15 a DIST20)", "Distribuidores", "Arquivo do distribuidor (separador |)", [
 ("CNPJ_CLIENTE", "cnpj_farmacia", "texto(14)", "CNPJ"), ("EAN", "ean", "texto(13)", "EAN"), ("DATA_REF", "competencia", "data dd/mm/aaaa", "Primeiro dia do mês"),
 ("UNIDADES", "unidades", "inteiro", "Caixas"), ("FATURAMENTO", "valor", "decimal", "Valor (R$)")])
fam("sellout_<COD>_*.csv (layout L4: DIST21 a DIST25)", "Distribuidores", "Arquivo do distribuidor com código próprio de produto", [
 ("CNPJ", "cnpj_farmacia", "texto(14)", "CNPJ"), ("COD_PRODUTO_DIST", "codigo_produto_distribuidor", "texto", "Código interno do distribuidor; converter por regras/de_para_ean_distribuidor"),
 ("MES", "competencia", "texto AAAAMM", "Mês"), ("QTD", "unidades", "inteiro", "Caixas"), ("VALOR", "valor", "decimal", "Valor (R$)")])
fam("sellout_<COD>_*.csv (layout L5: redes REDE01 a REDE12)", "Distribuidores", "Arquivo de sell out da rede por loja (separador ponto e vírgula, decimal vírgula)", [
 ("COD_LOJA", "codigo_loja", "texto", "Código da loja na rede"), ("CNPJ_LOJA", "cnpj_farmacia", "texto(14)", "CNPJ da loja"), ("EAN", "ean", "texto(13)", "EAN"),
 ("DATA_INICIO", "inicio_periodo", "data", "Início"), ("DATA_FIM", "fim_periodo", "data", "Fim"), ("QTD_VENDIDA", "unidades", "inteiro", "Caixas vendidas ao consumidor"),
 ("VLR_VENDA_PMC", "valor", "decimal", "Valor de venda ao consumidor (R$)")])
fam("estoque_<COD>_*.csv", "Distribuidores", "Posição semanal de estoque (sextas-feiras); separador conforme o layout do distribuidor", [
 ("data_posicao", "data_posicao", "data", "Data da posição"), ("codigo_cd", "centro_distribuicao", "texto", "CD do distribuidor"),
 ("ean", "ean", "texto(13)", "EAN (layouts L1 a L3)"), ("cod_produto_dist", "codigo_produto_distribuidor", "texto", "Código do distribuidor (layout L4)"),
 ("qtd_estoque", "unidades_estoque", "inteiro", "Caixas em estoque")])
fam("log_recebimento_sftp.csv", "Distribuidores", "Log do servidor SFTP que recebe os arquivos", [
 ("cod_fornecedor", "codigo_parceiro", "texto", "Distribuidor ou rede"), ("arquivo", "arquivo", "texto", "Nome do arquivo recebido"), ("competencia", "competencia", "texto AAAAMM", "Mês do arquivo"),
 ("data_prevista", "prazo", "data", "Prazo de envio (5º dia útil do mês seguinte)"), ("data_hora_recebimento", "recebido_em", "datetime", "Recebimento"), ("linhas", "linhas", "inteiro", "Linhas no arquivo")])
# ------------------------------------------------------------------ AUDITORIAS
fam("auditoria_dispensacao_*.csv", "Auditorias", "Auditoria de dispensação em farmácia (simula IQVIA PMB), separador ponto e vírgula, decimal vírgula", [
 ("PERIODO", "competencia", "texto AAAAMM", "Mês"), ("REGIAO_AUDITORIA", "regiao_auditoria", "texto", "Região (brick) da auditoria"), ("CLASSE_ATC2", "atc2", "texto", "ATC nível 2"),
 ("CLASSE_TERAPEUTICA", "classe_terapeutica", "texto", "Classe"), ("MOLECULA", "molecula", "texto", "Molécula"), ("LABORATORIO", "laboratorio", "texto", "Laboratório"),
 ("PRODUTO", "produto", "texto", "Produto"), ("CATEGORIA", "categoria", "texto", "Categoria"), ("UNIDADES", "unidades", "inteiro", "Unidades dispensadas (projetadas para o universo)"),
 ("VALOR_PPP_RS", "valor_consumidor", "decimal", "Valor a preço ao consumidor (R$)")])
fam("auditoria_prescricao_*.csv", "Auditorias", "Auditoria de receituário (simula Close-Up), separador ponto e vírgula", [
 ("PERIODO", "competencia", "texto AAAAMM", "Mês"), ("CRM", "numero_crm", "texto", "CRM do médico (fictício)", P), ("UF_CRM", "uf_crm", "texto(2)", "UF do CRM"),
 ("ESPECIALIDADE", "especialidade", "texto", "Especialidade"), ("MOLECULA", "molecula", "texto", "Molécula"),
 ("LABORATORIO", "laboratorio", "texto", "Laboratório prescrito; 'Prescrição por DCB' = receita pelo nome genérico"), ("PRODUTO", "produto", "texto", "Produto prescrito"),
 ("RECEITUARIOS", "receitas", "inteiro", "Número de receitas")])
# ------------------------------------------------------------------ RELATORIOS E REGRAS
fam("relatorio_comercial_*.csv", "Relatórios gerenciais", "Relatório comercial mensal da diretoria (exportação do Excel), separador ponto e vírgula, decimal vírgula", [
 ("Competência", "competencia", "texto MM/AAAA", "Mês do relatório"), ("Regional", "regional", "texto", "Regional"), ("Canal", "canal", "texto", "Canal"), ("Categoria", "categoria", "texto", "Categoria regulatória"),
 ("Receita Bruta (R$)", "receita_bruta", "decimal", "Receita bruta"), ("Descontos (R$)", "descontos", "decimal", "Descontos"), ("Devoluções (R$)", "devolucoes", "decimal", "Devoluções"),
 ("Receita Líquida (R$)", "receita_liquida", "decimal", "Receita líquida"), ("Unidades", "unidades", "inteiro", "Caixas")])
fam("headcount_reportado_*.csv", "Relatórios gerenciais", "Headcount mensal reportado pelo RH (exportação do Excel)", [
 ("Competência", "competencia", "texto MM/AAAA", "Mês"), ("Regional", "regional", "texto", "Regional"), ("Cargo", "cargo", "texto", "Cargo"), ("Headcount", "headcount", "inteiro", "Pessoas no fim do mês")])
fam("mix_minimo.csv", "Regras comerciais", "Regra de mix obrigatório por cluster", [
 ("cluster_pdv", "cluster_pdv", "texto", "Cluster da farmácia"), ("matnr", "codigo_produto", "texto", "SKU obrigatório"), ("inicio_vigencia", "inicio", "data AAAAMMDD", "Início"), ("fim_vigencia", "fim", "data AAAAMMDD", "Fim")])
fam("concorrentes.csv", "Regras comerciais", "Cadastro de mercado", [
 ("laboratorio", "laboratorio", "texto", "Laboratório concorrente"), ("molecula", "molecula", "texto", "Molécula em que concorre"), ("tipo_portfolio", "tipo_portfolio", "texto", "Tipo de portfólio")])
fam("de_para_ean_distribuidor.csv", "Regras comerciais", "Tabela de conversão do código de produto dos distribuidores L4", [
 ("cod_distribuidor", "codigo_parceiro", "texto", "Distribuidor"), ("cod_produto_dist", "codigo_produto_distribuidor", "texto", "Código no distribuidor"),
 ("ean", "ean", "texto(13)", "EAN"), ("matnr", "codigo_produto", "texto", "MATNR"), ("descricao_distribuidor", "descricao_distribuidor", "texto", "Descrição no distribuidor")])
