# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 03 · Bronze com Auto Loader (ZanonPharma)
# MAGIC Os 3.322 arquivos de `landing.arquivos` são lidos pelo **Auto Loader** e gravados na camada bronze **como chegaram**: uma tabela por família de arquivo (e por layout, no caso dos distribuidores), todas as colunas como texto (STRING), mais as colunas de linhagem `_arquivo`, `_lote`, `_dt_carga`, `_id_execucao` e `_rescued_data`.
# MAGIC Antes da carga, o cabeçalho de cada arquivo é comparado com o **contrato de layout**: o que não bate vai para a **quarentena** (`bronze.quarentena_layout`) e não entra na bronze. No fim, as linhas da bronze são conferidas, arquivo a arquivo, com o manifesto.
# MAGIC Rode uma célula por vez e mande o print do resultado de cada bloco.
# MAGIC
# MAGIC | Bloco | Pergunta |
# MAGIC |---|---|
# MAGIC | 3.1 | A landing está conferida (Lab 2) e cada um dos 3.322 arquivos tem exatamente um contrato de layout? O contrato fica em `meta.bronze_layout`. Se não, a execução **para aqui**. |
# MAGIC | 3.2 | O cabeçalho de cada arquivo é o do contrato? Os que não são vão para `bronze.quarentena_layout`, com o motivo. |
# MAGIC | 3.3 | O Auto Loader carregou, para cada uma das 50 tabelas bronze, só os arquivos aprovados no 3.2? |
# MAGIC | 3.4 | As linhas de cada arquivo na bronze são iguais às do manifesto? O resultado é acrescentado em `meta.bronze_conferencia` com o `id_execucao`. |
# MAGIC | 3.4 Resumo | Resumo por tabela, quarentena, histórico e checkpoint final (a célula falha se o checkpoint for NOK). |
# MAGIC
# MAGIC Linguagem: Python · Compute: Serverless · Tabelas sempre com o nome completo `zanonpharma.`

# COMMAND ----------

# DBTITLE 1,Bloco 3.1 - Pré-requisito e contrato de layout (meta.bronze_layout)
# Bloco 3.1 — Pré-requisito e contrato de layout (meta.bronze_layout)
# ============================================================
import os, re, csv, uuid, time
from datetime import datetime, timezone, timedelta
from pyspark.sql import types as T, functions as F

# Parâmetros (no Lab 33 viram parâmetros do Job)
CATALOGO      = "zanonpharma"
LANDING       = "/Volumes/zanonpharma/landing/arquivos"
MANIFESTO     = "/Volumes/zanonpharma/landing/zips/manifesto_arquivos.csv"
CHECKPOINTS   = "/Volumes/zanonpharma/meta/checkpoints/bronze"
T_LANDING     = "zanonpharma.meta.landing_conferencia"
T_LAYOUT      = "zanonpharma.meta.bronze_layout"
T_QUARENTENA  = "zanonpharma.bronze.quarentena_layout"
T_CONFERENCIA = "zanonpharma.meta.bronze_conferencia"
PARALELO_ARQ     = 16   # cabeçalhos lidos ao mesmo tempo (Bloco 3.2)
PARALELO_STREAMS = 4    # tabelas carregadas ao mesmo tempo pelo Auto Loader (Bloco 3.3)

ID_EXECUCAO = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
print("id_execucao:", ID_EXECUCAO)

def fmt(n):
    """Número no padrão brasileiro (1.234.567)."""
    return f"{n:,}".replace(",", ".")

# ---- Contrato de layout -------------------------------------------------
# Parceiros de cada layout de distribuidor (como estão cadastrados; o DIST12 é L1)
DIST = lambda a, b: [f"DIST{i:02d}" for i in range(a, b + 1)]
PARCEIROS = {
    "L1": DIST(1, 8) + ["DIST12"],
    "L2": DIST(9, 11) + DIST(13, 14),
    "L3": DIST(15, 20),
    "L4": DIST(21, 25),
    "L5": [f"REDE{i:02d}" for i in range(1, 13)],
}

# (tabela bronze, sistema, padrão do nome do arquivo, layout, separador, colunas na ordem do cabeçalho)
CONTRATO = [
    ("sap_material", "sap", r"sap_material\.csv", None, ",",
     ["MATNR", "MAKTX", "ZZDESCRICAO_LONGA", "EAN11", "MTART", "MATKL", "KONDM", "MEINS", "ZZMOLECULA", "ZZCONCENTRACAO", "ZZFORMA", "ZZQTD_EMB", "ZZCATEG_REG", "ZZCLASSE_TERAP", "ZZATC2", "ZZNOME_COMERCIAL", "ZZDT_LANC", "ERSDA"]),
    ("sap_condicoes_preco", "sap", r"sap_condicoes_preco\.csv", None, ",",
     ["KSCHL", "MATNR", "KUNNR", "KONDM", "KBETR", "KONWA", "KPEIN", "KMEIN", "DATAB", "DATBI"]),
    ("sap_cliente", "sap", r"sap_cliente\.csv", None, ",",
     ["KUNNR", "NAME1", "STCD1", "ORT01", "REGIO", "LAND1", "KTOKD", "KDGRP", "VKORG", "VTWEG", "SPART", "VKBUR", "ZZCOD_PARCEIRO", "ZTERM", "ERDAT", "AEDAT"]),
    ("sap_plano_contas", "sap", r"sap_plano_contas\.csv", None, ",",
     ["KTOPL", "SAKNR", "TXT50"]),
    ("sap_centro_custo", "sap", r"sap_centro_custo\.csv", None, ",",
     ["KOKRS", "KOSTL", "KTEXT", "PRCTR", "DATAB", "DATBI"]),
    ("sap_acordos_rebate", "sap", r"sap_acordos_rebate\.csv", None, ",",
     ["KNUMA", "BOART", "KUNNR", "ZZBASE_CALC", "KBETR", "ZZVALOR_FIXO", "WAERS", "DATAB", "DATBI", "ZZPERIODICIDADE"]),
    ("sap_custo_padrao", "sap", r"sap_custo_padrao\.csv", None, ",",
     ["MATNR", "BWKEY", "GJAHR", "STPRS", "PEINH"]),
    ("sap_pedidos", "sap", r"sap_pedidos_\d{6}\.csv", None, ",",
     ["VBELN", "POSNR", "AUDAT", "KUNNR", "MATNR", "KWMENG", "BMENG", "VRKME", "ABGRU"]),
    ("sap_faturamento", "sap", r"sap_faturamento_\d{8}\.csv", None, ",",
     ["VBELN", "POSNR", "FKART", "FKDAT", "VKORG", "VTWEG", "WERKS", "KUNNR", "MATNR", "CHARG", "FKIMG", "VRKME", "KZWI1", "KZWI2", "NETWR", "MWSBP", "WAERK", "FKSTO", "AUBEL", "VGBEL"]),
    ("sap_acdoca", "sap", r"sap_acdoca_\d{6}\.csv", None, ",",
     ["RBUKRS", "GJAHR", "POPER", "BELNR", "DOCLN", "BUDAT", "BLART", "RACCT", "PRCTR", "KOSTL", "HSL", "RHCUR", "KUNNR", "MATKL_MM", "AWREF", "SGTXT"]),
    ("bpc_meta_vendas", "planejamento", r"bpc_meta_vendas_\d{4}\.csv", None, ",",
     ["VERSION", "TIME", "ENTITY", "CUSTOMER", "PRODUCT", "ACCOUNT", "SIGNEDDATA"]),
    ("bpc_orcamento", "planejamento", r"bpc_orcamento_\d{4}\.csv", None, ",",
     ["VERSION", "TIME", "ENTITY", "REGIONAL", "CANAL", "PRODUCT", "ACCOUNT", "SIGNEDDATA"]),
    ("workday_worker_report", "workday", r"workday_worker_report\.csv", None, ",",
     ["Employee_ID", "Legal_Name", "Company", "Location", "Supervisory_Organization", "Manager_ID", "Position_ID", "Cost_Center", "Job_Family", "Job_Profile", "Management_Level", "Worker_Type", "Time_Type", "Gender", "Hire_Date", "Termination_Date", "Termination_Category", "Primary_Termination_Reason"]),
    ("workday_job_change_events", "workday", r"workday_job_change_events\.csv", None, ",",
     ["Employee_ID", "Business_Process_Type", "Effective_Date", "Prior_Job_Profile", "New_Job_Profile", "Prior_Position_ID", "New_Position_ID", "Prior_Supervisory_Organization", "New_Supervisory_Organization"]),
    ("workday_performance_review", "workday", r"workday_performance_review_\d{4}\.csv", None, ",",
     ["Employee_ID", "Review_Period", "Overall_Rating", "Manager_ID", "Completed_On"]),
    ("workday_job_requisitions", "workday", r"workday_job_requisitions\.csv", None, ",",
     ["Job_Requisition_ID", "Position_ID", "Supervisory_Organization", "Job_Profile", "Location", "Hiring_Reason", "Recruiting_Start_Date", "Filled_Date", "Requisition_Status", "Filled_By_Employee_ID"]),
    ("workday_engagement_survey", "workday", r"workday_engagement_survey_\d{4}\.csv", None, ",",
     ["Response_ID", "Employee_ID", "Survey", "Response_Date", "Question_ID", "Score"]),
    ("workday_engagement_survey_questions", "workday", r"workday_engagement_survey_questions\.csv", None, ",",
     ["Question_ID", "Question_Text", "Scale"]),
    ("veeva_account", "crm", r"veeva_account\.csv", None, ",",
     ["Id", "RecordType_DeveloperName", "Name", "FirstName", "LastName", "IsPersonAccount", "Specialty_1_vod__c", "Credentials_vod__c", "ZP_CRM_Numero__c", "ZP_CRM_UF__c", "ZP_Decil_Potencial__c", "ZP_CNPJ__c", "ZP_Tipo_PDV__c", "ZP_Rede__c", "ZP_Cluster__c", "ZP_Fornecedor_Principal__c", "External_ID_vod__c", "CreatedDate", "LastModifiedDate"]),
    ("veeva_address", "crm", r"veeva_address_vod__c\.csv", None, ",",
     ["Id", "Account_vod__c", "Name", "City_vod__c", "State_vod__c", "Zip_vod__c", "Brick_vod__c", "Primary_vod__c"]),
    ("veeva_account_territory_loader", "crm", r"veeva_account_territory_loader_vod__c\.csv", None, ",",
     ["Id", "Account_vod__c", "Territory_vod__c"]),
    ("veeva_territory2", "crm", r"veeva_territory2\.csv", None, ",",
     ["Id", "DeveloperName", "Name", "ParentTerritory2Id", "ZP_Tipo__c"]),
    ("veeva_user", "crm", r"veeva_user\.csv", None, ",",
     ["Id", "Username", "Name", "EmployeeNumber", "Title", "IsActive", "CreatedDate", "LastModifiedDate"]),
    ("veeva_user_territory2_association", "crm", r"veeva_user_territory2_association\.csv", None, ",",
     ["Id", "UserId", "Territory2Id", "RoleInTerritory2", "ZP_Data_Inicio__c", "ZP_Data_Fim__c"]),
    ("veeva_product", "crm", r"veeva_product_vod__c\.csv", None, ",",
     ["Id", "Name", "Product_Type_vod__c", "External_ID_vod__c", "Therapeutic_Class_vod__c", "Company_Product_vod__c"]),
    ("veeva_call2", "crm", r"veeva_call2_vod__c_\d{6}\.csv", None, ",",
     ["Id", "Account_vod__c", "Call_Date_vod__c", "Call_Datetime_vod__c", "OwnerId", "Territory_vod__c", "Status_vod__c", "Call_Channel_vod__c", "Call_Type_vod__c", "Detailed_Products_vod__c", "Next_Call_Notes_vod__c", "ZP_Resultado__c", "ZP_Pedido__c"]),
    ("veeva_call2_sample", "crm", r"veeva_call2_sample_vod__c_\d{6}\.csv", None, ",",
     ["Id", "Call2_vod__c", "Account_vod__c", "Product_vod__c", "Quantity_vod__c", "Lot_vod__c", "Call_Date_vod__c"]),
    ("veeva_multichannel_consent", "crm", r"veeva_multichannel_consent_vod__c\.csv", None, ",",
     ["Id", "Account_vod__c", "ZP_Canal__c", "Opt_Type_vod__c", "Channel_Value_vod__c", "Capture_Datetime_vod__c"]),
    ("veeva_campaign", "crm", r"veeva_campaign_vod__c\.csv", None, ",",
     ["Id", "Name", "Start_Date_vod__c", "End_Date_vod__c", "ZP_Canal__c", "ZP_Publico__c", "ZP_Classes__c", "ZP_Oferta__c", "Status_vod__c"]),
    ("veeva_campaign_target", "crm", r"veeva_campaign_target_vod__c\.csv", None, ",",
     ["Id", "Campaign_vod__c", "Target_Account_vod__c", "ZP_Grupo__c"]),
    ("veeva_multichannel_activity_line", "crm", r"veeva_multichannel_activity_line_vod__c_\d{6}\.csv", None, ",",
     ["Id", "Account_vod__c", "ZP_Campaign_vod__c", "ZP_Canal__c", "Event_Type_vod__c", "DateTime_vod__c"]),
    ("veeva_medical_event", "crm", r"veeva_medical_event_vod__c\.csv", None, ",",
     ["Id", "Name", "Start_Date_vod__c", "End_Date_vod__c", "ZP_Cidade__c", "ZP_UF__c", "Event_Type_vod__c", "ZP_Especialidade__c"]),
    ("veeva_event_attendee", "crm", r"veeva_event_attendee_vod__c\.csv", None, ",",
     ["Id", "Medical_Event_vod__c", "Account_vod__c", "Status_vod__c"]),
    ("dist_sellout_l1", "distribuidores", r"sellout_(?P<parceiro>DIST\d{2})_\d{6}(_reenvio)?\.csv", 'L1', ",",
     ["cnpj_farmacia", "ean", "ano_mes", "quantidade", "valor_venda"]),
    ("dist_sellout_l2", "distribuidores", r"sellout_(?P<parceiro>DIST\d{2})_\d{6}(_reenvio)?\.csv", 'L2', ";",
     ["CNPJ", "COD_EAN", "PERIODO", "QTD", "VLR_TOTAL"]),
    ("dist_sellout_l3", "distribuidores", r"sellout_(?P<parceiro>DIST\d{2})_\d{6}(_reenvio)?\.csv", 'L3', "|",
     ["CNPJ_CLIENTE", "EAN", "DATA_REF", "UNIDADES", "FATURAMENTO"]),
    ("dist_sellout_l4", "distribuidores", r"sellout_(?P<parceiro>DIST\d{2})_\d{6}(_reenvio)?\.csv", 'L4', ",",
     ["CNPJ", "COD_PRODUTO_DIST", "MES", "QTD", "VALOR"]),
    ("dist_sellout_l5", "distribuidores", r"sellout_(?P<parceiro>REDE\d{2})_\d{6}\.csv", 'L5', ";",
     ["COD_LOJA", "CNPJ_LOJA", "EAN", "DATA_INICIO", "DATA_FIM", "QTD_VENDIDA", "VLR_VENDA_PMC"]),
    ("dist_estoque_l1", "distribuidores", r"estoque_(?P<parceiro>DIST\d{2})_\d{6}\.csv", 'L1', ",",
     ["data_posicao", "codigo_cd", "ean", "qtd_estoque"]),
    ("dist_estoque_l2", "distribuidores", r"estoque_(?P<parceiro>DIST\d{2})_\d{6}\.csv", 'L2', ";",
     ["data_posicao", "codigo_cd", "ean", "qtd_estoque"]),
    ("dist_estoque_l3", "distribuidores", r"estoque_(?P<parceiro>DIST\d{2})_\d{6}\.csv", 'L3', "|",
     ["data_posicao", "codigo_cd", "ean", "qtd_estoque"]),
    ("dist_estoque_l4", "distribuidores", r"estoque_(?P<parceiro>DIST\d{2})_\d{6}\.csv", 'L4', ",",
     ["data_posicao", "codigo_cd", "cod_produto_dist", "qtd_estoque"]),
    ("dist_log_recebimento_sftp", "distribuidores", r"log_recebimento_sftp\.csv", None, ",",
     ["cod_fornecedor", "arquivo", "competencia", "data_prevista", "data_hora_recebimento", "linhas"]),
    ("auditoria_dispensacao", "auditorias", r"auditoria_dispensacao_\d{6}\.csv", None, ";",
     ["PERIODO", "REGIAO_AUDITORIA", "CLASSE_ATC2", "CLASSE_TERAPEUTICA", "MOLECULA", "LABORATORIO", "PRODUTO", "CATEGORIA", "UNIDADES", "VALOR_PPP_RS"]),
    ("auditoria_prescricao", "auditorias", r"auditoria_prescricao_\d{6}\.csv", None, ";",
     ["PERIODO", "CRM", "UF_CRM", "ESPECIALIDADE", "MOLECULA", "LABORATORIO", "PRODUTO", "RECEITUARIOS"]),
    ("relatorio_comercial", "relatorios", r"relatorio_comercial_\d{6}\.csv", None, ";",
     ["Competência", "Regional", "Canal", "Categoria", "Receita Bruta (R$)", "Descontos (R$)", "Devoluções (R$)", "Receita Líquida (R$)", "Unidades"]),
    ("relatorio_headcount_reportado", "relatorios", r"headcount_reportado_\d{6}\.csv", None, ";",
     ["Competência", "Regional", "Cargo", "Headcount"]),
    ("regras_mix_minimo", "regras", r"mix_minimo\.csv", None, ",",
     ["cluster_pdv", "matnr", "inicio_vigencia", "fim_vigencia"]),
    ("regras_concorrentes", "regras", r"concorrentes\.csv", None, ",",
     ["laboratorio", "molecula", "tipo_portfolio"]),
    ("regras_de_para_ean_distribuidor", "regras", r"de_para_ean_distribuidor\.csv", None, ",",
     ["cod_distribuidor", "cod_produto_dist", "ean", "matnr", "descricao_distribuidor"]),]

def nome_bronze(coluna):
    """Nome aceito pelo Delta: troca espaço, vírgula, ponto e vírgula, chaves, parênteses e '=' por '_'."""
    return re.sub(r"[ ,;{}()\n\t=]+", "_", coluna).strip("_")

def glob_de(padrao, layout):
    """Filtro de nome de arquivo para o Auto Loader (só para não ler o que não interessa)."""
    if layout:
        prefixo = padrao.split("_(?P")[0]                       # sellout ou estoque
        return f"{prefixo}_{{{','.join(PARCEIROS[layout])}}}_*.csv"
    return re.sub(r"\\d\{\d+\}", "*", padrao).replace("\\.", ".")

contrato = {}
for tabela, sistema, padrao, layout, sep, colunas in CONTRATO:
    contrato[tabela] = dict(tabela=tabela, sistema=sistema, padrao=padrao, layout=layout, sep=sep,
                            colunas=colunas, colunas_bronze=[nome_bronze(c) for c in colunas],
                            cabecalho=sep.join(colunas), glob=glob_de(padrao, layout))

# ---- Pré-requisito: a última conferência da landing (Lab 2) está toda OK -----
problemas = []
ultima = spark.sql(f"""
    SELECT id_execucao, COUNT(*) AS arquivos, SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) AS ok
    FROM {T_LANDING}
    GROUP BY id_execucao
    ORDER BY MAX(data_conferencia) DESC
    LIMIT 1""").collect()
if not ultima:
    problemas.append(f"PRÉ-REQUISITO: {T_LANDING} vazia (rode o Lab 2)")
else:
    u = ultima[0]
    print(f"Última conferência da landing: {u['id_execucao']} | arquivos: {fmt(u['arquivos'])} | OK: {fmt(u['ok'])}")
    if u["arquivos"] != u["ok"]:
        problemas.append(f"PRÉ-REQUISITO: a conferência {u['id_execucao']} tem {u['arquivos'] - u['ok']} arquivo(s) fora de OK")

# ---- Manifesto e classificação de cada arquivo no contrato -------------------
with open(MANIFESTO, encoding="utf-8", newline="") as fh:
    manifesto = {r["arquivo"]: r for r in csv.DictReader(fh)}

def classificar(arquivo, sistema):
    """Devolve a lista de tabelas bronze cujo contrato aceita o arquivo (o certo é exatamente uma)."""
    nome = arquivo.rsplit("/", 1)[-1]
    achou = []
    for c in contrato.values():
        m = re.fullmatch(c["padrao"], nome)
        if m and c["sistema"] == sistema and (c["layout"] is None or m.group("parceiro") in PARCEIROS[c["layout"]]):
            achou.append(c["tabela"])
    return achou

destino = {}                                     # arquivo -> tabela bronze do contrato
for arquivo, r in manifesto.items():
    achou = classificar(arquivo, r["sistema"])
    if len(achou) == 1:
        destino[arquivo] = achou[0]
    elif not achou:
        problemas.append(f"SEM CONTRATO: {arquivo}")
    else:
        problemas.append(f"CONTRATO AMBÍGUO: {arquivo} -> {achou}")

sem_arquivo = sorted(set(contrato) - set(destino.values()))
problemas += [f"CONTRATO SEM ARQUIVO: {t}" for t in sem_arquivo]

# ---- Grava o contrato vigente em meta.bronze_layout ---------------------------
spark.sql("CREATE VOLUME IF NOT EXISTS zanonpharma.meta.checkpoints COMMENT 'Checkpoints dos streams (Auto Loader)'")
qtd = {}
for t in destino.values():
    qtd[t] = qtd.get(t, 0) + 1
linhas_layout = [(c["tabela"], c["sistema"], c["padrao"], c["layout"],
                  ", ".join(PARCEIROS[c["layout"]]) if c["layout"] else None,
                  c["sep"], c["glob"], len(c["colunas"]), c["cabecalho"], ", ".join(c["colunas_bronze"]),
                  qtd.get(c["tabela"], 0), ID_EXECUCAO) for c in contrato.values()]
schema_layout = T.StructType([T.StructField(n, t) for n, t in [
    ("tabela_bronze", T.StringType()), ("sistema", T.StringType()), ("padrao_arquivo", T.StringType()),
    ("layout", T.StringType()), ("parceiros", T.StringType()), ("separador", T.StringType()),
    ("glob", T.StringType()), ("qtd_colunas", T.IntegerType()), ("cabecalho_esperado", T.StringType()),
    ("colunas_bronze", T.StringType()), ("arquivos_no_manifesto", T.IntegerType()), ("id_execucao", T.StringType())]])
(spark.createDataFrame(linhas_layout, schema_layout)
     .withColumn("data_registro", F.current_timestamp())
     .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(T_LAYOUT))

por_sistema = {}
for c in contrato.values():
    por_sistema[c["sistema"]] = por_sistema.get(c["sistema"], 0) + 1
print(f"Arquivos no manifesto: {fmt(len(manifesto))} | com contrato: {fmt(len(destino))} | linhas: {fmt(sum(int(r['linhas']) for r in manifesto.values()))}")
print(f"Tabelas bronze no contrato: {len(contrato)} -> " + ", ".join(f"{s} {n}" for s, n in sorted(por_sistema.items())))
print(f"Contrato gravado em {T_LAYOUT}: {len(linhas_layout)} linhas")
print(f"Problemas encontrados: {len(problemas)}")
for p in problemas[:50]:
    print("  -", p)
if problemas:
    raise RuntimeError(f"PRÉ-REQUISITO/CONTRATO NOK: {len(problemas)} problema(s). Nada foi carregado na bronze.")
print("CONTRATO OK")

# COMMAND ----------

# DBTITLE 1,Bloco 3.2 - Roteamento e quarentena de layout (bronze.quarentena_layout)
# Bloco 3.2 — Roteamento e quarentena de layout (bronze.quarentena_layout)
# ============================================================
from concurrent.futures import ThreadPoolExecutor

def ler_cabecalho(arquivo):
    """Primeira linha do arquivo, sem a quebra de linha."""
    try:
        with open(f"{LANDING}/{arquivo}", encoding="utf-8", newline="") as fh:
            return arquivo, fh.readline().rstrip("\r\n"), None
    except Exception as e:
        return arquivo, None, f"{type(e).__name__}: {e}"[:300]

def separador(cabecalho):
    return max([",", ";", "|", "\t"], key=cabecalho.count)

def motivo(c, encontrado):
    """Explica, em texto, a diferença entre o cabeçalho encontrado e o do contrato."""
    partes = []
    sep = separador(encontrado)
    if sep != c["sep"]:
        partes.append(f"separador '{c['sep']}' esperado, '{sep}' encontrado")
    cols = encontrado.split(sep)
    faltam = [x for x in c["colunas"] if x not in cols]
    novas  = [x for x in cols if x not in c["colunas"]]
    if faltam:
        partes.append("colunas que faltam: " + ", ".join(faltam))
    if novas:
        partes.append("colunas novas: " + ", ".join(novas))
    if not faltam and not novas and cols != c["colunas"]:
        partes.append("mesmas colunas em outra ordem")
    return "; ".join(partes) or "cabeçalho diferente"

t0 = time.time()
with ThreadPoolExecutor(max_workers=PARALELO_ARQ) as ex:
    cabecalhos = {a: (h, e) for a, h, e in ex.map(ler_cabecalho, sorted(destino))}

roteamento = {t: [] for t in contrato}           # tabela -> arquivos aprovados
quarentena = []
for arquivo in sorted(destino):
    c = contrato[destino[arquivo]]
    encontrado, erro = cabecalhos[arquivo]
    if erro is None and encontrado == c["cabecalho"]:
        roteamento[c["tabela"]].append(arquivo)
        continue
    r = manifesto[arquivo]
    quarentena.append((ID_EXECUCAO, arquivo, r["sistema"], r["lote"], c["tabela"], c["layout"],
                       c["cabecalho"], encontrado, erro or motivo(c, encontrado), int(r["linhas"])))

schema_q = T.StructType([T.StructField(n, t) for n, t in [
    ("id_execucao", T.StringType()), ("arquivo", T.StringType()), ("sistema", T.StringType()),
    ("lote", T.StringType()), ("tabela_prevista", T.StringType()), ("layout", T.StringType()),
    ("cabecalho_esperado", T.StringType()), ("cabecalho_encontrado", T.StringType()),
    ("motivo", T.StringType()), ("linhas_manifesto", T.LongType())]])
(spark.createDataFrame(quarentena, schema_q)
     .withColumn("data_quarentena", F.current_timestamp())
     .write.mode("append").saveAsTable(T_QUARENTENA))

aprovados = sum(len(v) for v in roteamento.values())
print(f"Arquivos com contrato: {fmt(len(destino))} | aprovados para a bronze: {fmt(aprovados)} | em quarentena: {len(quarentena)}")
print(f"Linhas em quarentena: {fmt(sum(q[9] for q in quarentena))}")
print(f"Tempo: {time.time() - t0:.0f} s")
print()
for q in quarentena:
    print(f"QUARENTENA  {q[1]}\n            {q[8]}")

# COMMAND ----------

# DBTITLE 1,Bloco 3.3 - Auto Loader: landing.arquivos -> bronze
# Bloco 3.3 — Auto Loader: landing.arquivos -> bronze
# ============================================================
def carregar(tabela):
    """Um stream do Auto Loader por tabela bronze, com schema explícito (tudo STRING) e linhagem."""
    c, arquivos = contrato[tabela], roteamento[tabela]
    if not arquivos:
        return tabela, 0, "sem arquivos aprovados"
    schema = T.StructType([T.StructField(col, T.StringType()) for col in c["colunas"]])   # nomes do cabeçalho
    t0 = time.time()
    df = (spark.readStream.format("cloudFiles")
               .option("cloudFiles.format", "csv")
               .option("header", "true")
               .option("sep", c["sep"])
               .option("quote", '"')
               .option("escape", '"')
               .option("encoding", "UTF-8")
               .option("pathGlobFilter", c["glob"])                # lê só a família (e os parceiros do layout)
               .option("rescuedDataColumn", "_rescued_data")       # o que não couber no schema vem para cá
               .schema(schema)
               .load(f"{LANDING}/dados/"))
    df = (df.withColumn("_arquivo", F.regexp_extract(F.col("_metadata.file_path"), r"(dados/.+)$", 1))
            .filter(F.col("_arquivo").isin(arquivos)))             # contrato: só os arquivos aprovados no 3.2
    for origem, novo in zip(c["colunas"], c["colunas_bronze"]):
        if origem != novo:
            df = df.withColumnRenamed(origem, novo)                  # Delta não aceita espaço e parênteses
    df = (df.withColumn("_lote", F.regexp_extract("_arquivo", r"^dados/(carga_inicial|lotes/[0-9]{4}-[0-9]{2})/", 1))
            .withColumn("_dt_carga", F.current_timestamp())
            .withColumn("_id_execucao", F.lit(ID_EXECUCAO)))
    df = df.select(*c["colunas_bronze"], "_arquivo", "_lote", "_dt_carga", "_id_execucao", "_rescued_data")
    q = (df.writeStream
           .option("checkpointLocation", f"{CHECKPOINTS}/{tabela}")
           .trigger(availableNow=True)
           .toTable(f"{CATALOGO}.bronze.{tabela}"))
    q.awaitTermination()
    spark.sql(f"COMMENT ON TABLE {CATALOGO}.bronze.{tabela} IS "
              f"'Bronze: arquivos {c['glob']} ({c['sistema']}{', layout ' + c['layout'] if c['layout'] else ''}) "
              f"como chegou; colunas STRING + linhagem. Carga pelo Auto Loader (Lab 3).'")
    return tabela, len(arquivos), f"{time.time() - t0:.0f} s"

t0 = time.time()
falhas = []
def carregar_seguro(tabela):
    try:
        return carregar(tabela)
    except Exception as e:                                           # uma tabela com erro não interrompe as outras
        falhas.append((tabela, f"{type(e).__name__}: {e}"[:500]))
        return tabela, len(roteamento[tabela]), "ERRO"

with ThreadPoolExecutor(max_workers=PARALELO_STREAMS) as ex:
    for tabela, arquivos, situacao in ex.map(carregar_seguro, list(contrato)):
        print(f"bronze.{tabela:<38} {fmt(arquivos):>6} arquivos  {situacao}")

print()
print(f"Tabelas carregadas: {len(contrato) - len(falhas)} de {len(contrato)} | tempo: {time.time() - t0:.0f} s")
for t, e in falhas:
    print(f"  - FALHA em bronze.{t}: {e}")
if falhas:
    raise RuntimeError(f"AUTO LOADER NOK: {len(falhas)} tabela(s) com erro. Mande o print; não rode o 3.4.")
print("AUTO LOADER OK")

# COMMAND ----------

# DBTITLE 1,Bloco 3.4 - Conferência bronze x manifesto (acrescentada em meta.bronze_conferencia)
# Bloco 3.4 — Conferência bronze x manifesto (acrescentada em meta.bronze_conferencia)
# ============================================================
t0 = time.time()

# 1) Linhas por arquivo em cada tabela bronze (a tabela inteira, não só esta execução)
partes = [spark.table(f"{CATALOGO}.bronze.{t}")
               .groupBy("_arquivo")
               .agg(F.count(F.lit(1)).alias("linhas"),
                    F.count("_rescued_data").alias("resgatadas"))
               .withColumn("tabela", F.lit(t))
          for t in contrato if spark.catalog.tableExists(f"{CATALOGO}.bronze.{t}")]
na_bronze = {}                                    # arquivo -> [(tabela, linhas, resgatadas)]
if partes:
    uniao = partes[0]
    for p in partes[1:]:
        uniao = uniao.unionByName(p)
    for r in uniao.collect():
        na_bronze.setdefault(r["_arquivo"], []).append((r["tabela"], r["linhas"], r["resgatadas"]))

em_quarentena = {q[1] for q in quarentena}

# 2) Status de cada arquivo
linhas_conf = []
for arquivo in sorted(set(manifesto) | set(na_bronze)):
    m = manifesto.get(arquivo)
    achados = na_bronze.get(arquivo, [])
    prevista = destino.get(arquivo)
    lb = sum(a[1] for a in achados) if achados else None
    rs = sum(a[2] for a in achados) if achados else None
    tabelas = ", ".join(sorted(a[0] for a in achados)) or None
    if m is None:
        status = "SOBRANDO"
    elif arquivo in em_quarentena:
        status = "QUARENTENA" if not achados else "QUARENTENA_NA_BRONZE"
    elif not achados and int(m["linhas"]) == 0:
        status, lb, rs = "OK", 0, 0          # arquivo só com cabeçalho: o Auto Loader não grava nada, e está certo
    elif not achados:
        status = "FALTANDO"
    elif tabelas != prevista:
        status = "TABELA_ERRADA"
    elif lb != int(m["linhas"]):
        status = "DIVERGENTE"
    elif rs:
        status = "RESGATADO"
    else:
        status = "OK"
    linhas_conf.append((ID_EXECUCAO, arquivo, m["sistema"] if m else None, m["lote"] if m else None,
                        prevista, tabelas, int(m["linhas"]) if m else None, lb, rs, status))

schema_c = T.StructType([T.StructField(n, t) for n, t in [
    ("id_execucao", T.StringType()), ("arquivo", T.StringType()), ("sistema", T.StringType()),
    ("lote", T.StringType()), ("tabela_prevista", T.StringType()), ("tabela_bronze", T.StringType()),
    ("linhas_manifesto", T.LongType()), ("linhas_bronze", T.LongType()),
    ("linhas_resgatadas", T.LongType()), ("status", T.StringType())]])
if spark.catalog.tableExists(T_CONFERENCIA):            # rodar o 3.4 de novo não duplica a execução
    spark.sql(f"DELETE FROM {T_CONFERENCIA} WHERE id_execucao = '{ID_EXECUCAO}'")
(spark.createDataFrame(linhas_conf, schema_c)
     .withColumn("data_conferencia", F.current_timestamp())
     .write.mode("append").saveAsTable(T_CONFERENCIA))

# 3) Números do checkpoint
cont = {}
for r in linhas_conf:
    cont[r[9]] = cont.get(r[9], 0) + 1
linhas_man  = sum(int(r["linhas"]) for r in manifesto.values())
linhas_brz  = sum(r[7] or 0 for r in linhas_conf if r[9] == "OK")
linhas_qua  = sum(q[9] for q in quarentena)
resgatadas  = sum(r[8] or 0 for r in linhas_conf)

# I2 do gabarito: sell out do DIST12 a partir de 202607 (6 arquivos) em quarentena
i2 = sorted(a for a in manifesto if re.search(r"/sellout_DIST12_2026(0[7-9]|1[0-2])\.csv$", a))
i2_ok = len(i2) == 6 and set(i2) <= em_quarentena
outros_q = sorted(em_quarentena - set(i2))

CHECKPOINT_OK = (cont.get("OK", 0) == aprovados
                 and cont.get("OK", 0) + cont.get("QUARENTENA", 0) == len(manifesto)
                 and linhas_brz + linhas_qua == linhas_man
                 and resgatadas == 0 and i2_ok)

print(f"id_execucao: {ID_EXECUCAO}")
print(f"Arquivos no manifesto: {fmt(len(manifesto))} | OK na bronze: {fmt(cont.get('OK', 0))} | em quarentena: {cont.get('QUARENTENA', 0)}")
print("Outros status: " + (", ".join(f"{k} {v}" for k, v in sorted(cont.items()) if k not in ("OK", "QUARENTENA")) or "nenhum"))
print(f"Linhas: manifesto {fmt(linhas_man)} | bronze {fmt(linhas_brz)} | quarentena {fmt(linhas_qua)} | "
      f"bronze + quarentena {fmt(linhas_brz + linhas_qua)}")
print(f"Linhas com _rescued_data: {fmt(resgatadas)}")
print(f"I2 (gabarito): sell out do DIST12 de jul a dez/2026 em quarentena: {sum(a in em_quarentena for a in i2)} de {len(i2)}")
print(f"Outros arquivos em quarentena (fora do I2): {len(outros_q)}")
for a in outros_q:
    print("  -", a)
print(f"Tempo: {time.time() - t0:.0f} s")
print()
print("CHECKPOINT OK" if CHECKPOINT_OK else "CHECKPOINT NOK: veja a célula seguinte")

# COMMAND ----------

# DBTITLE 1,Bloco 3.4 - Resumo, quarentena, histórico e checkpoint final
# Bloco 3.4 — Resumo, quarentena, histórico e checkpoint final
# ============================================================
# 1) Esta execução, por tabela bronze
display(spark.sql(f"""
    SELECT sistema, tabela_prevista AS tabela_bronze,
           COUNT(*)                                              AS arquivos,
           SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END)        AS ok,
           SUM(CASE WHEN status = 'QUARENTENA' THEN 1 ELSE 0 END) AS quarentena,
           SUM(linhas_manifesto)                                 AS linhas_manifesto,
           SUM(linhas_bronze)                                    AS linhas_bronze
    FROM {T_CONFERENCIA}
    WHERE id_execucao = '{ID_EXECUCAO}'
    GROUP BY sistema, tabela_prevista
    ORDER BY sistema, tabela_prevista"""))

# 2) Arquivos em quarentena nesta execução
display(spark.sql(f"""
    SELECT arquivo, lote, tabela_prevista, layout, motivo, linhas_manifesto
    FROM {T_QUARENTENA}
    WHERE id_execucao = '{ID_EXECUCAO}'
    ORDER BY arquivo"""))

# 3) Arquivos com problema (deve vir vazia: só OK e QUARENTENA são esperados)
display(spark.sql(f"""
    SELECT arquivo, tabela_prevista, tabela_bronze, status, linhas_manifesto, linhas_bronze, linhas_resgatadas
    FROM {T_CONFERENCIA}
    WHERE id_execucao = '{ID_EXECUCAO}' AND status NOT IN ('OK', 'QUARENTENA')
    ORDER BY arquivo"""))

# 4) Histórico das execuções
display(spark.sql(f"""
    SELECT id_execucao,
           MIN(data_conferencia)                                  AS data_conferencia,
           COUNT(*)                                               AS arquivos,
           SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END)         AS ok,
           SUM(CASE WHEN status = 'QUARENTENA' THEN 1 ELSE 0 END) AS quarentena,
           SUM(linhas_bronze)                                     AS linhas_bronze
    FROM {T_CONFERENCIA}
    GROUP BY id_execucao
    ORDER BY data_conferencia"""))

# 5) Checkpoint final: num Job (Lab 33), a falha interrompe o fluxo antes da silver
if not CHECKPOINT_OK:
    raise RuntimeError(f"CHECKPOINT NOK na execução {ID_EXECUCAO}: veja as tabelas acima.")
print(f"CHECKPOINT OK · execução {ID_EXECUCAO}")

# COMMAND ----------

# DBTITLE 1,Apoio - Recomeçar a bronze (rode só se o roteiro pedir)
# Apoio — Recomeçar a bronze (rode só se o roteiro pedir)
# ============================================================
# Apaga as tabelas bronze do contrato e os checkpoints do Auto Loader, para carregar tudo de novo.
# Os históricos (bronze.quarentena_layout e meta.bronze_conferencia) e a landing NÃO são apagados.
CONFIRMAR = False          # troque para True só quando o roteiro pedir
if not CONFIRMAR:
    print("Nada foi apagado (CONFIRMAR = False).")
else:
    for t in contrato:
        spark.sql(f"DROP TABLE IF EXISTS {CATALOGO}.bronze.{t}")
    dbutils.fs.rm(CHECKPOINTS, True)
    print(f"Apagadas {len(contrato)} tabelas bronze e os checkpoints em {CHECKPOINTS}. Rode de novo a partir do Bloco 3.1.")
